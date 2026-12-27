"""共享包单元测试（T-004）。"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared"))
sys.path.insert(0, str(ROOT))

from mfg_common.auth import Principal, authorize, issue_dev_token, verify_dev_token  # noqa: E402
from mfg_common.config import load_config, scan_sensitive  # noqa: E402
from mfg_common.contract_validator import ContractRegistry  # noqa: E402
from mfg_common.errors import ERROR_CATALOG, envelope, error  # noqa: E402
from mfg_common.idempotency import IdempotencyStore  # noqa: E402
from mfg_common.logging import mask_dict, mask_text  # noqa: E402
from mfg_common.tracing import make_traceparent, parse_traceparent  # noqa: E402


class TestCommon(unittest.TestCase):
    def test_config_four_envs_and_clean(self):
        for env in ("dev", "test", "staging", "prod"):
            cfg = load_config(env)
            self.assertEqual(cfg["meta"]["environment"], env)
            self.assertEqual(scan_sensitive(cfg), [])
        with self.assertRaises(ValueError):
            load_config("unknown")

    def test_log_masking(self):
        s = "password=abc123 token: xyz email a@b.com phone 13800138000 ip 10.1.2.3"
        m = mask_text(s)
        for bad in ("abc123", "xyz", "a@b.com", "13800138000", "10.1.2.3"):
            self.assertNotIn(bad, m)
        self.assertEqual(mask_dict({"api_key": "k", "nested": {"secret": "s", "ok": 1}})["nested"]["ok"], 1)
        self.assertEqual(mask_dict({"api_key": "k"})["api_key"], "<MASKED>")

    def test_tracing_roundtrip(self):
        tp = make_traceparent("a" * 32)
        tid, sid = parse_traceparent(tp)
        self.assertEqual(tid, "a" * 32)
        self.assertEqual(len(sid), 16)
        self.assertEqual(len(parse_traceparent(None)[0]), 32)

    def test_error_catalog(self):
        self.assertEqual(len(ERROR_CATALOG), 11)
        status, body = error("FORBIDDEN")
        self.assertEqual((status, body["code"]), (403, "FORBIDDEN"))
        self.assertIn("trace_id", envelope()["meta"])

    def test_idempotency(self):
        st = IdempotencyStore(ttl_seconds=60)
        self.assertEqual(st.check("key-00000001", {"a": 1}), "NEW")
        st.complete("key-00000001", {"ok": True})
        self.assertEqual(st.check("key-00000001", {"a": 1}), "REPLAY")
        self.assertEqual(st.result("key-00000001"), {"ok": True})
        self.assertEqual(st.check("key-00000001", {"a": 2}), "CONFLICT")

    def test_contract_registry(self):
        reg = ContractRegistry()
        self.assertEqual(reg.verify_integrity(), [])
        self.assertEqual(len(reg.checklist), 8)
        self.assertEqual(reg.validate_contract_id("IF-0001", "M1-01", "M1-02"), [])
        self.assertTrue(reg.validate_contract_id("IF-9999"))
        self.assertTrue(reg.validate_checklist({}))
        self.assertEqual(reg.validate_cloud_event({"specversion": "1.0"})[0].startswith("CloudEvents"), True)

    def test_rbac_default_deny(self):
        self.assertEqual(authorize(None, "READ")[1], "UNAUTHENTICATED")
        p = Principal("u1", ["QA"])
        self.assertEqual(authorize(p, "READ")[0], True)
        self.assertEqual(authorize(p, "DEPLOY")[1], "FORBIDDEN")
        owner = Principal("u2", ["DATA_OWNER"])
        self.assertEqual(authorize(owner, "WRITE_MASTER_DATA", resource_owners={"M6-01"}, actor_system="M6-01")[0], True)
        self.assertEqual(authorize(owner, "WRITE_MASTER_DATA", resource_owners={"M6-01"}, actor_system="M3-01")[1], "FORBIDDEN")
        tok = issue_dev_token(owner)
        self.assertEqual(verify_dev_token(tok).sub, "u2")
        self.assertIsNone(verify_dev_token(tok + "x"))


if __name__ == "__main__":
    unittest.main()
