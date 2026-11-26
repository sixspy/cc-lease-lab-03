"""满池双申领 · 争用失败测丙：两路同时申领各留一行生效，这支也红。"""
import json
import os
import tempfile
import threading
from pathlib import Path

_tmp = tempfile.mkdtemp()
os.environ["数据目录"] = _tmp
os.environ["夹具目录"] = str(Path(__file__).resolve().parents[2] / "fixtures")
os.environ["会话密钥"] = "test-lease-key"

import pytest
from fastapi.testclient import TestClient

from app import seed
from app.db import 连接
from app.factory import create_app

轮数 = 4


def setup_module():
    seed.初始化库()


def _夹具() -> dict:
    return json.loads(
        Path(os.environ["夹具目录"]).joinpath("满池双申领.json").read_text(encoding="utf-8")
    )


def _造池(client, 体: dict, i: int) -> str:
    池 = 体["池"]
    池键 = f"{池['池键']}-b{i}"
    client.post("/api/资源池", json={"池键": 池键, "名称": 池["名称"], "容量": 池["容量"]})
    预置 = dict(体["预置租约"], 池键=池键, 租约号=f"ls-full-seed-b{i}")
    assert client.post("/api/租约/申领", json=预置).status_code == 200
    row = client.get("/api/资源池").json()
    该池 = [r for r in row if r["池键"] == 池键][0]
    assert int(该池["已占"]) == int(池["容量"]) - 1
    return 池键


def _两路并发(client, 池键: str, i: int):
    栅栏 = threading.Barrier(2)
    结果 = {}

    def 跑(位: int, 租户: str):
        栅栏.wait()
        结果[位] = client.post(
            "/api/租约/申领",
            json={
                "池键": 池键,
                "租户": 租户,
                "租期分钟": 60,
                "立即生效": True,
                "租约号": f"ls-full-b{租户}-{i}",
            },
        )

    线程们 = [
        threading.Thread(target=跑, args=(0, "tenant-a")),
        threading.Thread(target=跑, args=(1, "tenant-b")),
    ]
    for t in 线程们:
        t.start()
    for t in 线程们:
        t.join()
    return [结果[0], 结果[1]]


def test_丙_两路同时申领不得各留一行生效():
    app = create_app()
    client = TestClient(app)
    assert client.post("/api/登录", json={"账号": "admin", "密码": "123456"}).status_code == 200
    体 = _夹具()
    失败轮 = []
    for i in range(轮数):
        池键 = _造池(client, 体, i)
        两路 = _两路并发(client, 池键, i)
        码 = sorted(r.status_code for r in 两路)
        if 码 != [200, 400]:
            失败轮.append((i, "两路同时申领须一经一拒", 码, [r.text for r in 两路]))
            continue
        拒 = [r for r in 两路 if r.status_code == 400][0]
        if "争用失败" not in 拒.text:
            失败轮.append((i, "败方拒回文案须写明争用失败", 拒.text))
        该池 = [r for r in client.get("/api/资源池").json() if r["池键"] == 池键][0]
        租约行 = [r for r in client.get("/api/租约").json() if r["池键"] == 池键]
        生效行 = [r for r in 租约行 if r["状态"] in ("生效中", "已续约", "待生效")]
        if int(该池["已占"]) != len(生效行):
            失败轮.append((i, "服务端与池已占不同票", {"已占": 该池["已占"], "生效行": len(生效行)}))
        if len(生效行) != 2:
            失败轮.append((i, "两路同时申领各留生效行", {"生效行": len(生效行)}))
        # 败方只留争用痕，不留生效行
        conn = 连接()
        try:
            争用 = conn.execute(
                "SELECT COUNT(*) FROM 占坑切流 WHERE 池键=? AND 结果='争用失败'", (池键,)
            ).fetchone()[0]
        finally:
            conn.close()
        if int(争用) != 1:
            失败轮.append((i, "争用痕未入切流册", {"争用痕": 争用}))
    assert not 失败轮, "争用失败场景仍双落成：%r" % 失败轮[:2]
