"""争用归档：只读影子租约轨。

败方影子只进不出，状态恒为「影子」，绝不升格为生效租约；
本模块只提供读，不参与台面占用计数。
"""
from __future__ import annotations

from app.db import 连接


def 列表(池键: str | None = None) -> list:
    conn = 连接()
    try:
        if 池键:
            rows = conn.execute(
                "SELECT * FROM 争用归档 WHERE 池键=? ORDER BY 入档时 DESC", (池键,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM 争用归档 ORDER BY 入档时 DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def 一条(归档号: str) -> dict | None:
    conn = 连接()
    try:
        row = conn.execute("SELECT * FROM 争用归档 WHERE 归档号=?", (归档号,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()
