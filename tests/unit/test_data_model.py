"""v2.0 数据模型 / 12 域服务注册表 / 端口登记一致性测试。"""
import json
import re
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))


class TestDataModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = yaml.safe_load((ROOT / "db" / "data_model.yaml").read_text(encoding="utf-8"))
        cls.ddl = (ROOT / "db" / "schema.sql").read_text(encoding="utf-8")
        cls.core = (ROOT / "db" / "schema_core.sql").read_text(encoding="utf-8")
        cls.domains_sql = (ROOT / "db" / "schema_domains.sql").read_text(encoding="utf-8")
        cls.reg = json.loads((ROOT / "services" / "domains" / "registry.json").read_text(encoding="utf-8"))
        cls.v2 = json.loads((ROOT / "app" / "v2-data.js").read_text(encoding="utf-8")
                            .split("window.MFG_V2 = ", 1)[1].rstrip().rstrip(";"))
        cls.systems = yaml.safe_load((ROOT / "data" / "systems.yaml").read_text(encoding="utf-8"))["systems"]
        cls.cfg = yaml.safe_load((ROOT / "skeleton" / "config" / "base.yaml").read_text(encoding="utf-8"))

    def test_12_domains_and_ddl_sync(self):
        self.assertEqual(len(self.model["domains"]), 12)
        tables = [f"{s}.{t['name']}" for s, d in self.model["domains"].items() for t in d["tables"]]
        self.assertEqual(len(tables), 39)
        self.assertEqual(set(tables), set(re.findall(r"CREATE TABLE IF NOT EXISTS ([a-z0-9_]+\.[a-z0-9_]+)", self.domains_sql)))
        self.assertEqual(len(re.findall(r"CREATE TABLE IF NOT EXISTS", self.core)), 19)
        self.assertEqual(len(re.findall(r"CREATE TABLE IF NOT EXISTS", self.ddl)), 58)
        self.assertEqual((ROOT / "skeleton" / "db" / "schema.sql").read_text(encoding="utf-8"), self.ddl)
        mig = (ROOT / "db" / "migrations" / "versions" / "0002_domain_tables.py").read_text(encoding="utf-8")
        self.assertIn('revision = "0002_domain_tables"', mig)
        self.assertIn('down_revision = "0001_initial"', mig)
        self.assertIn("schema_domains.sql", mig)

    def test_registry_and_systems_coverage(self):
        self.assertEqual(len(self.reg["domains"]), 12)
        covered = [sid for d in self.reg["domains"] for sid in d["systems"]]
        self.assertEqual(sorted(covered), sorted(s["id"] for s in self.systems))
        self.assertEqual(len(self.v2["domains"]), 12)
        self.assertEqual(self.v2["total_table_count"], 58)
        self.assertEqual(self.v2["system_count"], 180)
        self.assertEqual(self.v2["p0_count"], 21)
        for d in self.reg["domains"]:
            app = ROOT / "services" / "domains" / d["schema"] / "app.py"
            self.assertTrue(app.is_file(), app)
            self.assertIn("make_domain_app(SPEC)", app.read_text(encoding="utf-8"))

    def test_ports_unique_and_registered(self):
        ports = [d["port"] for d in self.model["domains"].values()]
        self.assertEqual(len(set(ports)), 12)
        self.assertEqual(sorted(ports), list(range(21001, 21013)))
        reg = self.cfg["local_site"]["port_registry"]
        for s, d in self.model["domains"].items():
            self.assertEqual(reg[f"domain_{s}"], d["port"])
        self.assertEqual(reg["local_site"], 20010)
        self.assertEqual(reg["mes"], 20012)
        self.assertEqual((reg["subsystem_local_from"], reg["subsystem_local_to"]), (22001, 22180))
        self.assertEqual(reg["gateway"], 20000)
        self.assertEqual(reg["loki"], 30000)
        self.assertEqual(reg["postgresql"], 40001)
        # 全集群五位数唯一性（含 180 子系统一对一端口）
        import yaml
        pr = yaml.safe_load((ROOT / "config" / "port-registry.yaml").read_text(encoding="utf-8"))
        all_ports = [x["port"] for x in pr["subsystems"]] + [
            x["port"] for k in ("core", "domains", "observability", "infrastructure") for x in pr[k]]
        self.assertEqual(len(all_ports), 206)
        self.assertEqual(len(set(all_ports)), 206)
        self.assertTrue(all(10000 <= p <= 65535 for p in all_ports))
        self.assertEqual([x["id"] for x in pr["subsystems"]], [s["id"] for s in self.systems])
        numeric = [v for v in reg.values() if isinstance(v, int)]
        self.assertTrue(all(10000 <= v <= 65535 for v in numeric))
        self.assertEqual(len(set(numeric)), len(numeric))

    def test_blueprint_front_end_pack(self):
        import json
        raw = (ROOT / "app" / "blueprint-data.js").read_text(encoding="utf-8")
        bp = json.loads(raw.split("window.MFG_BLUEPRINT = ", 1)[1].rstrip().rstrip(";"))
        self.assertGreaterEqual(len(bp["packs"]), 10)
        self.assertEqual(len(bp["adrs"]), 9)
        self.assertEqual(len(bp["systems"]), 180)
        self.assertEqual(bp["stats"]["subsystem_ports"], 180)
        self.assertTrue((ROOT / "app" / "blueprint.html").is_file())
        self.assertTrue((ROOT / "app" / "js" / "blueprint.js").is_file())
        self.assertTrue((ROOT / "app" / "apple.css").is_file())
        for required in ("app/blueprint.html", "app/js/blueprint.js", "app/apple.css",
                         "app/ports-data.js", "app/blueprint-data.js"):
            self.assertTrue((ROOT / required).is_file(), required)


if __name__ == "__main__":
    unittest.main()
