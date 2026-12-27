"""质量领域：特性级检验、NCR/MRB 8D、质量锁定与电子签名放行。"""
from __future__ import annotations

import json
from typing import Any

from app.errors import raise_if
from app.security import digest_signature
from app.services.common import audit, doc_no, many, must, one, write_tx


def overview(db) -> dict[str, Any]:
    with db.read() as (_, cur):
        return {
            "inspection_orders": many(cur, "SELECT * FROM v_inspection_summary ORDER BY recorded_at DESC"),
            "inspection_results": many(cur, "SELECT * FROM inspection_results ORDER BY measured_at DESC LIMIT 100"),
            "nonconformances": many(cur, "SELECT * FROM nonconformances ORDER BY opened_at DESC"),
            "quality_holds": many(cur, "SELECT * FROM quality_holds ORDER BY created_at DESC"),
            "e_signatures": many(cur, "SELECT * FROM e_signatures ORDER BY signed_at DESC"),
        }


def record_inspection(db, body: dict, *, actor: str, trace_id: str,
                      key: str, fp: str, contract_id: str) -> dict[str, Any]:
    def run(cur):
        wo = must(cur, "SELECT * FROM work_orders WHERE wo_no=%s", (body["wo_no"],))
        plan = must(cur, "SELECT * FROM quality_plans WHERE plan_no=%s", (body["plan_no"],))
        inspection_no = body.get("inspection_no") or doc_no(cur, "IO", 4)
        if not one(cur, "SELECT 1 AS ok FROM inspection_orders WHERE inspection_no=%s", (inspection_no,)):
            cur.execute("""
                INSERT INTO inspection_orders(inspection_no, wo_no, batch_no, plan_no, operation_no,
                                              inspector, sampled_qty)
                VALUES (%s,%s,%s,%s,%s,%s,%s)
            """, (inspection_no, wo["wo_no"], body["batch_no"], plan["plan_no"],
                  plan["operation_no"], body.get("inspector") or actor,
                  int(body.get("sampled_qty", plan["sample_size"]))))
        results = []
        any_fail = False
        for item in body["results"]:
            char = must(cur, "SELECT * FROM inspection_characters WHERE char_code=%s", (item["char_code"],))
            val = float(item["measured_value"])
            usl, lsl = char["usl"], char["lsl"]
            verdict = "PASS"
            if (usl is not None and val > float(usl)) or (lsl is not None and val < float(lsl)):
                verdict = "FAIL"
                any_fail = True
            cur.execute("""
                INSERT INTO inspection_results(inspection_no, char_code, measured_value, verdict)
                VALUES (%s,%s,%s,%s)
                ON CONFLICT (inspection_no, char_code) DO UPDATE
                SET measured_value=EXCLUDED.measured_value, verdict=EXCLUDED.verdict, measured_at=now()
            """, (inspection_no, char["char_code"], val, verdict))
            results.append({"char_code": char["char_code"], "measured_value": val,
                            "usl": usl, "lsl": lsl, "verdict": verdict})
        status = "FAIL" if any_fail else "PASS"
        cur.execute("UPDATE inspection_orders SET status=%s, recorded_at=now() WHERE inspection_no=%s",
                    (status, inspection_no))
        ncr_no = hold_no = andon_no = None
        if any_fail:
            ncr_no = doc_no(cur, "NCR", 4)
            fail_codes = [r["char_code"] for r in results if r["verdict"] == "FAIL"]
            cur.execute("""
                INSERT INTO nonconformances(ncr_no, wo_no, batch_no, defect_code, severity,
                                            description, status, disposition, eight_d, owner)
                VALUES (%s,%s,%s,'DIM-OUT','HIGH',%s,'OPEN','PENDING',%s::jsonb,%s)
            """, (ncr_no, wo["wo_no"], body["batch_no"],
                  f"检验 {inspection_no} 特性超差：{', '.join(fail_codes)}",
                  json.dumps({"D1": actor, "D2": "隔离遏制", "D3": "根本原因分析待完成"}, ensure_ascii=False),
                  body.get("inspector") or actor))
            hold_no = doc_no(cur, "HOLD", 4)
            cur.execute("""
                INSERT INTO quality_holds(hold_no, wo_no, batch_no, ncr_no, reason, status, created_by)
                VALUES (%s,%s,%s,%s,%s,'ACTIVE',%s)
            """, (hold_no, wo["wo_no"], body["batch_no"], ncr_no,
                  f"NCR {ncr_no} 待 MRB 裁决", body.get("inspector") or actor))
            andon_no = doc_no(cur, "AND", 4)
            cur.execute("""
                INSERT INTO andon_events(andon_no, level, category, line_code, wo_no, batch_no,
                                         message, status, sla_min, raised_by)
                VALUES (%s,'CRITICAL','QUALITY','LINE-A',%s,%s,%s,'OPEN',5,%s)
            """, (andon_no, wo["wo_no"], body["batch_no"],
                  f"检验 FAIL 自动锁定批次 {body['batch_no']}", actor))
        cur.execute("""
            INSERT INTO ebr_entries(ebr_no, entry_type, title, payload, source, actor)
            SELECT ebr_no, 'INSPECTION', %s, %s::jsonb, 'QMS', %s FROM ebr_records WHERE batch_no=%s
        """, (f"特性检验 {inspection_no} {status}",
              json.dumps({"inspection_no": inspection_no, "ncr_no": ncr_no,
                          "hold_no": hold_no, "results": results}, ensure_ascii=False),
              actor, body["batch_no"]))
        audit(cur, actor=actor, action="RECORD_INSPECTION", target_type="INSPECTION_ORDER",
              target_id=inspection_no, trace_id=trace_id,
              detail={"status": status, "ncr_no": ncr_no, "hold_no": hold_no, "andon_no": andon_no})
        return {"inspection_no": inspection_no, "status": status, "results": results,
                "ncr_no": ncr_no, "hold_no": hold_no, "andon_no": andon_no}

    return write_tx(db, key=key, fp=fp, trace_id=trace_id, actor=actor,
                    contract_id=contract_id, fn=run)


def disposition_ncr(db, ncr_no: str, body: dict, *, actor: str, trace_id: str,
                    key: str, fp: str, contract_id: str) -> dict[str, Any]:
    def run(cur):
        ncr = must(cur, "SELECT * FROM nonconformances WHERE ncr_no=%s FOR UPDATE", (ncr_no,))
        disp = body["disposition"]
        raise_if(disp not in ("REWORK", "SCRAP", "CONCESSION", "RETURN"), "VALIDATION_ERROR",
                 "处置结论必须为 REWORK/SCRAP/CONCESSION/RETURN")
        eight_d = body.get("eight_d") or {}
        raise_if(not (eight_d.get("D5") and eight_d.get("D6")), "VALIDATION_ERROR",
                 "MRB 8D 必须包含 D5(根因) 与 D6(永久纠正措施)")
        cur.execute("""
            UPDATE nonconformances SET disposition=%s, eight_d=%s::jsonb,
                   status='CLOSED', closed_at=now(), owner=COALESCE(%s,owner)
            WHERE ncr_no=%s
        """, (disp, json.dumps(eight_d, ensure_ascii=False), body.get("owner"), ncr_no))
        audit(cur, actor=actor, action="NCR_DISPOSITION", target_type="NCR", target_id=ncr_no,
              trace_id=trace_id, detail={"disposition": disp, "8d": eight_d})
        return one(cur, "SELECT * FROM nonconformances WHERE ncr_no=%s", (ncr_no,))

    return write_tx(db, key=key, fp=fp, trace_id=trace_id, actor=actor,
                    contract_id=contract_id, fn=run)


def release_hold(db, hold_no: str, body: dict, *, actor: str, trace_id: str,
                 key: str, fp: str, contract_id: str) -> dict[str, Any]:
    def run(cur):
        hold = must(cur, "SELECT * FROM quality_holds WHERE hold_no=%s FOR UPDATE", (hold_no,))
        raise_if(hold["status"] != "ACTIVE", "STATE_TRANSITION_INVALID", {"status": hold["status"]})
        raise_if(body.get("meaning") != "RELEASE", "E_SIGN_REQUIRED", "放行电子签名含义必须为 RELEASE")
        reason = body.get("reason", "")
        raise_if(len(reason) < 6, "VALIDATION_ERROR", "放行理由不得少于 6 个字符")
        signature_digest = body.get("signature_digest") or digest_signature(
            actor, "RELEASE", "QUALITY_HOLD", hold_no, reason)
        sig_no = doc_no(cur, "SIG", 4)
        cur.execute("""
            INSERT INTO e_signatures(sig_no, signer_user, signer_person, meaning, reason,
                                     target_type, target_id, digest)
            VALUES (%s,%s,%s,'RELEASE',%s,'QUALITY_HOLD',%s,%s)
        """, (sig_no, actor, body.get("signer_person"), reason, hold_no, signature_digest))
        cur.execute("""
            UPDATE quality_holds SET status='RELEASED', released_by=%s, released_at=now(),
                   release_sig_no=%s WHERE hold_no=%s
        """, (actor, sig_no, hold_no))
        audit(cur, actor=actor, action="RELEASE_HOLD", target_type="QUALITY_HOLD", target_id=hold_no,
              trace_id=trace_id, detail={"sig_no": sig_no, "reason": reason})
        return {"hold_no": hold_no, "sig_no": sig_no, "status": "RELEASED"}

    return write_tx(db, key=key, fp=fp, trace_id=trace_id, actor=actor,
                    contract_id=contract_id, fn=run)
