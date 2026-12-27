-- 0005_materials: BOM 齐套领发料与库存事务
CREATE TABLE material_issues (
    issue_no      text PRIMARY KEY,
    wo_no         text NOT NULL REFERENCES work_orders(wo_no),
    material_code text NOT NULL REFERENCES materials(material_code),
    lot_no        text NOT NULL REFERENCES material_lots(lot_no),
    qty           numeric(14,3) NOT NULL CHECK (qty > 0),
    uom           text NOT NULL,
    warehouse     text NOT NULL DEFAULT 'WH-01',
    issued_by     text REFERENCES personnel(person_code),
    kit_checked   boolean NOT NULL DEFAULT true,
    issued_at     timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_issue_wo ON material_issues (wo_no, issued_at DESC);
CREATE INDEX ix_issue_lot ON material_issues (lot_no);

CREATE TABLE inventory_transactions (
    id            bigserial PRIMARY KEY,
    tx_no         text NOT NULL UNIQUE,
    lot_no        text NOT NULL REFERENCES material_lots(lot_no),
    tx_type       text NOT NULL CHECK (tx_type IN ('RECEIPT','ISSUE','RETURN','ADJUST','QUARANTINE')),
    qty_delta     numeric(14,3) NOT NULL,
    wo_no         text REFERENCES work_orders(wo_no),
    ref_no        text,
    operator_code text,
    occurred_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_inv_tx_lot ON inventory_transactions (lot_no, occurred_at DESC);
