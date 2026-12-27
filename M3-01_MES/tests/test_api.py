"""FastAPI 契约与防错链路集成测试（TestClient + 独立测试库）。"""
from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.main import create_app
from tests.base import build_test_settings, setup_test_database


class TestApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.settings = build_test_settings()
        setup_test_database(cls.settings)
        cls.client = TestClient(create_app(cls.settings))
        cls.headers = {"X-Contract-Id": "IF-MES-0001"}
        res = cls.client.post("/v1/auth/login", json={"username": "admin", "password": "Mes@2026!"},
                              headers=cls.headers)
        cls.token = res.json()["data"]["access_token"]
        cls.auth = {**cls.headers, "Authorization": "Bearer " + cls.token}

    def _post(self, path: str, body: dict, key: str, headers: dict | None = None):
        return self.client.post(path, json=body, headers={**(headers or self.auth), "Idempotency-Key": key})

    def test_health_and_meta(self):
        self.assertEqual(self.client.get("/healthz").status_code, 200)
        self.assertEqual(self.client.get("/readyz").json()["data"]["audit_chain"]["intact"], True)
        self.assertIn("ISA-95/IEC 62264", self.client.get("/v1/meta").json()["data"]["standards"])

    def test_default_deny_and_contract(self):
        self.assertEqual(self.client.get("/v1/master").status_code, 401)
        no_cid = self._post("/v1/work-orders", {"material_code": "FG-VALVE-A", "planned_qty": 10},
                            "api-test-000001", {"Authorization": "Bearer " + self.token})
        self.assertEqual(no_cid.status_code, 400)
        self.assertEqual(no_cid.json()["errors"][0]["code"], "CONTRACT_HEADER_REQUIRED")

    def test_idempotency_replay_and_conflict(self):
        body = {"material_code": "FG-VALVE-A", "planned_qty": 10}
        a = self._post("/v1/work-orders", body, "api-idem-000001")
        b = self._post("/v1/work-orders", body, "api-idem-000001")
        c = self._post("/v1/work-orders", {**body, "planned_qty": 11}, "api-idem-000001")
        self.assertEqual(a.status_code, 200)
        self.assertEqual(a.json()["data"], b.json()["data"])
        self.assertEqual(c.status_code, 409)
        self.assertEqual(c.json()["errors"][0]["code"], "IDEMPOTENCY_CONFLICT")

    def test_fai_prevention_chain(self):
        blocked = self._post("/v1/station/report", {"dispatch_no": "DO-2612-002", "qty_good": 5}, "api-fai-000001")
        self.assertEqual(blocked.status_code, 409)
        self.assertEqual(blocked.json()["errors"][0]["code"], "FAI_REQUIRED")
        fai = self._post("/v1/fai", {"dispatch_no": "DO-2612-002", "result": "PASS",
                                     "inspector": "EMP-003", "measured": {"CHAR-DIA": 12.0}}, "api-fai-000002")
        self.assertEqual(fai.status_code, 200)
        self.assertEqual(fai.json()["data"]["result"], "PASS")

    def test_hold_and_sequence_prevention(self):
        seq = self._post("/v1/station/report", {"dispatch_no": "DO-2612-008", "qty_good": 5}, "api-seq-000001")
        self.assertEqual(seq.json()["errors"][0]["code"], "OPERATION_SEQUENCE_VIOLATION")
        hold = self._post("/v1/station/report", {"dispatch_no": "DO-2612-004", "qty_good": 5}, "api-hold-000001")
        self.assertEqual(hold.json()["errors"][0]["code"], "QUALITY_HOLD_ACTIVE")

    def test_quality_release_and_ebr_sign(self):
        rel = self._post("/v1/quality/holds/HOLD-2612-001/release",
                         {"meaning": "RELEASE", "reason": "8D 复检合格放行", "signer_person": "EMP-003"},
                         "api-rel-000001")
        self.assertEqual(rel.status_code, 200)
        self.assertTrue(rel.json()["data"]["sig_no"])
        sign = self._post("/v1/ebr/EBR-2612-C041/sign",
                          {"meaning": "RELEASE", "reason": "电子批记录复核完成", "signer_person": "EMP-003"},
                          "api-ebr-000001")
        self.assertEqual(sign.status_code, 200)
        self.assertEqual(sign.json()["data"]["status"], "RELEASED")


if __name__ == "__main__":
    unittest.main()
