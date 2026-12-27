# 自动生成 · 由 scripts/build_data_model.py 从 db/data_model.yaml 派生，请勿手改
"""0002 12 业务域核心业务表（与 db/schema_domains.sql 同源）。

Revision ID: 0002_domain_tables
Revises: 0001_initial
Create Date: 2026-12-27
"""
from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0002_domain_tables"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

ROOT = Path(__file__).resolve().parents[3]


def upgrade():
    sql = (ROOT / "db" / "schema_domains.sql").read_text(encoding="utf-8")
    for stmt in sql.split(";"):
        s = stmt.strip()
        if s and not s.startswith("--"):
            op.execute(s)


def downgrade():
    op.execute("DROP TABLE IF EXISTS m12.gov_risk_issue CASCADE")
    op.execute("DROP TABLE IF EXISTS m12.gov_milestone CASCADE")
    op.execute("DROP TABLE IF EXISTS m12.gov_program CASCADE")
    op.execute("DROP TABLE IF EXISTS m11.crm_service_ticket CASCADE")
    op.execute("DROP TABLE IF EXISTS m11.crm_shipment CASCADE")
    op.execute("DROP TABLE IF EXISTS m11.crm_customer_order CASCADE")
    op.execute("DROP TABLE IF EXISTS m10.hr_shift_roster CASCADE")
    op.execute("DROP TABLE IF EXISTS m10.fin_ar_ap CASCADE")
    op.execute("DROP TABLE IF EXISTS m10.fin_cost_object CASCADE")
    op.execute("DROP TABLE IF EXISTS m10.fin_voucher CASCADE")
    op.execute("DROP TABLE IF EXISTS m9.ot_security_incident CASCADE")
    op.execute("DROP TABLE IF EXISTS m9.ot_firewall_rule CASCADE")
    op.execute("DROP TABLE IF EXISTS m9.ot_asset CASCADE")
    op.execute("DROP TABLE IF EXISTS m8.ai_anomaly_alert CASCADE")
    op.execute("DROP TABLE IF EXISTS m8.ai_inference_log CASCADE")
    op.execute("DROP TABLE IF EXISTS m8.ai_model_registry CASCADE")
    op.execute("DROP TABLE IF EXISTS m7.md_quality_rule CASCADE")
    op.execute("DROP TABLE IF EXISTS m7.esb_route CASCADE")
    op.execute("DROP TABLE IF EXISTS m7.iot_tag CASCADE")
    op.execute("DROP TABLE IF EXISTS m6.eam_energy_meter CASCADE")
    op.execute("DROP TABLE IF EXISTS m6.eam_maintenance_order CASCADE")
    op.execute("DROP TABLE IF EXISTS m6.eam_asset CASCADE")
    op.execute("DROP TABLE IF EXISTS m5.qms_capa CASCADE")
    op.execute("DROP TABLE IF EXISTS m5.qms_defect CASCADE")
    op.execute("DROP TABLE IF EXISTS m5.qms_control_plan CASCADE")
    op.execute("DROP TABLE IF EXISTS m4.wms_delivery_order CASCADE")
    op.execute("DROP TABLE IF EXISTS m4.wms_inventory CASCADE")
    op.execute("DROP TABLE IF EXISTS m4.wms_location CASCADE")
    op.execute("DROP TABLE IF EXISTS m3.op_genealogy_edge CASCADE")
    op.execute("DROP TABLE IF EXISTS m3.op_operation_report CASCADE")
    op.execute("DROP TABLE IF EXISTS m3.op_routing CASCADE")
    op.execute("DROP TABLE IF EXISTS m2.plan_aps_schedule CASCADE")
    op.execute("DROP TABLE IF EXISTS m2.plan_supply_order CASCADE")
    op.execute("DROP TABLE IF EXISTS m2.plan_mrp_run CASCADE")
    op.execute("DROP TABLE IF EXISTS m2.plan_demand CASCADE")
    op.execute("DROP TABLE IF EXISTS m1.eng_npi_project CASCADE")
    op.execute("DROP TABLE IF EXISTS m1.eng_ecn CASCADE")
    op.execute("DROP TABLE IF EXISTS m1.eng_bom CASCADE")
    op.execute("DROP TABLE IF EXISTS m1.eng_document CASCADE")
