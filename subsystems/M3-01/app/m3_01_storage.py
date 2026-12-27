"""M3-01 MES 4.0 · SQLite 演示仓储与合成种子装载。

标准依据：ISA-95/IEC 62264（层级/对象）、MESA-11（11 大功能）、ISA-88（批次）、
ISO 22400（KPI 口径）、GS1/EPCIS（追溯事件）、ALCOA+（数据完整性）。

设计边界：
  - 演示运行态使用标准库 sqlite3（零外部依赖、进程重启数据不丢）；
  - 生产目标仍为 PostgreSQL 16 + TimescaleDB（见 db/ddl.sql 与 ADR-0002），
    业务规则集中在 app/domain.py，仓储替换不影响 API 契约与横切约束；
  - 全部演示数据来自 db/demo_seed.yaml，不含任何真实企业、人员或合同信息；
  - 保留 DemoStorage 类名与旧方法签名，保证旧版 22 个接口与验收脚本完全兼容。
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator

import yaml

TPL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB = TPL_DIR / "data" / "mes_demo.sqlite3"
SEED_PATH = TPL_DIR / "db" / "demo_seed.yaml"

SCHEMA_VERSION = "4.0.0-1"

# ---------- 旧版兼容核心表（字段只增不减） ----------
LEGACY_SCHEMA = """
CREATE TABLE IF NOT EXISTS work_orders (
    work_order_no   TEXT PRIMARY KEY,
    product_code    TEXT NOT NULL,
    product_name    TEXT NOT NULL DEFAULT '',
    planned_qty     INTEGER NOT NULL,
    produced_qty    INTEGER NOT NULL DEFAULT 0,
    scrap_qty       INTEGER NOT NULL DEFAULT 0,
    status          TEXT NOT NULL,
    version         INTEGER NOT NULL DEFAULT 1,
    line_code       TEXT NOT NULL DEFAULT 'LINE-A',
    priority        TEXT NOT NULL DEFAULT 'NORMAL',
    material_batches TEXT NOT NULL DEFAULT '[]',
    due_at          TEXT,
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL,
    production_order_no TEXT NOT NULL DEFAULT '',
    sales_order_no  TEXT NOT NULL DEFAULT '',
    route_code      TEXT NOT NULL DEFAULT '',
    bom_version     TEXT NOT NULL DEFAULT '',
    shift_code      TEXT NOT NULL DEFAULT 'D',
    hold_reason     TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS operations (
    wo_no           TEXT NOT NULL,
    operation_no    TEXT NOT NULL,
    operation_name  TEXT NOT NULL,
    work_center     TEXT NOT NULL,
    planned_qty     INTEGER NOT NULL,
    produced_qty    INTEGER NOT NULL DEFAULT 0,
    scrap_qty       INTEGER NOT NULL DEFAULT 0,
    status          TEXT NOT NULL DEFAULT 'PENDING',
    PRIMARY KEY (wo_no, operation_no)
);
CREATE TABLE IF NOT EXISTS reports (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    wo_no           TEXT NOT NULL,
    operation_no    TEXT NOT NULL,
    qty             INTEGER NOT NULL,
    scrap_qty       INTEGER NOT NULL DEFAULT 0,
    batch_no        TEXT NOT NULL DEFAULT '',
    operator        TEXT NOT NULL,
    equipment_code  TEXT NOT NULL DEFAULT '',
    reported_at     TEXT NOT NULL,
    idem_key        TEXT NOT NULL UNIQUE,
    shift_code      TEXT NOT NULL DEFAULT 'D',
    labor_minutes   REAL NOT NULL DEFAULT 0,
    rework_qty      INTEGER NOT NULL DEFAULT 0,
    start_at        TEXT,
    end_at          TEXT
);
CREATE TABLE IF NOT EXISTS batches (
    batch_no        TEXT PRIMARY KEY,
    wo_no           TEXT NOT NULL,
    operation_no    TEXT NOT NULL,
    product_code    TEXT NOT NULL DEFAULT '',
    qty             INTEGER NOT NULL,
    consumed_from   TEXT NOT NULL DEFAULT '[]',
    produced_at     TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'RELEASED',
    gs1_lot         TEXT NOT NULL DEFAULT '',
    ebr_no          TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS inspections (
    inspection_no   TEXT PRIMARY KEY,
    batch_no        TEXT NOT NULL,
    wo_no           TEXT NOT NULL,
    result          TEXT NOT NULL,
    defect_code     TEXT NOT NULL DEFAULT '',
    qty_checked     INTEGER NOT NULL DEFAULT 0,
    qty_defect      INTEGER NOT NULL DEFAULT 0,
    inspector       TEXT NOT NULL,
    checked_at      TEXT NOT NULL,
    stage           TEXT NOT NULL DEFAULT 'IPQC',
    inspection_order_no TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS exceptions (
    exception_no    TEXT PRIMARY KEY,
    wo_no           TEXT NOT NULL,
    batch_no        TEXT NOT NULL DEFAULT '',
    equipment_code  TEXT NOT NULL DEFAULT '',
    kind            TEXT NOT NULL,
    severity        TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'OPEN',
    reason          TEXT NOT NULL DEFAULT '',
    resolution      TEXT NOT NULL DEFAULT '',
    opened_at       TEXT NOT NULL,
    resolved_at     TEXT
);
CREATE TABLE IF NOT EXISTS audit_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id        TEXT NOT NULL,
    action          TEXT NOT NULL,
    target_type     TEXT NOT NULL,
    target_id       TEXT NOT NULL,
    contract_id     TEXT NOT NULL DEFAULT '',
    result          TEXT NOT NULL DEFAULT 'OK',
    trace_id        TEXT NOT NULL DEFAULT '',
    occurred_at     TEXT NOT NULL,
    prev_hash       TEXT NOT NULL DEFAULT '',
    entry_hash      TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS idempotency (
    idem_key        TEXT PRIMARY KEY,
    fingerprint     TEXT NOT NULL,
    response_json   TEXT NOT NULL,
    created_at      TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS meta (
    k               TEXT PRIMARY KEY,
    v               TEXT NOT NULL
);
"""

# ---------- ISA-95 / MESA-11 标准 MES 扩展表 ----------
STANDARD_SCHEMA = """
-- ISA-95 组织、资源与主数据
CREATE TABLE IF NOT EXISTS areas (
    area_code TEXT PRIMARY KEY, area_name TEXT NOT NULL, line_code TEXT NOT NULL, work_center TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS work_centers (
    work_center TEXT PRIMARY KEY, name TEXT NOT NULL, line_code TEXT NOT NULL, area_code TEXT NOT NULL,
    ideal_cycle_sec REAL NOT NULL, setup_min REAL NOT NULL);
CREATE TABLE IF NOT EXISTS equipment (
    equipment_code TEXT PRIMARY KEY, name TEXT NOT NULL, equipment_type TEXT NOT NULL,
    work_center TEXT NOT NULL, line_code TEXT NOT NULL, status TEXT NOT NULL,
    oee_asset INTEGER NOT NULL DEFAULT 1, plc_protocol TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS shifts (
    shift_code TEXT PRIMARY KEY, shift_name TEXT NOT NULL, start_time TEXT NOT NULL,
    end_time TEXT NOT NULL, planned_minutes REAL NOT NULL, planned_break_min REAL NOT NULL);
CREATE TABLE IF NOT EXISTS personnel (
    person_code TEXT PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL,
    shift_code TEXT NOT NULL, team TEXT NOT NULL, skill_level INTEGER NOT NULL, certified INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS materials (
    material_code TEXT PRIMARY KEY, material_name TEXT NOT NULL, material_type TEXT NOT NULL,
    uom TEXT NOT NULL, unit_price REAL NOT NULL, shelf_life_days INTEGER NOT NULL, gs1_gtin TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS bom (
    product_code TEXT NOT NULL, bom_version TEXT NOT NULL, component_code TEXT NOT NULL,
    qty_per_unit REAL NOT NULL, uom TEXT NOT NULL, scrap_rate REAL NOT NULL,
    PRIMARY KEY (product_code, bom_version, component_code));
CREATE TABLE IF NOT EXISTS routes (
    route_code TEXT PRIMARY KEY, product_code TEXT NOT NULL, route_version TEXT NOT NULL, effective_from TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS route_operations (
    route_code TEXT NOT NULL, operation_no TEXT NOT NULL, operation_name TEXT NOT NULL,
    work_center TEXT NOT NULL, ideal_cycle_sec REAL NOT NULL, setup_min REAL NOT NULL,
    fai_required INTEGER NOT NULL DEFAULT 1, control_plan TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (route_code, operation_no));
CREATE TABLE IF NOT EXISTS sop_steps (
    route_code TEXT NOT NULL, operation_no TEXT NOT NULL, step_no INTEGER NOT NULL,
    title TEXT NOT NULL, instruction TEXT NOT NULL, poka_yoke TEXT NOT NULL DEFAULT '',
    critical INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (route_code, operation_no, step_no));
CREATE TABLE IF NOT EXISTS defect_codes (
    code TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
    severity TEXT NOT NULL, disposition TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reason_codes (
    code TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, andon_level TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS quality_plans (
    plan_code TEXT PRIMARY KEY, product_code TEXT NOT NULL, revision TEXT NOT NULL,
    sampling_plan TEXT NOT NULL, stage TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS inspection_characters (
    character_code TEXT PRIMARY KEY, name TEXT NOT NULL, uom TEXT NOT NULL,
    nominal REAL NOT NULL, usl REAL NOT NULL, lsl REAL NOT NULL,
    method TEXT NOT NULL, plan_code TEXT NOT NULL);

-- MESA-11 派工、物料、WIP、停机、参数采集
CREATE TABLE IF NOT EXISTS dispatch_orders (
    dispatch_no TEXT PRIMARY KEY, wo_no TEXT NOT NULL, operation_no TEXT NOT NULL,
    work_center TEXT NOT NULL, equipment_code TEXT NOT NULL, person_code TEXT NOT NULL,
    shift_code TEXT NOT NULL, planned_qty INTEGER NOT NULL, dispatched_qty INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL, fai_status TEXT NOT NULL DEFAULT 'PENDING', sop_version TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS material_issues (
    issue_no TEXT PRIMARY KEY, wo_no TEXT NOT NULL, material_code TEXT NOT NULL,
    batch_no TEXT NOT NULL, qty REAL NOT NULL, uom TEXT NOT NULL, issued_by TEXT NOT NULL,
    warehouse TEXT NOT NULL, issued_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'ISSUED');
CREATE TABLE IF NOT EXISTS wip_movements (
    wip_no TEXT PRIMARY KEY, wo_no TEXT NOT NULL, from_op TEXT NOT NULL, to_op TEXT NOT NULL,
    qty INTEGER NOT NULL, location TEXT NOT NULL, moved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS downtime_events (
    downtime_no TEXT PRIMARY KEY, equipment_code TEXT NOT NULL, line_code TEXT NOT NULL,
    wo_no TEXT NOT NULL DEFAULT '', reason_code TEXT NOT NULL, category TEXT NOT NULL,
    planned INTEGER NOT NULL DEFAULT 0, duration_min REAL NOT NULL, start_at TEXT NOT NULL,
    acknowledged_by TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS andon_events (
    andon_no TEXT PRIMARY KEY, line_code TEXT NOT NULL, equipment_code TEXT NOT NULL DEFAULT '',
    wo_no TEXT NOT NULL DEFAULT '', batch_no TEXT NOT NULL DEFAULT '', level TEXT NOT NULL,
    category TEXT NOT NULL, message TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'OPEN',
    raised_by TEXT NOT NULL DEFAULT '', acknowledged_by TEXT NOT NULL DEFAULT '',
    response_min REAL NOT NULL DEFAULT 0, closed_at TEXT, raised_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS parameter_readings (
    reading_no TEXT PRIMARY KEY, equipment_code TEXT NOT NULL, wo_no TEXT NOT NULL,
    operation_no TEXT NOT NULL, parameter_code TEXT NOT NULL, value REAL NOT NULL,
    uom TEXT NOT NULL DEFAULT '', usl REAL, lsl REAL, status TEXT NOT NULL,
    reading_at TEXT NOT NULL);

-- MESA-11 质量、不合格处置、电子批记录与追溯
CREATE TABLE IF NOT EXISTS inspection_orders (
    inspection_order_no TEXT PRIMARY KEY, wo_no TEXT NOT NULL, batch_no TEXT NOT NULL,
    inspection_no TEXT NOT NULL, stage TEXT NOT NULL, plan_code TEXT NOT NULL,
    result TEXT NOT NULL, inspector TEXT NOT NULL, inspected_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS inspection_results (
    result_no TEXT PRIMARY KEY, inspection_no TEXT NOT NULL, character_code TEXT NOT NULL,
    measured REAL NOT NULL, uom TEXT NOT NULL DEFAULT '', usl REAL, lsl REAL, verdict TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS nonconformances (
    ncr_no TEXT PRIMARY KEY, wo_no TEXT NOT NULL, batch_no TEXT NOT NULL,
    exception_no TEXT NOT NULL DEFAULT '', defect_code TEXT NOT NULL, qty INTEGER NOT NULL,
    disposition TEXT NOT NULL DEFAULT 'PENDING_MRB', owner TEXT NOT NULL DEFAULT '',
    eight_d_stage TEXT NOT NULL DEFAULT 'D1 组建团队', opened_at TEXT NOT NULL, note TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS quality_holds (
    hold_no TEXT PRIMARY KEY, batch_no TEXT NOT NULL, wo_no TEXT NOT NULL,
    reason TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'HOLD', released_by TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL, released_at TEXT);
CREATE TABLE IF NOT EXISTS serials (
    serial_no TEXT PRIMARY KEY, batch_no TEXT NOT NULL, product_code TEXT NOT NULL, status TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ebr_records (
    ebr_no TEXT PRIMARY KEY, batch_no TEXT NOT NULL, wo_no TEXT NOT NULL,
    product_code TEXT NOT NULL, status TEXT NOT NULL, steps_completed INTEGER NOT NULL,
    steps_total INTEGER NOT NULL, signed_by TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS e_signatures (
    sig_no TEXT PRIMARY KEY, ebr_no TEXT NOT NULL, meaning TEXT NOT NULL, signer TEXT NOT NULL,
    reason TEXT NOT NULL, hash_algo TEXT NOT NULL DEFAULT 'SHA-256', digest TEXT NOT NULL DEFAULT '',
    signed_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS epcis_events (
    event_no TEXT PRIMARY KEY, event_type TEXT NOT NULL, epc TEXT NOT NULL,
    biz_step TEXT NOT NULL, read_point TEXT NOT NULL, wo_no TEXT NOT NULL DEFAULT '',
    batch_no TEXT NOT NULL DEFAULT '', input_batches TEXT NOT NULL DEFAULT '[]',
    event_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS recall_drills (
    drill_no TEXT PRIMARY KEY, target_batch TEXT NOT NULL, scope TEXT NOT NULL,
    duration_sec INTEGER NOT NULL, affected_batches TEXT NOT NULL DEFAULT '[]',
    affected_orders TEXT NOT NULL DEFAULT '[]', result TEXT NOT NULL, operator TEXT NOT NULL,
    drilled_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS handovers (
    handover_no TEXT PRIMARY KEY, from_shift TEXT NOT NULL, to_shift TEXT NOT NULL,
    line_code TEXT NOT NULL, open_issues TEXT NOT NULL DEFAULT '', wip_summary TEXT NOT NULL DEFAULT '',
    handed_by TEXT NOT NULL DEFAULT '', handed_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS integration_events (
    event_id TEXT PRIMARY KEY, source TEXT NOT NULL, target TEXT NOT NULL,
    message_type TEXT NOT NULL, contract_id TEXT NOT NULL, business_key TEXT NOT NULL,
    status TEXT NOT NULL, occurred_at TEXT NOT NULL);
"""

SCHEMA = LEGACY_SCHEMA + STANDARD_SCHEMA

ALL_TABLES = (
    "integration_events", "handovers", "recall_drills", "epcis_events", "e_signatures",
    "ebr_records", "serials", "quality_holds", "nonconformances", "inspection_results",
    "inspection_orders", "parameter_readings", "andon_events", "downtime_events",
    "wip_movements", "material_issues", "dispatch_orders", "inspection_characters",
    "quality_plans", "reason_codes", "defect_codes", "sop_steps", "route_operations",
    "routes", "bom", "materials", "personnel", "shifts", "equipment", "work_centers",
    "areas", "idempotency", "audit_log", "exceptions", "inspections", "batches",
    "reports", "operations", "work_orders", "meta",
)

# 由种子段名直接映射到同名表，便于单一事实源维护
SEED_TABLE_MAP = {
    "areas": "areas", "work_centers": "work_centers", "equipment": "equipment",
    "shifts": "shifts", "personnel": "personnel", "materials": "materials",
    "bom": "bom", "routes": "routes", "route_operations": "route_operations",
    "sop_steps": "sop_steps", "defect_codes": "defect_codes", "reason_codes": "reason_codes",
    "quality_plans": "quality_plans", "inspection_characters": "inspection_characters",
    "dispatch_orders": "dispatch_orders", "material_issues": "material_issues",
    "wip_movements": "wip_movements", "downtime_events": "downtime_events",
    "andon_events": "andon_events", "parameter_readings": "parameter_readings",
    "inspection_orders": "inspection_orders", "inspection_results": "inspection_results",
    "nonconformances": "nonconformances", "quality_holds": "quality_holds",
    "serials": "serials", "ebr_records": "ebr_records", "e_signatures": "e_signatures",
    "epcis_events": "epcis_events", "recall_drills": "recall_drills",
    "handovers": "handovers", "integration_events": "integration_events",
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def iso_offset(hours: float) -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()


def _hash(prev: str, actor: str, action: str, target: str, at: str, trace: str) -> str:
    payload = "|".join([prev, actor, action, target, at, trace])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class DemoStorage:
    """SQLite 演示库：事务上下文 + 合成种子装载 + 审计哈希链。"""

    def __init__(self, db_path: Path | str | None = None, seed_path: Path | str | None = None):
        self.db_path = Path(db_path or os.environ.get("M3_01_DB_PATH") or DEFAULT_DB)
        self.seed_path = Path(seed_path or SEED_PATH)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        seed = self.load_seed()
        with self.connect() as conn:
            conn.executescript(SCHEMA)
            ver = self.one(conn, "SELECT v FROM meta WHERE k='schema_version'")
            if not ver or ver["v"] != SCHEMA_VERSION:
                for table in ALL_TABLES:
                    conn.execute(f"DROP TABLE IF EXISTS {table}")
                conn.executescript(SCHEMA)
                conn.execute("INSERT INTO meta(k, v) VALUES ('schema_version', ?)", (SCHEMA_VERSION,))
            row = self.one(conn, "SELECT v FROM meta WHERE k='seed_version'")
            if not row or row["v"] != seed["seed_version"] or not self.one(conn, "SELECT 1 FROM work_orders LIMIT 1"):
                self.reset(conn, seed)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=10000")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def load_seed(self) -> dict:
        return yaml.safe_load(self.seed_path.read_text(encoding="utf-8"))

    @staticmethod
    def query(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict]:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]

    @staticmethod
    def one(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> dict | None:
        r = conn.execute(sql, params).fetchone()
        return dict(r) if r else None

    @staticmethod
    def execute(conn: sqlite3.Connection, sql: str, params: tuple = ()):
        return conn.execute(sql, params)

    @staticmethod
    def insert_dict(conn: sqlite3.Connection, table: str, row: dict):
        cols = [k for k in row if k in DemoStorage.table_columns(conn, table)]
        if not cols:
            return
        marks = ",".join("?" for _ in cols)
        values = tuple(json.dumps(row[k], ensure_ascii=False) if isinstance(row[k], (list, dict))
                       else row[k] for k in cols)
        conn.execute(f"INSERT INTO {table}({','.join(cols)}) VALUES ({marks})", values)

    @staticmethod
    def table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
        return {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}

    @staticmethod
    def append_audit(conn: sqlite3.Connection, ctx, action: str, target_type: str,
                     target_id: str, result: str = "OK"):
        """append-only 审计 + SHA-256 哈希链（ALCOA+ 可归属/持久/防篡改）。"""
        actor = ctx.principal.sub if ctx.principal else "anonymous"
        contract = ctx.contract_id or ""
        trace = ctx.trace_id or ""
        at = now()
        prev = DemoStorage.one(conn, "SELECT entry_hash FROM audit_log ORDER BY id DESC LIMIT 1")
        prev_hash = (prev or {}).get("entry_hash") or ""
        entry_hash = _hash(prev_hash, actor, action, target_id, at, trace)
        conn.execute(
            "INSERT INTO audit_log(actor_id, action, target_type, target_id, contract_id, result, "
            "trace_id, occurred_at, prev_hash, entry_hash) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (actor, action, target_type, target_id, contract, result, trace, at, prev_hash, entry_hash),
        )

    @staticmethod
    def verify_audit_chain(conn: sqlite3.Connection) -> dict:
        rows = DemoStorage.query(conn, "SELECT * FROM audit_log ORDER BY id ASC")
        prev, errors = "", []
        for idx, r in enumerate(rows, 1):
            expected = _hash(prev, r["actor_id"], r["action"], r["target_id"],
                             r["occurred_at"], r["trace_id"])
            if r["prev_hash"] != prev or (r["entry_hash"] and r["entry_hash"] != expected):
                errors.append({"id": r["id"], "reason": "hash_chain_mismatch"})
            prev = r["entry_hash"] or expected
        return {"total": len(rows), "intact": not errors, "errors": errors[:20],
                "head_hash": prev}

    @staticmethod
    def idem_get(conn: sqlite3.Connection, key: str, fingerprint: str) -> tuple[str, dict | None]:
        row = DemoStorage.one(conn, "SELECT fingerprint, response_json FROM idempotency WHERE idem_key=?", (key,))
        if not row:
            return "NEW", None
        if row["fingerprint"] != fingerprint:
            return "CONFLICT", None
        return "REPLAY", json.loads(row["response_json"])

    @staticmethod
    def idem_put(conn: sqlite3.Connection, key: str, fingerprint: str, response: dict):
        conn.execute(
            "INSERT OR REPLACE INTO idempotency(idem_key, fingerprint, response_json, created_at) VALUES (?,?,?,?)",
            (key, fingerprint, json.dumps(response, ensure_ascii=False, sort_keys=True), now()),
        )

    def reset(self, conn: sqlite3.Connection | None = None, seed: dict | None = None) -> dict:
        seed = seed or self.load_seed()
        own = conn is None
        if own:
            conn = self.connect().__enter__()
        try:
            for table in ALL_TABLES:
                conn.execute(f"DELETE FROM {table}")
            self._seed(conn, seed)
            if own:
                conn.commit()
            return {"seed_version": seed["seed_version"], "plant": seed.get("plant", "")}
        finally:
            if own:
                conn.close()

    def _seed(self, conn: sqlite3.Connection, seed: dict):
        # 1. 主数据与标准基线
        for key, table in SEED_TABLE_MAP.items():
            for row in seed.get(key, []) or []:
                r = dict(row)
                if "offset_hours" in r:
                    stamp_key = {
                        "dispatch_orders": "created_at", "material_issues": "issued_at",
                        "wip_movements": "moved_at", "downtime_events": "start_at",
                        "andon_events": "raised_at", "parameter_readings": "reading_at",
                        "inspection_orders": "inspected_at", "nonconformances": "opened_at",
                        "quality_holds": "created_at", "ebr_records": "updated_at",
                        "e_signatures": "signed_at", "epcis_events": "event_at",
                        "recall_drills": "drilled_at", "handovers": "handed_at",
                        "integration_events": "occurred_at",
                    }.get(key, "created_at")
                    r[stamp_key] = iso_offset(float(r.pop("offset_hours")))
                if key == "e_signatures" and not r.get("digest"):
                    r["digest"] = _hash("", r["signer"], r["meaning"], r["ebr_no"], r.get("signed_at", ""), "")
                if "input_batches" in r:
                    r["input_batches"] = json.dumps(r["input_batches"], ensure_ascii=False)
                self.insert_dict(conn, table, r)

        # 2. 旧版工单 / 工序 / 报工 / 批次 / 检验（字段与业务键兼容）
        ops_tpl = seed["operations_template"]
        route_op_map: dict[str, list[dict]] = {}
        for ro in seed.get("route_operations", []):
            route_op_map.setdefault(ro["route_code"], []).append(ro)
        for wo in seed["work_orders"]:
            no = wo["wo_no"]
            created_at = iso_offset(wo["reports"][0]["offset_hours"] - 1) if wo["reports"] else iso_offset(-4)
            updated_at = iso_offset(max((r["offset_hours"] for r in wo["reports"]), default=-4))
            ops_def = route_op_map.get(wo.get("route_code", "")) or ops_tpl
            op_acc: dict[str, dict] = {
                o["operation_no"]: dict(o, planned_qty=wo["planned_qty"], produced_qty=0, scrap_qty=0)
                for o in ops_def}
            prev_op_batch = ""
            for r in wo["reports"]:
                op_no = r["operation_no"]
                op_acc[op_no]["produced_qty"] += r["qty"]
                op_acc[op_no]["scrap_qty"] += r.get("scrap_qty", 0)
                rep_at = iso_offset(r["offset_hours"])
                ideal = float(op_acc[op_no].get("ideal_cycle_sec") or 45)
                conn.execute(
                    "INSERT INTO reports(wo_no, operation_no, qty, scrap_qty, batch_no, operator, "
                    "equipment_code, reported_at, idem_key, shift_code, labor_minutes, start_at, end_at)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (no, op_no, r["qty"], r.get("scrap_qty", 0), r.get("batch_no", ""),
                     r["operator"], r.get("equipment_code", ""), rep_at,
                     "seed:" + uuid.uuid4().hex, wo.get("shift_code", "D"),
                     round(r["qty"] * ideal / 60.0, 1), rep_at, rep_at),
                )
                if r.get("batch_no"):
                    consumed = list(wo.get("material_batches", []))
                    if op_no == "OP30" and prev_op_batch and prev_op_batch not in consumed:
                        consumed.append(prev_op_batch)
                    conn.execute(
                        "INSERT INTO batches(batch_no, wo_no, operation_no, product_code, qty, "
                        "consumed_from, produced_at, status, gs1_lot, ebr_no) VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (r["batch_no"], no, op_no, wo["product_code"], r["qty"],
                         json.dumps(consumed, ensure_ascii=False), rep_at, "RELEASED",
                         f"urn:epc:id:lot:0690123456003.{r['batch_no']}",
                         f"EBR-2612-{r['batch_no'].split('-')[-1]}"),
                    )
                    if op_no == "OP20":
                        prev_op_batch = r["batch_no"]
            produced_qty = max((o["produced_qty"] for o in op_acc.values()), default=0)
            scrap_qty = sum(o["scrap_qty"] for o in op_acc.values())
            conn.execute(
                "INSERT INTO work_orders(work_order_no, product_code, product_name, planned_qty, produced_qty, "
                "scrap_qty, status, version, line_code, priority, material_batches, due_at, created_at, updated_at, "
                "production_order_no, sales_order_no, route_code, bom_version, shift_code, hold_reason)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (no, wo["product_code"], wo["product_name"], wo["planned_qty"], produced_qty, scrap_qty,
                 wo["status"], 1 + len(wo["reports"]), wo["line_code"], wo["priority"],
                 json.dumps(wo.get("material_batches", []), ensure_ascii=False),
                 iso_offset(wo["due_offset_hours"]), created_at, updated_at,
                 wo.get("production_order_no", ""), wo.get("sales_order_no", ""),
                 wo.get("route_code", ""), wo.get("bom_version", ""), wo.get("shift_code", "D"), ""),
            )
            for o in op_acc.values():
                st = "DONE" if o["produced_qty"] >= o["planned_qty"] else (
                    "IN_PROGRESS" if o["produced_qty"] > 0 else "PENDING")
                conn.execute(
                    "INSERT INTO operations(wo_no, operation_no, operation_name, work_center, planned_qty, "
                    "produced_qty, scrap_qty, status) VALUES (?,?,?,?,?,?,?,?)",
                    (no, o["operation_no"], o.get("operation_name", ""), o.get("work_center", ""),
                     wo["planned_qty"], o["produced_qty"], o["scrap_qty"], st),
                )
            for ins in wo.get("inspections", []):
                conn.execute(
                    "INSERT INTO inspections(inspection_no, batch_no, wo_no, result, defect_code, qty_checked, "
                    "qty_defect, inspector, checked_at, stage, inspection_order_no) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (ins["inspection_no"], ins["batch_no"], no, ins["result"], ins.get("defect_code", ""),
                     ins.get("qty_checked", 0), ins.get("qty_defect", 0), ins.get("inspector", "<演示检验员>"),
                     iso_offset(ins["offset_hours"]), ins.get("stage", "IPQC"),
                     ins.get("inspection_order_no", "")),
                )
        for ex in seed.get("exceptions", []):
            conn.execute(
                "INSERT INTO exceptions(exception_no, wo_no, batch_no, equipment_code, kind, severity, status, "
                "reason, resolution, opened_at, resolved_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (ex["exception_no"], ex["wo_no"], ex.get("batch_no", ""), ex.get("equipment_code", ""),
                 ex["kind"], ex["severity"], ex["status"], ex.get("reason", ""), ex.get("resolution", ""),
                 iso_offset(ex["offset_hours"]), iso_offset(ex["offset_hours"] + 1) if ex["status"] == "RESOLVED" else None),
            )
        conn.execute("INSERT INTO meta(k, v) VALUES ('schema_version', ?)", (SCHEMA_VERSION,))
        conn.execute("INSERT INTO meta(k, v) VALUES ('seed_version', ?)", (seed["seed_version"],))
        conn.execute("INSERT INTO meta(k, v) VALUES ('plant', ?)", (seed.get("plant", "DEMO-01"),))
        seed_base = datetime.now(timezone.utc)
        at = (seed_base + timedelta(hours=-49)).isoformat()
        seed_trace = "00000000000000000000000000000000"
        plant = seed.get("plant", "DEMO-01")
        digest = _hash("", "system:seed", "SEED_DEMO", plant, at, seed_trace)
        conn.execute(
            "INSERT INTO audit_log(actor_id, action, target_type, target_id, contract_id, result, "
            "trace_id, occurred_at, prev_hash, entry_hash) VALUES (?,?,?,?,?,?,?,?,?,?)",
            ("system:seed", "SEED_DEMO", "PLANT", plant, "IF-0001", "OK",
             seed_trace, at, "", digest),
        )
        # 种子事务按发生时间顺序进入 SHA-256 哈希链，保证 ALCOA+ 可归属/一致/持久证据完整
        seed_events = []
        for wo in seed.get("work_orders", []):
            seed_events.append((-48, "system:erp", "CREATE_WORK_ORDER", "WORK_ORDER", wo["wo_no"]))
        for d in seed.get("dispatch_orders", []):
            seed_events.append((-20, "system:scheduler", "CREATE_DISPATCH", "DISPATCH_ORDER", d["dispatch_no"]))
        for mi in seed.get("material_issues", []):
            seed_events.append((-18, mi.get("issued_by") or "system:wms", "MATERIAL_ISSUE", "MATERIAL_ISSUE", mi["issue_no"]))
        for wm in seed.get("wip_movements", []):
            seed_events.append((wm.get("offset_hours", -16), "system:wms", "WIP_MOVE", "WIP_MOVEMENT", wm["wip_no"]))
        for pr in seed.get("parameter_readings", []):
            seed_events.append((pr.get("offset_hours", -12), "system:scada", "RECORD_PARAMETER", "PARAMETER_READING", pr["reading_no"]))
        for io in seed.get("inspection_orders", []):
            seed_events.append((io.get("offset_hours", -10), io.get("inspector") or "system:qms", "RECORD_INSPECTION", "INSPECTION_ORDER", io["inspection_order_no"]))
        for nc in seed.get("nonconformances", []):
            seed_events.append((nc.get("offset_hours", -8), nc.get("owner") or "system:qms", "CREATE_NCR", "NCR", nc["ncr_no"]))
        for qh in seed.get("quality_holds", []):
            seed_events.append((qh.get("offset_hours", -7), qh.get("released_by") or "system:qms", "QUALITY_HOLD", "QUALITY_HOLD", qh["hold_no"]))
        for sg in seed.get("e_signatures", []):
            seed_events.append((sg.get("offset_hours", -6), sg.get("signer") or "system:qms", "E_SIGN", "E_SIGNATURE", sg["sig_no"]))
        for ep in seed.get("epcis_events", []):
            seed_events.append((ep.get("offset_hours", -5), "system:epcis", "EPCIS_EVENT", "EPCIS_EVENT", ep["event_no"]))
        for dt in seed.get("downtime_events", []):
            seed_events.append((dt.get("offset_hours", -4), "system:scada", "RECORD_DOWNTIME", "DOWNTIME", dt["downtime_no"]))
        for an in seed.get("andon_events", []):
            seed_events.append((an.get("offset_hours", -3), an.get("raised_by") or "system:andon", "RAISE_ANDON", "ANDON", an["andon_no"]))
        for ho in seed.get("handovers", []):
            seed_events.append((ho.get("offset_hours", -2), ho.get("handed_by") or "system:shift", "CREATE_HANDOVER", "HANDOVER", ho["handover_no"]))
        for ie in seed.get("integration_events", []):
            seed_events.append((ie.get("offset_hours", -1), "system:integration", "INTEGRATION_EVENT", "INTEGRATION_EVENT", ie["event_id"]))
        prev_hash = digest
        for idx, (offset, actor, action, target_type, target_id) in enumerate(sorted(seed_events, key=lambda x: x[0])):
            ts = (seed_base + timedelta(hours=offset, microseconds=idx)).isoformat()
            h = _hash(prev_hash, actor, action, target_id, ts, seed_trace)
            conn.execute(
                "INSERT INTO audit_log(actor_id, action, target_type, target_id, contract_id, result, "
                "trace_id, occurred_at, prev_hash, entry_hash) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (actor, action, target_type, target_id, "IF-0001", "OK", seed_trace, ts, prev_hash, h),
            )
            prev_hash = h
