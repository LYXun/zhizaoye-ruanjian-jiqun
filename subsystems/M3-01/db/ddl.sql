-- M3-01 模板子系统 · 业务表 DDL（与 db/schema.sql 的 m3 schema 对齐）
-- 单一事实源：db/data_model.yaml；本文件为子系统复制时的业务表子集基线
-- 零真实凭据；所有敏感字段仅登记分级，不写明文

CREATE SCHEMA IF NOT EXISTS m3;

-- 工单主表（状态机与乐观锁）
CREATE TABLE IF NOT EXISTS m3.tpl_work_order (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  work_order_no   VARCHAR(64) NOT NULL UNIQUE,
  plant_code      VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  line_code       VARCHAR(32),
  product_code    VARCHAR(64) NOT NULL,
  planned_qty     NUMERIC(18,6) NOT NULL CHECK (planned_qty > 0),
  produced_qty    NUMERIC(18,6) NOT NULL DEFAULT 0,
  status          VARCHAR(32) NOT NULL DEFAULT 'CREATED'
                  CHECK (status IN ('CREATED','RELEASED','IN_PROGRESS','COMPLETED','CLOSED','CANCELLED')),
  material_batches JSONB NOT NULL DEFAULT '[]'::jsonb,
  version         INTEGER NOT NULL DEFAULT 1,
  trace_id        VARCHAR(64),
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_tpl_work_order_status ON m3.tpl_work_order (status);

-- 工序报工（幂等键唯一约束）
CREATE TABLE IF NOT EXISTS m3.tpl_operation_report (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  work_order_no   VARCHAR(64) NOT NULL REFERENCES m3.tpl_work_order (work_order_no),
  operation_no    VARCHAR(32) NOT NULL,
  qty             NUMERIC(18,6) NOT NULL CHECK (qty > 0),
  batch_no        VARCHAR(64),
  operator        VARCHAR(64) NOT NULL DEFAULT '<待填>',
  idempotency_key VARCHAR(128) NOT NULL,
  request_hash    VARCHAR(64) NOT NULL,
  reported_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (idempotency_key)
);
CREATE INDEX IF NOT EXISTS idx_tpl_report_wo ON m3.tpl_operation_report (work_order_no);

-- 批次与正反向追溯关系
CREATE TABLE IF NOT EXISTS m3.tpl_batch (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  batch_no        VARCHAR(64) NOT NULL UNIQUE,
  work_order_no   VARCHAR(64) NOT NULL,
  parent_batch_no VARCHAR(64),
  operation_no    VARCHAR(32),
  qty             NUMERIC(18,6) NOT NULL DEFAULT 0,
  consumed_from   JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_tpl_batch_wo ON m3.tpl_batch (work_order_no);
CREATE INDEX IF NOT EXISTS idx_tpl_batch_parent ON m3.tpl_batch (parent_batch_no);

-- append-only 审计台账（禁止 UPDATE / DELETE）
CREATE TABLE IF NOT EXISTS m3.tpl_audit_ledger (
  id              BIGSERIAL PRIMARY KEY,
  category        VARCHAR(32) NOT NULL,
  actor_type      VARCHAR(24) NOT NULL,
  actor_id        VARCHAR(64) NOT NULL,
  action          VARCHAR(64) NOT NULL,
  target_type     VARCHAR(64) NOT NULL,
  target_id       VARCHAR(128) NOT NULL,
  contract_id     VARCHAR(16),
  result          VARCHAR(24) NOT NULL,
  trace_id        VARCHAR(64),
  occurred_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_tpl_audit_target ON m3.tpl_audit_ledger (target_id, occurred_at DESC);

COMMENT ON TABLE m3.tpl_work_order IS 'M3-01 模板：工单状态机与乐观锁';
COMMENT ON TABLE m3.tpl_operation_report IS 'M3-01 模板：工序报工与幂等';
COMMENT ON TABLE m3.tpl_batch IS 'M3-01 模板：批次正反向追溯';
COMMENT ON TABLE m3.tpl_audit_ledger IS 'M3-01 模板：append-only 审计台账';
