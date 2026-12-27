"""M3-01 模板子系统验收测试：模板元数据 / 默认 DENY / 契约与幂等 / 状态机 / 追溯 / 审计。"""
from __future__ import annotations

import atexit
import importlib.util
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

TPL_DIR = Path(__file__).resolve().parents[1]
ROOT = TPL_DIR.parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from helpers import token  # noqa: E402

# 单元测试使用独立临时演示库，不污染 22079 示范实例数据
_TMP_DIR = Path(tempfile.mkdtemp(prefix="m3_01_test_"))
os.environ["M3_01_DB_PATH"] = str(_TMP_DIR / "test_demo.sqlite3")
atexit.register(lambda: shutil.rmtree(_TMP_DIR, ignore_errors=True))


def _load():
    p = TPL_DIR / "app" / "main.py"
    spec = importlib.util.spec_from_file_location("m3_01_template_under_test", p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


MOD = _load()
CLIENT = TestClient(MOD.app)
READ = {"Authorization": token("QA")}


def wh(key: str, **extra):
    return {"Authorization": token("INTEGRATION"), "Idempotency-Key": key,
            "X-Contract-Id": "IF-0001", **extra}


class TestTemplateSubsystem(unittest.TestCase):
    def test_template_meta_and_probes(self):
        self.assertEqual(CLIENT.get("/healthz").json()["port"], 22079)
        r = CLIENT.get("/readyz").json()
        self.assertEqual(r["service"], "M3-01")
        self.assertFalse(r["approved_for_batch"])
        meta = CLIENT.get("/v1/template/meta").json()["data"]
        self.assertEqual(meta["template"]["system"]["port"], 22079)
        self.assertEqual(meta["gate_order"], ["G0", "G1", "G2", "G3", "G6", "G7", "G8"])
        self.assertGreaterEqual(len(meta["endpoints"]), 10)

    def test_default_deny_contract_and_idempotency_headers(self):
        body = {"work_order_no": "WO-TPL-DENY", "product_code": "P-001", "planned_qty": 10}
        self.assertIn(CLIENT.post("/v1/work-orders", json=body).status_code, (401, 403))
        self.assertEqual(CLIENT.get("/v1/work-orders").status_code, 401)
        # 有鉴权但缺幂等键/契约头
        r = CLIENT.post("/v1/work-orders", headers={"Authorization": token("INTEGRATION")}, json=body)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "VALIDATION_ERROR")
        r2 = CLIENT.post("/v1/work-orders", headers={"Authorization": token("INTEGRATION"),
                                                    "Idempotency-Key": "idem-tpl-hdr-001"}, json=body)
        self.assertEqual(r2.status_code, 400)

    def test_state_machine_optimistic_lock_and_idempotency(self):
        no = "WO-TPL-STATE"
        body = {"work_order_no": no, "product_code": "P-100", "planned_qty": 20,
                "material_batches": ["MAT-TPL-01"]}
        r = CLIENT.post("/v1/work-orders", headers=wh("idem-tpl-create-001"), json=body)
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(r.json()["data"]["status"], "CREATED")
        rep = CLIENT.post("/v1/work-orders", headers=wh("idem-tpl-create-001"), json=body)
        self.assertEqual(rep.json()["data"]["work_order_no"], no)
        conflict = CLIENT.post("/v1/work-orders", headers=wh("idem-tpl-create-001"),
                               json={**body, "planned_qty": 99})
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(conflict.json()["code"], "IDEMPOTENCY_CONFLICT")
        bad = CLIENT.post(f"/v1/work-orders/{no}/transition", headers=wh("idem-tpl-bad-001"),
                          json={"status": "COMPLETED"})
        self.assertEqual(bad.status_code, 400)
        r1 = CLIENT.post(f"/v1/work-orders/{no}/transition", headers=wh("idem-tpl-tr-001"),
                         json={"status": "RELEASED", "version": 1})
        self.assertEqual(r1.status_code, 200)
        stale = CLIENT.post(f"/v1/work-orders/{no}/transition", headers=wh("idem-tpl-tr-002"),
                            json={"status": "IN_PROGRESS", "version": 1})
        self.assertEqual(stale.status_code, 409)
        self.assertEqual(stale.json()["code"], "VERSION_CONFLICT")
        r2 = CLIENT.post(f"/v1/work-orders/{no}/transition", headers=wh("idem-tpl-tr-003"),
                         json={"status": "IN_PROGRESS", "version": 2})
        self.assertEqual(r2.json()["data"]["version"], 3)
        detail = CLIENT.get(f"/v1/work-orders/{no}", headers=READ)
        self.assertEqual(detail.json()["data"]["status"], "IN_PROGRESS")

    def test_report_idempotency_trace_and_append_only_audit(self):
        no = "WO-TPL-TRACE"
        body = {"work_order_no": no, "product_code": "P-200", "planned_qty": 10,
                "material_batches": ["MAT-TPL-01"]}
        self.assertEqual(CLIENT.post("/v1/work-orders", headers=wh("idem-tpl-tc-001"), json=body).status_code, 201)
        self.assertEqual(CLIENT.post(f"/v1/work-orders/{no}/transition", headers=wh("idem-tpl-tc-002"),
                                     json={"status": "RELEASED"}).status_code, 200)
        rep = {"operation_no": "OP20", "qty": 4, "batch_no": "FG-TPL-A", "operator": "OP-1"}
        r = CLIENT.post(f"/v1/work-orders/{no}/report", headers=wh("idem-tpl-rep-001"), json=rep)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["data"]["produced_qty"], 4)
        r2 = CLIENT.post(f"/v1/work-orders/{no}/report", headers=wh("idem-tpl-rep-001"), json=rep)
        self.assertEqual(r2.json()["data"]["produced_qty"], 4)
        over = CLIENT.post(f"/v1/work-orders/{no}/report", headers=wh("idem-tpl-rep-002"),
                           json={"qty": 7, "batch_no": "FG-TPL-B"})
        self.assertEqual(over.status_code, 400)
        done = CLIENT.post(f"/v1/work-orders/{no}/report", headers=wh("idem-tpl-rep-003"),
                           json={"qty": 6, "batch_no": "FG-TPL-B"})
        self.assertEqual(done.json()["data"]["status"], "COMPLETED")
        t = CLIENT.get("/v1/trace/FG-TPL-A", headers=READ).json()["data"]
        self.assertEqual(t["work_order"]["work_order_no"], no)
        self.assertEqual(t["backward"][0]["batch_no"], "MAT-TPL-01")
        self.assertEqual(t["forward"][0]["batch_no"], "FG-TPL-B")
        self.assertEqual(CLIENT.get("/v1/trace/FG-TPL-A?aspect=backward", headers=READ)
                         .json()["data"]["forward"], [])
        self.assertEqual(CLIENT.get("/v1/trace/NO-SUCH", headers=READ).status_code, 404)
        audit = CLIENT.get(f"/v1/audit?target_id={no}", headers=READ).json()["data"]
        self.assertTrue(audit["append_only"])
        self.assertEqual([x["action"] for x in audit["items"]],
                         ["CREATE_WORK_ORDER", "TRANSITION_WORK_ORDER", "REPORT_PROGRESS", "REPORT_PROGRESS"])

    def test_demo_seed_metrics_and_web(self):
        self.assertEqual(CLIENT.post("/v1/demo/reset", headers=READ).status_code, 200)
        m = CLIENT.get("/v1/metrics", headers=READ).json()["data"]
        self.assertEqual(m["work_orders"], 8)
        self.assertEqual(m["batches"], 5)
        self.assertEqual(len(m["lines"]), 3)
        self.assertEqual(m["exceptions"]["open"], 1)
        self.assertEqual(m["inspections"]["failed"], 1)
        self.assertEqual(CLIENT.get("/").status_code, 200)
        self.assertEqual(CLIENT.get("/web/app.js").status_code, 200)
        self.assertEqual(CLIENT.get("/web/style.css").status_code, 200)
        self.assertEqual(CLIENT.get("/web/template.yaml").status_code, 404)
        tok = CLIENT.get("/v1/demo/token").json()["data"]["authorization_header"]
        self.assertTrue(tok.startswith("Bearer "))
        self.assertEqual(CLIENT.get("/v1/metrics", headers={"Authorization": tok}).status_code, 200)

    def test_inspection_failure_creates_exception_and_recall(self):
        r = CLIENT.post("/v1/inspections", headers=wh("idem-tpl-ins-fail"), json={
            "inspection_no": "QC-TPL-FAIL", "batch_no": "FG-2612-A061", "result": "FAIL",
            "defect_code": "DIM-OUT", "qty_checked": 10, "qty_defect": 3,
        })
        self.assertEqual(r.status_code, 201, r.text)
        self.assertIsNotNone(r.json()["data"]["created_exception"])
        high = CLIENT.get("/v1/trace/FG-2612-C041", headers=READ).json()["data"]
        self.assertEqual(high["recall_impact"]["risk_level"], "HIGH")
        self.assertIn("DIM-OUT", str(high["inspections"]))
        down = CLIENT.get("/v1/trace/FG-2612-A031", headers=READ).json()["data"]
        self.assertIn("WO-2612-006", down["recall_impact"]["downstream_work_orders"])
        self.assertIn("FG-2612-A061", down["recall_impact"]["downstream_batches"])
        self.assertGreater(len(down["nodes"]), 2)
        self.assertGreater(len(down["edges"]), 1)

    def test_exception_raise_resolve_and_demo_reset(self):
        r = CLIENT.post("/v1/exceptions", headers=wh("idem-tpl-ex-raise"), json={
            "wo_no": "WO-2612-005", "kind": "EQUIPMENT", "severity": "MEDIUM", "reason": "单元测试告警",
        })
        self.assertEqual(r.status_code, 201, r.text)
        ex_no = r.json()["data"]["exception_no"]
        done = CLIENT.post(f"/v1/exceptions/{ex_no}/resolve", headers=wh("idem-tpl-ex-resolve"),
                           json={"resolution": "已处置"})
        self.assertEqual(done.status_code, 200)
        self.assertEqual(done.json()["data"]["status"], "RESOLVED")
        reset = CLIENT.post("/v1/demo/reset", headers=READ).json()["data"]
        self.assertEqual(reset["metrics"]["work_orders"], 8)
        self.assertEqual(CLIENT.get("/v1/exceptions?status=OPEN", headers=READ)
                         .json()["data"]["total"], 1)


if __name__ == "__main__":
    unittest.main()
