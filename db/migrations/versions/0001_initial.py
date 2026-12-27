"""0001 初始化集群参考 DDL（与 db/schema.sql 同源）

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-26
"""
from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

ROOT = Path(__file__).resolve().parents[3]
TABLES = [
    ("cfg", "cfg_change_log"), ("sec", "sec_audit_event"),
    ("m7", "kpi_fact"), ("m7", "kpi_definition"),
    ("m7", "if_reconciliation_log"), ("m7", "if_dead_letter"),
    ("m7", "if_message_inbox"), ("m7", "if_message_outbox"), ("m7", "if_contract_registry"),
    ("ts", "ts_measurement"),
    ("m6", "op_equipment_event"), ("m5", "op_quality_inspection"),
    ("m4", "op_material_transaction"), ("m3", "op_batch_trace"),
    ("m3", "op_batch"), ("m3", "op_work_order"),
    ("m7", "md_master_record"), ("m7", "md_data_object"), ("m7", "md_system_catalog"),
]
SCHEMAS = ["m1", "m2", "m3", "m4", "m5", "m6", "m7", "m8", "m9", "m10", "m11", "m12", "ts", "sec", "cfg"]


def upgrade():
    sql = (ROOT / "db" / "schema_core.sql").read_text(encoding="utf-8")
    # 逐语句执行，避免 psycopg 多语句参数冲突；DO $$ ... $$ 含分号需整块保留
    for stmt in _split_sql(sql):
        op.execute(stmt)


def downgrade():
    for schema, table in TABLES:
        op.execute(f"DROP TABLE IF EXISTS {schema}.{table} CASCADE")
    # 保留 schema 容器（12 域结构为集群约定），仅清空业务表


def _split_sql(sql: str) -> list[str]:
    import re
    sql = re.sub(r"^\s*--.*$", "", sql, flags=re.M)
    parts, buf, in_dollar = [], [], False
    for line in sql.splitlines():
        if "$$" in line:
            in_dollar = not in_dollar
        buf.append(line)
        if not in_dollar and line.rstrip().endswith(";"):
            s = "\n".join(buf).strip()
            if s and s != ";":
                parts.append(s)
            buf = []
    tail = "\n".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts
