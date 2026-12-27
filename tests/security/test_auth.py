"""安全与审计测试：越权拒绝、append-only、敏感扫描（T-005 / G4）。"""
import os
import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
from helpers import load_service, token, valid_event  # noqa: E402
from mfg_common.audit import AuditLog  # noqa: E402
from mfg_common.config import scan_sensitive  # noqa: E402

GW = TestClient(load_service("gateway"))
ID = TestClient(load_service("identity"))
INT = TestClient(load_service("integration"))


class TestSecurity(unittest.TestCase):
    def test_unauthenticated_rejected(self):
        for method, path in [("get", "/v1/systems"), ("get", "/v1/contracts"),
                             ("get", "/v1/master-data/设备台账"), ("get", "/v1/kpis/OEE")]:
            r = getattr(GW, method)(path)
            self.assertEqual(r.status_code, 401, path)
            self.assertEqual(r.json()["code"], "UNAUTHENTICATED")

    def test_privilege_escalation_denied(self):
        qa = token("QA")
        self.assertEqual(GW.put("/v1/contracts/IF-0001", headers={"Authorization": qa},
                                json={"from_system": "M1-01", "to_system": "M1-02", "mode": "EVENT",
                                      "checklist": {}}).status_code, 403)
        self.assertEqual(ID.get("/v1/audit/events", headers={"Authorization": qa}).status_code, 403)
        self.assertEqual(INT.post("/v1/outbox/publish", headers={"Authorization": qa}).status_code, 403)
        self.assertEqual(ID.get("/v1/audit/export", headers={"Authorization": qa}).status_code, 403)

    def test_dev_issuance_blocked_in_prod(self):
        old = os.environ.get("MFG_ENV")
        os.environ["MFG_ENV"] = "prod"
        try:
            r = ID.post("/v1/auth/token", json={"sub": "x", "roles": ["QA"]})
            self.assertEqual(r.status_code, 403)
        finally:
            if old is None:
                os.environ.pop("MFG_ENV", None)
            else:
                os.environ["MFG_ENV"] = old

    def test_audit_append_only(self):
        log = AuditLog()
        ev = log.append(category="MASTER_DATA", actor_type="USER", actor_id="u1",
                        action="CREATE", result="OK")
        self.assertEqual(len(log.query(category="MASTER_DATA")), 1)
        self.assertFalse(any(hasattr(log, m) for m in ("update", "delete", "purge", "clear")))
        self.assertIn(ev["event_id"], log.export_jsonl())

    def test_config_and_contracts_no_sensitive(self):
        for env in ("base", "dev", "test", "staging", "prod", "env.example"):
            from mfg_common.config import ROOT as CROOT
            import yaml
            data = yaml.safe_load((CROOT / "config" / f"{env}.yaml").read_text(encoding="utf-8"))
            self.assertEqual(scan_sensitive(data), [], env)

    def test_integration_idempotency_and_dead_letter(self):
        auth = {"Authorization": token("INTEGRATION"), "Idempotency-Key": "idem-int-000001",
                "X-Contract-Id": "IF-0001"}
        ev = valid_event("mfg.mes.work-order.released.v1", "evt-int-0001")
        r = INT.post("/v1/events", headers=auth, json=ev)
        self.assertEqual(r.status_code, 202)
        self.assertTrue(r.json()["data"]["replay"] is False)
        r2 = INT.post("/v1/events", headers=auth, json=ev)
        self.assertTrue(r2.json()["data"]["replay"] is True)
        self.assertEqual(INT.get("/v1/inbox", headers={"Authorization": token("QA")}).status_code, 200)
        pub = INT.post("/v1/outbox/publish", headers={"Authorization": token("INTEGRATION")})
        self.assertEqual(pub.status_code, 200)
        self.assertGreaterEqual(pub.json()["data"]["published"], 1)
        dl = INT.post("/v1/dead-letters", headers={"Authorization": token("INTEGRATION")},
                      json={"contract_id": "IF-0001", "message_id": "msg-dl-1", "reason_code": "TIMEOUT"})
        self.assertEqual(dl.status_code, 201)
        rec = INT.post("/v1/reconciliations", headers={"Authorization": token("INTEGRATION")},
                       json={"contract_id": "IF-0001", "window_start": "2026-12-26T00:00:00Z",
                             "source_count": 10, "target_count": 9})
        self.assertEqual(rec.status_code, 201)
        self.assertEqual(rec.json()["data"]["status"], "DIFF")


if __name__ == "__main__":
    unittest.main()
