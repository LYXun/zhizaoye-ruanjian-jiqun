"""写操作幂等：指纹冲突检测 + 同事务结果缓存重放。"""
from __future__ import annotations

import hashlib
import json
from typing import Any

from app.errors import MesError


def fingerprint(method: str, path: str, body: Any, actor: str) -> str:
    material = json.dumps({
        "method": method.upper(), "path": path, "body": body, "actor": actor,
    }, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def check(cur, key: str, fp: str, actor: str, contract_id: str) -> dict[str, Any] | None:
    """返回缓存响应表示重放；返回 None 表示首次执行。"""
    cur.execute(
        "SELECT fingerprint, response FROM idempotency_keys WHERE key = %s FOR UPDATE", (key,)
    )
    row = cur.fetchone()
    if row is None:
        return None
    if row["fingerprint"] != fp:
        raise MesError("IDEMPOTENCY_CONFLICT", {"key": key})
    return row["response"]


def save(cur, key: str, fp: str, actor: str, contract_id: str, response: Any) -> None:
    cur.execute(
        """INSERT INTO idempotency_keys(key, fingerprint, actor_id, contract_id, response)
           VALUES (%s,%s,%s,%s,%s::jsonb)""",
        (key, fp, actor, contract_id, json.dumps(response, ensure_ascii=False, default=str)),
    )
