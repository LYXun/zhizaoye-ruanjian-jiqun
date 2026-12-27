"""ALCOA+ 审计哈希链单元测试。"""
from __future__ import annotations

import unittest

from app.audit import compute_hash, norm_time, verify_chain
from tests.base import build_test_settings, make_db, setup_test_database


class TestAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.settings = build_test_settings()
        setup_test_database(cls.settings)
        cls.db = make_db(cls.settings)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_norm_time_stable(self):
        self.assertEqual(norm_time("2026-12-28T00:00:00+08:00"), "2026-12-27T16:00:00.000000Z")
        self.assertEqual(norm_time("2026-12-27 16:00:00.000000+00"), "2026-12-27T16:00:00.000000Z")

    def test_hash_changes_on_result_tamper(self):
        a = compute_hash("", "admin", "LOGIN", "SESSION", "jti-1",
                         "2026-12-27T16:00:00.000000Z", "", {}, "OK")
        b = compute_hash("", "admin", "LOGIN", "SESSION", "jti-1",
                         "2026-12-27T16:00:00.000000Z", "", {}, "DENIED")
        self.assertNotEqual(a, b)

    def test_seed_audit_chain_intact(self):
        with self.db.read() as (conn, _):
            chain = verify_chain(conn)
        self.assertTrue(chain["intact"])
        self.assertGreaterEqual(chain["entries"], 69)


if __name__ == "__main__":
    unittest.main()
