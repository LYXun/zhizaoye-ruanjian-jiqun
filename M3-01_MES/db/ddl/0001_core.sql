-- 0001_core: 迁移基线、通用触发器、ALCOA+ 审计、幂等契约与单号序列
CREATE TABLE IF NOT EXISTS schema_migrations (
    version      text PRIMARY KEY,
    name         text NOT NULL,
    sha256       text NOT NULL,
    applied_at   timestamptz NOT NULL DEFAULT now()
);

CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
    NEW.updated_at := now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- append-only 审计日志：数据库层禁止 UPDATE/DELETE，保障 ALCOA+ 持久性与一致性
CREATE TABLE audit_log (
    id           bigserial PRIMARY KEY,
    actor_id     text NOT NULL,
    action       text NOT NULL,
    target_type  text NOT NULL,
    target_id    text NOT NULL,
    contract_id  text NOT NULL DEFAULT 'IF-MES-0001',
    result       text NOT NULL DEFAULT 'OK',
    trace_id     text NOT NULL,
    occurred_at  timestamptz NOT NULL DEFAULT now(),
    prev_hash    text NOT NULL DEFAULT '',
    entry_hash   text NOT NULL,
    detail       jsonb NOT NULL DEFAULT '{}'::jsonb
);
CREATE UNIQUE INDEX uq_audit_log_chain ON audit_log (id, prev_hash, entry_hash);
CREATE INDEX ix_audit_log_target ON audit_log (target_type, target_id, occurred_at DESC);
CREATE INDEX ix_audit_log_actor ON audit_log (actor_id, occurred_at DESC);

CREATE OR REPLACE FUNCTION audit_log_immutable() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'audit_log is append-only: % forbidden', TG_OP;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_audit_log_immutable ON audit_log;
CREATE TRIGGER trg_audit_log_immutable
    BEFORE UPDATE OR DELETE ON audit_log
    FOR EACH ROW EXECUTE FUNCTION audit_log_immutable();

-- 幂等键指纹：与业务写入同事务提交，重放返回首次结果，冲突拒绝
CREATE TABLE idempotency_keys (
    key          text PRIMARY KEY,
    fingerprint  text NOT NULL,
    status       text NOT NULL DEFAULT 'COMMITTED' CHECK (status IN ('COMMITTED', 'CONFLICT')),
    actor_id     text NOT NULL,
    contract_id  text NOT NULL,
    response     jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_idem_created ON idempotency_keys (created_at DESC);

-- 接口契约登记
CREATE TABLE contract_registry (
    contract_id  text PRIMARY KEY,
    name         text NOT NULL,
    version      text NOT NULL,
    owner        text NOT NULL,
    active       boolean NOT NULL DEFAULT true,
    registered_at timestamptz NOT NULL DEFAULT now()
);

-- 业务单号序列（事务内原子取号，避免并发重号）
CREATE TABLE number_sequences (
    prefix       text PRIMARY KEY,
    current_val  bigint NOT NULL DEFAULT 0,
    width        integer NOT NULL DEFAULT 4
);
CREATE OR REPLACE FUNCTION next_doc_no(p_prefix text, p_width integer DEFAULT 4) RETURNS text AS $$
DECLARE
    v_val bigint;
BEGIN
    INSERT INTO number_sequences(prefix, current_val, width)
    VALUES (p_prefix, 1, p_width)
    ON CONFLICT (prefix) DO UPDATE SET current_val = number_sequences.current_val + 1
    RETURNING current_val INTO v_val;
    RETURN p_prefix || '-' || lpad(v_val::text, p_width, '0');
END;
$$ LANGUAGE plpgsql;
