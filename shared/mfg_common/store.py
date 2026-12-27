"""离线内存仓储：由 db/seeds/*.json 播种，接口与 PostgreSQL 表一一对应。

生产环境由 SQLAlchemy 2 + psycopg 实现同接口仓储，业务代码不变（ADR-0002）。
"""
from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .audit import AuditLog

ROOT = Path(__file__).resolve().parents[2]
SEEDS = ROOT / "db" / "seeds"


def _load(name: str) -> list[dict]:
    p = SEEDS / f"{name}.json"
    if not p.exists():
        return []
    return json.loads(p.read_text(encoding="utf-8")).get("items", [])


class MemoryStore:
    def __init__(self, seeds: Path | None = None):
        self._lock = threading.RLock()
        self.systems = {r["system_id"]: r for r in _load("md_system_catalog")}
        self.objects = {r["object_name"]: r for r in _load("md_data_object")}
        self.contracts = {r["contract_id"]: r for r in _load("if_contract_registry")}
        self.kpis = {r["kpi_code"]: r for r in _load("kpi_definition")}
        self.standards = {r["code"]: r for r in _load("standard_catalog")}
        self.event_types = {r["type"]: r for r in _load("event_catalog")}
        self.master_records: dict[tuple[str, str, str], dict] = {}
        self.work_orders: dict[str, dict] = {}
        self.batches: dict[str, dict] = {}
        self.inspections: dict[str, dict] = {}
        self.outbox: dict[str, dict] = {}
        self.inbox: dict[tuple[str, str], dict] = {}
        self.dead_letters: dict[str, dict] = {}
        self.reconciliations: dict[tuple[str, str], dict] = {}
        self.audit = AuditLog()

    @staticmethod
    def now() -> str:
        return datetime.now(timezone.utc).isoformat()

    # ---- 主数据：唯一主责写入 ----
    def get_master_records(self, object_name: str, business_key: str | None = None) -> list[dict]:
        with self._lock:
            return [dict(r) for (obj, key, _), r in self.master_records.items()
                    if obj == object_name and (not business_key or key == business_key) and r["is_current"]]

    def put_master_record(self, object_name: str, business_key: str, owner_system: str, payload: dict,
                          plant_code: str = "DEFAULT") -> tuple[dict | None, str]:
        obj = self.objects.get(object_name)
        if not obj:
            return None, "NOT_FOUND"
        if obj["owner_system"] != owner_system:
            return None, "FORBIDDEN"
        key = (object_name, business_key, plant_code)
        with self._lock:
            old = self.master_records.get(key)
            rec = {
                "id": uuid.uuid4().hex, "object_name": object_name, "business_key": business_key,
                "owner_system": owner_system, "plant_code": plant_code, "payload": payload,
                "effective_from": self.now(), "is_current": True,
                "version": (old["version"] + 1) if old else 1,
            }
            if old:
                old_copy = dict(old)
                old_copy["is_current"] = False
                old_copy["effective_to"] = rec["effective_from"]
                self.master_records[(object_name, business_key, plant_code + f"#v{old['version']}")] = old_copy
            self.master_records[key] = rec
            return dict(rec), "OK"

    # ---- 运营对象 ----
    def create_work_order(self, body: dict) -> tuple[dict, str]:
        no = body["work_order_no"]
        with self._lock:
            if no in self.work_orders:
                return dict(self.work_orders[no]), "DUPLICATE_BUSINESS_KEY"
            rec = {**body, "status": "CREATED", "produced_qty": 0, "version": 1,
                   "created_at": self.now(), "updated_at": self.now()}
            self.work_orders[no] = rec
            return dict(rec), "OK"

    def patch_work_order(self, no: str, body: dict) -> tuple[dict | None, str]:
        with self._lock:
            cur = self.work_orders.get(no)
            if not cur:
                return None, "NOT_FOUND"
            if "version" in body and body["version"] != cur["version"]:
                return None, "VERSION_CONFLICT"
            allowed = {"CREATED", "RELEASED", "IN_PROGRESS", "COMPLETED", "CLOSED"}
            if "status" in body and body["status"] not in allowed:
                return None, "VALIDATION_ERROR"
            cur.update({k: v for k, v in body.items() if k in {"status", "produced_qty"}})
            cur["version"] += 1
            cur["updated_at"] = self.now()
            return dict(cur), "OK"

    def create_inspection(self, body: dict) -> tuple[dict, str]:
        no = body["inspection_no"]
        with self._lock:
            if no in self.inspections:
                return None, "DUPLICATE_BUSINESS_KEY"
            rec = {**body, "occurred_at": self.now(), "id": uuid.uuid4().hex}
            self.inspections[no] = rec
            return rec, "OK"

    # ---- 集成：Outbox / Inbox / 死信 / 对账 ----
    def enqueue_outbox(self, contract_id: str, idempotency_key: str, event_type: str, payload: dict) -> tuple[dict, str]:
        k = (contract_id, idempotency_key)
        with self._lock:
            if k in self.outbox:
                return dict(self.outbox[k]), "REPLAY"
            rec = {"id": uuid.uuid4().hex, "contract_id": contract_id,
                   "idempotency_key": idempotency_key, "event_type": event_type,
                   "payload": payload, "status": "PENDING", "retry_count": 0,
                   "created_at": self.now()}
            self.outbox[k] = rec
            return dict(rec), "OK"

    def publish_outbox(self) -> int:
        with self._lock:
            n = 0
            for rec in self.outbox.values():
                if rec["status"] == "PENDING":
                    rec["status"] = "PUBLISHED"
                    rec["published_at"] = self.now()
                    n += 1
            return n

    def ingest_inbox(self, contract_id: str, idempotency_key: str, event: dict) -> tuple[dict, str]:
        k = (contract_id, idempotency_key)
        with self._lock:
            if k in self.inbox:
                return dict(self.inbox[k]), "REPLAY"
            rec = {"id": uuid.uuid4().hex, "contract_id": contract_id,
                   "idempotency_key": idempotency_key, "event_type": event["type"],
                   "payload": event, "status": "RECEIVED", "created_at": self.now()}
            self.inbox[k] = rec
            # 事务性 Outbox：同一业务操作写入待发布消息
            self.outbox[(contract_id, idempotency_key)] = {
                "id": uuid.uuid4().hex, "contract_id": contract_id,
                "idempotency_key": idempotency_key, "event_type": event["type"],
                "payload": event, "status": "PENDING", "retry_count": 0, "created_at": self.now(),
            }
            return dict(rec), "OK"

    def dead_letter(self, contract_id: str, message_id: str, reason_code: str, payload: Any) -> dict:
        with self._lock:
            rec = {"id": uuid.uuid4().hex, "contract_id": contract_id, "message_id": message_id,
                   "reason_code": reason_code, "payload": payload, "created_at": self.now(),
                   "resolved_at": None}
            self.dead_letters[message_id] = rec
            return rec

    def reconcile(self, contract_id: str, window_start: str, source_count: int, target_count: int,
                  diff_detail: dict | None = None) -> dict:
        k = (contract_id, window_start)
        with self._lock:
            rec = {"id": uuid.uuid4().hex, "contract_id": contract_id, "window_start": window_start,
                   "window_end": self.now(), "source_count": source_count, "target_count": target_count,
                   "diff_count": abs(source_count - target_count), "diff_detail": diff_detail or {},
                   "status": "MATCHED" if source_count == target_count else "DIFF"}
            self.reconciliations[k] = rec
            return rec
