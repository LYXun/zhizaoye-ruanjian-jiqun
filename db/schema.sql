-- 自动生成 · 由 scripts/build_data_model.py 从 db/data_model.yaml 派生，请勿手改
-- 制造业软件集群 v2.0 全量 DDL：核心 19 表 + 12 域 39 表（PostgreSQL 16 + TimescaleDB）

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

-- 自动生成 · 由 scripts/build_data_model.py 从 db/data_model.yaml 派生，请勿手改

-- 12 业务域核心业务表（ADR-0003 / ADR-0009）；统一审计列与工厂内业务键唯一


-- ============================================================
-- M1 研发设计与产品工程（域端口 21001；主责 研发中心 / 工艺部）
-- ============================================================
CREATE TABLE IF NOT EXISTS m1.eng_document (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  doc_no             VARCHAR(64),
  doc_type           VARCHAR(32),
  title              VARCHAR(256),
  product_code       VARCHAR(64),
  doc_version        VARCHAR(32),
  revision_state     VARCHAR(24),
  file_ref           VARCHAR(256),
  UNIQUE (plant_code, doc_no)
);
COMMENT ON TABLE m1.eng_document IS '图文档与 CAD 模型版本登记（M1-01/M1-03）';
CREATE INDEX IF NOT EXISTS idx_m1_eng_document_product_code ON m1.eng_document (product_code);
CREATE INDEX IF NOT EXISTS idx_m1_eng_document_revision_state ON m1.eng_document (revision_state);

CREATE TABLE IF NOT EXISTS m1.eng_bom (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  bom_no             VARCHAR(64),
  parent_code        VARCHAR(64),
  child_code         VARCHAR(64),
  qty_per            NUMERIC(18,6),
  bom_type           VARCHAR(16),
  ecn_no             VARCHAR(64),
  status             VARCHAR(24),
  UNIQUE (plant_code, bom_no)
);
COMMENT ON TABLE m1.eng_bom IS 'EBOM/MBOM 层级行（M1-01/M1-06）';
CREATE INDEX IF NOT EXISTS idx_m1_eng_bom_parent_code ON m1.eng_bom (parent_code);
CREATE INDEX IF NOT EXISTS idx_m1_eng_bom_child_code ON m1.eng_bom (child_code);
CREATE INDEX IF NOT EXISTS idx_m1_eng_bom_status ON m1.eng_bom (status);

CREATE TABLE IF NOT EXISTS m1.eng_ecn (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  ecn_no             VARCHAR(64),
  change_type        VARCHAR(24),
  affected_item      VARCHAR(128),
  reason             TEXT,
  status             VARCHAR(24),
  effective_at       TIMESTAMPTZ,
  UNIQUE (plant_code, ecn_no)
);
COMMENT ON TABLE m1.eng_ecn IS '工程变更单 ECR/ECO/ECN（M1-14）';
CREATE INDEX IF NOT EXISTS idx_m1_eng_ecn_status ON m1.eng_ecn (status);
CREATE INDEX IF NOT EXISTS idx_m1_eng_ecn_effective_at ON m1.eng_ecn (effective_at);

CREATE TABLE IF NOT EXISTS m1.eng_npi_project (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  project_no         VARCHAR(64),
  product_code       VARCHAR(64),
  phase              VARCHAR(32),
  gate_code          VARCHAR(16),
  owner_role         VARCHAR(64),
  due_at             TIMESTAMPTZ,
  UNIQUE (plant_code, project_no)
);
COMMENT ON TABLE m1.eng_npi_project IS '新品导入 NPI 与阶段门禁（M1-11）';
CREATE INDEX IF NOT EXISTS idx_m1_eng_npi_project_product_code ON m1.eng_npi_project (product_code);
CREATE INDEX IF NOT EXISTS idx_m1_eng_npi_project_gate_code ON m1.eng_npi_project (gate_code);

-- ============================================================
-- M2 计划与供应链（域端口 21002；主责 计划部 / 采购部）
-- ============================================================
CREATE TABLE IF NOT EXISTS m2.plan_demand (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  demand_no          VARCHAR(64),
  source_system      VARCHAR(16),
  product_code       VARCHAR(64),
  qty                NUMERIC(18,6),
  due_at             TIMESTAMPTZ,
  status             VARCHAR(24),
  UNIQUE (plant_code, demand_no)
);
COMMENT ON TABLE m2.plan_demand IS '客户需求与预测（M2-01/M2-02）';
CREATE INDEX IF NOT EXISTS idx_m2_plan_demand_product_code ON m2.plan_demand (product_code);
CREATE INDEX IF NOT EXISTS idx_m2_plan_demand_status ON m2.plan_demand (status);
CREATE INDEX IF NOT EXISTS idx_m2_plan_demand_due_at ON m2.plan_demand (due_at);

CREATE TABLE IF NOT EXISTS m2.plan_mrp_run (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  run_no             VARCHAR(64),
  horizon_start      TIMESTAMPTZ,
  horizon_end        TIMESTAMPTZ,
  status             VARCHAR(24),
  shortage_count     INTEGER,
  result_ref         VARCHAR(128),
  UNIQUE (plant_code, run_no)
);
COMMENT ON TABLE m2.plan_mrp_run IS 'MRP 运算批次与 shortage 汇总（M2-02）';
CREATE INDEX IF NOT EXISTS idx_m2_plan_mrp_run_status ON m2.plan_mrp_run (status);
CREATE INDEX IF NOT EXISTS idx_m2_plan_mrp_run_horizon_start ON m2.plan_mrp_run (horizon_start);

CREATE TABLE IF NOT EXISTS m2.plan_supply_order (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  order_no           VARCHAR(64),
  item_code          VARCHAR(64),
  qty                NUMERIC(18,6),
  supplier_code      VARCHAR(64),
  promised_at        TIMESTAMPTZ,
  status             VARCHAR(24),
  UNIQUE (plant_code, order_no)
);
COMMENT ON TABLE m2.plan_supply_order IS '采购与委外订单（M2-01）';
CREATE INDEX IF NOT EXISTS idx_m2_plan_supply_order_item_code ON m2.plan_supply_order (item_code);
CREATE INDEX IF NOT EXISTS idx_m2_plan_supply_order_supplier_code ON m2.plan_supply_order (supplier_code);
CREATE INDEX IF NOT EXISTS idx_m2_plan_supply_order_status ON m2.plan_supply_order (status);

CREATE TABLE IF NOT EXISTS m2.plan_aps_schedule (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  schedule_no        VARCHAR(64),
  work_order_no      VARCHAR(64),
  line_code          VARCHAR(32),
  planned_start      TIMESTAMPTZ,
  planned_end        TIMESTAMPTZ,
  status             VARCHAR(24),
  UNIQUE (plant_code, schedule_no)
);
COMMENT ON TABLE m2.plan_aps_schedule IS 'APS 有限产能排程（M2-03）';
CREATE INDEX IF NOT EXISTS idx_m2_plan_aps_schedule_work_order_no ON m2.plan_aps_schedule (work_order_no);
CREATE INDEX IF NOT EXISTS idx_m2_plan_aps_schedule_line_code ON m2.plan_aps_schedule (line_code);
CREATE INDEX IF NOT EXISTS idx_m2_plan_aps_schedule_status ON m2.plan_aps_schedule (status);

-- ============================================================
-- M3 生产运营与制造执行（域端口 21003；主责 制造部 / 生产运营中心）
-- ============================================================
CREATE TABLE IF NOT EXISTS m3.op_routing (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  routing_no         VARCHAR(64),
  product_code       VARCHAR(64),
  operation_no       VARCHAR(32),
  work_center        VARCHAR(64),
  std_minutes        NUMERIC(12,3),
  status             VARCHAR(24),
  UNIQUE (plant_code, routing_no)
);
COMMENT ON TABLE m3.op_routing IS '工艺路线与工序工时（M1-06/M3-01）';
CREATE INDEX IF NOT EXISTS idx_m3_op_routing_product_code ON m3.op_routing (product_code);
CREATE INDEX IF NOT EXISTS idx_m3_op_routing_operation_no ON m3.op_routing (operation_no);
CREATE INDEX IF NOT EXISTS idx_m3_op_routing_status ON m3.op_routing (status);

CREATE TABLE IF NOT EXISTS m3.op_operation_report (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  report_no          VARCHAR(64),
  work_order_no      VARCHAR(64),
  operation_no       VARCHAR(32),
  qty                NUMERIC(18,6),
  batch_no           VARCHAR(64),
  operator           VARCHAR(64),
  report_state       VARCHAR(24),
  UNIQUE (plant_code, report_no)
);
COMMENT ON TABLE m3.op_operation_report IS '工序报工记录（M3-01，CH-06）';
CREATE INDEX IF NOT EXISTS idx_m3_op_operation_report_work_order_no ON m3.op_operation_report (work_order_no);
CREATE INDEX IF NOT EXISTS idx_m3_op_operation_report_operation_no ON m3.op_operation_report (operation_no);
CREATE INDEX IF NOT EXISTS idx_m3_op_operation_report_batch_no ON m3.op_operation_report (batch_no);

CREATE TABLE IF NOT EXISTS m3.op_genealogy_edge (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  edge_no            VARCHAR(64),
  parent_batch_no    VARCHAR(64),
  child_batch_no     VARCHAR(64),
  relation_type      VARCHAR(24),
  qty                NUMERIC(18,6),
  occurred_at        TIMESTAMPTZ,
  edge_state         VARCHAR(16),
  UNIQUE (plant_code, edge_no)
);
COMMENT ON TABLE m3.op_genealogy_edge IS '批次谱系关系边（M3-09，CH-08）';
CREATE INDEX IF NOT EXISTS idx_m3_op_genealogy_edge_parent_batch_no ON m3.op_genealogy_edge (parent_batch_no);
CREATE INDEX IF NOT EXISTS idx_m3_op_genealogy_edge_child_batch_no ON m3.op_genealogy_edge (child_batch_no);
CREATE INDEX IF NOT EXISTS idx_m3_op_genealogy_edge_relation_type ON m3.op_genealogy_edge (relation_type);

-- ============================================================
-- M4 仓储物流与场内配送（域端口 21004；主责 物流部 / 仓储中心）
-- ============================================================
CREATE TABLE IF NOT EXISTS m4.wms_location (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  location_code      VARCHAR(64),
  warehouse_code     VARCHAR(32),
  zone_code          VARCHAR(32),
  storage_type       VARCHAR(24),
  capacity_qty       NUMERIC(18,6),
  status             VARCHAR(24),
  UNIQUE (plant_code, location_code)
);
COMMENT ON TABLE m4.wms_location IS '仓库库位主数据（M4-01）';
CREATE INDEX IF NOT EXISTS idx_m4_wms_location_warehouse_code ON m4.wms_location (warehouse_code);
CREATE INDEX IF NOT EXISTS idx_m4_wms_location_zone_code ON m4.wms_location (zone_code);
CREATE INDEX IF NOT EXISTS idx_m4_wms_location_status ON m4.wms_location (status);

CREATE TABLE IF NOT EXISTS m4.wms_inventory (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  inventory_no       VARCHAR(64),
  material_code      VARCHAR(64),
  batch_no           VARCHAR(64),
  location_code      VARCHAR(64),
  qty_on_hand        NUMERIC(18,6),
  qty_reserved       NUMERIC(18,6),
  stock_state        VARCHAR(24),
  UNIQUE (plant_code, inventory_no)
);
COMMENT ON TABLE m4.wms_inventory IS '批次库存与可用量（M4-01，FIFO）';
CREATE INDEX IF NOT EXISTS idx_m4_wms_inventory_material_code ON m4.wms_inventory (material_code);
CREATE INDEX IF NOT EXISTS idx_m4_wms_inventory_batch_no ON m4.wms_inventory (batch_no);
CREATE INDEX IF NOT EXISTS idx_m4_wms_inventory_location_code ON m4.wms_inventory (location_code);

CREATE TABLE IF NOT EXISTS m4.wms_delivery_order (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  delivery_no        VARCHAR(64),
  work_order_no      VARCHAR(64),
  material_code      VARCHAR(64),
  qty                NUMERIC(18,6),
  to_location        VARCHAR(64),
  status             VARCHAR(24),
  UNIQUE (plant_code, delivery_no)
);
COMMENT ON TABLE m4.wms_delivery_order IS '线边配送单（M4-01，CH-06）';
CREATE INDEX IF NOT EXISTS idx_m4_wms_delivery_order_work_order_no ON m4.wms_delivery_order (work_order_no);
CREATE INDEX IF NOT EXISTS idx_m4_wms_delivery_order_material_code ON m4.wms_delivery_order (material_code);
CREATE INDEX IF NOT EXISTS idx_m4_wms_delivery_order_status ON m4.wms_delivery_order (status);

-- ============================================================
-- M5 质量与实验室（域端口 21005；主责 质量部 / 实验室）
-- ============================================================
CREATE TABLE IF NOT EXISTS m5.qms_control_plan (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  plan_no            VARCHAR(64),
  product_code       VARCHAR(64),
  operation_no       VARCHAR(32),
  char_code          VARCHAR(64),
  spec_min           NUMERIC(18,6),
  spec_max           NUMERIC(18,6),
  sample_size        INTEGER,
  status             VARCHAR(24),
  UNIQUE (plant_code, plan_no)
);
COMMENT ON TABLE m5.qms_control_plan IS '检验计划与公差（M5-01）';
CREATE INDEX IF NOT EXISTS idx_m5_qms_control_plan_product_code ON m5.qms_control_plan (product_code);
CREATE INDEX IF NOT EXISTS idx_m5_qms_control_plan_operation_no ON m5.qms_control_plan (operation_no);
CREATE INDEX IF NOT EXISTS idx_m5_qms_control_plan_status ON m5.qms_control_plan (status);

CREATE TABLE IF NOT EXISTS m5.qms_defect (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  defect_no          VARCHAR(64),
  batch_no           VARCHAR(64),
  defect_code        VARCHAR(64),
  severity           VARCHAR(24),
  qty                NUMERIC(18,6),
  disposition        VARCHAR(24),
  UNIQUE (plant_code, defect_no)
);
COMMENT ON TABLE m5.qms_defect IS '缺陷与不合格品处置（M5-01）';
CREATE INDEX IF NOT EXISTS idx_m5_qms_defect_batch_no ON m5.qms_defect (batch_no);
CREATE INDEX IF NOT EXISTS idx_m5_qms_defect_defect_code ON m5.qms_defect (defect_code);
CREATE INDEX IF NOT EXISTS idx_m5_qms_defect_disposition ON m5.qms_defect (disposition);

CREATE TABLE IF NOT EXISTS m5.qms_capa (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  capa_no            VARCHAR(64),
  source_defect_no   VARCHAR(64),
  root_cause         TEXT,
  action_plan        TEXT,
  status             VARCHAR(24),
  due_at             TIMESTAMPTZ,
  UNIQUE (plant_code, capa_no)
);
COMMENT ON TABLE m5.qms_capa IS '8D / CAPA 纠正预防措施闭环（M5-01）';
CREATE INDEX IF NOT EXISTS idx_m5_qms_capa_source_defect_no ON m5.qms_capa (source_defect_no);
CREATE INDEX IF NOT EXISTS idx_m5_qms_capa_status ON m5.qms_capa (status);
CREATE INDEX IF NOT EXISTS idx_m5_qms_capa_due_at ON m5.qms_capa (due_at);

-- ============================================================
-- M6 设备资产与能源（域端口 21006；主责 设备部 / 能源管理）
-- ============================================================
CREATE TABLE IF NOT EXISTS m6.eam_asset (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  asset_code         VARCHAR(64),
  asset_name         VARCHAR(128),
  asset_type         VARCHAR(32),
  line_code          VARCHAR(32),
  install_at         TIMESTAMPTZ,
  status             VARCHAR(24),
  UNIQUE (plant_code, asset_code)
);
COMMENT ON TABLE m6.eam_asset IS '设备资产台账（M6-02）';
CREATE INDEX IF NOT EXISTS idx_m6_eam_asset_asset_type ON m6.eam_asset (asset_type);
CREATE INDEX IF NOT EXISTS idx_m6_eam_asset_line_code ON m6.eam_asset (line_code);
CREATE INDEX IF NOT EXISTS idx_m6_eam_asset_status ON m6.eam_asset (status);

CREATE TABLE IF NOT EXISTS m6.eam_maintenance_order (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  mo_no              VARCHAR(64),
  asset_code         VARCHAR(64),
  mo_type            VARCHAR(24),
  downtime_code      VARCHAR(32),
  status             VARCHAR(24),
  planned_at         TIMESTAMPTZ,
  UNIQUE (plant_code, mo_no)
);
COMMENT ON TABLE m6.eam_maintenance_order IS '设备维保工单与停机归因（M6-02）';
CREATE INDEX IF NOT EXISTS idx_m6_eam_maintenance_order_asset_code ON m6.eam_maintenance_order (asset_code);
CREATE INDEX IF NOT EXISTS idx_m6_eam_maintenance_order_status ON m6.eam_maintenance_order (status);
CREATE INDEX IF NOT EXISTS idx_m6_eam_maintenance_order_planned_at ON m6.eam_maintenance_order (planned_at);

CREATE TABLE IF NOT EXISTS m6.eam_energy_meter (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  meter_no           VARCHAR(64),
  asset_code         VARCHAR(64),
  energy_type        VARCHAR(24),
  uom                VARCHAR(16),
  reading_num        NUMERIC(18,6),
  measured_at        TIMESTAMPTZ,
  UNIQUE (plant_code, meter_no)
);
COMMENT ON TABLE m6.eam_energy_meter IS '能源计量读数（M6-04）';
CREATE INDEX IF NOT EXISTS idx_m6_eam_energy_meter_asset_code ON m6.eam_energy_meter (asset_code);
CREATE INDEX IF NOT EXISTS idx_m6_eam_energy_meter_energy_type ON m6.eam_energy_meter (energy_type);
CREATE INDEX IF NOT EXISTS idx_m6_eam_energy_meter_measured_at ON m6.eam_energy_meter (measured_at);

-- ============================================================
-- M7 工业数据与集成底座（域端口 21007；主责 数据治理部 / 平台工程）
-- ============================================================
CREATE TABLE IF NOT EXISTS m7.iot_tag (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  tag_code           VARCHAR(64),
  asset_code         VARCHAR(64),
  metric_code        VARCHAR(64),
  protocol           VARCHAR(32),
  uom                VARCHAR(16),
  sample_interval_ms INTEGER,
  status             VARCHAR(24),
  UNIQUE (plant_code, tag_code)
);
COMMENT ON TABLE m7.iot_tag IS '采集测点字典（M7-01/M6-04）';
CREATE INDEX IF NOT EXISTS idx_m7_iot_tag_asset_code ON m7.iot_tag (asset_code);
CREATE INDEX IF NOT EXISTS idx_m7_iot_tag_metric_code ON m7.iot_tag (metric_code);
CREATE INDEX IF NOT EXISTS idx_m7_iot_tag_status ON m7.iot_tag (status);

CREATE TABLE IF NOT EXISTS m7.esb_route (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  route_no           VARCHAR(64),
  contract_id        VARCHAR(16),
  source_system      VARCHAR(16),
  target_system      VARCHAR(16),
  mode               VARCHAR(24),
  status             VARCHAR(24),
  UNIQUE (plant_code, route_no)
);
COMMENT ON TABLE m7.esb_route IS '集成路由与契约绑定（M7-10）';
CREATE INDEX IF NOT EXISTS idx_m7_esb_route_contract_id ON m7.esb_route (contract_id);
CREATE INDEX IF NOT EXISTS idx_m7_esb_route_status ON m7.esb_route (status);

CREATE TABLE IF NOT EXISTS m7.md_quality_rule (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  rule_no            VARCHAR(64),
  object_name        VARCHAR(128),
  field_name         VARCHAR(64),
  rule_type          VARCHAR(32),
  severity           VARCHAR(16),
  status             VARCHAR(24),
  UNIQUE (plant_code, rule_no)
);
COMMENT ON TABLE m7.md_quality_rule IS '主数据质量规则（M7-09）';
CREATE INDEX IF NOT EXISTS idx_m7_md_quality_rule_object_name ON m7.md_quality_rule (object_name);
CREATE INDEX IF NOT EXISTS idx_m7_md_quality_rule_severity ON m7.md_quality_rule (severity);
CREATE INDEX IF NOT EXISTS idx_m7_md_quality_rule_status ON m7.md_quality_rule (status);

-- ============================================================
-- M8 智能应用与工业AI（域端口 21008；主责 数字化创新部 / 数据科学）
-- ============================================================
CREATE TABLE IF NOT EXISTS m8.ai_model_registry (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  model_no           VARCHAR(64),
  model_type         VARCHAR(32),
  domain_code        VARCHAR(8),
  model_version      VARCHAR(32),
  accuracy_num       NUMERIC(8,5),
  status             VARCHAR(24),
  UNIQUE (plant_code, model_no)
);
COMMENT ON TABLE m8.ai_model_registry IS '工业 AI 模型登记与版本（M8）';
CREATE INDEX IF NOT EXISTS idx_m8_ai_model_registry_domain_code ON m8.ai_model_registry (domain_code);
CREATE INDEX IF NOT EXISTS idx_m8_ai_model_registry_status ON m8.ai_model_registry (status);

CREATE TABLE IF NOT EXISTS m8.ai_inference_log (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  inference_no       VARCHAR(64),
  model_no           VARCHAR(64),
  input_ref          VARCHAR(128),
  output_ref         VARCHAR(128),
  latency_ms         INTEGER,
  status             VARCHAR(24),
  UNIQUE (plant_code, inference_no)
);
COMMENT ON TABLE m8.ai_inference_log IS '模型推理调用日志';
CREATE INDEX IF NOT EXISTS idx_m8_ai_inference_log_model_no ON m8.ai_inference_log (model_no);
CREATE INDEX IF NOT EXISTS idx_m8_ai_inference_log_status ON m8.ai_inference_log (status);

CREATE TABLE IF NOT EXISTS m8.ai_anomaly_alert (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  alert_no           VARCHAR(64),
  model_no           VARCHAR(64),
  asset_code         VARCHAR(64),
  severity           VARCHAR(16),
  status             VARCHAR(24),
  detected_at        TIMESTAMPTZ,
  UNIQUE (plant_code, alert_no)
);
COMMENT ON TABLE m8.ai_anomaly_alert IS 'AI 异常与质量预警';
CREATE INDEX IF NOT EXISTS idx_m8_ai_anomaly_alert_model_no ON m8.ai_anomaly_alert (model_no);
CREATE INDEX IF NOT EXISTS idx_m8_ai_anomaly_alert_severity ON m8.ai_anomaly_alert (severity);
CREATE INDEX IF NOT EXISTS idx_m8_ai_anomaly_alert_status ON m8.ai_anomaly_alert (status);

-- ============================================================
-- M9 工厂基础设施与OT安全（域端口 21009；主责 信息安全部 / OT 运维）
-- ============================================================
CREATE TABLE IF NOT EXISTS m9.ot_asset (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  ot_asset_code      VARCHAR(64),
  asset_name         VARCHAR(128),
  zone_code          VARCHAR(32),
  vendor             VARCHAR(64),
  firmware_ver       VARCHAR(64),
  status             VARCHAR(24),
  UNIQUE (plant_code, ot_asset_code)
);
COMMENT ON TABLE m9.ot_asset IS 'OT 资产清单与分区（M9-01）';
CREATE INDEX IF NOT EXISTS idx_m9_ot_asset_zone_code ON m9.ot_asset (zone_code);
CREATE INDEX IF NOT EXISTS idx_m9_ot_asset_status ON m9.ot_asset (status);

CREATE TABLE IF NOT EXISTS m9.ot_firewall_rule (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  rule_no            VARCHAR(64),
  src_zone           VARCHAR(32),
  dst_zone           VARCHAR(32),
  protocol           VARCHAR(16),
  port_num           INTEGER,
  action             VARCHAR(16),
  status             VARCHAR(24),
  UNIQUE (plant_code, rule_no)
);
COMMENT ON TABLE m9.ot_firewall_rule IS '跨区白名单策略（M9-01，infra/network-zones）';
CREATE INDEX IF NOT EXISTS idx_m9_ot_firewall_rule_src_zone ON m9.ot_firewall_rule (src_zone);
CREATE INDEX IF NOT EXISTS idx_m9_ot_firewall_rule_dst_zone ON m9.ot_firewall_rule (dst_zone);
CREATE INDEX IF NOT EXISTS idx_m9_ot_firewall_rule_status ON m9.ot_firewall_rule (status);

CREATE TABLE IF NOT EXISTS m9.ot_security_incident (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  incident_no        VARCHAR(64),
  ot_asset_code      VARCHAR(64),
  severity           VARCHAR(16),
  status             VARCHAR(24),
  detected_at        TIMESTAMPTZ,
  UNIQUE (plant_code, incident_no)
);
COMMENT ON TABLE m9.ot_security_incident IS 'OT 安全事件与取证（M9-01）';
CREATE INDEX IF NOT EXISTS idx_m9_ot_security_incident_ot_asset_code ON m9.ot_security_incident (ot_asset_code);
CREATE INDEX IF NOT EXISTS idx_m9_ot_security_incident_severity ON m9.ot_security_incident (severity);
CREATE INDEX IF NOT EXISTS idx_m9_ot_security_incident_status ON m9.ot_security_incident (status);

-- ============================================================
-- M10 运营管理与财经人力（域端口 21010；主责 财务部 / 人力资源部）
-- ============================================================
CREATE TABLE IF NOT EXISTS m10.fin_voucher (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  voucher_no         VARCHAR(64),
  voucher_type       VARCHAR(24),
  period             VARCHAR(16),
  debit_amt          NUMERIC(18,6),
  credit_amt         NUMERIC(18,6),
  status             VARCHAR(24),
  posted_at          TIMESTAMPTZ,
  UNIQUE (plant_code, voucher_no)
);
COMMENT ON TABLE m10.fin_voucher IS '财务凭证（M10-01）';
CREATE INDEX IF NOT EXISTS idx_m10_fin_voucher_period ON m10.fin_voucher (period);
CREATE INDEX IF NOT EXISTS idx_m10_fin_voucher_status ON m10.fin_voucher (status);

CREATE TABLE IF NOT EXISTS m10.fin_cost_object (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  cost_no            VARCHAR(64),
  work_order_no      VARCHAR(64),
  cost_type          VARCHAR(24),
  amount_num         NUMERIC(18,6),
  uom                VARCHAR(16),
  status             VARCHAR(24),
  UNIQUE (plant_code, cost_no)
);
COMMENT ON TABLE m10.fin_cost_object IS '工单/产品成本对象（M10-01，CH-06）';
CREATE INDEX IF NOT EXISTS idx_m10_fin_cost_object_work_order_no ON m10.fin_cost_object (work_order_no);
CREATE INDEX IF NOT EXISTS idx_m10_fin_cost_object_cost_type ON m10.fin_cost_object (cost_type);
CREATE INDEX IF NOT EXISTS idx_m10_fin_cost_object_status ON m10.fin_cost_object (status);

CREATE TABLE IF NOT EXISTS m10.fin_ar_ap (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  bill_no            VARCHAR(64),
  bill_type          VARCHAR(16),
  partner_code       VARCHAR(64),
  amount_num         NUMERIC(18,6),
  due_at             TIMESTAMPTZ,
  status             VARCHAR(24),
  UNIQUE (plant_code, bill_no)
);
COMMENT ON TABLE m10.fin_ar_ap IS '应收应付单据';
CREATE INDEX IF NOT EXISTS idx_m10_fin_ar_ap_bill_type ON m10.fin_ar_ap (bill_type);
CREATE INDEX IF NOT EXISTS idx_m10_fin_ar_ap_partner_code ON m10.fin_ar_ap (partner_code);
CREATE INDEX IF NOT EXISTS idx_m10_fin_ar_ap_status ON m10.fin_ar_ap (status);

CREATE TABLE IF NOT EXISTS m10.hr_shift_roster (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  roster_no          VARCHAR(64),
  line_code          VARCHAR(32),
  shift_code         VARCHAR(24),
  role_code          VARCHAR(32),
  effective_date     DATE,
  status             VARCHAR(24),
  UNIQUE (plant_code, roster_no)
);
COMMENT ON TABLE m10.hr_shift_roster IS '产线班次与角色排班';
CREATE INDEX IF NOT EXISTS idx_m10_hr_shift_roster_line_code ON m10.hr_shift_roster (line_code);
CREATE INDEX IF NOT EXISTS idx_m10_hr_shift_roster_effective_date ON m10.hr_shift_roster (effective_date);
CREATE INDEX IF NOT EXISTS idx_m10_hr_shift_roster_status ON m10.hr_shift_roster (status);

-- ============================================================
-- M11 营销客户与售后服务（域端口 21011；主责 销售部 / 客户服务中心）
-- ============================================================
CREATE TABLE IF NOT EXISTS m11.crm_customer_order (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  sales_no           VARCHAR(64),
  customer_code      VARCHAR(64),
  product_code       VARCHAR(64),
  qty                NUMERIC(18,6),
  promised_at        TIMESTAMPTZ,
  status             VARCHAR(24),
  UNIQUE (plant_code, sales_no)
);
COMMENT ON TABLE m11.crm_customer_order IS '销售订单（M11）';
CREATE INDEX IF NOT EXISTS idx_m11_crm_customer_order_customer_code ON m11.crm_customer_order (customer_code);
CREATE INDEX IF NOT EXISTS idx_m11_crm_customer_order_product_code ON m11.crm_customer_order (product_code);
CREATE INDEX IF NOT EXISTS idx_m11_crm_customer_order_status ON m11.crm_customer_order (status);

CREATE TABLE IF NOT EXISTS m11.crm_shipment (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  shipment_no        VARCHAR(64),
  sales_no           VARCHAR(64),
  batch_no           VARCHAR(64),
  qty                NUMERIC(18,6),
  carrier            VARCHAR(64),
  status             VARCHAR(24),
  UNIQUE (plant_code, shipment_no)
);
COMMENT ON TABLE m11.crm_shipment IS '成品发运单（M11/M4）';
CREATE INDEX IF NOT EXISTS idx_m11_crm_shipment_sales_no ON m11.crm_shipment (sales_no);
CREATE INDEX IF NOT EXISTS idx_m11_crm_shipment_batch_no ON m11.crm_shipment (batch_no);
CREATE INDEX IF NOT EXISTS idx_m11_crm_shipment_status ON m11.crm_shipment (status);

CREATE TABLE IF NOT EXISTS m11.crm_service_ticket (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  ticket_no          VARCHAR(64),
  customer_code      VARCHAR(64),
  serial_no          VARCHAR(64),
  issue_type         VARCHAR(32),
  status             VARCHAR(24),
  opened_at          TIMESTAMPTZ,
  UNIQUE (plant_code, ticket_no)
);
COMMENT ON TABLE m11.crm_service_ticket IS '售后质量工单与召回线索（M11/M5，CH-08）';
CREATE INDEX IF NOT EXISTS idx_m11_crm_service_ticket_customer_code ON m11.crm_service_ticket (customer_code);
CREATE INDEX IF NOT EXISTS idx_m11_crm_service_ticket_serial_no ON m11.crm_service_ticket (serial_no);
CREATE INDEX IF NOT EXISTS idx_m11_crm_service_ticket_status ON m11.crm_service_ticket (status);

-- ============================================================
-- M12 行业专用与转型治理（域端口 21012；主责 集团数字化转型办公室）
-- ============================================================
CREATE TABLE IF NOT EXISTS m12.gov_program (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  program_no         VARCHAR(64),
  program_name       VARCHAR(128),
  sponsor_role       VARCHAR(64),
  wave_code          VARCHAR(24),
  status             VARCHAR(24),
  UNIQUE (plant_code, program_no)
);
COMMENT ON TABLE m12.gov_program IS '数字化转型项目群（M12）';
CREATE INDEX IF NOT EXISTS idx_m12_gov_program_wave_code ON m12.gov_program (wave_code);
CREATE INDEX IF NOT EXISTS idx_m12_gov_program_status ON m12.gov_program (status);

CREATE TABLE IF NOT EXISTS m12.gov_milestone (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  milestone_no       VARCHAR(64),
  program_no         VARCHAR(64),
  gate_code          VARCHAR(16),
  status             VARCHAR(24),
  review_at          TIMESTAMPTZ,
  UNIQUE (plant_code, milestone_no)
);
COMMENT ON TABLE m12.gov_milestone IS '阶段门禁与验收里程碑（S00~S10）';
CREATE INDEX IF NOT EXISTS idx_m12_gov_milestone_program_no ON m12.gov_milestone (program_no);
CREATE INDEX IF NOT EXISTS idx_m12_gov_milestone_gate_code ON m12.gov_milestone (gate_code);
CREATE INDEX IF NOT EXISTS idx_m12_gov_milestone_status ON m12.gov_milestone (status);

CREATE TABLE IF NOT EXISTS m12.gov_risk_issue (
  id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  plant_code         VARCHAR(32) NOT NULL DEFAULT 'DEFAULT',
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_by         VARCHAR(64),
  version            INTEGER NOT NULL DEFAULT 1,
  trace_id           VARCHAR(64),
  issue_no           VARCHAR(64),
  program_no         VARCHAR(64),
  category           VARCHAR(32),
  severity           VARCHAR(16),
  status             VARCHAR(24),
  owner_role         VARCHAR(64),
  UNIQUE (plant_code, issue_no)
);
COMMENT ON TABLE m12.gov_risk_issue IS '风险、阻塞与待办问题台账';
CREATE INDEX IF NOT EXISTS idx_m12_gov_risk_issue_program_no ON m12.gov_risk_issue (program_no);
CREATE INDEX IF NOT EXISTS idx_m12_gov_risk_issue_severity ON m12.gov_risk_issue (severity);
CREATE INDEX IF NOT EXISTS idx_m12_gov_risk_issue_status ON m12.gov_risk_issue (status);
