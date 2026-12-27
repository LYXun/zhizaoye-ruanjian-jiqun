-- 0007_traceability: ISA-88 电子批记录、GS1/EPCIS 事件、正反向谱系与召回演练
CREATE TABLE ebr_records (
    ebr_no        text PRIMARY KEY,
    batch_no      text NOT NULL UNIQUE,
    wo_no         text NOT NULL REFERENCES work_orders(wo_no),
    material_code text NOT NULL REFERENCES materials(material_code),
    status        text NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN','REVIEW','RELEASED')),
    created_at    timestamptz NOT NULL DEFAULT now(),
    released_at   timestamptz
);

CREATE TABLE ebr_entries (
    id          bigserial PRIMARY KEY,
    ebr_no      text NOT NULL REFERENCES ebr_records(ebr_no) ON DELETE CASCADE,
    entry_type  text NOT NULL CHECK (entry_type IN ('PRODUCTION','PARAMETER','INSPECTION','MATERIAL','SIGNATURE','EXCEPTION')),
    title       text NOT NULL,
    payload     jsonb NOT NULL DEFAULT '{}'::jsonb,
    source      text NOT NULL,
    actor       text NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_ebr_entries ON ebr_entries (ebr_no, recorded_at);

CREATE TABLE epcis_events (
    event_no      text PRIMARY KEY,
    event_type    text NOT NULL CHECK (event_type IN ('COMMISSIONING','TRANSFORMATION','AGGREGATION','SHIPPING')),
    epc           text NOT NULL,
    biz_step      text NOT NULL,
    location      text NOT NULL,
    batch_no      text NOT NULL,
    input_batches jsonb NOT NULL DEFAULT '[]'::jsonb,
    output_batch  text,
    wo_no         text REFERENCES work_orders(wo_no),
    quantity      numeric(14,3),
    contract_id   text NOT NULL DEFAULT 'IF-MES-0001',
    recorded_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_epcis_batch ON epcis_events (batch_no, recorded_at DESC);
CREATE INDEX ix_epcis_input ON epcis_events USING gin (input_batches);

CREATE TABLE recall_drills (
    drill_no         text PRIMARY KEY,
    batch_no         text NOT NULL,
    scope            text NOT NULL DEFAULT '24H',
    affected_batches jsonb NOT NULL DEFAULT '[]'::jsonb,
    affected_orders  jsonb NOT NULL DEFAULT '[]'::jsonb,
    depth            integer NOT NULL DEFAULT 0,
    result           text NOT NULL DEFAULT 'COMPLETED',
    executed_at      timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE integration_events (
    event_id      text PRIMARY KEY,
    source        text NOT NULL,
    target        text NOT NULL,
    message_type  text NOT NULL,
    contract_id   text NOT NULL,
    business_key  text NOT NULL,
    payload       jsonb NOT NULL DEFAULT '{}'::jsonb,
    status        text NOT NULL DEFAULT 'DELIVERED' CHECK (status IN ('PENDING','DELIVERED','FAILED','REPLAYED')),
    occurred_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_integration_key ON integration_events (business_key, occurred_at DESC);
