-- 0004_production: 工单、派工、工位报工、WIP、序列号、停机、安灯、参数采集与交接班
CREATE TABLE work_orders (
    wo_no          text PRIMARY KEY,
    erp_order_no   text,
    material_code  text NOT NULL REFERENCES materials(material_code),
    route_code     text NOT NULL REFERENCES routes(route_code),
    line_code      text REFERENCES lines(line_code),
    planned_qty    numeric(14,3) NOT NULL CHECK (planned_qty > 0),
    released_qty   numeric(14,3) NOT NULL DEFAULT 0 CHECK (released_qty >= 0),
    completed_qty  numeric(14,3) NOT NULL DEFAULT 0 CHECK (completed_qty >= 0),
    scrap_qty      numeric(14,3) NOT NULL DEFAULT 0 CHECK (scrap_qty >= 0),
    status         text NOT NULL DEFAULT 'CREATED'
                   CHECK (status IN ('CREATED','RELEASED','IN_PROGRESS','COMPLETED','CLOSED','CANCELLED')),
    priority       integer NOT NULL DEFAULT 5 CHECK (priority BETWEEN 1 AND 9),
    due_at         timestamptz,
    version        integer NOT NULL DEFAULT 1,
    created_at     timestamptz NOT NULL DEFAULT now(),
    updated_at     timestamptz NOT NULL DEFAULT now()
);
CREATE TRIGGER trg_wo_updated BEFORE UPDATE ON work_orders FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE INDEX ix_wo_status_due ON work_orders (status, due_at);

CREATE TABLE dispatch_orders (
    dispatch_no    text PRIMARY KEY,
    wo_no          text NOT NULL REFERENCES work_orders(wo_no) ON DELETE CASCADE,
    route_code     text NOT NULL REFERENCES routes(route_code),
    operation_no   text NOT NULL,
    wc_code        text NOT NULL REFERENCES work_centers(wc_code),
    equipment_code text REFERENCES equipment(equipment_code),
    person_code    text REFERENCES personnel(person_code),
    shift_code     text REFERENCES shifts(shift_code),
    planned_qty    numeric(14,3) NOT NULL CHECK (planned_qty > 0),
    reported_qty   numeric(14,3) NOT NULL DEFAULT 0 CHECK (reported_qty >= 0),
    status         text NOT NULL DEFAULT 'DISPATCHED'
                   CHECK (status IN ('DISPATCHED','IN_PROGRESS','COMPLETED','CLOSED','CANCELLED')),
    fai_status     text NOT NULL DEFAULT 'NOT_REQUIRED'
                   CHECK (fai_status IN ('NOT_REQUIRED','PENDING','PASS','FAIL')),
    version        integer NOT NULL DEFAULT 1,
    created_at     timestamptz NOT NULL DEFAULT now(),
    updated_at     timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (route_code, operation_no) REFERENCES route_operations(route_code, operation_no)
);
CREATE TRIGGER trg_dispatch_updated BEFORE UPDATE ON dispatch_orders FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE INDEX ix_dispatch_wo ON dispatch_orders (wo_no, operation_no);

CREATE TABLE station_reports (
    id           bigserial PRIMARY KEY,
    report_no    text NOT NULL UNIQUE,
    dispatch_no  text NOT NULL REFERENCES dispatch_orders(dispatch_no),
    wo_no        text NOT NULL REFERENCES work_orders(wo_no),
    operation_no text NOT NULL,
    batch_no     text NOT NULL,
    qty_good     numeric(14,3) NOT NULL CHECK (qty_good >= 0),
    qty_scrap    numeric(14,3) NOT NULL DEFAULT 0 CHECK (qty_scrap >= 0),
    operator_code text REFERENCES personnel(person_code),
    defect_code  text REFERENCES defect_codes(code),
    wip_no       text,
    epcis_event_no text,
    reported_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_reports_batch ON station_reports (batch_no, reported_at DESC);
CREATE INDEX ix_reports_wo ON station_reports (wo_no, reported_at DESC);

CREATE TABLE wip_movements (
    wip_no       text PRIMARY KEY,
    wo_no        text NOT NULL REFERENCES work_orders(wo_no),
    batch_no     text NOT NULL,
    from_loc     text NOT NULL,
    to_loc       text NOT NULL,
    qty          numeric(14,3) NOT NULL CHECK (qty > 0),
    uom          text NOT NULL,
    operator_code text REFERENCES personnel(person_code),
    moved_at     timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_wip_batch ON wip_movements (batch_no, moved_at DESC);

CREATE TABLE serials (
    serial_no     text PRIMARY KEY,
    batch_no      text NOT NULL,
    wo_no         text NOT NULL REFERENCES work_orders(wo_no),
    material_code text NOT NULL REFERENCES materials(material_code),
    status        text NOT NULL DEFAULT 'COMMISSIONED'
                  CHECK (status IN ('COMMISSIONED','IN_PROCESS','SHIPPED','VOID')),
    commission_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_serials_batch ON serials (batch_no);

CREATE TABLE downtime_events (
    downtime_no    text PRIMARY KEY,
    equipment_code text NOT NULL REFERENCES equipment(equipment_code),
    line_code      text NOT NULL REFERENCES lines(line_code),
    wo_no          text REFERENCES work_orders(wo_no),
    reason_code    text NOT NULL REFERENCES reason_codes(code),
    category       text NOT NULL CHECK (category IN ('PLANNED','UNPLANNED','BREAKDOWN','CHANGEOVER')),
    start_at       timestamptz NOT NULL,
    end_at         timestamptz,
    duration_min   numeric(10,2) NOT NULL CHECK (duration_min >= 0),
    note           text,
    created_at     timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_downtime_eq ON downtime_events (equipment_code, start_at DESC);

CREATE TABLE andon_events (
    andon_no       text PRIMARY KEY,
    level          text NOT NULL CHECK (level IN ('INFO','WARNING','CRITICAL')),
    category       text NOT NULL CHECK (category IN ('EQUIPMENT','QUALITY','MATERIAL','PROCESS','SAFETY')),
    line_code      text NOT NULL REFERENCES lines(line_code),
    equipment_code text REFERENCES equipment(equipment_code),
    wo_no          text REFERENCES work_orders(wo_no),
    batch_no       text,
    message        text NOT NULL,
    status         text NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN','ACKNOWLEDGED','CLOSED')),
    sla_min        integer NOT NULL DEFAULT 15 CHECK (sla_min > 0),
    raised_by      text NOT NULL,
    raised_at      timestamptz NOT NULL DEFAULT now(),
    ack_by         text,
    ack_at         timestamptz,
    closed_by      text,
    closed_at      timestamptz
);
CREATE INDEX ix_andon_open ON andon_events (status, level, raised_at DESC);

CREATE TABLE parameter_readings (
    reading_no     text PRIMARY KEY,
    dispatch_no    text REFERENCES dispatch_orders(dispatch_no),
    equipment_code text NOT NULL REFERENCES equipment(equipment_code),
    operation_no   text NOT NULL,
    parameter_code text NOT NULL,
    value          numeric(14,4) NOT NULL,
    uom            text NOT NULL,
    spec_violation boolean NOT NULL DEFAULT false,
    source         text NOT NULL DEFAULT 'OPC_UA',
    recorded_at    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_param_dispatch ON parameter_readings (dispatch_no, recorded_at DESC);

CREATE TABLE handovers (
    handover_no text PRIMARY KEY,
    from_shift  text NOT NULL REFERENCES shifts(shift_code),
    to_shift    text NOT NULL REFERENCES shifts(shift_code),
    line_code   text NOT NULL REFERENCES lines(line_code),
    handed_by   text NOT NULL REFERENCES personnel(person_code),
    received_by text REFERENCES personnel(person_code),
    wip_summary text NOT NULL,
    open_issues text,
    created_at  timestamptz NOT NULL DEFAULT now()
);
