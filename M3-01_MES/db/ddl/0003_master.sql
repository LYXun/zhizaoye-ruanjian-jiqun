-- 0003_master: ISA-95 主数据（工厂/产线/工作中心/设备/班次/人员/物料/BOM/工艺/eSOP/质量与参数规范）
CREATE TABLE plants (
    plant_code  text PRIMARY KEY,
    name        text NOT NULL,
    timezone    text NOT NULL DEFAULT 'Asia/Shanghai',
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE areas (
    area_code   text PRIMARY KEY,
    plant_code  text NOT NULL REFERENCES plants(plant_code),
    name        text NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE lines (
    line_code   text PRIMARY KEY,
    area_code   text NOT NULL REFERENCES areas(area_code),
    name        text NOT NULL,
    status      text NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'MAINTENANCE', 'IDLE')),
    takt_min    numeric(8,2) NOT NULL DEFAULT 1.00 CHECK (takt_min > 0),
    version     integer NOT NULL DEFAULT 1,
    created_at  timestamptz NOT NULL DEFAULT now(),
    updated_at  timestamptz NOT NULL DEFAULT now()
);
CREATE TRIGGER trg_lines_updated BEFORE UPDATE ON lines FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TABLE work_centers (
    wc_code     text PRIMARY KEY,
    area_code   text NOT NULL REFERENCES areas(area_code),
    line_code   text REFERENCES lines(line_code),
    name        text NOT NULL,
    version     integer NOT NULL DEFAULT 1,
    created_at  timestamptz NOT NULL DEFAULT now(),
    updated_at  timestamptz NOT NULL DEFAULT now()
);
CREATE TRIGGER trg_wc_updated BEFORE UPDATE ON work_centers FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TABLE equipment (
    equipment_code text PRIMARY KEY,
    line_code      text NOT NULL REFERENCES lines(line_code),
    wc_code        text NOT NULL REFERENCES work_centers(wc_code),
    name           text NOT NULL,
    eq_type        text NOT NULL,
    opcua_endpoint text,
    status         text NOT NULL DEFAULT 'RUNNING' CHECK (status IN ('RUNNING', 'IDLE', 'DOWN', 'MAINTENANCE')),
    mtbf_min       numeric(10,2) NOT NULL DEFAULT 480,
    mttr_min       numeric(10,2) NOT NULL DEFAULT 30,
    version        integer NOT NULL DEFAULT 1,
    created_at     timestamptz NOT NULL DEFAULT now(),
    updated_at     timestamptz NOT NULL DEFAULT now()
);
CREATE TRIGGER trg_equipment_updated BEFORE UPDATE ON equipment FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TABLE shifts (
    shift_code text PRIMARY KEY,
    name       text NOT NULL,
    start_time time NOT NULL,
    end_time   time NOT NULL
);

CREATE TABLE personnel (
    person_code  text PRIMARY KEY,
    user_id      bigint REFERENCES users(id) ON DELETE SET NULL,
    name         text NOT NULL,
    job_role     text NOT NULL,
    skill_level  integer NOT NULL DEFAULT 1 CHECK (skill_level BETWEEN 1 AND 5),
    shift_code   text REFERENCES shifts(shift_code),
    active       boolean NOT NULL DEFAULT true,
    created_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE materials (
    material_code  text PRIMARY KEY,
    name           text NOT NULL,
    material_type  text NOT NULL CHECK (material_type IN ('RAW', 'COMPONENT', 'WIP', 'FG')),
    uom            text NOT NULL,
    unit_cost      numeric(12,4) NOT NULL DEFAULT 0,
    shelf_life_days integer,
    storage_cond   text,
    version        integer NOT NULL DEFAULT 1,
    created_at     timestamptz NOT NULL DEFAULT now(),
    updated_at     timestamptz NOT NULL DEFAULT now()
);
CREATE TRIGGER trg_materials_updated BEFORE UPDATE ON materials FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TABLE material_lots (
    lot_no        text PRIMARY KEY,
    material_code text NOT NULL REFERENCES materials(material_code),
    qty_on_hand   numeric(14,3) NOT NULL DEFAULT 0 CHECK (qty_on_hand >= 0),
    qty_allocated numeric(14,3) NOT NULL DEFAULT 0 CHECK (qty_allocated >= 0),
    uom           text NOT NULL,
    supplier      text,
    received_at   timestamptz NOT NULL DEFAULT now(),
    status        text NOT NULL DEFAULT 'AVAILABLE' CHECK (status IN ('AVAILABLE', 'QUARANTINE', 'EXPIRED', 'CONSUMED')),
    version       integer NOT NULL DEFAULT 1,
    created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE bom (
    bom_id         bigserial PRIMARY KEY,
    parent_code    text NOT NULL REFERENCES materials(material_code),
    child_code     text NOT NULL REFERENCES materials(material_code),
    qty_per_unit   numeric(14,4) NOT NULL CHECK (qty_per_unit > 0),
    scrap_rate     numeric(6,4) NOT NULL DEFAULT 0 CHECK (scrap_rate >= 0 AND scrap_rate < 1),
    effective_from date NOT NULL DEFAULT current_date,
    version        integer NOT NULL DEFAULT 1,
    UNIQUE (parent_code, child_code, effective_from)
);

CREATE TABLE routes (
    route_code     text PRIMARY KEY,
    material_code  text NOT NULL REFERENCES materials(material_code),
    version_no     integer NOT NULL DEFAULT 1,
    effective_from date NOT NULL DEFAULT current_date,
    UNIQUE (material_code, version_no)
);

CREATE TABLE route_operations (
    route_code     text NOT NULL REFERENCES routes(route_code) ON DELETE CASCADE,
    operation_no   text NOT NULL,
    sequence       integer NOT NULL CHECK (sequence > 0),
    name           text NOT NULL,
    wc_code        text NOT NULL REFERENCES work_centers(wc_code),
    equipment_code text REFERENCES equipment(equipment_code),
    standard_min   numeric(10,2) NOT NULL CHECK (standard_min > 0),
    fai_required   boolean NOT NULL DEFAULT false,
    control_level  text NOT NULL DEFAULT 'STANDARD' CHECK (control_level IN ('STANDARD', 'CRITICAL', 'KEY')),
    UNIQUE (route_code, operation_no),
    UNIQUE (route_code, sequence)
);

CREATE TABLE sop_steps (
    sop_id       bigserial PRIMARY KEY,
    route_code   text NOT NULL REFERENCES routes(route_code) ON DELETE CASCADE,
    operation_no text NOT NULL,
    step_no      integer NOT NULL CHECK (step_no > 0),
    title        text NOT NULL,
    content      text NOT NULL,
    control_type text NOT NULL DEFAULT 'MANUAL' CHECK (control_type IN ('MANUAL', 'SCADA', 'CHECK', 'SIGN')),
    critical     boolean NOT NULL DEFAULT false,
    UNIQUE (route_code, operation_no, step_no),
    FOREIGN KEY (route_code, operation_no) REFERENCES route_operations(route_code, operation_no) ON DELETE CASCADE
);

CREATE TABLE defect_codes (
    code       text PRIMARY KEY,
    name       text NOT NULL,
    category   text NOT NULL,
    severity   text NOT NULL CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL'))
);

CREATE TABLE reason_codes (
    code        text PRIMARY KEY,
    name        text NOT NULL,
    category    text NOT NULL,
    is_planned  boolean NOT NULL DEFAULT false
);

CREATE TABLE quality_plans (
    plan_no       text PRIMARY KEY,
    material_code text NOT NULL REFERENCES materials(material_code),
    operation_no  text,
    sampling_type text NOT NULL DEFAULT 'NORMAL',
    sample_size   integer NOT NULL DEFAULT 5 CHECK (sample_size > 0),
    aql           numeric(5,3) NOT NULL DEFAULT 0.025
);

CREATE TABLE inspection_characters (
    char_code    text PRIMARY KEY,
    plan_no      text NOT NULL REFERENCES quality_plans(plan_no) ON DELETE CASCADE,
    name         text NOT NULL,
    uom          text NOT NULL,
    nominal      numeric(14,4),
    usl          numeric(14,4),
    lsl          numeric(14,4),
    method       text NOT NULL,
    criticality  text NOT NULL DEFAULT 'MAJOR' CHECK (criticality IN ('CRITICAL', 'MAJOR', 'MINOR')),
    CHECK (usl IS NULL OR lsl IS NULL OR usl >= lsl)
);

CREATE TABLE parameter_specs (
    spec_no        text PRIMARY KEY,
    equipment_code text NOT NULL REFERENCES equipment(equipment_code),
    operation_no   text NOT NULL,
    parameter_code text NOT NULL,
    name           text NOT NULL,
    uom            text NOT NULL,
    nominal        numeric(14,4),
    usl            numeric(14,4),
    lsl            numeric(14,4),
    scada_tag      text,
    CHECK (usl IS NULL OR lsl IS NULL OR usl >= lsl),
    UNIQUE (equipment_code, operation_no, parameter_code)
);
