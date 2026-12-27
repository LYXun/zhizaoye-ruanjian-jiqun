-- 制造业软件集群 · 参考数据库种子 DDL（PostgreSQL 16 + TimescaleDB）
-- 说明：仅含结构与占位约束，不含任何真实凭据或内网地址。
-- 初始化：psql -f skeleton/db/schema.sql（dev/test）；生产由 Alembic 迁移链管理。

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- 按 12 业务域建立独立 schema（ADR-0009）；跨域禁止直接写表
DO $$
DECLARE d text;
BEGIN
  FOREACH d IN ARRAY ARRAY['m1','m2','m3','m4','m5','m6','m7','m8','m9','m10','m11','m12','ts','sec','cfg']
  LOOP
    EXECUTE format('CREATE SCHEMA IF NOT EXISTS %I', d);
  END LOOP;
END $$;

-- ============================================================
-- 1. 主数据与目录
-- ============================================================
CREATE TABLE IF NOT EXISTS m7.md_system_catalog (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  system_id       VARCHAR(16) NOT NULL UNIQUE,
  name            VARCHAR(128) NOT NULL,
  abbr            VARCHAR(32),
  category_code   VARCHAR(8) NOT NULL,
  layer_code      VARCHAR(8) NOT NULL,
  priority        VARCHAR(4) NOT NULL CHECK (priority IN ('P0','P1','P2')),
  owner_role      VARCHAR(128),
  metadata        JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  version         INTEGER NOT NULL DEFAULT 1,
  trace_id        VARCHAR(64)
);
COMMENT ON TABLE m7.md_system_catalog IS '180 系统元数据；种子来源 skeleton/data/project-manifest.yaml';

CREATE TABLE IF NOT EXISTS m7.md_data_object (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  object_name     VARCHAR(128) NOT NULL UNIQUE,
  object_en       VARCHAR(128),
  object_kind     VARCHAR(64),
  owner_system    VARCHAR(16),
  field_defs      JSONB NOT NULL DEFAULT '[]'::jsonb,
  dq_rules        JSONB NOT NULL DEFAULT '[]'::jsonb,
  pitfall         TEXT,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  version         INTEGER NOT NULL DEFAULT 1,
  trace_id        VARCHAR(64)
);
COMMENT ON TABLE m7.md_data_object IS '125 数据对象登记；种子来源 skeleton/data/master-data-registry.yaml';

CREATE TABLE IF NOT EXISTS m7.md_master_record (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  object_name     VARCHAR(128) NOT NULL,
  business_key    VARCHAR(128) NOT NULL,
  owner_system    VARCHAR(16) NOT NULL,
  plant_code      VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  payload         JSONB NOT NULL DEFAULT '{}'::jsonb,
  effective_from  TIMESTAMPTZ NOT NULL DEFAULT now(),
  effective_to    TIMESTAMPTZ,
  is_current      BOOLEAN NOT NULL DEFAULT true,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by      VARCHAR(64),
  version         INTEGER NOT NULL DEFAULT 1,
  trace_id        VARCHAR(64),
  UNIQUE (object_name, business_key, version)
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_md_master_current
  ON m7.md_master_record (object_name, business_key, plant_code) WHERE is_current;
CREATE INDEX IF NOT EXISTS idx_md_master_owner ON m7.md_master_record (owner_system);

-- ============================================================
-- 2. 运营事务（L3 执行域：工单 / 批次 / 追溯）
-- ============================================================
CREATE TABLE IF NOT EXISTS m3.op_work_order (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  work_order_no   VARCHAR(64) NOT NULL UNIQUE,
  plant_code      VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  line_code       VARCHAR(32),
  product_code    VARCHAR(64) NOT NULL,
  planned_qty     NUMERIC(18,6) NOT NULL DEFAULT 0,
  produced_qty    NUMERIC(18,6) NOT NULL DEFAULT 0,
  status          VARCHAR(32) NOT NULL DEFAULT 'CREATED',
  priority_code   VARCHAR(16),
  planned_start   TIMESTAMPTZ,
  planned_end     TIMESTAMPTZ,
  actual_start    TIMESTAMPTZ,
  actual_end      TIMESTAMPTZ,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by      VARCHAR(64),
  version         INTEGER NOT NULL DEFAULT 1,
  trace_id        VARCHAR(64)
);
CREATE INDEX IF NOT EXISTS idx_wo_status ON m3.op_work_order (plant_code, status, planned_start);

CREATE TABLE IF NOT EXISTS m3.op_batch (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  batch_no        VARCHAR(64) NOT NULL UNIQUE,
  work_order_no   VARCHAR(64) NOT NULL,
  parent_batch_no VARCHAR(64),
  product_code    VARCHAR(64) NOT NULL,
  qty             NUMERIC(18,6) NOT NULL DEFAULT 0,
  status          VARCHAR(32) NOT NULL DEFAULT 'OPEN',
  plant_code      VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by      VARCHAR(64),
  version         INTEGER NOT NULL DEFAULT 1,
  trace_id        VARCHAR(64)
);
CREATE INDEX IF NOT EXISTS idx_batch_wo ON m3.op_batch (work_order_no);

CREATE TABLE IF NOT EXISTS m3.op_batch_trace (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  batch_no        VARCHAR(64) NOT NULL,
  event_seq       BIGINT NOT NULL,
  event_type      VARCHAR(48) NOT NULL,
  aspect          VARCHAR(16) NOT NULL CHECK (aspect IN ('MAN','MACHINE','MATERIAL','METHOD','ENVIRONMENT','MEASURE')),
  ref_object      VARCHAR(128),
  ref_key         VARCHAR(128),
  payload         JSONB NOT NULL DEFAULT '{}'::jsonb,
  occurred_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
  plant_code      VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  trace_id        VARCHAR(64),
  UNIQUE (batch_no, event_seq)
);
CREATE INDEX IF NOT EXISTS idx_trace_occurred ON m3.op_batch_trace (batch_no, occurred_at);

CREATE TABLE IF NOT EXISTS m4.op_material_transaction (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  transaction_no  VARCHAR(64) NOT NULL UNIQUE,
  batch_no        VARCHAR(64),
  material_code   VARCHAR(64) NOT NULL,
  from_location   VARCHAR(64),
  to_location     VARCHAR(64),
  qty             NUMERIC(18,6) NOT NULL,
  uom             VARCHAR(16) NOT NULL,
  tx_type         VARCHAR(32) NOT NULL,
  occurred_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
  plant_code      VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  trace_id        VARCHAR(64)
);
CREATE INDEX IF NOT EXISTS idx_mat_tx_batch ON m4.op_material_transaction (batch_no, occurred_at);

CREATE TABLE IF NOT EXISTS m5.op_quality_inspection (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  inspection_no   VARCHAR(64) NOT NULL UNIQUE,
  batch_no        VARCHAR(64) NOT NULL,
  plan_code       VARCHAR(64),
  result          VARCHAR(24) NOT NULL CHECK (result IN ('PASS','FAIL','REWORK','SCRAP','PENDING')),
  defect_code     VARCHAR(64),
  inspector_role  VARCHAR(64),
  measured_values JSONB NOT NULL DEFAULT '{}'::jsonb,
  occurred_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
  plant_code      VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  trace_id        VARCHAR(64)
);
CREATE INDEX IF NOT EXISTS idx_qc_batch ON m5.op_quality_inspection (batch_no, occurred_at);

CREATE TABLE IF NOT EXISTS m6.op_equipment_event (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  event_no        VARCHAR(64) NOT NULL UNIQUE,
  asset_code      VARCHAR(64) NOT NULL,
  event_type      VARCHAR(32) NOT NULL,
  downtime_code   VARCHAR(32),
  started_at      TIMESTAMPTZ NOT NULL,
  ended_at        TIMESTAMPTZ,
  plant_code      VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  trace_id        VARCHAR(64)
);
CREATE INDEX IF NOT EXISTS idx_eq_event ON m6.op_equipment_event (asset_code, started_at);

-- ============================================================
-- 3. 时序数据（TimescaleDB hypertable）
-- ============================================================
CREATE TABLE IF NOT EXISTS ts.ts_measurement (
  measured_at     TIMESTAMPTZ NOT NULL,
  plant_code      VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  asset_code      VARCHAR(64) NOT NULL,
  metric_code     VARCHAR(64) NOT NULL,
  value_num       DOUBLE PRECISION,
  value_text      VARCHAR(128),
  uom             VARCHAR(16),
  quality_flag    VARCHAR(16) DEFAULT 'GOOD',
  batch_no        VARCHAR(64),
  trace_id        VARCHAR(64),
  PRIMARY KEY (measured_at, asset_code, metric_code)
);
SELECT create_hypertable('ts.ts_measurement', 'measured_at', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS idx_ts_batch ON ts.ts_measurement (batch_no, measured_at DESC);

-- ============================================================
-- 4. 集成契约 · Outbox / Inbox / 死信 / 对账
-- ============================================================
CREATE TABLE IF NOT EXISTS m7.if_contract_registry (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  contract_id     VARCHAR(16) NOT NULL UNIQUE, -- IF-0001 .. IF-0805
  from_system     VARCHAR(16) NOT NULL,
  to_system       VARCHAR(16) NOT NULL,
  contract_version VARCHAR(16) NOT NULL DEFAULT '1.0.0',
  mode            VARCHAR(24) NOT NULL DEFAULT 'EVENT',
  field_mapping   JSONB NOT NULL DEFAULT '{}'::jsonb,
  checklist       JSONB NOT NULL DEFAULT '{}'::jsonb,
  status          VARCHAR(24) NOT NULL DEFAULT 'DRAFT',
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  version         INTEGER NOT NULL DEFAULT 1,
  trace_id        VARCHAR(64)
);
CREATE INDEX IF NOT EXISTS idx_if_pair ON m7.if_contract_registry (from_system, to_system);

CREATE TABLE IF NOT EXISTS m7.if_message_outbox (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  contract_id     VARCHAR(16) NOT NULL,
  idempotency_key VARCHAR(128) NOT NULL,
  event_type      VARCHAR(128) NOT NULL,
  payload         JSONB NOT NULL,
  status          VARCHAR(24) NOT NULL DEFAULT 'PENDING',
  retry_count     INTEGER NOT NULL DEFAULT 0,
  next_attempt_at TIMESTAMPTZ,
  published_at    TIMESTAMPTZ,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  trace_id        VARCHAR(64),
  UNIQUE (contract_id, idempotency_key)
);
CREATE INDEX IF NOT EXISTS idx_outbox_pending ON m7.if_message_outbox (status, next_attempt_at);

CREATE TABLE IF NOT EXISTS m7.if_message_inbox (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  contract_id     VARCHAR(16) NOT NULL,
  idempotency_key VARCHAR(128) NOT NULL,
  event_type      VARCHAR(128) NOT NULL,
  payload         JSONB NOT NULL,
  status          VARCHAR(24) NOT NULL DEFAULT 'RECEIVED',
  processed_at    TIMESTAMPTZ,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  trace_id        VARCHAR(64),
  UNIQUE (contract_id, idempotency_key)
);

CREATE TABLE IF NOT EXISTS m7.if_dead_letter (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  contract_id     VARCHAR(16) NOT NULL,
  message_id      VARCHAR(128) NOT NULL UNIQUE,
  reason_code     VARCHAR(64) NOT NULL,
  payload         JSONB NOT NULL,
  resolved_at     TIMESTAMPTZ,
  resolution_note TEXT,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  trace_id        VARCHAR(64)
);

CREATE TABLE IF NOT EXISTS m7.if_reconciliation_log (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  contract_id     VARCHAR(16) NOT NULL,
  window_start    TIMESTAMPTZ NOT NULL,
  window_end      TIMESTAMPTZ NOT NULL,
  source_count    BIGINT NOT NULL DEFAULT 0,
  target_count    BIGINT NOT NULL DEFAULT 0,
  diff_count      BIGINT NOT NULL DEFAULT 0,
  diff_detail     JSONB NOT NULL DEFAULT '{}'::jsonb,
  status          VARCHAR(24) NOT NULL DEFAULT 'PENDING',
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (contract_id, window_start)
);

-- ============================================================
-- 5. 指标 · 审计 · 配置变更
-- ============================================================
CREATE TABLE IF NOT EXISTS m7.kpi_definition (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  kpi_code        VARCHAR(64) NOT NULL UNIQUE,
  formula         TEXT NOT NULL,
  unit            VARCHAR(32),
  direction       VARCHAR(16),
  pitfall         TEXT,
  version         VARCHAR(16) NOT NULL DEFAULT '1.0.0',
  approved_by_role VARCHAR(64),
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE m7.kpi_definition IS '79 KPI 口径；种子来源 skeleton/data/kpi-standard-baseline.yaml';

CREATE TABLE IF NOT EXISTS m7.kpi_fact (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  kpi_code        VARCHAR(64) NOT NULL,
  plant_code      VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  dim_key         VARCHAR(128) NOT NULL DEFAULT 'ALL',
  period_start    TIMESTAMPTZ NOT NULL,
  period_end      TIMESTAMPTZ NOT NULL,
  value_num       NUMERIC(18,6) NOT NULL,
  uom             VARCHAR(32),
  calc_version    VARCHAR(16) NOT NULL DEFAULT '1.0.0',
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (kpi_code, plant_code, dim_key, period_start, calc_version)
);

CREATE TABLE IF NOT EXISTS sec.sec_audit_event (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  event_id        VARCHAR(128) NOT NULL UNIQUE,
  event_category  VARCHAR(48) NOT NULL,
  actor_type      VARCHAR(24) NOT NULL,
  actor_id        VARCHAR(128) NOT NULL,
  action          VARCHAR(64) NOT NULL,
  target_type     VARCHAR(64),
  target_id       VARCHAR(128),
  contract_id     VARCHAR(16),
  result          VARCHAR(24) NOT NULL,
  detail          JSONB NOT NULL DEFAULT '{}'::jsonb,
  occurred_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
  trace_id        VARCHAR(64)
);
CREATE INDEX IF NOT EXISTS idx_audit_occurred ON sec.sec_audit_event (occurred_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_actor ON sec.sec_audit_event (actor_id, occurred_at DESC);
-- append-only 约束：生产角色仅授予 INSERT/SELECT
REVOKE UPDATE, DELETE ON sec.sec_audit_event FROM PUBLIC;

CREATE TABLE IF NOT EXISTS cfg.cfg_change_log (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  change_id       VARCHAR(64) NOT NULL UNIQUE,
  env             VARCHAR(24) NOT NULL,
  config_key      VARCHAR(128) NOT NULL,
  old_ref         VARCHAR(128),
  new_ref         VARCHAR(128),
  approved_by_role VARCHAR(64),
  applied_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  trace_id        VARCHAR(64)
);
