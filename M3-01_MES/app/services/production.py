"""生产执行领域：工单状态机、派工、eSOP、FAI/参数/顺序/锁定防错与工位报工。"""
from __future__ import annotations

import json
from typing import Any

from app.errors import MesError, raise_if
from app.services.common import audit, doc_no, many, must, one, utcnow, version_lock

TRANSITIONS = {
    "CREATED": {"RELEASED", "CANCELLED"},
    "RELEASED": {"IN_PROGRESS", "CANCELLED"},
    "IN_PROGRESS": {"COMPLETED", "CANCELLED"},
    "COMPLETED": {"CLOSED"},
    "CLOSED": set(),
    "CANCELLED": set(),
}


def list_work_orders(db, *, status: str | None = None, page: int = 1,
                     page_size: int = 50) -> dict[str, Any]:
    with db.read() as (_, cur):
        where = "WHERE status=%s" if status else ""
        params: list[Any] = [status] if status else []
        total = one(cur, f"SELECT count(*) AS n FROM work_orders {where}", params)["n"]
        rows = many(cur, f"""
            SELECT * FROM v_work_order_progress {where}
            ORDER BY updated_at DESC LIMIT %s OFFSET %s
        """, params + [page_size, (page - 1) * page_size])
        return {"items": rows, "total": total, "page": page, "page_size": page_size}


def work_order_detail(db, wo_no: str) -> dict[str, Any]:
    with db.read() as (_, cur):
        wo = must(cur, "SELECT * FROM work_orders WHERE wo_no=%s", (wo_no,))
        return {
            "work_order": wo,
            "dispatch_orders": many(cur, "SELECT * FROM dispatch_orders WHERE wo_no=%s ORDER BY created_at", (wo_no,)),
            "station_reports": many(cur, "SELECT * FROM station_reports WHERE wo_no=%s ORDER BY reported_at", (wo_no,)),
            "quality_holds": many(cur, "SELECT * FROM quality_holds WHERE wo_no=%s ORDER BY created_at", (wo_no,)),
            "nonconformances": many(cur, "SELECT * FROM nonconformances WHERE wo_no=%s ORDER BY opened_at", (wo_no,)),
            "inspection_orders": many(cur, "SELECT * FROM inspection_orders WHERE wo_no=%s ORDER BY recorded_at", (wo_no,)),
        }


def create_work_order(db, body: dict, *, actor: str, trace_id: str,
                      key: str, fp: str, contract_id: str) -> dict[str, Any]:
    from app.services.common import write_tx

    def run(cur):
        material = must(cur, "SELECT * FROM materials WHERE material_code=%s", (body["material_code"],))
        route = must(cur, "SELECT * FROM routes WHERE material_code=%s ORDER BY version_no DESC LIMIT 1",
                     (body["material_code"],))
        raise_if(route["route_code"] != body.get("route_code", route["route_code"]),
                 "VALIDATION_ERROR", "工艺路线与物料不匹配")
        qty = float(body["planned_qty"])
        raise_if(qty <= 0, "VALIDATION_ERROR", "计划数量必须 > 0")
        wo_no = doc_no(cur, "WO", 4)
        cur.execute("""
            INSERT INTO work_orders(wo_no, erp_order_no, material_code, route_code, line_code,
                                    planned_qty, priority, due_at, version)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,1)
        """, (wo_no, body.get("erp_order_no"), material["material_code"], route["route_code"],
              body.get("line_code"), qty, int(body.get("priority", 5)), body.get("due_at")))
        audit(cur, actor=actor, action="CREATE_WORK_ORDER", target_type="WORK_ORDER",
              target_id=wo_no, trace_id=trace_id, detail={"planned_qty": qty})
        return one(cur, "SELECT * FROM work_orders WHERE wo_no=%s", (wo_no,))

    return write_tx(db, key=key, fp=fp, trace_id=trace_id, actor=actor,
                    contract_id=contract_id, fn=run)


def transition_work_order(db, wo_no: str, body: dict, *, actor: str, trace_id: str,
                          key: str, fp: str, contract_id: str) -> dict[str, Any]:
    from app.services.common import write_tx
    from app.services.materials import kit_check

    def run(cur):
        row = version_lock(cur, "work_orders", "wo_no", wo_no, body["version"])
        to_status = body["to_status"]
        raise_if(to_status not in TRANSITIONS.get(row["status"], set()), "STATE_TRANSITION_INVALID",
                 {"from": row["status"], "to": to_status})
        if to_status == "RELEASED":
            kit = kit_check(cur, wo_no)
            raise_if(not kit["ready"], "BOM_SHORTAGE", kit)
        cur.execute("""
            UPDATE work_orders SET status=%s, released_qty=CASE WHEN %s='RELEASED' THEN planned_qty ELSE released_qty END,
                   version=version+1 WHERE wo_no=%s
        """, (to_status, to_status, wo_no))
        audit(cur, actor=actor, action="TRANSITION_WORK_ORDER", target_type="WORK_ORDER",
              target_id=wo_no, trace_id=trace_id, detail={"from": row["status"], "to": to_status})
        return one(cur, "SELECT * FROM work_orders WHERE wo_no=%s", (wo_no,))

    return write_tx(db, key=key, fp=fp, trace_id=trace_id, actor=actor,
                    contract_id=contract_id, fn=run)


def list_dispatch(db, *, wo_no: str | None = None) -> list[dict[str, Any]]:
    with db.read() as (_, cur):
        if wo_no:
            return many(cur, "SELECT * FROM dispatch_orders WHERE wo_no=%s ORDER BY created_at", (wo_no,))
        return many(cur, "SELECT * FROM dispatch_orders ORDER BY created_at DESC")


def create_dispatch(db, body: dict, *, actor: str, trace_id: str,
                    key: str, fp: str, contract_id: str) -> dict[str, Any]:
    from app.services.common import write_tx

    def run(cur):
        wo = must(cur, "SELECT * FROM work_orders WHERE wo_no=%s FOR UPDATE", (body["wo_no"],))
        raise_if(wo["status"] in ("CLOSED", "CANCELLED"), "STATE_TRANSITION_INVALID",
                 {"wo_status": wo["status"]})
        op = must(cur, """
            SELECT ro.* FROM route_operations ro WHERE ro.route_code=%s AND ro.operation_no=%s
        """, (wo["route_code"], body["operation_no"]))
        # 严格工序顺序：前序必须已完工
        prev = one(cur, """
            SELECT operation_no, status FROM dispatch_orders
            WHERE wo_no=%s AND operation_no<>%s
              AND operation_no IN (SELECT operation_no FROM route_operations
                                   WHERE route_code=%s AND sequence < %s)
            ORDER BY created_at
        """, (wo["wo_no"], op["operation_no"], wo["route_code"], op["sequence"]))
        if prev and prev["status"] != "COMPLETED":
            raise MesError("OPERATION_SEQUENCE_VIOLATION", {"previous": prev})
        dispatch_no = doc_no(cur, "DO", 4)
        qty = float(body.get("planned_qty") or wo["planned_qty"])
        fai_status = "PENDING" if op["fai_required"] else "NOT_REQUIRED"
        cur.execute("""
            INSERT INTO dispatch_orders(dispatch_no, wo_no, route_code, operation_no, wc_code,
                                        equipment_code, person_code, shift_code, planned_qty,
                                        fai_status, version)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1)
        """, (dispatch_no, wo["wo_no"], wo["route_code"], op["operation_no"],
              body.get("wc_code") or op["wc_code"], body.get("equipment_code") or op["equipment_code"],
              body.get("person_code"), body.get("shift_code"), qty, fai_status))
        audit(cur, actor=actor, action="CREATE_DISPATCH", target_type="DISPATCH_ORDER",
              target_id=dispatch_no, trace_id=trace_id, detail={"wo_no": wo["wo_no"],
                                                                "operation_no": op["operation_no"]})
        return one(cur, "SELECT * FROM dispatch_orders WHERE dispatch_no=%s", (dispatch_no,))

    return write_tx(db, key=key, fp=fp, trace_id=trace_id, actor=actor,
                    contract_id=contract_id, fn=run)


def station_view(db, dispatch_no: str) -> dict[str, Any]:
    with db.read() as (_, cur):
        d = must(cur, "SELECT * FROM dispatch_orders WHERE dispatch_no=%s", (dispatch_no,))
        wo = must(cur, "SELECT * FROM work_orders WHERE wo_no=%s", (d["wo_no"],))
        sop = many(cur, """
            SELECT * FROM sop_steps WHERE route_code=%s AND operation_no=%s ORDER BY step_no
        """, (d["route_code"], d["operation_no"]))
        specs = many(cur, """
            SELECT * FROM parameter_specs WHERE operation_no=%s
              AND (%s IS NULL OR equipment_code=%s)
        """, (d["operation_no"], d["equipment_code"], d["equipment_code"]))
        readings = many(cur, """
            SELECT * FROM parameter_readings WHERE dispatch_no=%s ORDER BY recorded_at DESC LIMIT 20
        """, (dispatch_no,))
        fai = many(cur, "SELECT * FROM fai_records WHERE dispatch_no=%s ORDER BY recorded_at DESC", (dispatch_no,))
        # 前道状态检查（按工序 sequence 精确判断）
        cur.execute("""
            SELECT d.operation_no, d.status FROM dispatch_orders d
            JOIN route_operations ro ON ro.route_code=d.route_code AND ro.operation_no=d.operation_no
            WHERE d.wo_no=%s AND ro.sequence < (
                SELECT sequence FROM route_operations WHERE route_code=%s AND operation_no=%s
            )
        """, (d["wo_no"], d["route_code"], d["operation_no"]))
        predecessors = cur.fetchall()
        holds = many(cur, """
            SELECT * FROM quality_holds WHERE wo_no=%s AND status='ACTIVE'
        """, (d["wo_no"],))
        from app.services.materials import kit_check
        kit_ok = kit_check(cur, d["wo_no"])["ready"]
        violation = any(bool(r["spec_violation"]) for r in readings[:1])
        gates = {
            "fai_ok": d["fai_status"] in ("PASS", "NOT_REQUIRED"),
            "sequence_ok": all(r["status"] == "COMPLETED" for r in predecessors),
            "parameter_ok": not violation,
            "hold_ok": not holds,
            "kit_ok": kit_ok,
        }
        return {"dispatch": d, "work_order": wo, "sop_steps": sop, "parameter_specs": specs,
                "recent_readings": readings, "fai_records": fai, "predecessors": predecessors,
                "active_holds": holds, "gates": gates, "ready": all(gates.values())}


def record_fai(db, body: dict, *, actor: str, trace_id: str,
               key: str, fp: str, contract_id: str) -> dict[str, Any]:
    from app.services.common import write_tx

    def run(cur):
        d = must(cur, "SELECT * FROM dispatch_orders WHERE dispatch_no=%s FOR UPDATE", (body["dispatch_no"],))
        fai_no = doc_no(cur, "FAI", 4)
        result = body["result"]
        raise_if(result not in ("PASS", "FAIL"), "VALIDATION_ERROR", "FAI 结果必须为 PASS/FAIL")
        cur.execute("""
            INSERT INTO fai_records(fai_no, dispatch_no, wo_no, result, inspector, measured, remarks)
            VALUES (%s,%s,%s,%s,%s,%s::jsonb,%s)
        """, (fai_no, d["dispatch_no"], d["wo_no"], result, body["inspector"],
              json.dumps(body.get("measured") or {}, ensure_ascii=False), body.get("remarks")))
        cur.execute("UPDATE dispatch_orders SET fai_status=%s, version=version+1 WHERE dispatch_no=%s",
                    (result, d["dispatch_no"]))
        alert_no = None
        if result == "FAIL":
            alert_no = doc_no(cur, "AND", 4)
            cur.execute("""
                INSERT INTO andon_events(andon_no, level, category, line_code, equipment_code, wo_no,
                                         batch_no, message, status, sla_min, raised_by)
                VALUES (%s,'CRITICAL','QUALITY','LINE-A',%s,%s,NULL,%s,'OPEN',5,%s)
            """, (alert_no, d["equipment_code"], d["wo_no"], f"FAI 首件检验失败：{fai_no}", actor))
        audit(cur, actor=actor, action="FAI_RECORD", target_type="FAI_RECORD", target_id=fai_no,
              trace_id=trace_id, detail={"dispatch_no": d["dispatch_no"], "result": result,
                                         "andon_no": alert_no})
        return {"fai_no": fai_no, "result": result, "dispatch_no": d["dispatch_no"],
                "andon_no": alert_no}

    return write_tx(db, key=key, fp=fp, trace_id=trace_id, actor=actor,
                    contract_id=contract_id, fn=run)


def record_parameter(db, body: dict, *, actor: str, trace_id: str,
                     key: str, fp: str, contract_id: str) -> dict[str, Any]:
    from app.services.common import write_tx

    def run(cur):
        d = must(cur, "SELECT * FROM dispatch_orders WHERE dispatch_no=%s", (body["dispatch_no"],))
        op_no = body.get("operation_no") or d["operation_no"]
        raise_if(op_no != d["operation_no"], "VALIDATION_ERROR",
                 {"dispatch_operation": d["operation_no"], "provided": op_no})
        eq = body.get("equipment_code") or d["equipment_code"]
        spec = one(cur, """
            SELECT * FROM parameter_specs WHERE equipment_code=%s AND operation_no=%s AND parameter_code=%s
        """, (eq, op_no, body["parameter_code"]))
        value = float(body["value"])
        violation = False
        if spec:
            violation = (spec["usl"] is not None and value > float(spec["usl"])) or \
                        (spec["lsl"] is not None and value < float(spec["lsl"]))
        reading_no = doc_no(cur, "PR", 4)
        cur.execute("""
            INSERT INTO parameter_readings(reading_no, dispatch_no, equipment_code, operation_no,
                                           parameter_code, value, uom, spec_violation, source)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (reading_no, d["dispatch_no"], eq, d["operation_no"], body["parameter_code"],
              value, body.get("uom") or (spec["uom"] if spec else "EA"), violation,
              body.get("source", "OPC_UA")))
        alert_no = None
        if violation:
            alert_no = doc_no(cur, "AND", 4)
            cur.execute("""
                INSERT INTO andon_events(andon_no, level, category, line_code, equipment_code, wo_no,
                                         batch_no, message, status, sla_min, raised_by)
                VALUES (%s,'CRITICAL','PROCESS','LINE-A',%s,%s,NULL,%s,'OPEN',5,%s)
            """, (alert_no, eq, d["wo_no"], f"参数 {body['parameter_code']}={value} 越限，自动阻断报工", actor))
        audit(cur, actor=actor, action="RECORD_PARAMETER", target_type="PARAMETER_READING",
              target_id=reading_no, trace_id=trace_id,
              detail={"value": value, "violation": violation, "andon_no": alert_no})
        return {"reading_no": reading_no, "spec_violation": violation, "andon_no": alert_no}

    return write_tx(db, key=key, fp=fp, trace_id=trace_id, actor=actor,
                    contract_id=contract_id, fn=run)


def station_report(db, body: dict, *, actor: str, trace_id: str,
                   key: str, fp: str, contract_id: str) -> dict[str, Any]:
    from app.services.common import write_tx
    from app.services.materials import kit_check

    def run(cur):
        d = must(cur, "SELECT * FROM dispatch_orders WHERE dispatch_no=%s FOR UPDATE", (body["dispatch_no"],))
        wo = must(cur, "SELECT * FROM work_orders WHERE wo_no=%s FOR UPDATE", (d["wo_no"],))
        raise_if(d["status"] in ("CLOSED", "CANCELLED"), "STATE_TRANSITION_INVALID",
                 {"dispatch_status": d["status"]})
        # 1) FAI 防错
        raise_if(d["fai_status"] in ("PENDING", "FAIL"), "FAI_REQUIRED",
                 {"dispatch_no": d["dispatch_no"], "fai_status": d["fai_status"]})
        # 2) 工序顺序防错
        cur.execute("""
            SELECT d.operation_no, d.status FROM dispatch_orders d
            JOIN route_operations ro ON ro.route_code=d.route_code AND ro.operation_no=d.operation_no
            WHERE d.wo_no=%s AND ro.sequence < (
                SELECT sequence FROM route_operations WHERE route_code=%s AND operation_no=%s
            ) AND d.status <> 'COMPLETED'
        """, (d["wo_no"], d["route_code"], d["operation_no"]))
        unfinished = cur.fetchall()
        raise_if(bool(unfinished), "OPERATION_SEQUENCE_VIOLATION", {"unfinished": unfinished})
        # 3) 参数越限防错
        latest = one(cur, "SELECT * FROM parameter_readings WHERE dispatch_no=%s ORDER BY recorded_at DESC LIMIT 1",
                     (d["dispatch_no"],))
        if latest and latest["spec_violation"]:
            raise MesError("PARAMETER_OUT_OF_RANGE", {"reading_no": latest["reading_no"]})
        # 4) 质量锁定防错
        hold = one(cur, "SELECT * FROM quality_holds WHERE wo_no=%s AND status='ACTIVE' LIMIT 1", (wo["wo_no"],))
        if hold:
            raise MesError("QUALITY_HOLD_ACTIVE", {"hold_no": hold["hold_no"]})
        # 5) BOM 齐套防错
        kit = kit_check(cur, wo["wo_no"])
        raise_if(not kit["ready"], "BOM_SHORTAGE", kit)

        good = float(body["qty_good"])
        scrap = float(body.get("qty_scrap", 0))
        raise_if(good < 0 or scrap < 0 or (good + scrap) <= 0, "VALIDATION_ERROR", "报工数量必须为正")
        remaining = float(d["planned_qty"]) - float(d["reported_qty"])
        raise_if(good + scrap > remaining + 1e-9, "CONFLICT",
                 {"remaining": remaining, "attempted": good + scrap})

        # 6) 生成批次、WIP、EPCIS、EBR 与单件序列号（单事务原子联动）
        report_no = doc_no(cur, "SR", 4)
        batch_no = body.get("batch_no") or doc_no(cur, "FG", 4)
        wip_no = doc_no(cur, "WIP", 4)
        epcis_no = doc_no(cur, "EV", 4)
        cur.execute("""
            INSERT INTO station_reports(report_no, dispatch_no, wo_no, operation_no, batch_no,
                                        qty_good, qty_scrap, operator_code, defect_code, wip_no, epcis_event_no)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (report_no, d["dispatch_no"], wo["wo_no"], d["operation_no"], batch_no,
              good, scrap, body.get("operator_code") or d["person_code"],
              body.get("defect_code"), wip_no, epcis_no))
        cur.execute("""
            INSERT INTO wip_movements(wip_no, wo_no, batch_no, from_loc, to_loc, qty, uom, operator_code)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """, (wip_no, wo["wo_no"], batch_no, "WC-CNC", "WIP-STOCK", good + scrap,
              "pcs", body.get("operator_code") or d["person_code"]))
        cur.execute("""
            INSERT INTO epcis_events(event_no, event_type, epc, biz_step, location, batch_no,
                                     input_batches, output_batch, wo_no, quantity)
            VALUES (%s,'TRANSFORMATION',%s,'producing','WC-CNC',%s,%s::jsonb,%s,%s,%s)
        """, (epcis_no, f"urn:epc:id:lot:0614141.123456.{batch_no}", batch_no,
              json.dumps(kit["input_lots"], ensure_ascii=False), batch_no, wo["wo_no"], good))
        cur.execute("""
            INSERT INTO ebr_entries(ebr_no, entry_type, title, payload, source, actor)
            SELECT ebr_no, 'PRODUCTION', %s, %s::jsonb, 'MES', %s
            FROM ebr_records WHERE wo_no=%s
        """, (f"工位报工 {report_no}",
              json.dumps({"report_no": report_no, "batch_no": batch_no, "qty_good": good,
                          "qty_scrap": scrap}, ensure_ascii=False),
              actor, wo["wo_no"]))
        if body.get("generate_serials") and good > 0:
            for i in range(1, min(int(good), 100) + 1):
                cur.execute("""
                    INSERT INTO serials(serial_no, batch_no, wo_no, material_code, status)
                    VALUES (%s,%s,%s,%s,'COMMISSIONED') ON CONFLICT DO NOTHING
                """, (f"SN-{batch_no}-{i:04d}", batch_no, wo["wo_no"], wo["material_code"]))

        new_dispatch_qty = float(d["reported_qty"]) + good + scrap
        new_dispatch_status = "COMPLETED" if new_dispatch_qty >= float(d["planned_qty"]) - 1e-9 else "IN_PROGRESS"
        cur.execute("""
            UPDATE dispatch_orders SET reported_qty=%s, status=%s, version=version+1 WHERE dispatch_no=%s
        """, (new_dispatch_qty, new_dispatch_status, d["dispatch_no"]))
        new_wo_status = "IN_PROGRESS" if wo["status"] == "RELEASED" else wo["status"]
        cur.execute("""
            UPDATE work_orders SET completed_qty=completed_qty+%s, scrap_qty=scrap_qty+%s,
                   status=%s, version=version+1 WHERE wo_no=%s
        """, (good, scrap, new_wo_status, wo["wo_no"]))
        audit(cur, actor=actor, action="STATION_REPORT", target_type="STATION_REPORT",
              target_id=report_no, trace_id=trace_id,
              detail={"batch_no": batch_no, "qty_good": good, "qty_scrap": scrap,
                      "wip_no": wip_no, "epcis_event_no": epcis_no})
        return {"report_no": report_no, "batch_no": batch_no, "wip_no": wip_no,
                "epcis_event_no": epcis_no, "dispatch_status": new_dispatch_status,
                "qty_good": good, "qty_scrap": scrap}

    return write_tx(db, key=key, fp=fp, trace_id=trace_id, actor=actor,
                    contract_id=contract_id, fn=run)


def list_andon(db, *, status: str | None = None) -> list[dict[str, Any]]:
    with db.read() as (_, cur):
        if status:
            return many(cur, "SELECT * FROM v_andon_open WHERE status=%s ORDER BY raised_at DESC", (status,))
        return many(cur, "SELECT * FROM v_andon_open ORDER BY raised_at DESC")


def raise_andon(db, body: dict, *, actor: str, trace_id: str,
                key: str, fp: str, contract_id: str) -> dict[str, Any]:
    from app.services.common import write_tx

    def run(cur):
        andon_no = doc_no(cur, "AND", 4)
        sla = {"INFO": 30, "WARNING": 15, "CRITICAL": 5}[body["level"]]
        cur.execute("""
            INSERT INTO andon_events(andon_no, level, category, line_code, equipment_code, wo_no,
                                     batch_no, message, status, sla_min, raised_by)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'OPEN',%s,%s)
        """, (andon_no, body["level"], body["category"], body["line_code"],
              body.get("equipment_code"), body.get("wo_no"), body.get("batch_no"),
              body["message"], sla, actor))
        audit(cur, actor=actor, action="RAISE_ANDON", target_type="ANDON", target_id=andon_no,
              trace_id=trace_id, detail={"level": body["level"], "category": body["category"]})
        return one(cur, "SELECT * FROM andon_events WHERE andon_no=%s", (andon_no,))

    return write_tx(db, key=key, fp=fp, trace_id=trace_id, actor=actor,
                    contract_id=contract_id, fn=run)


def andon_action(db, andon_no: str, body: dict, *, actor: str, trace_id: str,
                 key: str, fp: str, contract_id: str) -> dict[str, Any]:
    from app.services.common import write_tx

    def run(cur):
        row = must(cur, "SELECT * FROM andon_events WHERE andon_no=%s FOR UPDATE", (andon_no,))
        action = body["action"]
        if action == "ack":
            raise_if(row["status"] != "OPEN", "STATE_TRANSITION_INVALID", {"status": row["status"]})
            cur.execute("UPDATE andon_events SET status='ACKNOWLEDGED', ack_by=%s, ack_at=now() WHERE andon_no=%s",
                        (actor, andon_no))
        elif action == "close":
            raise_if(row["status"] == "CLOSED", "STATE_TRANSITION_INVALID", {"status": row["status"]})
            cur.execute("""UPDATE andon_events SET status='CLOSED', closed_by=%s, closed_at=now(),
                           ack_by=COALESCE(ack_by,%s), ack_at=COALESCE(ack_at,now()) WHERE andon_no=%s""",
                        (actor, actor, andon_no))
        else:
            raise MesError("VALIDATION_ERROR", "action 必须为 ack 或 close")
        audit(cur, actor=actor, action="ANDON_ACTION", target_type="ANDON", target_id=andon_no,
              trace_id=trace_id, detail={"action": action})
        return one(cur, "SELECT * FROM andon_events WHERE andon_no=%s", (andon_no,))

    return write_tx(db, key=key, fp=fp, trace_id=trace_id, actor=actor,
                    contract_id=contract_id, fn=run)


def list_downtime(db) -> list[dict[str, Any]]:
    with db.read() as (_, cur):
        return many(cur, "SELECT * FROM downtime_events ORDER BY start_at DESC")


def record_downtime(db, body: dict, *, actor: str, trace_id: str,
                    key: str, fp: str, contract_id: str) -> dict[str, Any]:
    from app.services.common import write_tx

    def run(cur):
        dt_no = doc_no(cur, "DT", 4)
        cur.execute("""
            INSERT INTO downtime_events(downtime_no, equipment_code, line_code, wo_no,
                                        reason_code, category, start_at, end_at, duration_min, note)
            VALUES (%s,%s,%s,%s,%s,%s,COALESCE(%s,now()),%s,%s,%s)
        """, (dt_no, body["equipment_code"], body["line_code"], body.get("wo_no"),
              body["reason_code"], body.get("category", "UNPLANNED"), body.get("start_at"),
              body.get("end_at"), float(body["duration_min"]), body.get("note")))
        audit(cur, actor=actor, action="RECORD_DOWNTIME", target_type="DOWNTIME", target_id=dt_no,
              trace_id=trace_id, detail={"duration_min": body["duration_min"]})
        return one(cur, "SELECT * FROM downtime_events WHERE downtime_no=%s", (dt_no,))

    return write_tx(db, key=key, fp=fp, trace_id=trace_id, actor=actor,
                    contract_id=contract_id, fn=run)


def list_handovers(db) -> list[dict[str, Any]]:
    with db.read() as (_, cur):
        return many(cur, "SELECT * FROM handovers ORDER BY created_at DESC")


def create_handover(db, body: dict, *, actor: str, trace_id: str,
                    key: str, fp: str, contract_id: str) -> dict[str, Any]:
    from app.services.common import write_tx

    def run(cur):
        ho_no = doc_no(cur, "HO", 4)
        cur.execute("""
            INSERT INTO handovers(handover_no, from_shift, to_shift, line_code, handed_by,
                                  received_by, wip_summary, open_issues)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """, (ho_no, body["from_shift"], body["to_shift"], body["line_code"],
              body["handed_by"], body.get("received_by"), body["wip_summary"],
              body.get("open_issues")))
        audit(cur, actor=actor, action="CREATE_HANDOVER", target_type="HANDOVER", target_id=ho_no,
              trace_id=trace_id)
        return one(cur, "SELECT * FROM handovers WHERE handover_no=%s", (ho_no,))

    return write_tx(db, key=key, fp=fp, trace_id=trace_id, actor=actor,
                    contract_id=contract_id, fn=run)
