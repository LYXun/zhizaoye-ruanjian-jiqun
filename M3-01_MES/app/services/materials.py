"""物料领域：BOM 齐套检查、批次绑定领发料、WIP 移动与单件序列号。"""
from __future__ import annotations

from typing import Any

from app.errors import raise_if
from app.services.common import audit, doc_no, many, must, one, write_tx


def kit_check(cur, wo_no: str) -> dict[str, Any]:
    wo = must(cur, "SELECT * FROM work_orders WHERE wo_no=%s", (wo_no,))
    cur.execute("""
        SELECT b.child_code, m.name, b.qty_per_unit, b.scrap_rate, m.uom,
               COALESCE((SELECT sum(mi.qty) FROM material_issues mi
                         WHERE mi.wo_no=%s AND mi.material_code=b.child_code),0) AS issued_qty,
               COALESCE((SELECT sum(ml.qty_on_hand - ml.qty_allocated) FROM material_lots ml
                         WHERE ml.material_code=b.child_code AND ml.status='AVAILABLE'),0) AS available_qty
        FROM bom b JOIN materials m ON m.material_code=b.child_code
        WHERE b.parent_code=%s
        ORDER BY b.bom_id
    """, (wo_no, wo["material_code"]))
    lines = []
    for r in cur.fetchall():
        required = float(r["qty_per_unit"]) * float(wo["planned_qty"]) * (1 + float(r["scrap_rate"]))
        issued = float(r["issued_qty"])
        lines.append({
            "material_code": r["child_code"], "name": r["name"], "uom": r["uom"],
            "required": round(required, 3), "issued": round(issued, 3),
            "shortage": round(max(0.0, required - issued), 3),
            "available": round(float(r["available_qty"]), 3),
            "ready": issued + 1e-9 >= required,
        })
    cur.execute("""
        SELECT DISTINCT lot_no FROM material_issues WHERE wo_no=%s ORDER BY lot_no
    """, (wo_no,))
    input_lots = [r["lot_no"] for r in cur.fetchall()]
    return {"wo_no": wo_no, "ready": all(x["ready"] for x in lines) if lines else True,
            "lines": lines, "input_lots": input_lots}


def kit_check_read(db, wo_no: str) -> dict[str, Any]:
    with db.read() as (_, cur):
        return kit_check(cur, wo_no)


def overview(db) -> dict[str, Any]:
    with db.read() as (_, cur):
        return {
            "material_lots": many(cur, "SELECT * FROM material_lots ORDER BY received_at DESC"),
            "material_issues": many(cur, "SELECT * FROM material_issues ORDER BY issued_at DESC"),
            "wip_movements": many(cur, "SELECT * FROM wip_movements ORDER BY moved_at DESC"),
            "serials": many(cur, "SELECT * FROM serials ORDER BY commission_at DESC"),
            "inventory_transactions": many(cur, "SELECT * FROM inventory_transactions ORDER BY occurred_at DESC LIMIT 100"),
        }


def material_issue(db, body: dict, *, actor: str, trace_id: str,
                   key: str, fp: str, contract_id: str) -> dict[str, Any]:
    def run(cur):
        wo = must(cur, "SELECT * FROM work_orders WHERE wo_no=%s FOR UPDATE", (body["wo_no"],))
        lot = must(cur, "SELECT * FROM material_lots WHERE lot_no=%s FOR UPDATE", (body["lot_no"],))
        raise_if(lot["material_code"] != body["material_code"], "VALIDATION_ERROR",
                 "领料批次与物料编码不匹配")
        raise_if(lot["status"] != "AVAILABLE", "CONFLICT", {"lot_status": lot["status"]})
        qty = float(body["qty"])
        raise_if(qty <= 0, "VALIDATION_ERROR", "领料数量必须 > 0")
        free = float(lot["qty_on_hand"]) - float(lot["qty_allocated"])
        raise_if(qty > free + 1e-9, "BOM_SHORTAGE", {"available": free, "requested": qty})
        issue_no = doc_no(cur, "MI", 4)
        tx_no = doc_no(cur, "IT", 4)
        cur.execute("""
            INSERT INTO material_issues(issue_no, wo_no, material_code, lot_no, qty, uom,
                                        warehouse, issued_by, kit_checked)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (issue_no, wo["wo_no"], lot["material_code"], lot["lot_no"], qty, lot["uom"],
              body.get("warehouse", "WH-01"), body.get("issued_by"), bool(body.get("kit_checked", True))))
        cur.execute("""
            UPDATE material_lots SET qty_allocated=qty_allocated+%s, version=version+1 WHERE lot_no=%s
        """, (qty, lot["lot_no"]))
        cur.execute("""
            INSERT INTO inventory_transactions(tx_no, lot_no, tx_type, qty_delta, wo_no, ref_no, operator_code)
            VALUES (%s,%s,'ISSUE',%s,%s,%s,%s)
        """, (tx_no, lot["lot_no"], -qty, wo["wo_no"], issue_no, body.get("issued_by")))
        cur.execute("""
            INSERT INTO ebr_entries(ebr_no, entry_type, title, payload, source, actor)
            SELECT ebr_no, 'MATERIAL', %s, %s::jsonb, 'WMS', %s FROM ebr_records WHERE wo_no=%s
        """, (f"领发料 {issue_no}",
              f'{{"issue_no":"{issue_no}","lot_no":"{lot["lot_no"]}","qty":{qty}}}',
              actor, wo["wo_no"]))
        audit(cur, actor=actor, action="MATERIAL_ISSUE", target_type="MATERIAL_ISSUE",
              target_id=issue_no, trace_id=trace_id,
              detail={"wo_no": wo["wo_no"], "lot_no": lot["lot_no"], "qty": qty})
        return {"issue_no": issue_no, "tx_no": tx_no, "lot_no": lot["lot_no"],
                "qty": qty, "wo_no": wo["wo_no"]}

    return write_tx(db, key=key, fp=fp, trace_id=trace_id, actor=actor,
                    contract_id=contract_id, fn=run)
