"""统一网关 API 契约与业务规则测试（T-005 / T-007）。"""
import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
from helpers import load_service, token, valid_event  # noqa: E402
from mfg_common.contract_validator import ContractRegistry  # noqa: E402

CLIENT = TestClient(load_service("gateway"))
REG = ContractRegistry()
READ = {"Authorization": token("QA")}


class TestGateway(unittest.TestCase):
    def test_health_and_ready(self):
        self.assertEqual(CLIENT.get("/healthz").json()["status"], "alive")
        r = CLIENT.get("/readyz")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["contracts"], 805)

    def test_systems_catalog(self):
        r = CLIENT.get("/v1/systems?page=1&page_size=10&priority=P0", headers=READ)
        self.assertEqual(r.status_code, 200)
        d = r.json()["data"]
        self.assertEqual(len(d["items"]), 10)
        self.assertEqual(d["total"], 21)
        self.assertTrue(d["has_next"])
        self.assertEqual(CLIENT.get("/v1/systems/M3-01", headers=READ).status_code, 200)
        self.assertEqual(CLIENT.get("/v1/systems/BAD-ID", headers=READ).status_code, 400)
        self.assertEqual(CLIENT.get("/v1/systems/M9-99", headers=READ).status_code, 404)

    def test_contracts_list_and_upsert(self):
        r = CLIENT.get("/v1/contracts?from_system=M1-01", headers=READ)
        self.assertEqual(r.status_code, 200)
        self.assertGreater(r.json()["data"]["total"], 0)
        cid = "IF-0001"
        edge = REG.contracts[cid]
        hdrs = {"Authorization": token("INTEGRATION"), "Idempotency-Key": "idem-contract-0001",
                "X-Contract-Version": "1.0.0", "X-Contract-Id": cid}
        body = {"from_system": edge["from"], "to_system": edge["to"], "mode": "EVENT",
                "field_mapping": {}, "checklist": {k: True for k in REG.checklist}}
        r = CLIENT.put(f"/v1/contracts/{cid}", headers=hdrs, json=body)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["data"]["status"], "REVIEWED")
        # 缺条款 → 400
        bad = dict(body, checklist={})
        r2 = CLIENT.put(f"/v1/contracts/{cid}", headers={**hdrs, "Idempotency-Key": "idem-contract-0002"}, json=bad)
        self.assertEqual(r2.status_code, 400)
        self.assertEqual(r2.json()["code"], "VALIDATION_ERROR")

    def test_master_data_unique_owner(self):
        # 设备台账唯一主责 M6-01
        ok_hdr = {"Authorization": token("DATA_OWNER"), "Idempotency-Key": "idem-md-000001",
                  "X-Contract-Id": "IF-0001"}
        body = {"business_key": "EQ-TEST-001", "owner_system": "M6-01", "payload": {"name": "设备A"}}
        r = CLIENT.post("/v1/master-data/设备台账", headers=ok_hdr, json=body)
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(r.json()["data"]["version"], 1)
        # 非主责系统写入 → 403
        bad = dict(body, owner_system="M3-01")
        r2 = CLIENT.post("/v1/master-data/设备台账",
                         headers={**ok_hdr, "Idempotency-Key": "idem-md-000002"}, json=bad)
        self.assertEqual(r2.status_code, 403)
        self.assertEqual(r2.json()["code"], "FORBIDDEN")
        r3 = CLIENT.get("/v1/master-data/设备台账?business_key=EQ-TEST-001", headers=READ)
        self.assertEqual(r3.status_code, 200)
        self.assertEqual(len(r3.json()["data"]["records"]), 1)

    def test_work_order_and_version_conflict(self):
        hdr = {"Authorization": token("INTEGRATION"), "Idempotency-Key": "idem-wo-000001",
               "X-Contract-Id": "IF-0001"}
        body = {"work_order_no": "WO-UNIT-0001", "product_code": "P-001", "planned_qty": 100}
        r = CLIENT.post("/v1/work-orders", headers=hdr, json=body)
        self.assertEqual(r.status_code, 201, r.text)
        r2 = CLIENT.patch("/v1/work-orders/WO-UNIT-0001",
                          headers={"Authorization": token("INTEGRATION"), "Idempotency-Key": "idem-wo-000002"},
                          json={"status": "RELEASED", "version": 1})
        self.assertEqual(r2.status_code, 200)
        r3 = CLIENT.patch("/v1/work-orders/WO-UNIT-0001",
                          headers={"Authorization": token("INTEGRATION"), "Idempotency-Key": "idem-wo-000003"},
                          json={"status": "COMPLETED", "version": 1})
        self.assertEqual(r3.status_code, 409)
        self.assertEqual(r3.json()["code"], "VERSION_CONFLICT")
        r4 = CLIENT.patch("/v1/work-orders/WO-UNIT-0001",
                          headers={"Authorization": token("INTEGRATION"), "Idempotency-Key": "idem-wo-000004"},
                          json={"status": "INVALID"})
        self.assertEqual(r4.status_code, 400)

    def test_inspection_kpi_batch_and_events(self):
        hdr = {"Authorization": token("INTEGRATION"), "Idempotency-Key": "idem-insp-00001",
               "X-Contract-Id": "IF-0001"}
        r = CLIENT.post("/v1/quality-inspections", headers=hdr,
                        json={"inspection_no": "QC-1", "batch_no": "B-1", "result": "PASS"})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(CLIENT.get("/v1/batches/B-1/trace", headers=READ).status_code, 200)
        self.assertEqual(CLIENT.get("/v1/kpis/OEE", headers=READ).status_code, 200)
        self.assertEqual(CLIENT.get("/v1/kpis/NO_SUCH_KPI", headers=READ).status_code, 404)
        ev = valid_event()
        r2 = CLIENT.post("/v1/events", headers={**hdr, "Idempotency-Key": "idem-evt-000001"}, json=ev)
        self.assertEqual(r2.status_code, 202, r2.text)
        self.assertEqual(r2.json()["data"]["replay"], False)
        r3 = CLIENT.post("/v1/events", headers={**hdr, "Idempotency-Key": "idem-evt-000001"}, json=ev)
        self.assertEqual(r3.json()["data"]["replay"], True)
        r4 = CLIENT.post("/v1/events", headers={**hdr, "Idempotency-Key": "idem-evt-000002"},
                         json={"specversion": "1.0"})
        self.assertEqual(r4.status_code, 400)
        self.assertEqual(CLIENT.get("/v1/reconciliations", headers=READ).status_code, 200)


if __name__ == "__main__":
    unittest.main()
