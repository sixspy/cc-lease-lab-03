"""占坑切流册：占坑指纹 + 成败分录的唯一落笔处（旁路轨）。

台面（租约/资源池已占）与归档轨（争用影子）各自读各自的表，
本模块只读 占坑 / 占坑切流，不与租约、池占用并成同一查询。
"""
from __future__ import annotations

import hashlib
import uuid

from app.db import 连接
from app.services import 校验

判据文本 = "池启用 且 已占 < 容量，单事务 BEGIN IMMEDIATE 抢坑"
信托路径 = "先占坑（占坑表 + 切流成功行），后落租约；败方只写切流行与影子归档"


def 指纹(池键: str, 租约号: str, 租户: str) -> str:
    原文 = f"{池键}\x1f{租约号}\x1f{租户}".encode("utf-8")
    return hashlib.sha256(原文).hexdigest()[:16]


def 判据() -> dict:
    return {"判据": 判据文本, "信托路径": 信托路径}


def 记成功(conn, 池键: str, 租约号: str, 租户: str, 指纹: str, 时刻: str) -> str:
    占坑号 = f"pk-{指纹[:8]}-{uuid.uuid4().hex[:4]}"
    conn.execute(
        """INSERT INTO 占坑(占坑号,指纹,池键,租约号,租户,判据,占坑时)
           VALUES (?,?,?,?,?,?,?)""",
        (占坑号, 指纹, 池键, 租约号, 租户, 判据文本, 时刻),
    )
    conn.execute(
        """INSERT INTO 占坑切流(时刻,池键,租约号,租户,结果,指纹,占坑号,拒因)
           VALUES (?,?,?,?,?,?,?,?)""",
        (时刻, 池键, 租约号, 租户, "占坑成功", 指纹, 占坑号, ""),
    )
    return 占坑号


def 记争用(池键: str, 租约号: str, 租户: str, 指纹: str, 时刻: str, 拒因: str) -> str:
    归档号 = f"cg-{指纹[:8]}-{uuid.uuid4().hex[:4]}"
    conn = 连接()
    try:
        # 每次争用各留一影：切流册争用行与归档影子一一对应，便于互证对账。
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            """INSERT INTO 争用归档(归档号,池键,租约号,租户,影子状态,原申领时,入档时,拒因,指纹)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (归档号, 池键, 租约号, 租户, "影子", 时刻, 校验.此刻(), 拒因, 指纹),
        )
        conn.execute(
            """INSERT INTO 占坑切流(时刻,池键,租约号,租户,结果,指纹,归档号,拒因)
               VALUES (?,?,?,?,?,?,?,?)""",
            (时刻, 池键, 租约号, 租户, "争用失败", 指纹, 归档号, 拒因),
        )
        conn.commit()
        return 归档号
    finally:
        conn.close()


def 列表() -> list:
    conn = 连接()
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM 占坑 ORDER BY 占坑时 DESC").fetchall()]
    finally:
        conn.close()


def 一条(占坑号: str) -> dict | None:
    conn = 连接()
    try:
        row = conn.execute("SELECT * FROM 占坑 WHERE 占坑号=?", (占坑号,)).fetchone()
        if not row:
            return None
        流水 = conn.execute(
            "SELECT * FROM 占坑切流 WHERE 占坑号=? ORDER BY 编号 DESC", (占坑号,)
        ).fetchall()
        return {"占坑": dict(row), "切流": [dict(x) for x in 流水]}
    finally:
        conn.close()


def 切流列表(池键: str | None = None) -> list:
    conn = 连接()
    try:
        if 池键:
            rows = conn.execute(
                "SELECT * FROM 占坑切流 WHERE 池键=? ORDER BY 编号 DESC", (池键,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM 占坑切流 ORDER BY 编号 DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
