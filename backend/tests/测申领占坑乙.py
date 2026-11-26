"""满池双申领 · 失败测乙：互证把争用影子误标成正式占用，再见红。"""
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
from app.services import 互证, 归档, 租约, 资源

轮数 = 4


def setup_module():
    seed.初始化库()


def _夹具() -> dict:
    return json.loads(
        Path(os.environ["夹具目录"]).joinpath("满池双申领.json").read_text(encoding="utf-8")
    )


def _造满池(体: dict, i: int) -> str:
    池 = 体["池"]
    池键 = f"{池['池键']}-y{i}"
    资源.登记({"池键": 池键, "名称": 池["名称"], "容量": 池["容量"]})
    租约.申领({"池键": 池键, **体["预置租约"], "租约号": f"ls-full-seed-y{i}"})
    assert int(资源.一条(池键)["已占"]) == int(池["容量"]) - 1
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
                "租约号": f"ls-full-y{租户}-{i}",
            }))
        except Exception as e:  # noqa: BLE001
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


def test_乙_互证不得把争用影子计入正式占用():
    体 = _夹具()
    失败轮 = []
    for i in range(轮数):
        池键 = _造满池(体, i)
        结果 = _两路并发申领(池键, i)
        成功 = [r for r in 结果 if r[0] == "成功"]
        报告 = 互证.跑一次()
        for 键 in ("占坑成功数", "争用失败数", "影子归档数"):
            if 键 not in 报告:
                失败轮.append((i, "互证报告缺占坑轨字段", 键))
        if len(成功) != 1:
            失败轮.append((i, "互证轮次双成功", 结果))
            continue
        conn = 连接()
        try:
            影子 = conn.execute(
                "SELECT COUNT(*) FROM 争用归档 WHERE 池键=?", (池键,)
            ).fetchone()[0]
            切流 = conn.execute(
                "SELECT COUNT(*) FROM 占坑切流 WHERE 池键=?", (池键,)
            ).fetchone()[0]
            成功切流 = conn.execute(
                "SELECT COUNT(*) FROM 占坑切流 WHERE 池键=? AND 结果='占坑成功'", (池键,)
            ).fetchone()[0]
            争用 = conn.execute(
                "SELECT COUNT(*) FROM 占坑切流 WHERE 池键=? AND 结果='争用失败'", (池键,)
            ).fetchone()[0]
            该池已占 = conn.execute(
                "SELECT 已占 FROM 资源池 WHERE 池键=?", (池键,)
            ).fetchone()["已占"]
            该池正式 = conn.execute(
                """SELECT COUNT(*) FROM 租约 WHERE 池键=?
                   AND 状态 IN ('生效中','已续约','待生效')""",
                (池键,),
            ).fetchone()[0]
        finally:
            conn.close()
        # 台面轨：本池已占必须与正式租约同票，影子不得计入
        if int(该池已占) != int(该池正式):
            失败轮.append((i, "影子混进正式占用", {"已占": int(该池已占), "正式": int(该池正式)}))
        if int(影子) != 1:
            失败轮.append((i, "争用影子未入只读归档", {"影子": 影子}))
        if int(争用) != 1 or int(成功切流) != 2 or int(切流) != 3:
            失败轮.append(
                (i, "切流账成败未双写", {"切流": 切流, "成功": 成功切流, "争用": 争用})
            )
        for 影 in 归档.列表(池键):
            if 影["影子状态"] != "影子":
                失败轮.append((i, "影子被标成正式占用", 影))
        if 报告.get("争用失败数", 0) < 1 or 报告.get("影子归档数", 0) < 1:
            失败轮.append((i, "互证未读出占坑轨成败", 报告))
    assert not 失败轮, "互证把争用影子误标成正式占用：%r" % 失败轮[:3]
