-- M3-01 模板子系统 · 合成演示种子（禁止真实企业、客户与产量数据）
BEGIN;

INSERT INTO m3.tpl_work_order (work_order_no, plant_code, line_code, product_code, planned_qty, produced_qty, status, material_batches, version)
VALUES
  ('WO-TPL-0001', 'DEMO-PLANT', 'LINE-01', 'P-DEMO-100', 100, 0, 'CREATED', '["MAT-DEMO-01"]'::jsonb, 1),
  ('WO-TPL-0002', 'DEMO-PLANT', 'LINE-02', 'P-DEMO-200', 50, 50, 'COMPLETED', '["MAT-DEMO-02"]'::jsonb, 4)
ON CONFLICT (work_order_no) DO NOTHING;

INSERT INTO m3.tpl_batch (batch_no, work_order_no, operation_no, qty, consumed_from)
VALUES ('FG-DEMO-A', 'WO-TPL-0002', 'OP20', 50, '["MAT-DEMO-02"]'::jsonb)
ON CONFLICT (batch_no) DO NOTHING;

COMMIT;
