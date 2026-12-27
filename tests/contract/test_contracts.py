"""机读契约与骨架齐套性测试（G0~G2）。"""
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared"))
from mfg_common.contract_validator import ContractRegistry  # noqa: E402


class TestContracts(unittest.TestCase):
    def test_registry_integrity(self):
        self.assertEqual(ContractRegistry().verify_integrity(), [])

    def test_openapi_and_events(self):
        oa = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text(encoding="utf-8"))
        self.assertEqual(oa["openapi"], "3.1.0")
        self.assertGreaterEqual(len(oa["paths"]), 14)
        self.assertGreaterEqual(len(oa["components"]["schemas"]), 8)
        self.assertIn("OidcJwt", oa["components"]["securitySchemes"])
        ev = yaml.safe_load((ROOT / "contracts/events/events.yaml").read_text(encoding="utf-8"))
        self.assertEqual(len(ev["events"]), 11)
        for e in ev["events"]:
            self.assertEqual(e["specversion"] if "specversion" in e else "1.0", "1.0")

    def test_generated_files_present(self):
        self.assertEqual(len(list((ROOT / "contracts/interfaces").glob("IF-*.yaml"))), 805)
        self.assertEqual(len(list((ROOT / "contracts/schemas").glob("O-*.yaml"))), 125)
        for env in ("dev", "test", "staging", "prod"):
            self.assertTrue((ROOT / "config" / f"{env}.yaml").exists())
        self.assertEqual(len(list((ROOT / "decisions").glob("ADR-*.md"))), 9)
        self.assertEqual(len(list((ROOT / "skeleton/architecture").glob("*.mmd"))), 3)

    def test_ci_gates(self):
        ci = yaml.safe_load((ROOT / "ci/checks.yaml").read_text(encoding="utf-8"))
        self.assertEqual(len(ci["stages"]), 9)
        self.assertTrue(all(s["blocking"] for s in ci["stages"]))


if __name__ == "__main__":
    unittest.main()
