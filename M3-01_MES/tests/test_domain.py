"""领域服务集成测试（独立测试库）。"""
from __future__ import annotations

import unittest

from app.services import analytics, materials, production, quality, traceability
from tests.base import build_test_settings, make_db, setup_test_database


class TestDomain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.settings = build_test_settings()
        setup_test_database(cls.settings)
        cls.db = make_db(cls.settings)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_work_order_pagination(self):
        res = production.list_work_orders(self.db, page=1, page_size=3)
        self.assertEqual(res["total"], 8)
        self.assertEqual(len(res["items"]), 3)

    def test_station_gates(self):
        view = production.station_view(self.db, "DO-2612-002")
        self.assertFalse(view["gates"]["fai_ok"])
        self.assertTrue(view["gates"]["sequence_ok"])
        self.assertTrue(len(view["sop_steps"]) >= 3)
        self.assertIn("ready", view)

    def test_kit_check(self):
        kit = materials.kit_check_read(self.db, "WO-2612-001")
        self.assertTrue(kit["ready"])
        self.assertTrue(kit["input_lots"])
        self.assertTrue(all(line["shortage"] == 0 for line in kit["lines"]))

    def test_oee_identity(self):
        oee = analytics.oee_report(self.db)["overall"]
        self.assertAlmostEqual(oee["oee"], oee["availability"] * oee["performance"] * oee["quality"], places=3)

    def test_kpi_count(self):
        kpi = analytics.kpi_report(self.db)
        self.assertEqual(len(kpi["items"]), 8)
        self.assertIn("OEE", [x["code"] for x in kpi["items"]])

    def test_compliance(self):
        c = analytics.compliance(self.db)
        self.assertEqual(len(c["mesa11"]), 11)
        self.assertEqual(len(c["alcoa_plus"]), 9)
        self.assertTrue(c["audit_chain"]["intact"])

    def test_trace_and_recall(self):
        t = traceability.trace_batch(self.db, "FG-2612-A031")
        self.assertTrue(t["upstream_batches"])
        self.assertIsNotNone(t["ebr"])
        self.assertTrue(t["station_reports"])
        r = traceability.recall_report(self.db, "FG-2612-A031")
        self.assertIn("FG-2612-A031", r["affected_batches"])
        self.assertIn("WO-2612-006", r["affected_orders"])

    def test_read_models(self):
        self.assertGreaterEqual(len(quality.overview(self.db)["nonconformances"]), 2)
        self.assertGreaterEqual(len(traceability.list_epcis(self.db)), 6)
        self.assertGreaterEqual(len(traceability.list_integration(self.db)), 4)
        self.assertGreaterEqual(len(production.list_downtime(self.db)), 4)
        self.assertGreaterEqual(len(production.list_handovers(self.db)), 2)


if __name__ == "__main__":
    unittest.main()
