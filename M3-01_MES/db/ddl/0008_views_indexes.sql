-- 0008_views_indexes: ISO 22400 分析视图、谱系视图与查询索引
CREATE OR REPLACE VIEW v_work_order_progress AS
SELECT
    w.wo_no, w.material_code, w.status, w.planned_qty, w.completed_qty, w.scrap_qty,
    COALESCE(d.dispatch_cnt, 0) AS dispatch_cnt,
    COALESCE(r.report_cnt, 0) AS report_cnt,
    COALESCE(h.active_holds, 0) AS active_holds,
    COALESCE(n.open_ncr, 0) AS open_ncr,
    w.due_at, w.version, w.updated_at
FROM work_orders w
LEFT JOIN (SELECT wo_no, count(*) AS dispatch_cnt FROM dispatch_orders GROUP BY wo_no) d ON d.wo_no = w.wo_no
LEFT JOIN (SELECT wo_no, count(*) AS report_cnt FROM station_reports GROUP BY wo_no) r ON r.wo_no = w.wo_no
LEFT JOIN (SELECT wo_no, count(*) AS active_holds FROM quality_holds WHERE status = 'ACTIVE' GROUP BY wo_no) h ON h.wo_no = w.wo_no
LEFT JOIN (SELECT wo_no, count(*) AS open_ncr FROM nonconformances WHERE status = 'OPEN' GROUP BY wo_no) n ON n.wo_no = w.wo_no;

CREATE OR REPLACE VIEW v_oee_inputs AS
SELECT
    e.equipment_code, e.line_code,
    COALESCE(dt.downtime_min, 0) AS downtime_min,
    COALESCE(rt.run_min, 0) AS run_min,
    COALESCE(rt.theory_min, 0) AS theory_min,
    COALESCE(rp.good_qty, 0) AS good_qty,
    COALESCE(rp.total_qty, 0) AS total_qty
FROM equipment e
LEFT JOIN (
    SELECT equipment_code, sum(duration_min) AS downtime_min
    FROM downtime_events WHERE category <> 'PLANNED' GROUP BY equipment_code
) dt ON dt.equipment_code = e.equipment_code
LEFT JOIN (
    SELECT pr.equipment_code,
           count(DISTINCT date_trunc('day', pr.recorded_at)) * 480 AS run_min,
           count(*) * 1.5 AS theory_min
    FROM parameter_readings pr GROUP BY pr.equipment_code
) rt ON rt.equipment_code = e.equipment_code
LEFT JOIN (
    SELECT d.equipment_code,
           sum(sr.qty_good) AS good_qty,
           sum(sr.qty_good + sr.qty_scrap) AS total_qty
    FROM station_reports sr JOIN dispatch_orders d ON d.dispatch_no = sr.dispatch_no
    GROUP BY d.equipment_code
) rp ON rp.equipment_code = e.equipment_code;

CREATE OR REPLACE VIEW v_batch_genealogy AS
SELECT
    ev.event_no, ev.event_type, ev.batch_no, ev.input_batches, ev.output_batch,
    ev.wo_no, ev.epc, ev.location, ev.quantity, ev.recorded_at
FROM epcis_events ev;

CREATE OR REPLACE VIEW v_andon_open AS
SELECT
    a.andon_no, a.level, a.category, a.line_code, a.equipment_code, a.wo_no, a.batch_no,
    a.message, a.status, a.raised_at, a.sla_min,
    (a.status <> 'CLOSED' AND now() > a.raised_at + make_interval(mins => a.sla_min)) AS sla_breached
FROM andon_events a;

CREATE OR REPLACE VIEW v_inspection_summary AS
SELECT
    io.inspection_no, io.wo_no, io.batch_no, io.plan_no, io.status, io.sampled_qty, io.recorded_at,
    count(ir.id) AS result_cnt,
    count(*) FILTER (WHERE ir.verdict = 'FAIL') AS fail_cnt
FROM inspection_orders io
LEFT JOIN inspection_results ir ON ir.inspection_no = io.inspection_no
GROUP BY io.inspection_no, io.wo_no, io.batch_no, io.plan_no, io.status, io.sampled_qty, io.recorded_at;

CREATE INDEX ix_audit_occurred ON audit_log (occurred_at DESC);
CREATE INDEX ix_epcis_wo ON epcis_events (wo_no, recorded_at DESC);
CREATE INDEX ix_ebr_wo ON ebr_records (wo_no);
CREATE INDEX ix_ebr_entries_type ON ebr_entries (ebr_no, entry_type);
CREATE INDEX ix_integration_status ON integration_events (status, occurred_at DESC);
