"""M3-01 MES 工单状态机、报工幂等与批次追溯测试（WBS T-102 / CH-06）。"""
import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
from helpers import load_service, token  # noqa: E402

CLIENT = TestClient(load_service("mes"))
READ = {"Authorization": token("QA")}
WRITE = {"Authorization": token("INTEGRATION"), "Idempotency-Key": "idem-mes-default-001",
         "X-Contract-Id": "IF-0001"}


def write_hdr(key: str, **extra):
    return {"Authorization": token("INTEGRATION"), "Idempotency-Key": key,
            "X-Contract-Id": "IF-0001", **extra}


class TestMes(unittest.TestCase):
    def test_health_ready_and_transition_table(self):
        self.assertEqual(CLIENT.get("/healthz").json()["status"], "alive")
        r = CLIENT.get("/readyz")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["service"], "M3-01")
        r2 = CLIENT.get("/v1/work-orders", headers=READ)
        self.assertEqual(r2.status_code, 200)
        self.assertIn("RELEASED", r2.json()["data"]["transitions"]["CREATED"])

    def test_default_deny_and_validation(self):
        body = {"work_order_no": "WO-DENY-001", "product_code": "P-001", "planned_qty": 10}
        self.assertIn(CLIENT.post("/v1/work-orders", json=body).status_code, (401, 403))
        r = CLIENT.post("/v1/work-orders", headers=write_hdr("idem-mes-val-001"),
                        json={"work_order_no": "WO-VAL-001", "product_code": "P-001"})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "VALIDATION_ERROR")

    def test_create_and_state_machine(self):
        no = "WO-STATE-001"
        body = {"work_order_no": no, "product_code": "P-100", "planned_qty": 20,
                "material_batches": ["MAT-BATCH-01"]}
        r = CLIENT.post("/v1/work-orders", headers=write_hdr("idem-mes-create-001"), json=body)
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(r.json()["data"]["status"], "CREATED")
        # 幂等重放
        r_rep = CLIENT.post("/v1/work-orders", headers=write_hdr("idem-mes-create-001"), json=body)
        self.assertEqual(r_rep.status_code, 201)
        self.assertEqual(r_rep.json()["data"]["work_order_no"], no)
        # 非法跃迁 CREATED -> COMPLETED
        bad = CLIENT.post(f"/v1/work-orders/{no}/transition",
                          headers=write_hdr("idem-mes-tr-bad-001"), json={"status": "COMPLETED"})
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(bad.json()["code"], "VALIDATION_ERROR")
        # 合法跃迁 CREATED -> RELEASED -> IN_PROGRESS
        r1 = CLIENT.post(f"/v1/work-orders/{no}/transition",
                         headers=write_hdr("idem-mes-tr-001"), json={"status": "RELEASED", "version": 1})
        self.assertEqual(r1.status_code, 200, r1.text)
        self.assertEqual(r1.json()["data"]["status"], "RELEASED")
        # 过期版本 → 409
        stale = CLIENT.post(f"/v1/work-orders/{no}/transition",
                            headers=write_hdr("idem-mes-tr-002"), json={"status": "IN_PROGRESS", "version": 1})
        self.assertEqual(stale.status_code, 409)
        self.assertEqual(stale.json()["code"], "VERSION_CONFLICT")
        r2 = CLIENT.post(f"/v1/work-orders/{no}/transition",
                         headers=write_hdr("idem-mes-tr-003"), json={"status": "IN_PROGRESS", "version": 2})
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.json()["data"]["version"], 3)

    def test_report_idempotency_and_batch_trace(self):
        no = "WO-TRACE-001"
        body = {"work_order_no": no, "product_code": "P-200", "planned_qty": 10,
                "material_batches": ["MAT-BATCH-01"]}
        self.assertEqual(CLIENT.post("/v1/work-orders",
                                     headers=write_hdr("idem-mes-tc-001"), json=body).status_code, 201)
        self.assertEqual(CLIENT.post(f"/v1/work-orders/{no}/transition",
                                     headers=write_hdr("idem-mes-tc-002"), json={"status": "RELEASED"}).status_code, 200)
        rep = {"operation_no": "OP20", "qty": 4, "batch_no": "FG-BATCH-A", "operator": "OP-1"}
        r = CLIENT.post(f"/v1/work-orders/{no}/report", headers=write_hdr("idem-mes-rep-001"), json=rep)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["data"]["produced_qty"], 4)
        # 幂等重放不重复累加
        r2 = CLIENT.post(f"/v1/work-orders/{no}/report", headers=write_hdr("idem-mes-rep-001"), json=rep)
        self.assertEqual(r2.json()["data"]["produced_qty"], 4)
        # 超量报工拒绝
        over = CLIENT.post(f"/v1/work-orders/{no}/report", headers=write_hdr("idem-mes-rep-002"),
                           json={"qty": 7, "batch_no": "FG-BATCH-B"})
        self.assertEqual(over.status_code, 400)
        # 完工
        done = CLIENT.post(f"/v1/work-orders/{no}/report", headers=write_hdr("idem-mes-rep-003"),
                           json={"qty": 6, "batch_no": "FG-BATCH-B"})
        self.assertEqual(done.json()["data"]["status"], "COMPLETED")
        # 正反向追溯
        t = CLIENT.get("/v1/trace/FG-BATCH-A", headers=READ)
        self.assertEqual(t.status_code, 200)
        d = t.json()["data"]
        self.assertEqual(d["work_order"]["work_order_no"], no)
        self.assertEqual(d["backward"][0]["batch_no"], "MAT-BATCH-01")
        self.assertEqual(d["forward"][0]["batch_no"], "FG-BATCH-B")
        self.assertEqual(len(d["reports"]), 1)
        self.assertEqual(CLIENT.get("/v1/trace/FG-BATCH-A?aspect=forward", headers=READ)
                         .json()["data"]["backward"], [])
        self.assertEqual(CLIENT.get("/v1/trace/NO-SUCH-BATCH", headers=READ).status_code, 404)

    def test_audit_entries(self):
        no = "WO-AUDIT-001"
        self.assertEqual(CLIENT.post("/v1/work-orders", headers=write_hdr("idem-mes-ad-001"),
                                     json={"work_order_no": no, "product_code": "P-300", "planned_qty": 5}).status_code, 201)
        self.assertEqual(CLIENT.post(f"/v1/work-orders/{no}/transition",
                                     headers=write_hdr("idem-mes-ad-002"), json={"status": "RELEASED"}).status_code, 200)
        self.assertEqual(CLIENT.post(f"/v1/work-orders/{no}/report",
                                     headers=write_hdr("idem-mes-ad-003"), json={"qty": 1, "batch_no": "FG-AUDIT"}).status_code, 200)
        mod = sys.modules["mfg_service_mes"]
        actions = [e["action"] for e in mod.store.audit.query(limit=500) if e["target_id"] == no]
        self.assertEqual(actions, ["CREATE_WORK_ORDER", "TRANSITION_WORK_ORDER", "REPORT_PROGRESS"])


if __name__ == "__main__":
    unittest.main()
