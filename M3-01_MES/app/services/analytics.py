"""分析领域：ISO 22400 OEE 与 KPI、MESA-11/ALCOA+ 合规、审计查询。"""
from __future__ import annotations

from typing import Any

from app.audit import verify_chain
from app.services.common import many, one


def _oee_rows(cur) -> list[dict[str, Any]]:
    cur.execute("""
        WITH scope AS (
            SELECT e.equipment_code, e.line_code,
                   480.0 AS apt_min,
                   COALESCE((SELECT sum(dt.duration_min) FROM downtime_events dt
                             WHERE dt.equipment_code=e.equipment_code AND dt.category <> 'PLANNED'),0) AS downtime_min
            FROM equipment e
        ),
        theory AS (
            SELECT d.equipment_code,
                   COALESCE(sum((sr.qty_good + sr.qty_scrap) * ro.standard_min),0) AS theory_min,
                   COALESCE(sum(sr.qty_good),0) AS good_qty,
                   COALESCE(sum(sr.qty_good + sr.qty_scrap),0) AS total_qty,
                   count(sr.id) AS report_cnt
            FROM station_reports sr
            JOIN dispatch_orders d ON d.dispatch_no=sr.dispatch_no
            JOIN route_operations ro ON ro.route_code=d.route_code AND ro.operation_no=d.operation_no
            GROUP BY d.equipment_code
        )
        SELECT s.equipment_code, s.line_code, s.apt_min, s.downtime_min,
               GREATEST(s.apt_min - s.downtime_min, 0) AS run_min,
               COALESCE(t.theory_min,0) AS theory_min,
               COALESCE(t.good_qty,0) AS good_qty,
               COALESCE(t.total_qty,0) AS total_qty,
               COALESCE(t.report_cnt,0) AS report_cnt
        FROM scope s LEFT JOIN theory t ON t.equipment_code=s.equipment_code
        ORDER BY s.equipment_code
    """)
    rows = []
    for r in cur.fetchall():
        apt = float(r["apt_min"])
        down = float(r["downtime_min"])
        run = float(r["run_min"])
        theory = float(r["theory_min"])
        good = float(r["good_qty"])
        total = float(r["total_qty"])
        a = run / apt if apt > 0 else 0.0
        p = min(1.0, theory / run) if run > 0 else 0.0
        q = good / total if total > 0 else 1.0
        rows.append({
            "equipment_code": r["equipment_code"], "line_code": r["line_code"],
            "apt_min": apt, "downtime_min": down, "run_min": run,
            "theory_min": round(theory, 2), "good_qty": good, "total_qty": total,
            "availability": round(a, 4), "performance": round(p, 4),
            "quality": round(q, 4), "oee": round(a * p * q, 4),
        })
    return rows


def oee_report(db) -> dict[str, Any]:
    with db.read() as (_, cur):
        rows = _oee_rows(cur)
        apt = sum(r["apt_min"] for r in rows)
        down = sum(r["downtime_min"] for r in rows)
        run = sum(r["run_min"] for r in rows)
        theory = sum(r["theory_min"] for r in rows)
        good = sum(r["good_qty"] for r in rows)
        total = sum(r["total_qty"] for r in rows)
        a = run / apt if apt > 0 else 0.0
        p = min(1.0, theory / run) if run > 0 else 0.0
        q = good / total if total > 0 else 1.0
        note = ("理论加工工时超过计划运行时间，性能率按上限 1.0 计，需核查排程负荷或标准工时。"
                if theory > run else "")
        return {
            "standard": "ISO 22400-2 / OEE = A × P × Q",
            "capacity_note": note,
            "overall": {
                "availability": round(a, 4), "performance": round(p, 4),
                "quality": round(q, 4), "oee": round(a * p * q, 4),
                "apt_min": apt, "downtime_min": down, "run_min": run,
                "theory_min": round(theory, 2), "good_qty": good, "total_qty": total,
            },
            "by_equipment": rows,
        }


def kpi_report(db) -> dict[str, Any]:
    with db.read() as (_, cur):
        oee = oee_report(db)["overall"]
        wo = one(cur, "SELECT COALESCE(sum(planned_qty),0) AS planned, COALESCE(sum(completed_qty),0) AS completed FROM work_orders WHERE status<>'CANCELLED'")
        insp = one(cur, "SELECT count(*) AS total, count(*) FILTER (WHERE status='PASS') AS passed FROM inspection_orders")
        andon = one(cur, "SELECT count(*) FILTER (WHERE status<>'CLOSED') AS open_cnt, count(*) FILTER (WHERE sla_breached) AS sla_breach FROM v_andon_open")
        wip = one(cur, "SELECT count(*) AS cnt, COALESCE(sum(qty),0) AS qty FROM wip_movements")
        holds = one(cur, "SELECT count(*) AS cnt FROM quality_holds WHERE status='ACTIVE'")
        ncr = one(cur, "SELECT count(*) AS cnt FROM nonconformances WHERE status='OPEN'")
        planned = float(wo["planned"]) or 1.0
        items = [
            {"code": "OEE", "name": "设备综合效率", "value": oee["oee"], "uom": "ratio", "formula": "A×P×Q"},
            {"code": "PLAN_ATTAINMENT", "name": "计划达成率", "value": round(float(wo["completed"]) / planned, 4),
             "uom": "ratio", "formula": "完工数量 / 计划数量"},
            {"code": "FPY", "name": "一次交检合格率", "value": round(float(insp["passed"]) / (insp["total"] or 1), 4),
             "uom": "ratio", "formula": "一次检验 PASS 单 / 检验单总数"},
            {"code": "WIP", "name": "在制品数量", "value": int(wip["qty"]), "uom": "pcs",
             "formula": "WIP 移动台账累计数量"},
            {"code": "OPEN_ANDON", "name": "未闭环安灯", "value": int(andon["open_cnt"]), "uom": "count",
             "formula": "status <> CLOSED"},
            {"code": "ANDON_SLA_BREACH", "name": "安灯 SLA 超时", "value": int(andon["sla_breach"]), "uom": "count",
             "formula": "now() > raised_at + sla_min"},
            {"code": "QUALITY_HOLD", "name": "质量锁定", "value": int(holds["cnt"]), "uom": "count",
             "formula": "quality_holds.status = ACTIVE"},
            {"code": "OPEN_NCR", "name": "未闭环不合格项", "value": int(ncr["cnt"]), "uom": "count",
             "formula": "nonconformances.status = OPEN"},
        ]
        return {"standard": "ISO 22400-2", "items": items}


def compliance(db) -> dict[str, Any]:
    with db.read() as (conn, _):
        chain = verify_chain(conn)
    mesa11 = [
        ("资源分配", "equipment / personnel / work_centers / shifts"),
        ("调度派工", "work_orders / dispatch_orders / 工序顺序校验"),
        ("数据采集", "parameter_readings / OPC UA 标签 / station_reports"),
        ("质量管理", "quality_plans / inspection_characters / FAI / NCR"),
        ("维护管理", "equipment.mtbf/mttr / downtime_events / 计划保养"),
        ("物料追踪", "BOM / material_lots / material_issues / wip_movements / serials"),
        ("性能分析", "ISO 22400 OEE / 8 项 KPI / 停机 Pareto"),
        ("作业与人员", "sop_steps / personnel / handovers"),
        ("过程管理", "parameter_specs / 越限自动安灯 / 状态机"),
        ("电子批记录", "ebr_records / ebr_entries / e_signatures"),
        ("产品谱系", "epcis_events / 正反向追溯 / 24h 召回影响"),
    ]
    alcoa = [
        ("Attributable 可归属", "actor_id + RBAC 登录身份"),
        ("Legible 清晰", "结构化 envelope + 错误码目录"),
        ("Contemporaneous 同步", "审计与业务同事务写入"),
        ("Original 原始", "append-only 审计 + 禁止 UPDATE/DELETE 触发器"),
        ("Accurate 准确", "USL/LSL 校验与参数防错"),
        ("Complete 完整", "事务覆盖工单/派工/报工/检验/签名/EPCIS"),
        ("Consistent 一致", "单事务提交 + 时区统一 UTC"),
        ("Enduring 持久", "PostgreSQL 17 WAL + SHA-256 哈希链"),
        ("Available 可获取", "审计查询 API + 导出"),
    ]
    return {
        "standards": ["ISA-95/IEC 62264", "MESA-11", "ISA-88/IEC 61512", "ISO 22400",
                      "ISA-18.2", "ISA-101", "GS1/EPCIS", "IATF 16949", "ALCOA+"],
        "mesa11": [{"id": i + 1, "function": name, "implemented": impl} for i, (name, impl) in enumerate(mesa11)],
        "alcoa_plus": [{"code": name.split()[0], "name": name, "control": ctrl} for name, ctrl in alcoa],
        "audit_chain": chain,
    }


def audit_query(db, *, page: int = 1, page_size: int = 50,
                target_type: str | None = None, actor: str | None = None) -> dict[str, Any]:
    with db.read() as (_, cur):
        clauses, params = [], []
        if target_type:
            clauses.append("target_type=%s")
            params.append(target_type)
        if actor:
            clauses.append("actor_id=%s")
            params.append(actor)
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        total = one(cur, f"SELECT count(*) AS n FROM audit_log {where}", params)["n"]
        items = many(cur, f"""
            SELECT id, actor_id, action, target_type, target_id, contract_id, result,
                   trace_id, occurred_at::text AS occurred_at, prev_hash, entry_hash, detail
            FROM audit_log {where} ORDER BY id DESC LIMIT %s OFFSET %s
        """, params + [page_size, (page - 1) * page_size])
        return {"items": items, "total": total, "page": page, "page_size": page_size}


def dashboard(db) -> dict[str, Any]:
    with db.read() as (_, cur):
        wo_status = many(cur, "SELECT status, count(*) AS cnt FROM work_orders GROUP BY status ORDER BY status")
        eq_status = many(cur, "SELECT status, count(*) AS cnt FROM equipment GROUP BY status ORDER BY status")
        recent_reports = many(cur, "SELECT * FROM station_reports ORDER BY reported_at DESC LIMIT 8")
        return {
            "kpi": kpi_report(db)["items"],
            "oee": oee_report(db)["overall"],
            "alarms": many(cur, "SELECT * FROM v_andon_open WHERE status<>'CLOSED' ORDER BY raised_at DESC LIMIT 10"),
            "work_order_status": wo_status,
            "equipment_status": eq_status,
            "recent_reports": recent_reports,
            "active_holds": many(cur, "SELECT * FROM quality_holds WHERE status='ACTIVE'"),
            "open_ncr": many(cur, "SELECT * FROM nonconformances WHERE status='OPEN'"),
        }
