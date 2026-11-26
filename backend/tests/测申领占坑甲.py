"""满池双申领 · 失败测甲：池已满仍落出第二张生效租约，先见红。"""
import json
import os
import tempfile
import threading
from pathlib import Path

_tmp = tempfile.mkdtemp()
os.environ["数据目录"] = _tmp
os.environ["夹具目录"] = str(Path(__file__).resolve().parents[2] / "fixtures")

from app import seed
from app.db import 连接
from app.services import 租约, 资源

轮数 = 4


def setup_module():
    seed.初始化库()


def _夹具() -> dict:
    return json.loads(
        Path(os.environ["夹具目录"]).joinpath("满池双申领.json").read_text(encoding="utf-8")
    )


def _造满池(体: dict, i: int) -> str:
    池 = 体["池"]
    池键 = f"{池['池键']}-{i}"
    资源.登记({"池键": 池键, "名称": 池["名称"], "容量": 池["容量"]})
    租约.申领({"池键": 池键, **体["预置租约"], "租约号": f"ls-full-seed-{i}"})
    assert int(资源.一条(池键)["已占"]) == int(池["容量"]) - 1, "夹具预置后应只剩一格"
    return 池键


def _两路并发申领(池键: str, i: int):
    栅栏 = threading.Barrier(2)
    结果 = {}

    def 跑(位: int, 租户: str):
        栅栏.wait()
        try:
            结果[位] = ("成功", 租约.申领({
                "池键": 池键,
                "租户": 租户,
                "租期分钟": 60,
                "立即生效": True,
                "租约号": f"ls-full-{租户}-{i}",
            }))
        except Exception as e:  # noqa: BLE001 - 争用失败也是合法结局
            结果[位] = ("失败", str(e))

    线程们 = [
        threading.Thread(target=跑, args=(0, "tenant-a")),
        threading.Thread(target=跑, args=(1, "tenant-b")),
    ]
    for t in 线程们:
        t.start()
    for t in 线程们:
        t.join()
    return [结果[0], 结果[1]]


def test_甲_满池双申领不得落出第二张生效租约():
    体 = _夹具()
    失败轮 = []
    for i in range(轮数):
        池键 = _造满池(体, i)
        结果 = _两路并发申领(池键, i)
        成功 = [r for r in 结果 if r[0] == "成功"]
        if len(成功) != 1:
            失败轮.append((i, 结果))
            continue
        conn = 连接()
        try:
            已占 = int(资源.一条(池键)["已占"])
            生效 = conn.execute(
                "SELECT COUNT(*) FROM 租约 WHERE 池键=? AND 状态 IN ('生效中','已续约','待生效')",
                (池键,),
            ).fetchone()[0]
        finally:
            conn.close()
        if 已占 != 2 or int(生效) != 2:
            失败轮.append((i, {"已占": 已占, "生效租约": 生效}))
    assert not 失败轮, "满池双申领出现双成功或占用越界：%r" % 失败轮
