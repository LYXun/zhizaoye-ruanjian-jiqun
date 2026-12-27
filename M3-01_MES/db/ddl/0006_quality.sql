-- 0006_quality: FAI、特性级检验、NCR/MRB 8D、质量锁定与电子签名
CREATE TABLE fai_records (
    fai_no       text PRIMARY KEY,
    dispatch_no  text NOT NULL REFERENCES dispatch_orders(dispatch_no),
    wo_no        text NOT NULL REFERENCES work_orders(wo_no),
    result       text NOT NULL CHECK (result IN ('PASS','FAIL')),
    inspector    text NOT NULL REFERENCES personnel(person_code),
    measured     jsonb NOT NULL DEFAULT '{}'::jsonb,
    remarks      text,
    recorded_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_fai_dispatch ON fai_records (dispatch_no, recorded_at DESC);

CREATE TABLE inspection_orders (
    inspection_no text PRIMARY KEY,
    wo_no         text NOT NULL REFERENCES work_orders(wo_no),
    batch_no      text NOT NULL,
    plan_no       text NOT NULL REFERENCES quality_plans(plan_no),
    operation_no  text,
    inspector     text REFERENCES personnel(person_code),
    sampled_qty   integer NOT NULL DEFAULT 1 CHECK (sampled_qty > 0),
    status        text NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','PASS','FAIL')),
    recorded_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_insp_batch ON inspection_orders (batch_no, recorded_at DESC);

CREATE TABLE inspection_results (
    id             bigserial PRIMARY KEY,
    inspection_no  text NOT NULL REFERENCES inspection_orders(inspection_no) ON DELETE CASCADE,
    char_code      text NOT NULL REFERENCES inspection_characters(char_code),
    measured_value numeric(14,4) NOT NULL,
    verdict        text NOT NULL CHECK (verdict IN ('PASS','FAIL')),
    measured_at    timestamptz NOT NULL DEFAULT now(),
    UNIQUE (inspection_no, char_code)
);

CREATE TABLE nonconformances (
    ncr_no       text PRIMARY KEY,
    wo_no        text NOT NULL REFERENCES work_orders(wo_no),
    batch_no     text NOT NULL,
    defect_code  text REFERENCES defect_codes(code),
    severity     text NOT NULL CHECK (severity IN ('LOW','MEDIUM','HIGH','CRITICAL')),
    description  text NOT NULL,
    status       text NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN','CLOSED')),
    disposition  text CHECK (disposition IN ('REWORK','SCRAP','CONCESSION','RETURN','PENDING')),
    eight_d      jsonb NOT NULL DEFAULT '{}'::jsonb,
    owner        text REFERENCES personnel(person_code),
    opened_at    timestamptz NOT NULL DEFAULT now(),
    closed_at    timestamptz
);
CREATE INDEX ix_ncr_status ON nonconformances (status, severity, opened_at DESC);

CREATE TABLE quality_holds (
    hold_no       text PRIMARY KEY,
    wo_no         text NOT NULL REFERENCES work_orders(wo_no),
    batch_no      text NOT NULL,
    ncr_no        text REFERENCES nonconformances(ncr_no),
    reason        text NOT NULL,
    status        text NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','RELEASED')),
    created_by    text NOT NULL,
    created_at    timestamptz NOT NULL DEFAULT now(),
    released_by   text,
    released_at   timestamptz,
    release_sig_no text
);
CREATE INDEX ix_hold_active ON quality_holds (status, wo_no, batch_no);

CREATE TABLE e_signatures (
    sig_no         text PRIMARY KEY,
    signer_user    text NOT NULL,
    signer_person  text,
    meaning        text NOT NULL CHECK (meaning IN ('RELEASE','APPROVE','VERIFY')),
    reason         text NOT NULL,
    target_type    text NOT NULL,
    target_id      text NOT NULL,
    digest         text NOT NULL,
    signed_at      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_sig_target ON e_signatures (target_type, target_id, signed_at DESC);
