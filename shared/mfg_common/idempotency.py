"""幂等工具：内存 TTL 去重缓存（生产可替换为 Redis SET NX EX）。"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from typing import Any


class IdempotencyStore:
    def __init__(self, ttl_seconds: int = 86400):
        self.ttl = ttl_seconds
        self._data: dict[str, tuple[float, str, Any]] = {}
        self._lock = threading.RLock()

    @staticmethod
    def fingerprint(payload: Any) -> str:
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def check(self, key: str, payload: Any) -> str:
        """返回 NEW / REPLAY / CONFLICT。"""
        now = time.time()
        fp = self.fingerprint(payload)
        with self._lock:
            expired = [k for k, (ts, _, _) in self._data.items() if now - ts > self.ttl]
            for k in expired:
                self._data.pop(k, None)
            item = self._data.get(key)
            if not item:
                self._data[key] = (now, fp, None)
                return "NEW"
            return "REPLAY" if item[1] == fp else "CONFLICT"

    def complete(self, key: str, result: Any):
        with self._lock:
            if key in self._data:
                ts, fp, _ = self._data[key]
                self._data[key] = (ts, fp, result)

    def result(self, key: str) -> Any:
        with self._lock:
            item = self._data.get(key)
            return item[2] if item else None
