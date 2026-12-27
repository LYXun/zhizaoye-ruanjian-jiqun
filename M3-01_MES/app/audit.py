"""ALCOA+ append-only 审计 + SHA-256 哈希链。"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

import psycopg2


def norm_time(value: Any) -> str:
    """统一 UTC 微秒格式，避免 timestamptz 文本表示差异破坏哈希链。"""
    if isinstance(value, datetime):
        dt = value
    else:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def compute_hash(prev_hash: str, actor: str, action: str, target_type: str, target_id: str,
                 occurred_at: str, trace_id: str, detail: Any = None, result: str = "OK") -> str:
    material = "|".join([
        prev_hash, actor, action, target_type, target_id, norm_time(occurred_at),
        trace_id, result,
        json.dumps(dict(detail or {}), ensure_ascii=False, sort_keys=True, default=str),
    ])
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def append_audit(cur, *, actor: str, action: str, target_type: str, target_id: str,
                 contract_id: str = "IF-MES-0001", trace_id: str = "",
                 detail: Any = None, occurred_at: datetime | None = None,
                 result: str = "OK") -> str:
    """必须在业务事务内调用；与业务写入同事务提交，失败整体回滚。"""
    at = occurred_at or datetime.now(timezone.utc)
    at_text = at.isoformat()
    cur.execute("SELECT entry_hash FROM audit_log ORDER BY id DESC LIMIT 1")
    row = cur.fetchone()
    prev_hash = (row["entry_hash"] if isinstance(row, dict) else row[0]) if row else ""
    entry_hash = compute_hash(prev_hash, actor, action, target_type, target_id,
                              at_text, trace_id, detail, result)
    cur.execute(
        """INSERT INTO audit_log
           (actor_id, action, target_type, target_id, contract_id, result, trace_id,
            occurred_at, prev_hash, entry_hash, detail)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb)""",
        (actor, action, target_type, target_id, contract_id, result, trace_id, at,
         prev_hash, entry_hash, json.dumps(detail or {}, ensure_ascii=False, default=str)),
    )
    return entry_hash


def verify_chain(conn) -> dict[str, Any]:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT id, actor_id, action, target_type, target_id, trace_id,
                   occurred_at::text, prev_hash, entry_hash, detail, result
            FROM audit_log ORDER BY id
        """)
        rows = cur.fetchall()
    errors: list[dict[str, Any]] = []
    prev = ""
    for r in rows:
        def cell(key: str, idx: int):
            return r[key] if isinstance(r, dict) else r[idx]
        expected = compute_hash(prev, cell("actor_id", 1), cell("action", 2),
                                cell("target_type", 3), cell("target_id", 4),
                                cell("occurred_at", 6), cell("trace_id", 5),
                                cell("detail", 9), cell("result", 10))
        if cell("prev_hash", 7) != prev or cell("entry_hash", 8) != expected:
            errors.append({"id": cell("id", 0), "reason": "hash_chain_mismatch"})
        prev = cell("entry_hash", 8)
    return {"intact": not errors, "entries": len(rows), "head": prev, "errors": errors}
