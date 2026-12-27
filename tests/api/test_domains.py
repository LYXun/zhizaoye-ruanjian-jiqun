"""v2.0 12 业务域模块化服务组契约与端到端业务测试（ADR-0009）。"""
import sys
import unittest
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
from helpers import load_service, token  # noqa: E402

MODEL = yaml.safe_load((ROOT / "db" / "data_model.yaml").read_text(encoding="utf-8"))
CLIENTS = {s: TestClient(load_service(f"domains/{s}")) for s in MODEL["domains"]}
READ = {"Authorization": token("QA")}


def write_hdr(key: str, contract: str = "IF-0001"):
    return {"Authorization": token("INTEGRATION"), "Idempotency-Key": key, "X-Contract-Id": contract}


class TestDomainServices(unittest.TestCase):
    def test_all_12_domains_baseline(self):
        self.assertEqual(len(CLIENTS), 12)
        total_sys = 0
        for schema, cli in CLIENTS.items():
            self.assertEqual(cli.get("/healthz").json()["status"], "alive", schema)
            self.assertEqual(cli.get("/readyz").json()["status"], "ready", schema)
            meta = cli.get("/v1/meta", headers=READ)
            self.assertEqual(meta.status_code, 200, schema)
            spec = meta.json()["data"]
            self.assertEqual(spec["schema"], schema)
            self.assertEqual(spec["port"], MODEL["domains"][schema]["port"])
            self.assertEqual(len(spec["tables"]), len(MODEL["domains"][schema]["tables"]))
            total_sys += len(spec["systems"])
            # 默认 DENY
            first = spec["resources"][0]["name"]
            self.assertIn(cli.post(f"/v1/{first}", json={}).status_code, (401, 403))
            # 缺幂等键/契约头的写请求应 400
            r = cli.post(f"/v1/{first}", headers={"Authorization": token("INTEGRATION")}, json={})
            self.assertEqual(r.status_code, 400)
            self.assertEqual(r.json()["code"], "VALIDATION_ERROR")
            self.assertEqual(cli.get("/v1/records", headers=READ).status_code, 200)
        self.assertEqual(total_sys, 180)

    def test_m1_bom_state_machine_idempotency_and_audit(self):
        cli = CLIENTS["m1"]
        body = {"bom_no": "BOM-T-001", "parent_code": "P-100", "child_code": "C-200",
                "qty_per": 2, "bom_type": "EBOM", "ecn_no": "ECN-T-001"}
        hdr = write_hdr("idem-m1-bom-create-001")
        r = cli.post("/v1/eng_bom", headers=hdr, json=body)
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(r.json()["data"]["status"], "DRAFT")
        # 幂等重放
        rep = cli.post("/v1/eng_bom", headers=hdr, json=body)
        self.assertEqual(rep.status_code, 201)
        self.assertEqual(rep.json()["data"]["bom_no"], "BOM-T-001")
        # 幂等键冲突
        conf = cli.post("/v1/eng_bom", headers=hdr, json={**body, "qty_per": 3})
        self.assertEqual(conf.status_code, 409)
        self.assertEqual(conf.json()["code"], "IDEMPOTENCY_CONFLICT")
        # 业务键重复
        dup = cli.post("/v1/eng_bom", headers=write_hdr("idem-m1-bom-dup-001"), json=body)
        self.assertEqual(dup.status_code, 409)
        self.assertEqual(dup.json()["code"], "DUPLICATE_BUSINESS_KEY")
        # 非法跃迁
        bad = cli.post("/v1/eng_bom/BOM-T-001/transition",
                       headers=write_hdr("idem-m1-bom-tr-bad"), json={"status": "RELEASED"})
        self.assertEqual(bad.status_code, 400)
        # 合法跃迁 + 乐观锁
        tr = cli.post("/v1/eng_bom/BOM-T-001/transition",
                      headers=write_hdr("idem-m1-bom-tr-001"), json={"status": "REVIEW", "version": 1})
        self.assertEqual(tr.status_code, 200, tr.text)
        self.assertEqual(tr.json()["data"]["status"], "REVIEW")
        self.assertEqual(tr.json()["data"]["version"], 2)
        vc = cli.post("/v1/eng_bom/BOM-T-001/transition",
                      headers=write_hdr("idem-m1-bom-tr-vc"), json={"status": "RELEASED", "version": 1})
        self.assertEqual(vc.status_code, 409)
        self.assertEqual(vc.json()["code"], "VERSION_CONFLICT")
        ok = cli.post("/v1/eng_bom/BOM-T-001/transition",
                      headers=write_hdr("idem-m1-bom-tr-002"), json={"status": "RELEASED", "version": 2})
        self.assertEqual(ok.status_code, 200)
        got = cli.get("/v1/eng_bom/BOM-T-001", headers=READ)
        self.assertEqual(got.json()["data"]["status"], "RELEASED")
        actions = [e["action"] for e in cli.app.state.audit.query()]
        self.assertIn("CREATE_ENG_BOM", actions)
        self.assertIn("TRANSITION_ENG_BOM", actions)

    def test_representative_domain_transactions(self):
        samples = [
            ("m2", "plan_demand", {"demand_no": "D-T-001", "source_system": "M11-01",
                                   "product_code": "P-100", "qty": 50, "due_at": "2026-12-30T00:00:00Z"}, "CONFIRMED"),
            ("m4", "wms_inventory", {"inventory_no": "INV-T-001", "material_code": "MAT-A",
                                     "batch_no": "BAT-A", "location_code": "LOC-A",
                                     "qty_on_hand": 100, "qty_reserved": 0}, "QUARANTINE"),
            ("m5", "qms_defect", {"defect_no": "DF-T-001", "batch_no": "BAT-A",
                                  "defect_code": "DIM-01", "severity": "MAJOR", "qty": 2}, "REWORK"),
            ("m9", "ot_firewall_rule", {"rule_no": "RULE-T-001", "src_zone": "OT-2",
                                        "dst_zone": "DMZ", "protocol": "TCP", "port_num": 443,
                                        "action": "ALLOW"}, "ACTIVE"),
            ("m10", "fin_voucher", {"voucher_no": "V-T-001", "voucher_type": "转",
                                    "period": "2026-12", "debit_amt": 100, "credit_amt": 100}, "POSTED"),
        ]
        for schema, resource, body, target in samples:
            cli = CLIENTS[schema]
            key = body[next(iter(body))]
            r = cli.post(f"/v1/{resource}", headers=write_hdr(f"idem-{schema}-{resource}-001"), json=body)
            self.assertEqual(r.status_code, 201, f"{schema}/{resource}: {r.text}")
            tr = cli.post(f"/v1/{resource}/{key}/transition",
                          headers=write_hdr(f"idem-{schema}-{resource}-tr"), json={"status": target})
            self.assertEqual(tr.status_code, 200, f"{schema}/{resource} → {target}: {tr.text}")
            got = cli.get(f"/v1/{resource}/{key}", headers=READ)
            self.assertEqual(got.status_code, 200)
            state_col = next(r["state_col"] for r in cli.app.state.spec["resources"]
                             if r["name"] == resource)
            self.assertEqual(got.json()["data"][state_col], target)


if __name__ == "__main__":
    unittest.main()
