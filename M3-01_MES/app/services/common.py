"""领域服务公共事务封装：幂等 + 业务写入 + 审计同事务提交。"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Callable

from app import idempotency
from app.audit import append_audit
from app.errors import MesError, raise_if
from app.db import row_dict, rows_dict


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def doc_no(cur, prefix: str, width: int = 4) -> str:
    cur.execute("SELECT next_doc_no(%s,%s) AS no", (prefix, width))
    return cur.fetchone()["no"]


def one(cur, sql: str, params: tuple | list = ()) -> dict[str, Any]:
    cur.execute(sql, params)
    return row_dict(cur.fetchone())


def many(cur, sql: str, params: tuple | list = ()) -> list[dict[str, Any]]:
    cur.execute(sql, params)
    return rows_dict(cur.fetchall())


def must(cur, sql: str, params: tuple | list = (), code: str = "NOT_FOUND") -> dict[str, Any]:
    row = one(cur, sql, params)
    raise_if(not row, code)
    return row


def audit(cur, *, actor: str, action: str, target_type: str, target_id: str,
          trace_id: str = "", detail: Any = None, result: str = "OK") -> str:
    return append_audit(cur, actor=actor, action=action, target_type=target_type,
                        target_id=target_id, trace_id=trace_id, detail=detail, result=result)


def version_lock(cur, table: str, key_col: str, key: str, version: int) -> dict[str, Any]:
    cur.execute(f'SELECT * FROM "{table}" WHERE "{key_col}"=%s FOR UPDATE', (key,))
    row = cur.fetchone()
    raise_if(row is None, "NOT_FOUND", {table: key})
    raise_if(int(row["version"]) != int(version), "VERSION_CONFLICT",
             {"expected": version, "current": row["version"], "key": key})
    return row_dict(row)


def write_tx(db, *, key: str, fp: str, trace_id: str, actor: str,
             contract_id: str, fn: Callable[[Any], dict[str, Any]]) -> dict[str, Any]:
    """单事务：幂等检查 → 业务闭包（含审计）→ 幂等结果落账。"""
    with db.transaction(for_update="m3-01-mes-write") as (_, cur):
        cached = idempotency.check(cur, key, fp, actor, contract_id)
        if cached is not None:
            return cached
        result = fn(cur)
        # 规范化为 JSON 兼容结构，保证首次响应与幂等重放完全一致
        normalized = json.loads(json.dumps(result, ensure_ascii=False, default=str))
        idempotency.save(cur, key, fp, actor, contract_id, normalized)
        return normalized
