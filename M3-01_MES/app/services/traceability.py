"""追溯领域：GS1/EPCIS 事件流、正反向谱系、24h 召回影响、ISA-88 电子批记录。"""
from __future__ import annotations

import json
from datetime import timedelta
from typing import Any

from app.errors import raise_if
from app.security import digest_signature
from app.services.common import audit, doc_no, many, must, one, utcnow, write_tx


def _as_list(value: Any) -> list:
    """jsonb 列经 psycopg2 自动解析为 list，旧字符串形态兼容。"""
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        return json.loads(value or "[]")
    return []


def list_epcis(db, *, batch_no: str | None = None) -> list[dict[str, Any]]:
    with db.read() as (_, cur):
        if batch_no:
            return many(cur, "SELECT * FROM epcis_events WHERE batch_no=%s OR input_batches::text LIKE %s ORDER BY recorded_at DESC",
                        (batch_no, f"%{batch_no}%"))
        return many(cur, "SELECT * FROM epcis_events ORDER BY recorded_at DESC")


def list_integration(db) -> list[dict[str, Any]]:
    with db.read() as (_, cur):
        return many(cur, "SELECT * FROM integration_events ORDER BY occurred_at DESC")


def trace_batch(db, batch_no: str) -> dict[str, Any]:
    with db.read() as (_, cur):
        events = many(cur, "SELECT * FROM epcis_events ORDER BY recorded_at")
        upstream: list[str] = []
        downstream: list[dict[str, Any]] = []
        for ev in events:
            inputs = _as_list(ev["input_batches"])
            if ev["batch_no"] == batch_no or ev["output_batch"] == batch_no:
                for x in inputs:
                    if x not in upstream:
                        upstream.append(x)
            if batch_no in inputs:
                downstream.append({
                    "event_no": ev["event_no"], "batch_no": ev["batch_no"],
                    "event_type": ev["event_type"], "wo_no": ev["wo_no"],
                    "quantity": ev["quantity"], "recorded_at": ev["recorded_at"],
                })
        ebr = one(cur, "SELECT * FROM ebr_records WHERE batch_no=%s", (batch_no,))
        entries = many(cur, "SELECT * FROM ebr_entries WHERE ebr_no=%s ORDER BY recorded_at",
                       (ebr["ebr_no"],)) if ebr else []
        return {
            "batch_no": batch_no,
            "upstream_batches": upstream,
            "downstream": downstream,
            "epcis_events": [e for e in events if e["batch_no"] == batch_no or batch_no in (e["input_batches"] or "[]")],
            "ebr": ebr,
            "ebr_entries": entries,
            "inspection_orders": many(cur, "SELECT * FROM v_inspection_summary WHERE batch_no=%s", (batch_no,)),
            "nonconformances": many(cur, "SELECT * FROM nonconformances WHERE batch_no=%s", (batch_no,)),
            "quality_holds": many(cur, "SELECT * FROM quality_holds WHERE batch_no=%s", (batch_no,)),
            "serials": many(cur, "SELECT * FROM serials WHERE batch_no=%s", (batch_no,)),
            "station_reports": many(cur, "SELECT * FROM station_reports WHERE batch_no=%s", (batch_no,)),
        }


def recall_report(db, batch_no: str, *, window_hours: int = 24) -> dict[str, Any]:
    with db.read() as (_, cur):
        cutoff = utcnow() - timedelta(hours=window_hours)
        events = many(cur, "SELECT * FROM epcis_events WHERE recorded_at >= %s ORDER BY recorded_at", (cutoff,))
        affected_batches = {batch_no}
        affected_orders: set[str] = set()
        frontier = [batch_no]
        depth = 0
        while frontier:
            next_frontier = []
            for ev in events:
                inputs = _as_list(ev["input_batches"])
                if any(b in frontier for b in inputs) and ev["batch_no"] not in affected_batches:
                    affected_batches.add(ev["batch_no"])
                    next_frontier.append(ev["batch_no"])
                    depth += 1
                    if ev["wo_no"]:
                        affected_orders.add(ev["wo_no"])
                if ev["batch_no"] in frontier and ev["wo_no"]:
                    affected_orders.add(ev["wo_no"])
            frontier = next_frontier
        drill_no = None
        cur.execute("SELECT drill_no FROM recall_drills WHERE batch_no=%s ORDER BY executed_at DESC LIMIT 1",
                    (batch_no,))
        row = cur.fetchone()
        if row:
            drill_no = row["drill_no"]
        return {
            "batch_no": batch_no, "window_hours": window_hours, "depth": depth,
            "affected_batches": sorted(affected_batches),
            "affected_orders": sorted(affected_orders),
            "last_drill_no": drill_no,
            "serials": many(cur, "SELECT serial_no, status FROM serials WHERE batch_no = ANY(%s)",
                            (sorted(affected_batches),)),
        }


def ebr_view(db, ebr_no: str) -> dict[str, Any]:
    with db.read() as (_, cur):
        ebr = must(cur, "SELECT * FROM ebr_records WHERE ebr_no=%s", (ebr_no,))
        return {"record": ebr,
                "entries": many(cur, "SELECT * FROM ebr_entries WHERE ebr_no=%s ORDER BY recorded_at", (ebr_no,)),
                "signatures": many(cur, "SELECT * FROM e_signatures WHERE target_type='EBR' AND target_id=%s",
                                   (ebr_no,))}


def ebr_sign(db, ebr_no: str, body: dict, *, actor: str, trace_id: str,
             key: str, fp: str, contract_id: str) -> dict[str, Any]:
    def run(cur):
        ebr = must(cur, "SELECT * FROM ebr_records WHERE ebr_no=%s FOR UPDATE", (ebr_no,))
        raise_if(ebr["status"] == "RELEASED", "STATE_TRANSITION_INVALID", {"status": ebr["status"]})
        meaning = body.get("meaning", "RELEASE")
        reason = body.get("reason", "")
        raise_if(len(reason) < 6, "VALIDATION_ERROR", "电子签名理由不得少于 6 个字符")
        sig_no = doc_no(cur, "SIG", 4)
        digest = body.get("signature_digest") or digest_signature(
            actor, meaning, "EBR", ebr_no, reason)
        cur.execute("""
            INSERT INTO e_signatures(sig_no, signer_user, signer_person, meaning, reason,
                                     target_type, target_id, digest)
            VALUES (%s,%s,%s,%s,%s,'EBR',%s,%s)
        """, (sig_no, actor, body.get("signer_person"), meaning, reason, ebr_no, digest))
        cur.execute("UPDATE ebr_records SET status='RELEASED', released_at=now() WHERE ebr_no=%s", (ebr_no,))
        cur.execute("""
            INSERT INTO ebr_entries(ebr_no, entry_type, title, payload, source, actor)
            VALUES (%s,'SIGNATURE',%s,%s::jsonb,'QMS',%s)
        """, (ebr_no, f"电子批记录签名放行 {sig_no}",
              json.dumps({"sig_no": sig_no, "meaning": meaning, "reason": reason}, ensure_ascii=False),
              actor))
        audit(cur, actor=actor, action="E_SIGN_EBR", target_type="EBR", target_id=ebr_no,
              trace_id=trace_id, detail={"sig_no": sig_no, "meaning": meaning})
        return {"ebr_no": ebr_no, "sig_no": sig_no, "status": "RELEASED"}

    return write_tx(db, key=key, fp=fp, trace_id=trace_id, actor=actor,
                    contract_id=contract_id, fn=run)
