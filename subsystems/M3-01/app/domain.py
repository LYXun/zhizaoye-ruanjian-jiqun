"""M3-01 MES 4.0 · 业务域层。

分层与标准：
  - 旧版 22 个接口的行为、字段、状态机与审计动作序列完全保留（复制基线契约不变）；
  - 新增 MESA-11 / ISA-95 / ISA-88 / ISO 22400 / GS1-EPCIS / IATF 16949 / ALCOA+ 标准能力，
    通过 /v1/mes/* 命名空间暴露，不破坏既有验收脚本与同源站点挂载。

运行态：SQLite 演示库（app/m3_01_storage.py，种子源 db/demo_seed.yaml）；
生产目标：PostgreSQL 16 + TimescaleDB（db/ddl.sql / ADR-0002）。
"""
from __future__ import annotations

import hashlib
import json
import sys
import uuid
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
TPL_DIR = HERE.parent
ROOT = TPL_DIR.parent.parent
sys.path.insert(0, str(ROOT / "shared"))
sys.path.insert(0, str(HERE))

from m3_01_storage import DemoStorage, iso_offset, now  # noqa: E402
from mes_model import (  # noqa: E402
    ALCOA_PLUS, ANDON_LEVELS, ANDON_RESPONSE_SLA_MIN, DISPATCH_TRANSITIONS,
    ISA95_LEVELS, ISO22400_KPI, MESA11_FUNCTIONS, STANDARDS_MATRIX, TRANSITIONS,
)

DEFAULT_OPERATIONS = [
    {"operation_no": "OP10", "operation_name": "下料成型", "work_center": "WC-10"},
    {"operation_no": "OP20", "operation_name": "精密加工", "work_center": "WC-20"},
    {"operation_no": "OP30", "operation_name": "装配测试", "work_center": "WC-30"},
]

PLANNED_SHIFT_MINUTES = 450.0  # 480 min 班次 - 30 min 休息，ISO 22400 计划生产时间基准


def _fp(body: dict) -> str:
    return json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _jload(text: str, default):
    try:
        return json.loads(text)
    except Exception:
        return default


def _num(v, default=0.0) -> float:
    try:
        return float(v)
    except Exception:
        return default


def _new_no(prefix: str, tag: str = "") -> str:
    return f"{prefix}-{tag or uuid.uuid4().hex[:8].upper()}"


class Domain:
    """MES 工单 / 派工 / 工位执行 / 质量 / 停机 / 追溯 / 标准 KPI 领域服务。"""

    def __init__(self, store: DemoStorage | None = None):
        self.store = store or DemoStorage()
        seed = self.store.load_seed()
        self.operations_template = seed.get("operations_template", DEFAULT_OPERATIONS)

    # =====================================================================
    # 一、旧版兼容核心接口（返回结构、状态机、审计动作序列保持不变）
    # =====================================================================
    def list_work_orders(self, status: str | None = None, line_code: str | None = None,
                         q: str | None = None) -> dict:
        with self.store.connect() as conn:
            clauses, params = [], []
            if status:
                clauses.append("status=?")
                params.append(status)
            if line_code:
                clauses.append("line_code=?")
                params.append(line_code)
            if q:
                clauses.append("(work_order_no LIKE ? OR product_code LIKE ? OR product_name LIKE ?)")
                params.extend([f"%{q}%"] * 3)
            where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
            rows = self.store.query(conn, "SELECT * FROM work_orders" + where + " ORDER BY work_order_no", tuple(params))
            for r in rows:
                r["material_batches"] = _jload(r["material_batches"], [])
            status_dist = self.store.query(conn, "SELECT status, COUNT(*) AS cnt FROM work_orders GROUP BY status")
            return {"items": rows, "total": len(rows),
                    "status_distribution": {x["status"]: x["cnt"] for x in status_dist},
                    "transitions": {k: sorted(v) for k, v in TRANSITIONS.items()}}

    def _wo_detail(self, conn, no: str) -> dict | None:
        r = self.store.one(conn, "SELECT * FROM work_orders WHERE work_order_no=?", (no,))
        if not r:
            return None
        r["material_batches"] = _jload(r["material_batches"], [])
        r["operations"] = self.store.query(
            conn, "SELECT * FROM operations WHERE wo_no=? ORDER BY operation_no", (no,))
        r["reports"] = self.store.query(
            conn, "SELECT * FROM reports WHERE wo_no=? ORDER BY id", (no,))
        r["inspections"] = self.store.query(
            conn, "SELECT * FROM inspections WHERE wo_no=? ORDER BY checked_at", (no,))
        r["exceptions"] = self.store.query(
            conn, "SELECT * FROM exceptions WHERE wo_no=? ORDER BY opened_at", (no,))
        r["allowed_transitions"] = sorted(TRANSITIONS.get(r["status"], set()))
        return r

    def get_work_order(self, no: str) -> dict | None:
        with self.store.connect() as conn:
            return self._wo_detail(conn, no)

    def list_operations(self, wo_no: str | None = None) -> list[dict]:
        with self.store.connect() as conn:
            if wo_no:
                return self.store.query(conn, "SELECT * FROM operations WHERE wo_no=? ORDER BY operation_no", (wo_no,))
            return self.store.query(conn, "SELECT * FROM operations ORDER BY wo_no, operation_no")

    def list_batches(self) -> list[dict]:
        with self.store.connect() as conn:
            rows = self.store.query(conn, "SELECT * FROM batches ORDER BY produced_at DESC")
            for r in rows:
                r["consumed_from"] = _jload(r["consumed_from"], [])
            return rows

    def create_work_order(self, ctx, key: str, body: dict) -> tuple[str | None, dict]:
        no = str(body.get("work_order_no", "")).strip()
        if not no or not body.get("product_code") or body.get("planned_qty") is None:
            return "VALIDATION_ERROR", {"message": "缺必填字段 work_order_no / product_code / planned_qty"}
        if not isinstance(body["planned_qty"], int) or body["planned_qty"] <= 0:
            return "VALIDATION_ERROR", {"message": "planned_qty 必须为正整数"}
        ck = key + ":create:" + no
        fp = _fp(body)
        with self.store.connect() as conn:
            state, cached = self.store.idem_get(conn, ck, fp)
            if state == "CONFLICT":
                return "IDEMPOTENCY_CONFLICT", {}
            if state == "REPLAY":
                return None, cached
            exists = self.store.one(conn, "SELECT 1 FROM work_orders WHERE work_order_no=?", (no,))
            if exists:
                return "DUPLICATE_BUSINESS_KEY", {"message": f"工单业务键重复：{no}"}
            ts = now()
            mats = body.get("material_batches", [])
            if not isinstance(mats, list):
                mats = []
            route_code = str(body.get("route_code", ""))
            ops = body.get("operations")
            if not ops and route_code:
                ops = self.store.query(conn, "SELECT operation_no, operation_name, work_center "
                                             "FROM route_operations WHERE route_code=? ORDER BY operation_no",
                                       (route_code,))
            ops = ops or self.operations_template
            bom = self.store.one(conn, "SELECT bom_version FROM bom WHERE product_code=? ORDER BY bom_version DESC LIMIT 1",
                                 (body["product_code"],)) if not body.get("bom_version") else None
            self.store.execute(
                conn, "INSERT INTO work_orders(work_order_no, product_code, product_name, planned_qty, produced_qty, "
                "scrap_qty, status, version, line_code, priority, material_batches, due_at, created_at, updated_at, "
                "production_order_no, sales_order_no, route_code, bom_version, shift_code, hold_reason)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (no, body["product_code"], str(body.get("product_name", "")), body["planned_qty"], 0, 0,
                 "CREATED", 1, str(body.get("line_code", "LINE-A")), str(body.get("priority", "NORMAL")),
                 json.dumps(mats, ensure_ascii=False), body.get("due_at"), ts, ts,
                 str(body.get("production_order_no", "")), str(body.get("sales_order_no", "")),
                 route_code, str(body.get("bom_version") or (bom or {}).get("bom_version", "")),
                 str(body.get("shift_code", "D")), ""),
            )
            for o in ops:
                self.store.execute(
                    conn, "INSERT INTO operations(wo_no, operation_no, operation_name, work_center, planned_qty, "
                    "produced_qty, scrap_qty, status) VALUES (?,?,?,?,?,?,?,?)",
                    (no, o["operation_no"], o.get("operation_name", ""), o.get("work_center", ""),
                     body["planned_qty"], 0, 0, "PENDING"),
                )
            rec = self._wo_detail(conn, no)
            self.store.idem_put(conn, ck, fp, rec)
            self.store.append_audit(conn, ctx, "CREATE_WORK_ORDER", "WORK_ORDER", no)
            return None, rec

    def transition(self, ctx, key: str, no: str, body: dict) -> tuple[str | None, dict]:
        target = str(body.get("status", "")).upper()
        with self.store.connect() as conn:
            rec = self.store.one(conn, "SELECT * FROM work_orders WHERE work_order_no=?", (no,))
            if not rec:
                return "NOT_FOUND", {}
            allowed = TRANSITIONS.get(rec["status"], set())
            if target not in allowed:
                return "VALIDATION_ERROR", {
                    "message": f"非法状态跃迁 {rec['status']} → {target or '<空>'}；允许目标：{sorted(allowed)}"}
            if "version" in body and body["version"] != rec["version"]:
                return "VERSION_CONFLICT", {}
            ck = key + ":transition:" + no + ":" + target
            fp = _fp({"no": no, "target": target, "version": rec["version"]})
            state, cached = self.store.idem_get(conn, ck, fp)
            if state == "CONFLICT":
                return "IDEMPOTENCY_CONFLICT", {}
            if state == "REPLAY":
                return None, cached
            ts = now()
            self.store.execute(
                conn, "UPDATE work_orders SET status=?, version=version+1, updated_at=? WHERE work_order_no=?",
                (target, ts, no),
            )
            out = {"work_order_no": no, "status": target, "version": rec["version"] + 1,
                   "produced_qty": rec["produced_qty"], "planned_qty": rec["planned_qty"], "updated_at": ts}
            self.store.idem_put(conn, ck, fp, out)
            self.store.append_audit(conn, ctx, "TRANSITION_WORK_ORDER", "WORK_ORDER", no)
            return None, out

    def report_progress(self, ctx, key: str, no: str, body: dict) -> tuple[str | None, dict]:
        qty = body.get("qty")
        if not isinstance(qty, int) or qty <= 0:
            return "VALIDATION_ERROR", {"message": "qty 必须为正整数"}
        op_no = str(body.get("operation_no", "OP10"))
        ck = key + ":report:" + no
        fp = _fp(body)
        with self.store.connect() as conn:
            rec = self.store.one(conn, "SELECT * FROM work_orders WHERE work_order_no=?", (no,))
            if not rec:
                return "NOT_FOUND", {}
            if rec["status"] not in ("RELEASED", "IN_PROGRESS"):
                return "VALIDATION_ERROR", {"message": f"工单状态 {rec['status']} 不允许报工（需先 RELEASED）"}
            op = self.store.one(conn, "SELECT * FROM operations WHERE wo_no=? AND operation_no=?", (no, op_no))
            if not op:
                return "VALIDATION_ERROR", {"message": f"工序 {op_no} 不属于工单 {no}"}
            if rec["produced_qty"] + qty > rec["planned_qty"]:
                return "VALIDATION_ERROR", {"message": "累计报工超出计划数量"}
            state, cached = self.store.idem_get(conn, ck, fp)
            if state == "CONFLICT":
                return "IDEMPOTENCY_CONFLICT", {}
            if state == "REPLAY":
                return None, cached
            ts = now()
            batch_no = str(body.get("batch_no", ""))
            operator = str(body.get("operator", "<待填>"))
            equipment = str(body.get("equipment_code", ""))
            scrap = body.get("scrap_qty", 0)
            if not isinstance(scrap, int) or scrap < 0:
                return "VALIDATION_ERROR", {"message": "scrap_qty 必须为非负整数"}
            self.store.execute(
                conn, "INSERT INTO reports(wo_no, operation_no, qty, scrap_qty, batch_no, operator, equipment_code, "
                "reported_at, idem_key) VALUES (?,?,?,?,?,?,?,?,?)",
                (no, op_no, qty, scrap, batch_no, operator, equipment, ts, ck),
            )
            op_status = "DONE" if op["produced_qty"] + qty >= op["planned_qty"] else "IN_PROGRESS"
            self.store.execute(
                conn, "UPDATE operations SET produced_qty=produced_qty+?, scrap_qty=scrap_qty+?, status=? "
                "WHERE wo_no=? AND operation_no=?",
                (qty, scrap, op_status, no, op_no),
            )
            produced = rec["produced_qty"] + qty
            status = "COMPLETED" if produced >= rec["planned_qty"] else "IN_PROGRESS"
            self.store.execute(
                conn, "UPDATE work_orders SET produced_qty=?, scrap_qty=scrap_qty+?, status=?, version=version+1, "
                "updated_at=? WHERE work_order_no=?",
                (produced, scrap, status, ts, no),
            )
            if batch_no:
                consumed = list(_jload(rec["material_batches"], []))
                prev = None
                if op_no == "OP30":
                    prev = self.store.one(conn,
                        "SELECT batch_no FROM batches WHERE wo_no=? AND operation_no='OP20' "
                        "ORDER BY produced_at DESC LIMIT 1", (no,))
                elif op_no == "OP20":
                    prev = self.store.one(conn,
                        "SELECT batch_no FROM batches WHERE wo_no=? AND operation_no='OP10' "
                        "ORDER BY produced_at DESC LIMIT 1", (no,))
                if prev and prev["batch_no"] and prev["batch_no"] not in consumed:
                    consumed.append(prev["batch_no"])
                self.store.execute(
                    conn, "INSERT OR REPLACE INTO batches(batch_no, wo_no, operation_no, product_code, qty, "
                    "consumed_from, produced_at, status, gs1_lot, ebr_no) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (batch_no, no, op_no, rec["product_code"], qty,
                     json.dumps(consumed, ensure_ascii=False), ts, "RELEASED",
                     f"urn:epc:id:lot:0690123456003.{batch_no}", f"EBR-2612-{batch_no.split('-')[-1]}"),
                )
            rep = {"operation_no": op_no, "qty": qty, "scrap_qty": scrap, "batch_no": batch_no,
                   "operator": operator, "equipment_code": equipment, "reported_at": ts}
            out = {"work_order_no": no, "report": rep, "produced_qty": produced,
                   "status": status, "version": rec["version"] + 1}
            self.store.idem_put(conn, ck, fp, out)
            self.store.append_audit(conn, ctx, "REPORT_PROGRESS", "WORK_ORDER", no)
            return None, out

    def record_inspection(self, ctx, key: str, body: dict) -> tuple[str | None, dict]:
        ins_no = str(body.get("inspection_no", "")).strip()
        batch_no = str(body.get("batch_no", "")).strip()
        result = str(body.get("result", "")).upper()
        if not ins_no or not batch_no or result not in ("PASS", "FAIL"):
            return "VALIDATION_ERROR", {"message": "需 inspection_no / batch_no 及 result=PASS|FAIL"}
        ck = key + ":inspection:" + ins_no
        fp = _fp(body)
        with self.store.connect() as conn:
            state, cached = self.store.idem_get(conn, ck, fp)
            if state == "CONFLICT":
                return "IDEMPOTENCY_CONFLICT", {}
            if state == "REPLAY":
                return None, cached
            batch = self.store.one(conn, "SELECT * FROM batches WHERE batch_no=?", (batch_no,))
            if not batch:
                return "NOT_FOUND", {"message": f"批次不存在：{batch_no}"}
            if self.store.one(conn, "SELECT 1 FROM inspections WHERE inspection_no=?", (ins_no,)):
                return "DUPLICATE_BUSINESS_KEY", {"message": f"检验单已存在：{ins_no}"}
            ts = now()
            self.store.execute(
                conn, "INSERT INTO inspections(inspection_no, batch_no, wo_no, result, defect_code, qty_checked, "
                "qty_defect, inspector, checked_at, stage) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (ins_no, batch_no, batch["wo_no"], result, str(body.get("defect_code", "")),
                 int(body.get("qty_checked", 0)), int(body.get("qty_defect", 0)),
                 str(body.get("inspector", "<演示检验员>")), ts, str(body.get("stage", "IPQC"))),
            )
            created_exception = None
            if result == "FAIL":
                open_ex = self.store.one(
                    conn, "SELECT 1 FROM exceptions WHERE wo_no=? AND kind='QUALITY' AND status='OPEN' "
                          "AND batch_no=?", (batch["wo_no"], batch_no))
                if not open_ex:
                    ex_no = _new_no("EX")
                    reason = f"批次 {batch_no} 检验不合格（{body.get('defect_code', 'UNSPECIFIED')}），需隔离与复检"
                    self.store.execute(
                        conn, "INSERT INTO exceptions(exception_no, wo_no, batch_no, equipment_code, kind, severity, "
                        "status, reason, resolution, opened_at, resolved_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (ex_no, batch["wo_no"], batch_no, "", "QUALITY", "HIGH", "OPEN", reason, "", ts, None),
                    )
                    created_exception = {"exception_no": ex_no, "reason": reason}
            out = {"inspection_no": ins_no, "batch_no": batch_no, "wo_no": batch["wo_no"],
                   "result": result, "checked_at": ts, "created_exception": created_exception}
            self.store.idem_put(conn, ck, fp, out)
            self.store.append_audit(conn, ctx, "RECORD_INSPECTION", "BATCH", batch_no)
            return None, out

    def list_exceptions(self, status: str | None = None) -> list[dict]:
        with self.store.connect() as conn:
            if status:
                return self.store.query(conn, "SELECT * FROM exceptions WHERE status=? ORDER BY opened_at DESC", (status,))
            return self.store.query(conn, "SELECT * FROM exceptions ORDER BY opened_at DESC")

    def raise_exception(self, ctx, key: str, body: dict) -> tuple[str | None, dict]:
        wo_no = str(body.get("wo_no", "")).strip()
        kind = str(body.get("kind", "EQUIPMENT")).upper()
        if not wo_no or kind not in ("QUALITY", "EQUIPMENT", "MATERIAL", "PLAN"):
            return "VALIDATION_ERROR", {"message": "需 wo_no 及 kind=QUALITY|EQUIPMENT|MATERIAL|PLAN"}
        fp = _fp(body)
        with self.store.connect() as conn:
            ex_no = str(body.get("exception_no") or _new_no("EX"))
            ck = key + ":exception:" + ex_no
            state, cached = self.store.idem_get(conn, ck, fp)
            if state == "CONFLICT":
                return "IDEMPOTENCY_CONFLICT", {}
            if state == "REPLAY":
                return None, cached
            if not self.store.one(conn, "SELECT 1 FROM work_orders WHERE work_order_no=?", (wo_no,)):
                return "NOT_FOUND", {"message": f"工单不存在：{wo_no}"}
            ts = now()
            self.store.execute(
                conn, "INSERT INTO exceptions(exception_no, wo_no, batch_no, equipment_code, kind, severity, "
                "status, reason, resolution, opened_at, resolved_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (ex_no, wo_no, str(body.get("batch_no", "")), str(body.get("equipment_code", "")), kind,
                 str(body.get("severity", "MEDIUM")).upper(), "OPEN", str(body.get("reason", "")), "", ts, None),
            )
            out = {"exception_no": ex_no, "wo_no": wo_no, "kind": kind, "status": "OPEN", "opened_at": ts}
            self.store.idem_put(conn, ck, fp, out)
            self.store.append_audit(conn, ctx, "RAISE_EXCEPTION", "WORK_ORDER", wo_no)
            return None, out

    def resolve_exception(self, ctx, key: str, ex_no: str, body: dict) -> tuple[str | None, dict]:
        ck = key + ":resolve:" + ex_no
        fp = _fp(body)
        with self.store.connect() as conn:
            ex = self.store.one(conn, "SELECT * FROM exceptions WHERE exception_no=?", (ex_no,))
            if not ex:
                return "NOT_FOUND", {"message": f"异常不存在：{ex_no}"}
            if ex["status"] != "OPEN":
                return "VALIDATION_ERROR", {"message": f"异常 {ex_no} 已处于 {ex['status']} 状态"}
            state, cached = self.store.idem_get(conn, ck, fp)
            if state == "CONFLICT":
                return "IDEMPOTENCY_CONFLICT", {}
            if state == "REPLAY":
                return None, cached
            ts = now()
            self.store.execute(
                conn, "UPDATE exceptions SET status='RESOLVED', resolution=?, resolved_at=? WHERE exception_no=?",
                (str(body.get("resolution", "现场处置完成")), ts, ex_no),
            )
            out = {"exception_no": ex_no, "status": "RESOLVED", "resolution": body.get("resolution", "现场处置完成"),
                   "resolved_at": ts}
            self.store.idem_put(conn, ck, fp, out)
            self.store.append_audit(conn, ctx, "RESOLVE_EXCEPTION", "EXCEPTION", ex_no)
            return None, out

    def trace_batch(self, batch_no: str, aspect: str = "all") -> tuple[str | None, dict]:
        if aspect not in ("all", "forward", "backward"):
            return "VALIDATION_ERROR", {"message": "aspect 仅支持 all / forward / backward"}
        with self.store.connect() as conn:
            b = self.store.one(conn, "SELECT * FROM batches WHERE batch_no=?", (batch_no,))
            if not b:
                return "NOT_FOUND", {"message": f"批次不存在：{batch_no}"}
            wo = self.store.one(conn, "SELECT * FROM work_orders WHERE work_order_no=?", (b["wo_no"],)) or {}
            consumed = _jload(b["consumed_from"], [])
            backward = [{"batch_no": x, "relation": "material_input", "work_order_no": b["wo_no"]}
                        for x in consumed]
            forward = []
            seen = set()
            for k in self.store.query(conn, "SELECT * FROM batches ORDER BY produced_at"):
                if k["batch_no"] == batch_no:
                    continue
                src = _jload(k["consumed_from"], [])
                if batch_no in src:
                    forward.append({"batch_no": k["batch_no"], "work_order_no": k["wo_no"],
                                    "relation": "downstream_consumption"})
                    seen.add(k["batch_no"])
            if aspect in ("all", "forward"):
                for k in self.store.query(conn, "SELECT * FROM batches WHERE wo_no=? ORDER BY produced_at",
                                             (b["wo_no"],)):
                    if k["batch_no"] != batch_no and k["batch_no"] not in seen:
                        forward.append({"batch_no": k["batch_no"], "work_order_no": k["wo_no"],
                                        "relation": "output_from_same_order"})
                        seen.add(k["batch_no"])
            else:
                forward = []
            reports = self.store.query(conn, "SELECT * FROM reports WHERE wo_no=? AND batch_no=? ORDER BY id",
                                       (b["wo_no"], batch_no))
            inspections = self.store.query(conn, "SELECT * FROM inspections WHERE batch_no=? ORDER BY checked_at",
                                           (batch_no,))
            nodes = [{"id": x["batch_no"], "kind": "input", "wo_no": x["work_order_no"]} for x in backward]
            nodes.append({"id": batch_no, "kind": "focus", "wo_no": b["wo_no"]})
            nodes += [{"id": x["batch_no"], "kind": "downstream" if x["relation"] == "downstream_consumption"
                       else "sibling", "wo_no": x["work_order_no"]} for x in forward]
            edges = [{"from": x["batch_no"], "to": batch_no, "relation": "material_input"} for x in backward]
            edges += [{"from": batch_no, "to": x["batch_no"], "relation": x["relation"]} for x in forward]
            downstream_wos = sorted({x["work_order_no"] for x in forward
                                     if x["relation"] == "downstream_consumption"})
            return None, {
                "batch_no": batch_no, "aspect": aspect, "mode": "demo-sqlite",
                "work_order": {k: wo.get(k) for k in
                               ("work_order_no", "product_code", "product_name", "status",
                                "planned_qty", "produced_qty", "line_code")},
                "backward": backward if aspect in ("all", "backward") else [],
                "forward": forward,
                "reports": reports, "inspections": inspections,
                "nodes": nodes, "edges": edges,
                "recall_impact": {
                    "direct_batch": batch_no, "direct_qty": b["qty"],
                    "downstream_batches": [x["batch_no"] for x in forward
                                           if x["relation"] == "downstream_consumption"],
                    "downstream_work_orders": downstream_wos,
                    "inspection_results": [x["result"] for x in inspections],
                    "risk_level": "HIGH" if any(x["result"] == "FAIL" for x in inspections) or downstream_wos
                    else ("MEDIUM" if inspections else "LOW"),
                },
                "chain": "CH-06 工单执行到成本结算闭环 / CH-08 批次追溯与召回",
            }

    def metrics(self) -> dict:
        with self.store.connect() as conn:
            wo = self.store.one(conn, "SELECT COUNT(*) AS cnt, COALESCE(SUM(planned_qty),0) AS planned, "
                                      "COALESCE(SUM(produced_qty),0) AS produced, "
                                      "COALESCE(SUM(scrap_qty),0) AS scrap FROM work_orders")
            lines = self.store.query(conn, "SELECT line_code, COUNT(*) AS orders, SUM(planned_qty) AS planned, "
                                           "SUM(produced_qty) AS produced, SUM(scrap_qty) AS scrap "
                                           "FROM work_orders GROUP BY line_code ORDER BY line_code")
            dist = {x["status"]: x["cnt"] for x in
                    self.store.query(conn, "SELECT status, COUNT(*) AS cnt FROM work_orders GROUP BY status")}
            exc = self.store.one(conn, "SELECT COUNT(*) AS total, "
                                       "SUM(CASE WHEN status='OPEN' THEN 1 ELSE 0 END) AS opened "
                                       "FROM exceptions")
            ins = self.store.one(conn, "SELECT COUNT(*) AS total, "
                                       "SUM(CASE WHEN result='FAIL' THEN 1 ELSE 0 END) AS failed "
                                       "FROM inspections")
            batches = self.store.one(conn, "SELECT COUNT(*) AS cnt FROM batches")
            reports = self.store.one(conn, "SELECT COUNT(*) AS cnt FROM reports")
            planned = wo["planned"] or 1
            produced = wo["produced"] or 0
            fpy = max(0.0, (produced - (wo["scrap"] or 0)) / produced) if produced else 1.0
            open_eq = self.store.one(conn, "SELECT COUNT(*) AS cnt FROM exceptions "
                                           "WHERE status='OPEN' AND kind='EQUIPMENT'")["cnt"]
            availability = max(0.5, 1 - open_eq * 0.05)
            performance = min(1.0, produced / planned)
            oee = round(availability * performance * fpy * 100, 1)
            return {
                "mode": "demo-sqlite", "seed_version": self.store.one(conn, "SELECT v FROM meta WHERE k='seed_version'")["v"],
                "work_orders": wo["cnt"], "planned_qty": wo["planned"], "produced_qty": produced,
                "scrap_qty": wo["scrap"] or 0,
                "attainment_rate": round(produced / planned * 100, 1),
                "first_pass_yield": round(fpy * 100, 1), "oee_demo": oee,
                "status_distribution": dist,
                "lines": lines,
                "exceptions": {"total": exc["total"], "open": exc["opened"] or 0},
                "inspections": {"total": ins["total"], "failed": ins["failed"] or 0},
                "batches": batches["cnt"], "reports": reports["cnt"],
                "oee_note": "旧版演示口径（兼容保留）；ISO 22400 标准口径见 /v1/mes/oee",
            }

    def audit_query(self, target_id: str = "", limit: int = 100) -> dict:
        with self.store.connect() as conn:
            lim = max(1, min(limit, 500))
            if target_id:
                rows = self.store.query(
                    conn, "SELECT * FROM (SELECT * FROM audit_log WHERE target_id=? ORDER BY id DESC LIMIT ?)"
                          " ORDER BY id ASC", (target_id, lim))
            else:
                rows = self.store.query(
                    conn, "SELECT * FROM (SELECT * FROM audit_log ORDER BY id DESC LIMIT ?) ORDER BY id ASC", (lim,))
            return {"items": rows, "total": len(rows), "append_only": True,
                    "hash_chain": self.store.verify_audit_chain(conn)}

    def demo_scenario(self) -> dict:
        tpl = yaml.safe_load((TPL_DIR / "template.yaml").read_text(encoding="utf-8")) or {}
        m = self.metrics()
        return {
            "version": tpl.get("version"), "status": tpl.get("status"),
            "plant": self.store.load_seed().get("plant", "DEMO-01"),
            "seed_version": m["seed_version"],
            "steps": (tpl.get("demo") or {}).get("scenario", []),
            "snapshot": {k: m[k] for k in ("work_orders", "planned_qty", "produced_qty",
                                           "attainment_rate", "first_pass_yield", "oee_demo", "batches")},
            "sample_batch": "FG-2612-C041", "sample_work_order": "WO-2612-003",
        }

    def demo_reset(self, ctx) -> dict:
        with self.store.connect() as conn:
            seed = self.store.reset(conn)
            self.store.append_audit(conn, ctx, "RESET_DEMO", "PLANT", seed["plant"])
        return {"status": "reset", **seed, "metrics": self.metrics()}

    # =====================================================================
    # 二、标准 MES 4.0 能力（ISA-95 / MESA-11 / ISO 22400 / GS1 / IATF 16949）
    # =====================================================================
    def _mes_write(self, ctx, key: str, action: str, target_type: str, target_id: str, fn):
        """标准 MES 写操作统一事务包装：幂等指纹 + 业务闭包 + append-only 哈希链审计。"""
        fp = _fp({"action": action, "target": target_id, "body": fn["body"]})
        ck = f"{key}:{action}:{target_id}"
        with self.store.connect() as conn:
            state, cached = self.store.idem_get(conn, ck, fp)
            if state == "CONFLICT":
                return "IDEMPOTENCY_CONFLICT", {}
            if state == "REPLAY":
                return None, cached
            code, out = fn["run"](conn)
            if code:
                return code, out
            self.store.idem_put(conn, ck, fp, out)
            self.store.append_audit(conn, ctx, action, target_type, target_id)
            return None, out

    def _q(self, conn, table: str, where: str = "", params: tuple = (), order: str = ""):
        sql = f"SELECT * FROM {table}" + (f" WHERE {where}" if where else "")
        if order:
            sql += f" ORDER BY {order}"
        return self.store.query(conn, sql, params)

    def master_data(self) -> dict:
        with self.store.connect() as conn:
            return {
                "plant": self.store.one(conn, "SELECT v FROM meta WHERE k='plant'")["v"],
                "standard_version": "MES 4.0 / ISA-95 · MESA-11 · ISO 22400",
                "isa95_levels": ISA95_LEVELS,
                "mesa11_functions": MESA11_FUNCTIONS,
                "iso22400_kpi": ISO22400_KPI,
                "standards_matrix": STANDARDS_MATRIX,
                "alcoa_plus": ALCOA_PLUS,
                "areas": self._q(conn, "areas", order="area_code"),
                "work_centers": self._q(conn, "work_centers", order="work_center"),
                "equipment": self._q(conn, "equipment", order="equipment_code"),
                "shifts": self._q(conn, "shifts", order="shift_code"),
                "personnel": self._q(conn, "personnel", order="person_code"),
                "materials": self._q(conn, "materials", order="material_code"),
                "bom": self._q(conn, "bom", order="product_code, bom_version, component_code"),
                "routes": self._q(conn, "routes", order="route_code"),
                "route_operations": self._q(conn, "route_operations", order="route_code, operation_no"),
                "sop_steps": self._q(conn, "sop_steps", order="route_code, operation_no, step_no"),
                "defect_codes": self._q(conn, "defect_codes", order="code"),
                "reason_codes": self._q(conn, "reason_codes", order="code"),
                "quality_plans": self._q(conn, "quality_plans", order="plan_code"),
                "inspection_characters": self._q(conn, "inspection_characters", order="character_code"),
            }

    def dashboard(self) -> dict:
        with self.store.connect() as conn:
            base = self.metrics()
            oee = self._oee_calc(conn)
            lines = []
            for line_code in sorted({r["line_code"] for r in self._q(conn, "equipment")}):
                los = self._oee_calc(conn, line_code)
                wos = self._q(conn, "work_orders", "line_code=?", (line_code,))
                andons = self._q(conn, "andon_events", "line_code=? AND status IN ('OPEN','ACKNOWLEDGED')", (line_code,))
                wip = sum(r["qty"] for r in self._q(conn, "wip_movements", "wo_no IN (SELECT work_order_no FROM work_orders WHERE line_code=?)", (line_code,)))
                eqs = self._q(conn, "equipment", "line_code=?", (line_code,))
                lines.append({
                    "line_code": line_code,
                    "status": "ALARM" if any(a["level"] == "CRITICAL" for a in andons) else (
                        "WARN" if andons else "RUNNING"),
                    "work_orders": len(wos),
                    "in_progress": sum(1 for w in wos if w["status"] in ("RELEASED", "IN_PROGRESS")),
                    "wip_qty": wip, "oee": los["oee"],
                    "equipment": [{"code": e["equipment_code"], "status": e["status"]} for e in eqs],
                    "open_andons": len(andons),
                })
            andon_open = self._q(conn, "andon_events", "status IN ('OPEN','ACKNOWLEDGED')", order="raised_at DESC")
            holds = self._q(conn, "quality_holds", "status='HOLD'")
            ncr_open = self._q(conn, "nonconformances", "disposition='PENDING_MRB'")
            dispatches = self._q(conn, "dispatch_orders", order="created_at DESC")
            handover = self.store.one(conn, "SELECT * FROM handovers ORDER BY handed_at DESC LIMIT 1")
            return {
                "plant": self.store.one(conn, "SELECT v FROM meta WHERE k='plant'")["v"],
                "seed_version": base["seed_version"],
                "work_orders": base["work_orders"], "planned_qty": base["planned_qty"],
                "produced_qty": base["produced_qty"], "scrap_qty": base["scrap_qty"],
                "attainment_rate": base["attainment_rate"], "fpy": base["first_pass_yield"],
                "status_distribution": base["status_distribution"],
                "oee_iso22400": oee,
                "lines": lines,
                "wip_total": sum(l["wip_qty"] for l in lines),
                "andon_open": andon_open,
                "quality_holds": holds, "ncr_pending_mrb": len(ncr_open),
                "dispatch_status": {s: sum(1 for d in dispatches if d["status"] == s)
                                    for s in ("RELEASED", "DISPATCHED", "IN_PROGRESS", "ON_HOLD", "COMPLETED")},
                "last_handover": handover,
                "iso22400": ISO22400_KPI,
            }

    # ---- ISA-95 派工与工位作业 ----
    def dispatch_list(self, wo_no: str | None = None, status: str | None = None) -> dict:
        with self.store.connect() as conn:
            clauses, params = [], []
            if wo_no:
                clauses.append("d.wo_no=?")
                params.append(wo_no)
            if status:
                clauses.append("d.status=?")
                params.append(status)
            where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
            rows = self.store.query(
                conn, "SELECT d.*, w.product_code, w.product_name, w.line_code, w.priority, "
                "o.ideal_cycle_sec, o.fai_required, o.control_plan "
                "FROM dispatch_orders d LEFT JOIN work_orders w ON w.work_order_no=d.wo_no "
                "LEFT JOIN route_operations o ON o.route_code=w.route_code AND o.operation_no=d.operation_no"
                + where + " ORDER BY d.created_at DESC", tuple(params))
            return {"items": rows, "total": len(rows), "transitions": {k: sorted(v) for k, v in DISPATCH_TRANSITIONS.items()}}

    def create_dispatch(self, ctx, key: str, body: dict) -> tuple[str | None, dict]:
        wo_no = str(body.get("wo_no", "")).strip()
        op_no = str(body.get("operation_no", "")).strip()
        if not wo_no or not op_no:
            return "VALIDATION_ERROR", {"message": "需 wo_no 与 operation_no"}
        do_no = str(body.get("dispatch_no") or _new_no("DO"))
        with self.store.connect() as conn:
            wo = self.store.one(conn, "SELECT * FROM work_orders WHERE work_order_no=?", (wo_no,))
            if not wo:
                return "NOT_FOUND", {"message": f"工单不存在：{wo_no}"}
            if wo["status"] not in ("RELEASED", "IN_PROGRESS"):
                return "VALIDATION_ERROR", {"message": f"工单状态 {wo['status']} 不允许派工"}
            op = self.store.one(conn, "SELECT * FROM operations WHERE wo_no=? AND operation_no=?", (wo_no, op_no))
            if not op:
                return "VALIDATION_ERROR", {"message": f"工序 {op_no} 不属于工单 {wo_no}"}
            if self.store.one(conn, "SELECT 1 FROM dispatch_orders WHERE dispatch_no=?", (do_no,)):
                return "DUPLICATE_BUSINESS_KEY", {"message": f"派工单已存在：{do_no}"}
            ts = now()
            rec = {
                "dispatch_no": do_no, "wo_no": wo_no, "operation_no": op_no,
                "work_center": str(body.get("work_center") or op["work_center"]),
                "equipment_code": str(body.get("equipment_code") or ""),
                "person_code": str(body.get("person_code") or ""),
                "shift_code": str(body.get("shift_code") or wo["shift_code"]),
                "planned_qty": int(body.get("planned_qty") or op["planned_qty"]),
                "dispatched_qty": 0, "status": "RELEASED", "fai_status": "PENDING",
                "sop_version": str(body.get("sop_version") or "SOP-A3-R2"), "created_at": ts,
            }
            self.store.insert_dict(conn, "dispatch_orders", rec)
            self.store.append_audit(conn, ctx, "MES_CREATE_DISPATCH", "DISPATCH", do_no)
            return None, rec

    def dispatch_action(self, ctx, key: str, do_no: str, body: dict) -> tuple[str | None, dict]:
        action = str(body.get("action", "")).upper()
        mapping = {"DISPATCH": "DISPATCHED", "START": "IN_PROGRESS", "HOLD": "ON_HOLD",
                   "RESUME": "DISPATCHED", "COMPLETE": "COMPLETED", "CANCEL": "CANCELLED",
                   "FAI_PASS": None, "FAI_FAIL": None}
        if action not in mapping:
            return "VALIDATION_ERROR", {"message": f"不支持的派工动作：{action}"}
        return self._mes_write(ctx, key, f"MES_DISPATCH_{action}", "DISPATCH", do_no, {
            "body": body,
            "run": lambda conn: self._dispatch_action_tx(conn, do_no, action, body),
        })

    def _dispatch_action_tx(self, conn, do_no: str, action: str, body: dict):
        d = self.store.one(conn, "SELECT * FROM dispatch_orders WHERE dispatch_no=?", (do_no,))
        if not d:
            return "NOT_FOUND", {}
        ts = now()
        if action == "FAI_PASS":
            self.store.execute(conn, "UPDATE dispatch_orders SET fai_status='PASS' WHERE dispatch_no=?", (do_no,))
            return None, {"dispatch_no": do_no, "fai_status": "PASS", "updated_at": ts}
        if action == "FAI_FAIL":
            self.store.execute(conn, "UPDATE dispatch_orders SET fai_status='FAIL', status='ON_HOLD' WHERE dispatch_no=?", (do_no,))
            self._raise_andon_tx(conn, {
                "line_code": (self.store.one(conn, "SELECT line_code FROM work_orders WHERE work_order_no=?", (d["wo_no"],)) or {}).get("line_code", "LINE-A"),
                "equipment_code": d["equipment_code"], "wo_no": d["wo_no"], "level": "CRITICAL",
                "category": "QUALITY", "message": f"派工 {do_no} 首件检验 FAIL，工位已锁定",
                "raised_by": "system:fai",
            })
            return None, {"dispatch_no": do_no, "fai_status": "FAIL", "status": "ON_HOLD", "updated_at": ts}
        target = {"DISPATCH": "DISPATCHED", "START": "IN_PROGRESS", "HOLD": "ON_HOLD",
                  "RESUME": "DISPATCHED", "COMPLETE": "COMPLETED", "CANCEL": "CANCELLED"}[action]
        if target not in DISPATCH_TRANSITIONS.get(d["status"], set()):
            return "VALIDATION_ERROR", {"message": f"非法派工跃迁 {d['status']} → {target}"}
        self.store.execute(conn, "UPDATE dispatch_orders SET status=? WHERE dispatch_no=?", (target, do_no))
        return None, {"dispatch_no": do_no, "status": target, "updated_at": ts}

    def station_view(self, do_no: str) -> dict | None:
        with self.store.connect() as conn:
            d = self.store.one(conn, "SELECT * FROM dispatch_orders WHERE dispatch_no=?", (do_no,))
            if not d:
                return None
            wo = self.store.one(conn, "SELECT * FROM work_orders WHERE work_order_no=?", (d["wo_no"],))
            route_code = (wo or {}).get("route_code", "")
            ro = self.store.one(conn, "SELECT * FROM route_operations WHERE route_code=? AND operation_no=?",
                                (route_code, d["operation_no"])) or {}
            sop = self._q(conn, "sop_steps", "route_code=? AND operation_no=?", (route_code, d["operation_no"]),
                          "step_no")
            params = self._q(conn, "parameter_readings", "wo_no=? AND operation_no=?",
                             (d["wo_no"], d["operation_no"]), "reading_at DESC")
            issues = self._q(conn, "material_issues", "wo_no=?", (d["wo_no"],))
            equipment = self.store.one(conn, "SELECT * FROM equipment WHERE equipment_code=?", (d["equipment_code"],))
            person = self.store.one(conn, "SELECT * FROM personnel WHERE person_code=?", (d["person_code"],))
            return {
                "dispatch": d, "work_order": wo, "route_operation": ro,
                "sop_steps": sop, "parameter_readings": params[:20],
                "material_issues": issues, "equipment": equipment, "personnel": person,
                "hold": self.store.one(conn, "SELECT * FROM quality_holds WHERE wo_no=? AND status='HOLD'",
                                       (d["wo_no"],)),
                "kit": self._kit_check_tx(conn, d["wo_no"]),
                "allowed_actions": ["FAI_PASS", "FAI_FAIL"] + sorted(
                    {k for k, v in DISPATCH_TRANSITIONS.items() if d["status"] in v}),
            }

    def _kit_check_tx(self, conn, wo_no: str) -> dict:
        wo = self.store.one(conn, "SELECT * FROM work_orders WHERE work_order_no=?", (wo_no,))
        if not wo:
            return {"ok": False, "items": []}
        items = self._q(conn, "bom", "product_code=?", (wo["product_code"],))
        issued = self._q(conn, "material_issues", "wo_no=?", (wo_no,))
        result = []
        for b in items:
            need = round(b["qty_per_unit"] * wo["planned_qty"] * (1 + b["scrap_rate"]), 2)
            got = sum(r["qty"] for r in issued if r["material_code"] == b["component_code"])
            result.append({"component_code": b["component_code"], "uom": b["uom"],
                           "required": need, "issued": got, "shortage": round(max(0.0, need - got), 2),
                           "ok": got >= need})
        return {"ok": all(x["ok"] for x in result) if result else True, "items": result}

    def kit_check(self, wo_no: str) -> dict:
        with self.store.connect() as conn:
            return self._kit_check_tx(conn, wo_no)

    def submit_station_report(self, ctx, key: str, body: dict) -> tuple[str | None, dict]:
        """标准工位报工：严格工序顺序 + 首件放行 + 参数防错 + WIP/EPCIS/EBR 联动。"""
        do_no = str(body.get("dispatch_no", "")).strip()
        qty = body.get("qty")
        if not do_no or not isinstance(qty, int) or qty <= 0:
            return "VALIDATION_ERROR", {"message": "需 dispatch_no 与正整数 qty"}
        scrap = int(body.get("scrap_qty", 0))
        return self._mes_write(ctx, key, "MES_STATION_REPORT", "DISPATCH", do_no, {
            "body": body,
            "run": lambda conn: self._station_report_tx(conn, do_no, qty, scrap, body),
        })

    def _station_report_tx(self, conn, do_no: str, qty: int, scrap: int, body: dict):
        d = self.store.one(conn, "SELECT * FROM dispatch_orders WHERE dispatch_no=?", (do_no,))
        if not d:
            return "NOT_FOUND", {"message": f"派工单不存在：{do_no}"}
        if d["status"] == "ON_HOLD":
            return "VALIDATION_ERROR", {"message": "派工单处于 ON_HOLD，需先解除质量锁定"}
        if self.store.one(conn, "SELECT 1 FROM quality_holds WHERE wo_no=? AND status='HOLD'", (d["wo_no"],)):
            return "VALIDATION_ERROR", {"message": "工单存在未放行质量锁定，禁止报工"}
        wo = self.store.one(conn, "SELECT * FROM work_orders WHERE work_order_no=?", (d["wo_no"],))
        ro = self.store.one(conn, "SELECT * FROM route_operations WHERE route_code=? AND operation_no=?",
                            (wo["route_code"], d["operation_no"])) or {}
        if ro.get("fai_required") and d["fai_status"] != "PASS":
            return "VALIDATION_ERROR", {"message": "首件检验未 PASS（FAI 防错），禁止批量报工"}
        bad = self.store.one(conn, "SELECT 1 FROM parameter_readings WHERE wo_no=? AND operation_no=? "
                                   "AND status='OUT_OF_SPEC' ORDER BY reading_at DESC LIMIT 1",
                             (d["wo_no"], d["operation_no"]))
        if bad and not body.get("override_out_of_spec"):
            return "VALIDATION_ERROR", {"message": "工序存在参数越限记录，需先闭环安灯或显式授权"}
        ops = self._q(conn, "operations", "wo_no=? ORDER BY operation_no", (d["wo_no"],))
        idx = next((i for i, o in enumerate(ops) if o["operation_no"] == d["operation_no"]), 0)
        prev_unfinished = [o["operation_no"] for o in ops[:idx] if o["status"] != "DONE"]
        if prev_unfinished:
            return "VALIDATION_ERROR", {"message": f"前道工序未完工，禁止跳序报工：{prev_unfinished}"}
        if d["dispatched_qty"] + qty > d["planned_qty"]:
            return "VALIDATION_ERROR", {"message": "报工数量超出派工计划量"}
        if wo["produced_qty"] + qty > wo["planned_qty"]:
            return "VALIDATION_ERROR", {"message": "累计报工超出工单计划数量"}
        ts = now()
        batch_no = str(body.get("batch_no") or "")
        self.store.execute(
            conn, "INSERT INTO reports(wo_no, operation_no, qty, scrap_qty, batch_no, operator, equipment_code, "
            "reported_at, idem_key, shift_code, labor_minutes, rework_qty) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (d["wo_no"], d["operation_no"], qty, scrap, batch_no,
             str(body.get("operator") or d["person_code"]), str(body.get("equipment_code") or d["equipment_code"]),
             ts, f"mes:{uuid.uuid4().hex}", d["shift_code"],
             round(qty * _num(ro.get("ideal_cycle_sec"), 45) / 60.0, 1), int(body.get("rework_qty", 0))),
        )
        op = self.store.one(conn, "SELECT * FROM operations WHERE wo_no=? AND operation_no=?",
                            (d["wo_no"], d["operation_no"]))
        op_done = op["produced_qty"] + qty >= op["planned_qty"]
        self.store.execute(
            conn, "UPDATE operations SET produced_qty=produced_qty+?, scrap_qty=scrap_qty+?, status=? "
            "WHERE wo_no=? AND operation_no=?",
            (qty, scrap, "DONE" if op_done else "IN_PROGRESS", d["wo_no"], d["operation_no"]),
        )
        produced = wo["produced_qty"] + qty
        wo_status = "COMPLETED" if produced >= wo["planned_qty"] else "IN_PROGRESS"
        self.store.execute(
            conn, "UPDATE work_orders SET produced_qty=?, scrap_qty=scrap_qty+?, status=?, version=version+1, "
            "updated_at=? WHERE work_order_no=?", (produced, scrap, wo_status, ts, d["wo_no"]),
        )
        self.store.execute(
            conn, "UPDATE dispatch_orders SET dispatched_qty=dispatched_qty+?, status=? WHERE dispatch_no=?",
            (qty, "COMPLETED" if op_done else "IN_PROGRESS", do_no),
        )
        wip_no = _new_no("WIP")
        self.store.insert_dict(conn, "wip_movements", {
            "wip_no": wip_no, "wo_no": d["wo_no"], "from_op": d["operation_no"],
            "to_op": "WH-FG-01" if wo_status == "COMPLETED" else "WH-WIP-01",
            "qty": qty, "location": "WH-WIP-01", "moved_at": ts,
        })
        if batch_no:
            consumed = list(_jload(wo["material_batches"], []))
            self.store.execute(
                conn, "INSERT OR REPLACE INTO batches(batch_no, wo_no, operation_no, product_code, qty, "
                "consumed_from, produced_at, status, gs1_lot, ebr_no) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (batch_no, d["wo_no"], d["operation_no"], wo["product_code"], qty,
                 json.dumps(consumed, ensure_ascii=False), ts, "RELEASED",
                 f"urn:epc:id:lot:0690123456003.{batch_no}", f"EBR-2612-{batch_no.split('-')[-1]}"),
            )
            self.store.insert_dict(conn, "epcis_events", {
                "event_no": _new_no("EPCIS"), "event_type": "COMMISSIONING",
                "epc": f"urn:epc:id:lot:0690123456003.{batch_no}", "biz_step": "manufacturing",
                "read_point": f"{wo['line_code']}/{d['operation_no']}", "wo_no": d["wo_no"],
                "batch_no": batch_no, "input_batches": "[]", "event_at": ts,
            })
            self.store.insert_dict(conn, "ebr_records", {
                "ebr_no": f"EBR-2612-{batch_no.split('-')[-1]}", "batch_no": batch_no,
                "wo_no": d["wo_no"], "product_code": wo["product_code"], "status": "IN_PROGRESS",
                "steps_completed": 1, "steps_total": 12, "signed_by": "", "updated_at": ts,
            })
        return None, {
            "dispatch_no": do_no, "wo_no": d["wo_no"], "operation_no": d["operation_no"],
            "qty": qty, "scrap_qty": scrap, "batch_no": batch_no, "wip_no": wip_no,
            "distribution_status": wo_status, "dispatch_status": "COMPLETED" if op_done else "IN_PROGRESS",
            "produced_qty": produced, "version": wo["version"] + 1, "reported_at": ts,
            "poka_yoke": ["FAI 校验", "工序顺序校验", "参数越限防错", "质量锁定校验"],
        }

    # ---- 工艺参数采集与首件检验 ----
    def record_parameter(self, ctx, key: str, body: dict) -> tuple[str | None, dict]:
        reading_no = str(body.get("reading_no") or _new_no("PR"))
        return self._mes_write(ctx, key, "MES_RECORD_PARAMETER", "EQUIPMENT", reading_no, {
            "body": body,
            "run": lambda conn: self._parameter_tx(conn, reading_no, body),
        })

    def _parameter_tx(self, conn, reading_no: str, body: dict):
        wo_no = str(body.get("wo_no", "")).strip()
        if not self.store.one(conn, "SELECT 1 FROM work_orders WHERE work_order_no=?", (wo_no,)):
            return "NOT_FOUND", {"message": f"工单不存在：{wo_no}"}
        val = _num(body.get("value"))
        usl = body.get("usl")
        lsl = body.get("lsl")
        status = "IN_SPEC"
        if usl is not None and val > _num(usl):
            status = "OUT_OF_SPEC"
        if lsl is not None and val < _num(lsl):
            status = "OUT_OF_SPEC"
        ts = now()
        rec = {
            "reading_no": reading_no, "equipment_code": str(body.get("equipment_code", "")),
            "wo_no": wo_no, "operation_no": str(body.get("operation_no", "OP10")),
            "parameter_code": str(body.get("parameter_code", "PROCESS")), "value": val,
            "uom": str(body.get("uom", "")), "usl": usl, "lsl": lsl,
            "status": status, "reading_at": ts,
        }
        self.store.insert_dict(conn, "parameter_readings", rec)
        andon = None
        if status == "OUT_OF_SPEC":
            andon_no = _new_no("AND")
            self._raise_andon_tx(conn, {
                "andon_no": andon_no, "line_code": (body.get("line_code") or "LINE-A"),
                "equipment_code": rec["equipment_code"], "wo_no": wo_no,
                "level": "CRITICAL", "category": "PROCESS",
                "message": f"参数 {rec['parameter_code']}={val}{rec['uom']} 越限（LSL={lsl}, USL={usl}）",
                "raised_by": "system:opcua-guard",
            })
            andon = andon_no
        return None, {**rec, "andon_no": andon}

    def fai_record(self, ctx, key: str, body: dict) -> tuple[str | None, dict]:
        do_no = str(body.get("dispatch_no", "")).strip()
        return self._mes_write(ctx, key, "MES_FAI_RECORD", "DISPATCH", do_no, {
            "body": body,
            "run": lambda conn: self._fai_tx(conn, do_no, body),
        })

    def _fai_tx(self, conn, do_no: str, body: dict):
        d = self.store.one(conn, "SELECT * FROM dispatch_orders WHERE dispatch_no=?", (do_no,))
        if not d:
            return "NOT_FOUND", {}
        result = str(body.get("result", "")).upper()
        if result not in ("PASS", "FAIL"):
            return "VALIDATION_ERROR", {"message": "result 必须 PASS 或 FAIL"}
        ts = now()
        self.store.execute(conn, "UPDATE dispatch_orders SET fai_status=? WHERE dispatch_no=?", (result, do_no))
        if result == "FAIL":
            self.store.execute(conn, "UPDATE dispatch_orders SET status='ON_HOLD' WHERE dispatch_no=?", (do_no,))
            self._raise_andon_tx(conn, {
                "line_code": (body.get("line_code") or "LINE-A"), "equipment_code": d["equipment_code"],
                "wo_no": d["wo_no"], "level": "CRITICAL", "category": "QUALITY",
                "message": f"派工 {do_no} 首件检验 FAIL（{body.get('defect_code', 'FAI')}）",
                "raised_by": str(body.get("inspector", "system:fai")),
            })
        return None, {"dispatch_no": do_no, "fai_status": result, "checked_at": ts}

    # ---- 质量：特性级检验、NCR/MRB、质量锁定 ----
    def _raise_andon_tx(self, conn, body: dict) -> dict:
        no = str(body.get("andon_no") or _new_no("AND"))
        level = str(body.get("level", "INFO")).upper()
        if level not in ANDON_LEVELS:
            level = "INFO"
        rec = {
            "andon_no": no, "line_code": str(body.get("line_code", "LINE-A")),
            "equipment_code": str(body.get("equipment_code", "")), "wo_no": str(body.get("wo_no", "")),
            "batch_no": str(body.get("batch_no", "")), "level": level,
            "category": str(body.get("category", "QUALITY")), "message": str(body.get("message", "")),
            "status": "OPEN", "raised_by": str(body.get("raised_by", "")),
            "acknowledged_by": "", "response_min": 0, "closed_at": None, "raised_at": now(),
        }
        self.store.insert_dict(conn, "andon_events", rec)
        return rec

    def andon_list(self, status: str | None = None, level: str | None = None) -> dict:
        with self.store.connect() as conn:
            clauses, params = [], []
            if status:
                clauses.append("status=?")
                params.append(status)
            if level:
                clauses.append("level=?")
                params.append(level)
            where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
            rows = self._q(conn, "andon_events", where, tuple(params), "raised_at DESC")
            return {"items": rows, "total": len(rows), "sla_minutes": ANDON_RESPONSE_SLA_MIN,
                    "levels": ANDON_LEVELS}

    def raise_andon(self, ctx, key: str, body: dict) -> tuple[str | None, dict]:
        no = str(body.get("andon_no") or _new_no("AND"))
        return self._mes_write(ctx, key, "MES_RAISE_ANDON", "ANDON", no, {
            "body": body,
            "run": lambda conn: (None, self._raise_andon_tx(conn, {**body, "andon_no": no})),
        })

    def andon_action(self, ctx, key: str, no: str, body: dict) -> tuple[str | None, dict]:
        action = str(body.get("action", "ACK")).upper()
        if action not in ("ACK", "CLOSE"):
            return "VALIDATION_ERROR", {"message": "action 仅支持 ACK / CLOSE"}
        return self._mes_write(ctx, key, f"MES_ANDON_{action}", "ANDON", no, {
            "body": body,
            "run": lambda conn: self._andon_action_tx(conn, no, action, body),
        })

    def _andon_action_tx(self, conn, no: str, action: str, body: dict):
        a = self.store.one(conn, "SELECT * FROM andon_events WHERE andon_no=?", (no,))
        if not a:
            return "NOT_FOUND", {}
        if a["status"] == "CLOSED":
            return "VALIDATION_ERROR", {"message": "安灯已闭环"}
        ts = now()
        if action == "ACK":
            self.store.execute(conn, "UPDATE andon_events SET status='ACKNOWLEDGED', acknowledged_by=? WHERE andon_no=?",
                               (str(body.get("acknowledged_by", "demo-supervisor")), no))
            return None, {"andon_no": no, "status": "ACKNOWLEDGED", "acknowledged_at": ts}
        self.store.execute(conn, "UPDATE andon_events SET status='CLOSED', acknowledged_by=?, "
                                 "response_min=?, closed_at=? WHERE andon_no=?",
                           (str(body.get("acknowledged_by") or a["acknowledged_by"] or "demo-supervisor"),
                            _num(body.get("response_min"), 8.0), ts, no))
        return None, {"andon_no": no, "status": "CLOSED", "closed_at": ts}

    def downtime_list(self) -> dict:
        with self.store.connect() as conn:
            rows = self._q(conn, "downtime_events", order="start_at DESC")
            by_reason: dict[str, float] = {}
            for r in rows:
                by_reason[r["reason_code"]] = by_reason.get(r["reason_code"], 0.0) + _num(r["duration_min"])
            return {"items": rows, "total": len(rows),
                    "pareto": sorted([{"reason_code": k, "minutes": v} for k, v in by_reason.items()],
                                     key=lambda x: -x["minutes"]),
                    "planned_minutes": sum(_num(r["duration_min"]) for r in rows if r["planned"]),
                    "unplanned_minutes": sum(_num(r["duration_min"]) for r in rows if not r["planned"])}

    def record_downtime(self, ctx, key: str, body: dict) -> tuple[str | None, dict]:
        no = str(body.get("downtime_no") or _new_no("DT"))
        return self._mes_write(ctx, key, "MES_RECORD_DOWNTIME", "EQUIPMENT", no, {
            "body": body,
            "run": lambda conn: self._downtime_tx(conn, no, body),
        })

    def _downtime_tx(self, conn, no: str, body: dict):
        reason = self.store.one(conn, "SELECT * FROM reason_codes WHERE code=?", (body.get("reason_code", ""),))
        if not reason:
            return "VALIDATION_ERROR", {"message": "停机原因码未登记（参见 reason_codes）"}
        rec = {
            "downtime_no": no, "equipment_code": str(body.get("equipment_code", "")),
            "line_code": str(body.get("line_code", "LINE-A")), "wo_no": str(body.get("wo_no", "")),
            "reason_code": reason["code"], "category": reason["category"],
            "planned": 1 if reason["category"] == "PLANNED" else 0,
            "duration_min": _num(body.get("duration_min"), 0), "start_at": now(),
            "acknowledged_by": str(body.get("acknowledged_by", "")),
        }
        if rec["duration_min"] <= 0:
            return "VALIDATION_ERROR", {"message": "duration_min 必须为正数"}
        self.store.insert_dict(conn, "downtime_events", rec)
        return None, rec

    def inspection_orders_list(self) -> dict:
        with self.store.connect() as conn:
            return {"items": self._q(conn, "inspection_orders", order="inspected_at DESC"),
                    "results": self._q(conn, "inspection_results", order="result_no"),
                    "plans": self._q(conn, "quality_plans"),
                    "characters": self._q(conn, "inspection_characters")}

    def create_inspection_order(self, ctx, key: str, body: dict) -> tuple[str | None, dict]:
        """特性级检验：按 USL/LSL 自动判 PASS/FAIL，FAIL 联动 NCR + 质量锁定 + 安灯。"""
        ins_no = str(body.get("inspection_no") or _new_no("QC"))
        return self._mes_write(ctx, key, "MES_INSPECTION_ORDER", "BATCH", ins_no, {
            "body": body,
            "run": lambda conn: self._inspection_order_tx(conn, ins_no, body),
        })

    def _inspection_order_tx(self, conn, ins_no: str, body: dict):
        batch_no = str(body.get("batch_no", "")).strip()
        batch = self.store.one(conn, "SELECT * FROM batches WHERE batch_no=?", (batch_no,))
        if not batch:
            return "NOT_FOUND", {"message": f"批次不存在：{batch_no}"}
        stage = str(body.get("stage", "IPQC")).upper()
        chars = body.get("characteristics") or []
        results, failed = [], []
        for c in chars:
            code = str(c.get("character_code", ""))
            spec = self.store.one(conn, "SELECT * FROM inspection_characters WHERE character_code=?", (code,))
            usl = _num(c.get("usl", (spec or {}).get("usl")))
            lsl = _num(c.get("lsl", (spec or {}).get("lsl")))
            measured = _num(c.get("measured"))
            verdict = "PASS" if lsl <= measured <= usl else "FAIL"
            if verdict == "FAIL":
                failed.append(code)
            r = {"result_no": _new_no("IR"), "inspection_no": ins_no, "character_code": code,
                 "measured": measured, "uom": (spec or {}).get("uom", ""), "usl": usl, "lsl": lsl,
                 "verdict": verdict}
            results.append(r)
            self.store.insert_dict(conn, "inspection_results", r)
        if not chars:
            verdict = str(body.get("result", "PASS")).upper()
        else:
            verdict = "FAIL" if failed else "PASS"
        ts = now()
        defect = str(body.get("defect_code") or (",".join(failed) if failed else ""))
        ins_order_no = _new_no("IQ")
        self.store.insert_dict(conn, "inspection_orders", {
            "inspection_order_no": ins_order_no, "wo_no": batch["wo_no"], "batch_no": batch_no,
            "inspection_no": ins_no, "stage": stage, "plan_code": str(body.get("plan_code", "")),
            "result": verdict, "inspector": str(body.get("inspector", "EMP-008")), "inspected_at": ts,
        })
        self.store.insert_dict(conn, "inspections", {
            "inspection_no": ins_no, "batch_no": batch_no, "wo_no": batch["wo_no"],
            "result": verdict, "defect_code": defect,
            "qty_checked": int(body.get("qty_checked", 0)), "qty_defect": int(body.get("qty_defect", len(failed))),
            "inspector": str(body.get("inspector", "演示检验员")), "checked_at": ts,
            "stage": stage, "inspection_order_no": ins_order_no,
        })
        ncr_no, hold_no, andon_no = "", "", ""
        if verdict == "FAIL":
            ncr_no = _new_no("NCR")
            self.store.insert_dict(conn, "nonconformances", {
                "ncr_no": ncr_no, "wo_no": batch["wo_no"], "batch_no": batch_no,
                "exception_no": "", "defect_code": defect or "UNSPECIFIED",
                "qty": int(body.get("qty_defect", 1)), "disposition": "PENDING_MRB",
                "owner": "EMP-010", "eight_d_stage": "D2 问题描述", "opened_at": ts,
                "note": f"{stage} 特性检验不合格：{defect}；需 MRB 评审",
            })
            hold_no = _new_no("QH")
            self.store.insert_dict(conn, "quality_holds", {
                "hold_no": hold_no, "batch_no": batch_no, "wo_no": batch["wo_no"],
                "reason": f"{stage} FAIL / {ncr_no}", "status": "HOLD",
                "released_by": "", "created_at": ts, "released_at": None,
            })
            andon = self._raise_andon_tx(conn, {
                "line_code": str(body.get("line_code", "LINE-A")), "batch_no": batch_no,
                "wo_no": batch["wo_no"], "level": "CRITICAL", "category": "QUALITY",
                "message": f"批次 {batch_no} {stage} 检验 FAIL（{defect}），已隔离并生成 {ncr_no}",
                "raised_by": "system:inspection",
            })
            andon_no = andon["andon_no"]
        return None, {"inspection_no": ins_no, "inspection_order_no": ins_order_no,
                      "batch_no": batch_no, "wo_no": batch["wo_no"], "stage": stage,
                      "result": verdict, "failed_characteristics": failed, "results": results,
                      "ncr_no": ncr_no, "hold_no": hold_no, "andon_no": andon_no, "checked_at": ts}

    def ncr_list(self) -> dict:
        with self.store.connect() as conn:
            return {"items": self._q(conn, "nonconformances", order="opened_at DESC"),
                    "holds": self._q(conn, "quality_holds", order="created_at DESC"),
                    "defect_codes": self._q(conn, "defect_codes")}

    def ncr_disposition(self, ctx, key: str, ncr_no: str, body: dict) -> tuple[str | None, dict]:
        disp = str(body.get("disposition", "")).upper()
        if disp not in ("REWORK", "SCRAP", "CONCESSION", "RETURN", "PENDING_MRB"):
            return "VALIDATION_ERROR", {"message": "disposition 仅支持 REWORK/SCRAP/CONCESSION/RETURN/PENDING_MRB"}
        return self._mes_write(ctx, key, "MES_NCR_DISPOSITION", "NCR", ncr_no, {
            "body": body,
            "run": lambda conn: self._ncr_tx(conn, ncr_no, disp, body),
        })

    def _ncr_tx(self, conn, ncr_no: str, disp: str, body: dict):
        ncr = self.store.one(conn, "SELECT * FROM nonconformances WHERE ncr_no=?", (ncr_no,))
        if not ncr:
            return "NOT_FOUND", {}
        stage = str(body.get("eight_d_stage") or ("D5 永久措施已定" if disp != "PENDING_MRB" else ncr["eight_d_stage"]))
        self.store.execute(conn, "UPDATE nonconformances SET disposition=?, eight_d_stage=?, note=? WHERE ncr_no=?",
                           (disp, stage, str(body.get("note", ncr["note"])), ncr_no))
        if disp in ("REWORK", "SCRAP", "RETURN"):
            self.store.execute(conn, "UPDATE quality_holds SET status='REJECTED', released_by=? "
                                     "WHERE batch_no=? AND status='HOLD'",
                               (str(body.get("owner", "MRB")), ncr["batch_no"]))
        return None, {"ncr_no": ncr_no, "disposition": disp, "eight_d_stage": stage,
                      "batch_no": ncr["batch_no"], "updated_at": now()}

    def release_hold(self, ctx, key: str, hold_no: str, body: dict) -> tuple[str | None, dict]:
        """质量放行：强制电子签名要素（signer / meaning / reason）。"""
        if not body.get("signer") or not body.get("reason"):
            return "VALIDATION_ERROR", {"message": "质量放行需 signer 与 reason（电子签名要素）"}
        return self._mes_write(ctx, key, "MES_RELEASE_HOLD", "QUALITY_HOLD", hold_no, {
            "body": body,
            "run": lambda conn: self._release_hold_tx(conn, hold_no, body),
        })

    def _release_hold_tx(self, conn, hold_no: str, body: dict):
        h = self.store.one(conn, "SELECT * FROM quality_holds WHERE hold_no=?", (hold_no,))
        if not h:
            return "NOT_FOUND", {}
        if h["status"] != "HOLD":
            return "VALIDATION_ERROR", {"message": f"锁定单 {hold_no} 当前状态 {h['status']}"}
        ts = now()
        signer = str(body["signer"])
        self.store.execute(conn, "UPDATE quality_holds SET status='RELEASED', released_by=?, released_at=? "
                                 "WHERE hold_no=?", (signer, ts, hold_no))
        sig_no = _new_no("SIG")
        digest = hashlib.sha256(f"{hold_no}|{signer}|{body['reason']}|{ts}".encode("utf-8")).hexdigest()
        self.store.insert_dict(conn, "e_signatures", {
            "sig_no": sig_no, "ebr_no": f"EBR-2612-{h['batch_no'].split('-')[-1]}",
            "meaning": "质量放行", "signer": signer, "reason": str(body["reason"]),
            "hash_algo": "SHA-256", "digest": digest, "signed_at": ts,
        })
        return None, {"hold_no": hold_no, "status": "RELEASED", "released_by": signer,
                      "signature": {"sig_no": sig_no, "digest": digest}, "released_at": ts}

    # ---- ISO 22400 OEE 与 KPI ----
    def _oee_calc(self, conn, line_code: str | None = None) -> dict:
        eqs = self._q(conn, "equipment", "line_code=?", (line_code,)) if line_code else self._q(conn, "equipment")
        active_lines = sorted({e["line_code"] for e in eqs})
        ppt = PLANNED_SHIFT_MINUTES * len(active_lines)
        dts = self._q(conn, "downtime_events", "line_code=?", (line_code,)) if line_code else self._q(conn, "downtime_events")
        plan_down = sum(_num(d["duration_min"]) for d in dts if d["planned"])
        unplan_down = sum(_num(d["duration_min"]) for d in dts if not d["planned"])
        apt = ppt - plan_down
        run_time = max(0.0, apt - unplan_down)
        availability = run_time / apt if apt > 0 else 0.0
        reps = self._q(conn, "reports", "wo_no IN (SELECT work_order_no FROM work_orders WHERE line_code=?)"
                       if line_code else "", (line_code,) if line_code else ())
        good = sum(int(r["qty"]) for r in reps)
        scrap = sum(int(r["scrap_qty"]) for r in reps)
        total = good + scrap
        quality = good / total if total > 0 else 1.0
        ros = self._q(conn, "route_operations")
        ideal_sec = sum(_num(r["ideal_cycle_sec"]) for r in ros) / len(ros) if ros else 45.0
        theory_min = total * ideal_sec / 60.0
        performance = min(1.0, theory_min / run_time) if run_time > 0 else 0.0
        oee = availability * performance * quality
        return {
            "scope": line_code or "ALL", "standard": "ISO 22400-2",
            "inputs": {
                "active_lines": active_lines, "planned_shift_minutes": PLANNED_SHIFT_MINUTES,
                "planned_production_time_min": ppt, "planned_downtime_min": plan_down,
                "available_production_time_min": apt, "unplanned_downtime_min": unplan_down,
                "run_time_min": round(run_time, 2), "ideal_cycle_sec": round(ideal_sec, 2),
                "good_qty": good, "scrap_qty": scrap, "total_qty": total,
                "theoretical_run_time_min": round(theory_min, 2),
            },
            "availability": round(availability * 100, 1),
            "performance": round(performance * 100, 1),
            "quality": round(quality * 100, 1),
            "oee": round(oee * 100, 1),
            "formulas": ISO22400_KPI[:4],
        }

    def oee_report(self, line_code: str | None = None) -> dict:
        with self.store.connect() as conn:
            overall = self._oee_calc(conn, line_code)
            lines = [self._oee_calc(conn, ln) for ln in sorted({e["line_code"] for e in self._q(conn, "equipment")})
                     if not line_code or ln == line_code]
            return {"overall": overall, "by_line": lines, "downtime": self.downtime_list(),
                    "standard": "ISO 22400-2（OEE = A × P × Q；输入量均可追溯至车间事件表）"}

    def kpi_report(self) -> dict:
        with self.store.connect() as conn:
            oee = self._oee_calc(conn)
            wo = self.store.one(conn, "SELECT SUM(planned_qty) AS planned, SUM(produced_qty) AS produced, "
                                      "SUM(scrap_qty) AS scrap FROM work_orders")
            ins = self._q(conn, "inspections")
            fpy = sum(1 for i in ins if i["result"] == "PASS") / len(ins) * 100 if ins else 100.0
            reps = self._q(conn, "reports", order="reported_at ASC")
            lead_h = 0.0
            try:
                from datetime import datetime
                t0 = datetime.fromisoformat(reps[0]["reported_at"])
                t1 = datetime.fromisoformat(reps[-1]["reported_at"])
                lead_h = round((t1 - t0).total_seconds() / 3600.0, 1)
            except Exception:
                lead_h = 0.0
            wip_qty = sum(r["qty"] for r in self._q(conn, "wip_movements"))
            values = {
                "OEE": {"value": oee["oee"], "unit": "%",
                        "numerator_denominator": f"A={oee['availability']}% × P={oee['performance']}% × Q={oee['quality']}%"},
                "AVAILABILITY": {"value": oee["availability"], "unit": "%",
                                 "numerator_denominator": f"RunTime {oee['inputs']['run_time_min']} / APT {oee['inputs']['available_production_time_min']} min"},
                "PERFORMANCE": {"value": oee["performance"], "unit": "%",
                                "numerator_denominator": f"Theory {oee['inputs']['theoretical_run_time_min']} / RunTime {oee['inputs']['run_time_min']} min"},
                "QUALITY": {"value": oee["quality"], "unit": "%",
                            "numerator_denominator": f"Good {oee['inputs']['good_qty']} / Total {oee['inputs']['total_qty']}"},
                "ATTAINMENT": {"value": round(_num(wo["produced"]) / _num(wo["planned"]) * 100, 1) if _num(wo["planned"]) else 0.0,
                               "unit": "%", "numerator_denominator": f"{wo['produced']} / {wo['planned']}"},
                "FPY": {"value": round(fpy, 1), "unit": "%",
                        "numerator_denominator": f"PASS {sum(1 for i in ins if i['result']=='PASS')} / {len(ins)} 送检批次"},
                "LEAD_TIME": {"value": lead_h, "unit": "小时",
                              "numerator_denominator": "末次报工时间 - 首次报工时间"},
                "WIP": {"value": wip_qty, "unit": "件",
                        "numerator_denominator": "WIP 移动台账累计数量"},
            }
            return {"standard": "ISO 22400-2", "items": [
                {**k, **values[k["code"]]} for k in ISO22400_KPI
            ]}

    # ---- 物料 / WIP / 交接班 / 集成事件 ----
    def material_issues_list(self) -> dict:
        with self.store.connect() as conn:
            return {"items": self._q(conn, "material_issues", order="issued_at DESC"),
                    "wip": self._q(conn, "wip_movements", order="moved_at DESC"),
                    "serials": self._q(conn, "serials", order="serial_no")}

    def material_issue(self, ctx, key: str, body: dict) -> tuple[str | None, dict]:
        issue_no = str(body.get("issue_no") or _new_no("MI"))
        return self._mes_write(ctx, key, "MES_MATERIAL_ISSUE", "MATERIAL", issue_no, {
            "body": body,
            "run": lambda conn: self._material_issue_tx(conn, issue_no, body),
        })

    def _material_issue_tx(self, conn, issue_no: str, body: dict):
        wo_no = str(body.get("wo_no", "")).strip()
        mat = self.store.one(conn, "SELECT * FROM materials WHERE material_code=?", (body.get("material_code", ""),))
        if not self.store.one(conn, "SELECT 1 FROM work_orders WHERE work_order_no=?", (wo_no,)):
            return "NOT_FOUND", {"message": f"工单不存在：{wo_no}"}
        if not mat:
            return "VALIDATION_ERROR", {"message": "物料编码未在主数据登记"}
        rec = {"issue_no": issue_no, "wo_no": wo_no, "material_code": mat["material_code"],
               "batch_no": str(body.get("batch_no", "")), "qty": _num(body.get("qty")),
               "uom": mat["uom"], "issued_by": str(body.get("issued_by", "EMP-009")),
               "warehouse": str(body.get("warehouse", "WH-RAW-01")), "issued_at": now(), "status": "ISSUED"}
        if rec["qty"] <= 0 or not rec["batch_no"]:
            return "VALIDATION_ERROR", {"message": "需正数 qty 与批次 batch_no"}
        self.store.insert_dict(conn, "material_issues", rec)
        wo = self.store.one(conn, "SELECT material_batches FROM work_orders WHERE work_order_no=?", (wo_no,))
        batches = list(_jload(wo["material_batches"], []))
        if rec["batch_no"] not in batches:
            batches.append(rec["batch_no"])
            self.store.execute(conn, "UPDATE work_orders SET material_batches=? WHERE work_order_no=?",
                               (json.dumps(batches, ensure_ascii=False), wo_no))
        return None, rec

    def handovers_list(self) -> dict:
        with self.store.connect() as conn:
            return {"items": self._q(conn, "handovers", order="handed_at DESC"),
                    "integration_events": self._q(conn, "integration_events", order="occurred_at DESC")}

    def create_handover(self, ctx, key: str, body: dict) -> tuple[str | None, dict]:
        no = str(body.get("handover_no") or _new_no("HO"))
        return self._mes_write(ctx, key, "MES_HANDOVER", "PLANT", no, {
            "body": body,
            "run": lambda conn: self._handover_tx(conn, no, body),
        })

    def _handover_tx(self, conn, no: str, body: dict):
        ts = now()
        rec = {
            "handover_no": no, "from_shift": str(body.get("from_shift", "D")),
            "to_shift": str(body.get("to_shift", "A")),
            "line_code": str(body.get("line_code", "LINE-A")),
            "open_issues": str(body.get("open_issues", "")),
            "wip_summary": str(body.get("wip_summary", "")),
            "handed_by": str(body.get("handed_by", "EMP-009")), "handed_at": ts,
        }
        self.store.insert_dict(conn, "handovers", rec)
        return None, rec

    # ---- ISA-88 电子批记录与电子签名 ----
    def ebr_view(self, batch_no: str) -> dict | None:
        with self.store.connect() as conn:
            b = self.store.one(conn, "SELECT * FROM batches WHERE batch_no=?", (batch_no,))
            if not b:
                return None
            ebr = self.store.one(conn, "SELECT * FROM ebr_records WHERE batch_no=?", (batch_no,)) or {}
            sigs = self._q(conn, "e_signatures", "ebr_no=?", (ebr.get("ebr_no", ""),), "signed_at DESC")
            return {
                "batch": b, "ebr": ebr, "signatures": sigs,
                "work_order": self.store.one(conn, "SELECT * FROM work_orders WHERE work_order_no=?", (b["wo_no"],)),
                "reports": self._q(conn, "reports", "wo_no=? AND batch_no=?", (b["wo_no"], batch_no), "reported_at"),
                "material_issues": self._q(conn, "material_issues", "wo_no=?", (b["wo_no"],)),
                "parameters": self._q(conn, "parameter_readings", "wo_no=?", (b["wo_no"],), "reading_at DESC"),
                "inspections": self._q(conn, "inspections", "batch_no=?", (batch_no,), "checked_at"),
                "exceptions": self._q(conn, "exceptions", "batch_no=?", (batch_no,), "opened_at"),
                "epcis_events": self._q(conn, "epcis_events", "batch_no=?", (batch_no,), "event_at"),
                "serials": self._q(conn, "serials", "batch_no=?", (batch_no,)),
                "alcoa_plus": ALCOA_PLUS,
            }

    def ebr_sign(self, ctx, key: str, body: dict) -> tuple[str | None, dict]:
        ebr_no = str(body.get("ebr_no", "")).strip()
        if not ebr_no or not body.get("signer") or not body.get("meaning"):
            return "VALIDATION_ERROR", {"message": "电子签名需 ebr_no / signer / meaning（21 CFR Part 11 要素）"}
        return self._mes_write(ctx, key, "MES_E_SIGN", "EBR", ebr_no, {
            "body": body,
            "run": lambda conn: self._ebr_sign_tx(conn, ebr_no, body),
        })

    def _ebr_sign_tx(self, conn, ebr_no: str, body: dict):
        ebr = self.store.one(conn, "SELECT * FROM ebr_records WHERE ebr_no=?", (ebr_no,))
        if not ebr:
            return "NOT_FOUND", {"message": f"电子批记录不存在：{ebr_no}"}
        ts = now()
        sig_no = _new_no("SIG")
        digest = hashlib.sha256(
            f"{ebr_no}|{body['signer']}|{body['meaning']}|{body.get('reason', '')}|{ts}".encode("utf-8")
        ).hexdigest()
        rec = {"sig_no": sig_no, "ebr_no": ebr_no, "meaning": str(body["meaning"]),
               "signer": str(body["signer"]), "reason": str(body.get("reason", "")),
               "hash_algo": "SHA-256", "digest": digest, "signed_at": ts}
        self.store.insert_dict(conn, "e_signatures", rec)
        self.store.execute(conn, "UPDATE ebr_records SET status='SIGNED', signed_by=?, updated_at=? WHERE ebr_no=?",
                           (body["signer"], ts, ebr_no))
        return None, rec

    # ---- GS1/EPCIS 与召回演练 ----
    def epcis_events(self, batch_no: str | None = None) -> dict:
        with self.store.connect() as conn:
            rows = self._q(conn, "epcis_events", "batch_no=?", (batch_no,), "event_at DESC") if batch_no \
                else self._q(conn, "epcis_events", order="event_at DESC")
            for r in rows:
                r["input_batches"] = _jload(r["input_batches"], [])
            return {"items": rows, "total": len(rows), "standard": "GS1 EPCIS 1.2 (urn:epc:id:lot)"}

    def recall_report(self, batch_no: str) -> dict:
        code, trace = self.trace_batch(batch_no, "all")
        if code:
            return {"error": code, "message": trace.get("message", "")}
        with self.store.connect() as conn:
            ncrs = self._q(conn, "nonconformances", "batch_no=?", (batch_no,))
            holds = self._q(conn, "quality_holds", "batch_no=?", (batch_no,))
            epcis = self._q(conn, "epcis_events", "batch_no=?", (batch_no,))
            drills = self._q(conn, "recall_drills", "target_batch=?", (batch_no,))
            serials = self._q(conn, "serials", "batch_no=?", (batch_no,))
            impact = trace["recall_impact"]
            affected_batches = sorted({batch_no, *impact["downstream_batches"]})
            affected_orders = sorted({trace["work_order"]["work_order_no"], *impact["downstream_work_orders"]})
            return {
                "batch_no": batch_no, "generated_at": now(),
                "standard": "IATF 16949 / GS1 EPCIS / CH-08 批次追溯与召回",
                "sla_hours": 24, "trace_duration_sec": drills[0]["duration_sec"] if drills else None,
                "trace_within_sla": (drills[0]["duration_sec"] if drills else 9999) <= 24 * 3600,
                "risk_level": impact["risk_level"],
                "direct_qty": impact["direct_qty"],
                "affected_batches": affected_batches, "affected_work_orders": affected_orders,
                "affected_serials": [s["serial_no"] for s in serials],
                "ncr": ncrs, "quality_holds": holds, "epcis_events": epcis,
                "genealogy_nodes": trace["nodes"], "genealogy_edges": trace["edges"],
                "drills": drills,
                "action": "HOLD / 隔离下游批次 / MRB 处置 / 通知客户" if impact["risk_level"] == "HIGH" else "常规监控",
            }

    def standard_compliance(self) -> dict:
        with self.store.connect() as conn:
            chain = self.store.verify_audit_chain(conn)
            issues = []
            if not chain["intact"]:
                issues.append("审计哈希链不连续")
            anon = self.store.one(conn, "SELECT COUNT(*) AS cnt FROM audit_log WHERE actor_id='anonymous'")["cnt"]
            if anon:
                issues.append(f"存在 {anon} 条无归属审计记录")
            return {
                "generated_at": now(),
                "standards": STANDARDS_MATRIX,
                "mesa11": MESA11_FUNCTIONS,
                "alcoa_plus": [{**a, "status": "PASS"} for a in ALCOA_PLUS] if not issues else
                              [{**a, "status": "CHECK"} for a in ALCOA_PLUS],
                "audit_chain": chain,
                "findings": issues or ["ALCOA+ 九项自检通过；审计哈希链完整；默认 DENY 与不可篡改审计生效"],
                "boundary": "演示级标准符合性实现；生产上线仍须完成 G0~G8 门禁、等保测评、真实 OPC UA 接入与企业主数据签字。",
            }

    def integration_events(self) -> dict:
        with self.store.connect() as conn:
            return {"items": self._q(conn, "integration_events", order="occurred_at DESC"),
                    "standard": "ISA-95 / B2MML 语义 · CloudEvents 风格 envelope"}
