"""商业演示种子装载器：单事务幂等重置 + ALCOA+ 审计哈希链重建。"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import psycopg2
from psycopg2.extras import RealDictCursor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.audit import append_audit  # noqa: E402
from app.config import load_settings, load_yaml  # noqa: E402
from app.db import Database  # noqa: E402
from app.security import PERMISSIONS, ROLE_PERMISSIONS, hash_password  # noqa: E402

SEED_FILE = ROOT / "db" / "seeds" / "demo_seed.yaml"
LOCK_ID = 81023080

TABLES = [
    "schema_migrations",  # 仅占位，实际不清空
    "contract_registry", "users", "roles", "permissions", "role_permissions",
    "user_roles", "sessions", "plants", "areas", "lines", "work_centers",
    "equipment", "shifts", "personnel", "materials", "material_lots", "bom",
    "routes", "route_operations", "sop_steps", "defect_codes", "reason_codes",
    "quality_plans", "inspection_characters", "parameter_specs", "work_orders",
    "dispatch_orders", "station_reports", "wip_movements", "serials",
    "material_issues", "inventory_transactions", "fai_records",
    "inspection_orders", "inspection_results", "nonconformances", "quality_holds",
    "e_signatures", "downtime_events", "andon_events", "parameter_readings",
    "handovers", "ebr_records", "ebr_entries", "epcis_events", "recall_drills",
    "integration_events", "idempotency_keys", "audit_log",
]
TRUNCATE_TABLES = [t for t in TABLES if t != "schema_migrations"]

TIME_COL = {
    "work_orders": "created_at", "dispatch_orders": "created_at",
    "station_reports": "reported_at", "wip_movements": "moved_at",
    "serials": "commission_at", "downtime_events": "start_at",
    "andon_events": "raised_at", "parameter_readings": "recorded_at",
    "handovers": "created_at", "material_issues": "issued_at",
    "inventory_transactions": "occurred_at", "fai_records": "recorded_at",
    "inspection_orders": "recorded_at", "inspection_results": "measured_at",
    "nonconformances": "opened_at", "quality_holds": "created_at",
    "e_signatures": "signed_at", "ebr_entries": "recorded_at",
    "epcis_events": "recorded_at", "recall_drills": "executed_at",
    "integration_events": "occurred_at", "sessions": "issued_at",
}


def _normalize_row(table: str, row: dict[str, Any], now: datetime) -> dict[str, Any]:
    out = dict(row)
    for k in list(out):
        if k.endswith("offset_hours"):
            prefix = k[: -len("offset_hours")].rstrip("_")
            if not prefix:
                target = TIME_COL.get(table, "created_at")
            elif prefix.endswith("_at"):
                target = prefix
            else:
                target = prefix + "_at"
            hours = out.pop(k)
            out[target] = now + timedelta(hours=float(hours))
        elif isinstance(out[k], (list, dict)):
            out[k] = json.dumps(out[k], ensure_ascii=False, default=str)
    return out


def insert_rows(cur, table: str, rows: list[dict[str, Any]], now: datetime) -> int:
    if not rows:
        return 0
    normalized = [_normalize_row(table, r, now) for r in rows]
    cols = sorted({c for r in normalized for c in r})
    placeholders = ", ".join(["%s"] * len(cols))
    col_sql = ", ".join(f'"{c}"' for c in cols)
    sql = f'INSERT INTO "{table}" ({col_sql}) VALUES ({placeholders})'
    for row in normalized:
        cur.execute(sql, [row.get(c) for c in cols])
    return len(normalized)


def _seed_audit_events(seed: dict[str, Any], now: datetime) -> list[tuple[str, str, str, str, datetime, dict]]:
    events: list[tuple[str, str, str, str, datetime, dict]] = []
    base = now - timedelta(hours=49)

    def add(actor, action, target_type, target_id, ts, detail=None):
        events.append((actor, action, target_type, target_id, ts, detail or {}))

    add("system:seed", "SEED_DEMO", "PLANT", seed.get("plant", {}).get("plant_code", "PLANT-01"), base)
    for r in seed.get("work_orders", []):
        add("system:erp", "CREATE_WORK_ORDER", "WORK_ORDER", r["wo_no"], now + timedelta(hours=-44))
    for r in seed.get("dispatch_orders", []):
        add("system:scheduler", "CREATE_DISPATCH", "DISPATCH_ORDER", r["dispatch_no"], now + timedelta(hours=-30))
    for r in seed.get("material_issues", []):
        add(r.get("issued_by") or "system:wms", "MATERIAL_ISSUE", "MATERIAL_ISSUE",
            r["issue_no"], now + timedelta(hours=float(r.get("offset_hours", -26))))
    for r in seed.get("fai_records", []):
        add(r.get("inspector") or "system:qms", "FAI_RECORD", "FAI_RECORD",
            r["fai_no"], now + timedelta(hours=float(r.get("offset_hours", -20))))
    for r in seed.get("parameter_readings", []):
        add("system:scada", "RECORD_PARAMETER", "PARAMETER_READING",
            r["reading_no"], now + timedelta(hours=float(r.get("offset_hours", -18))))
    for r in seed.get("station_reports", []):
        add(r.get("operator_code") or "system:mes", "STATION_REPORT", "STATION_REPORT",
            r["report_no"], now + timedelta(hours=float(r.get("offset_hours", -16))))
    for r in seed.get("wip_movements", []):
        add("system:wms", "WIP_MOVE", "WIP_MOVEMENT",
            r["wip_no"], now + timedelta(hours=float(r.get("offset_hours", -15))))
    for r in seed.get("inspection_orders", []):
        add(r.get("inspector") or "system:qms", "RECORD_INSPECTION", "INSPECTION_ORDER",
            r["inspection_no"], now + timedelta(hours=float(r.get("offset_hours", -12))))
    for r in seed.get("nonconformances", []):
        add(r.get("owner") or "system:qms", "CREATE_NCR", "NCR",
            r["ncr_no"], now + timedelta(hours=float(r.get("offset_hours", -10))))
    for r in seed.get("quality_holds", []):
        add(r.get("created_by") or "system:qms", "QUALITY_HOLD", "QUALITY_HOLD",
            r["hold_no"], now + timedelta(hours=float(r.get("offset_hours", -9))))
    for r in seed.get("e_signatures", []):
        add(r.get("signer_user") or "system:qms", "E_SIGN", "E_SIGNATURE",
            r["sig_no"], now + timedelta(hours=float(r.get("offset_hours", -8))))
    for r in seed.get("epcis_events", []):
        add("system:epcis", "EPCIS_EVENT", "EPCIS_EVENT",
            r["event_no"], now + timedelta(hours=float(r.get("offset_hours", -7))))
    for r in seed.get("downtime_events", []):
        add("system:scada", "RECORD_DOWNTIME", "DOWNTIME",
            r["downtime_no"], now + timedelta(hours=float(r.get("offset_hours", -6))))
    for r in seed.get("andon_events", []):
        add(r.get("raised_by") or "system:andon", "RAISE_ANDON", "ANDON",
            r["andon_no"], now + timedelta(hours=float(r.get("offset_hours", -5))))
    for r in seed.get("handovers", []):
        add(r.get("handed_by") or "system:shift", "CREATE_HANDOVER", "HANDOVER",
            r["handover_no"], now + timedelta(hours=float(r.get("offset_hours", -3))))
    for r in seed.get("integration_events", []):
        add("system:integration", "INTEGRATION_EVENT", "INTEGRATION_EVENT",
            r["event_id"], now + timedelta(hours=float(r.get("offset_hours", -1))))
    return sorted(events, key=lambda x: x[4])


def load(settings: dict | None = None, seed_file: Path = SEED_FILE) -> dict[str, Any]:
    settings = settings or load_settings()
    seed = load_yaml(seed_file)
    db = Database(settings)
    now = datetime.now(timezone.utc)
    counts: dict[str, int] = {}
    try:
        with db.transaction(for_update="m3-01-mes-seed") as (_, cur):
            cur.execute(f"TRUNCATE TABLE {', '.join(chr(34) + t + chr(34) for t in TRUNCATE_TABLES)} RESTART IDENTITY CASCADE")

            # RBAC 与合同
            insert_rows(cur, "contract_registry", seed.get("contract_registry", []), now)
            insert_rows(cur, "roles", seed.get("roles", []), now)
            insert_rows(cur, "permissions", [{"code": k, "description": v} for k, v in PERMISSIONS.items()], now)
            cur.execute("SELECT code, id FROM roles")
            role_ids = {r["code"]: r["id"] for r in cur.fetchall()}
            cur.execute("SELECT code, id FROM permissions")
            perm_ids = {r["code"]: r["id"] for r in cur.fetchall()}
            rp_rows = [{"role_id": role_ids[role], "permission_id": perm_ids[p]}
                       for role, perms in ROLE_PERMISSIONS.items() for p in perms]
            insert_rows(cur, "role_permissions", rp_rows, now)

            # 用户（仅演示种子含 password_plain，入库前转 PBKDF2，绝不落明文）
            users = []
            for u in seed.get("users", []):
                row = dict(u)
                plain = row.pop("password_plain", "Mes@2026!")
                row.pop("roles", None)
                row["password_hash"] = hash_password(plain, settings["security"]["pbkdf2_iterations"])
                users.append(row)
            insert_rows(cur, "users", users, now)
            cur.execute("SELECT username, id FROM users")
            user_ids = {r["username"]: r["id"] for r in cur.fetchall()}
            insert_rows(cur, "user_roles", [
                {"user_id": user_ids[u["username"]], "role_id": role_ids[r]}
                for u in seed.get("users", []) for r in u.get("roles", [])
            ], now)

            # 主数据
            for table in ["plants", "areas", "lines", "work_centers", "equipment", "shifts",
                          "personnel", "materials", "material_lots", "bom", "routes",
                          "route_operations", "sop_steps", "defect_codes", "reason_codes",
                          "quality_plans", "inspection_characters", "parameter_specs"]:
                counts[table] = insert_rows(cur, table, seed.get(table, []), now)

            # 事务数据（严格按外键顺序）
            for table in ["work_orders", "dispatch_orders", "material_issues",
                          "inventory_transactions", "fai_records", "station_reports",
                          "wip_movements", "serials", "inspection_orders",
                          "inspection_results", "nonconformances", "quality_holds",
                          "e_signatures", "downtime_events", "andon_events",
                          "parameter_readings", "handovers", "ebr_records", "ebr_entries",
                          "epcis_events", "recall_drills", "integration_events"]:
                counts[table] = insert_rows(cur, table, seed.get(table, []), now)

            # 同步业务单号序列，避免新单号与种子单号冲突
            prefixes = {
                "WO": ("work_orders", "wo_no"), "DO": ("dispatch_orders", "dispatch_no"),
                "SR": ("station_reports", "report_no"), "WIP": ("wip_movements", "wip_no"),
                "EV": ("epcis_events", "event_no"), "AND": ("andon_events", "andon_no"),
                "DT": ("downtime_events", "downtime_no"), "PR": ("parameter_readings", "reading_no"),
                "HO": ("handovers", "handover_no"), "MI": ("material_issues", "issue_no"),
                "IT": ("inventory_transactions", "tx_no"), "FAI": ("fai_records", "fai_no"),
                "IO": ("inspection_orders", "inspection_no"), "NCR": ("nonconformances", "ncr_no"),
                "HOLD": ("quality_holds", "hold_no"), "SIG": ("e_signatures", "sig_no"),
            }
            for prefix, (table, col) in prefixes.items():
                cur.execute(f'SELECT "{col}" FROM "{table}"')
                vals = [row[col] for row in cur.fetchall()]
                nums = [int(m.group(1)) for val in vals
                        if (m := re.search(r"-(\d+)$", val or ""))]
                if nums:
                    cur.execute("""
                        INSERT INTO number_sequences(prefix, current_val) VALUES (%s,%s)
                        ON CONFLICT (prefix) DO UPDATE SET current_val=EXCLUDED.current_val
                    """, (prefix, max(nums)))

            # ALCOA+ 审计哈希链
            trace_id = "00000000000000000000000000000000"
            chain = _seed_audit_events(seed, now)
            for actor, action, target_type, target_id, ts, detail in chain:
                append_audit(cur, actor=actor, action=action, target_type=target_type,
                             target_id=target_id, contract_id="IF-MES-0001",
                             trace_id=trace_id, detail=detail, occurred_at=ts)
            counts["audit_log"] = len(chain)
    finally:
        db.close()
    return {"seed_version": seed.get("seed_version"), "loaded": sum(counts.values()),
            "tables": counts, "audit_entries": counts["audit_log"]}


def main() -> int:
    import json
    print(json.dumps(load(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
