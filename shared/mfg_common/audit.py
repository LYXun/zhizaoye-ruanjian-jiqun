"""Append-only 审计日志：仅提供 append/query，不暴露 update/delete（06/14 节）。"""
from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone
from typing import Any


class AuditLog:
    def __init__(self):
        self._events: list[dict] = []
        self._lock = threading.RLock()

    def append(self, *, category: str, actor_type: str, actor_id: str, action: str,
               result: str, target_type: str | None = None, target_id: str | None = None,
               contract_id: str | None = None, detail: dict | None = None, trace_id: str = "") -> dict:
        ev = {
            "event_id": uuid.uuid4().hex,
            "event_category": category,
            "actor_type": actor_type,
            "actor_id": actor_id,
            "action": action,
            "target_type": target_type,
            "target_id": target_id,
            "contract_id": contract_id,
            "result": result,
            "detail": detail or {},
            "occurred_at": datetime.now(timezone.utc).isoformat(),
            "trace_id": trace_id,
        }
        with self._lock:
            self._events.append(ev)
        return ev

    def query(self, *, category: str | None = None, actor_id: str | None = None,
              result: str | None = None, limit: int = 100) -> list[dict]:
        with self._lock:
            rows = list(self._events)
        if category:
            rows = [r for r in rows if r["event_category"] == category]
        if actor_id:
            rows = [r for r in rows if r["actor_id"] == actor_id]
        if result:
            rows = [r for r in rows if r["result"] == result]
        return rows[:limit]

    def export_jsonl(self) -> str:
        import json
        with self._lock:
            rows = list(self._events)
        return "\n".join(json.dumps(r, ensure_ascii=False) for r in rows)
