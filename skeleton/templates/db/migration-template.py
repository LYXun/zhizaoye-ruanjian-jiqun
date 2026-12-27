# -*- coding: utf-8 -*-
"""Alembic 迁移脚本种子（对应 skeleton/11 与 ADR-0003）。

要求：upgrade / downgrade 双向可运行；禁止破坏性 DROP 未兼容过渡；
所有变更先在 dev/test 演练并记录回滚耗时。
"""
from alembic import op
import sqlalchemy as sa

revision = "<REVISION_ID>"
down_revision = "<PREV_REVISION_ID>"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "<domain_table>",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("business_key", sa.String(128), nullable=False),
        sa.Column("plant_code", sa.String(32), server_default="DEFAULT", nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_by", sa.String(64), nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("trace_id", sa.String(64)),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("business_key", "plant_code", name="uq_domain_business_key"),
        schema="<m1..m12>",
    )
    op.create_index("ix_domain_created_at", "<domain_table>", ["created_at"], schema="<m1..m12>")


def downgrade() -> None:
    op.drop_index("ix_domain_created_at", "<domain_table>", schema="<m1..m12>")
    op.drop_table("<domain_table>", schema="<m1..m12>")
