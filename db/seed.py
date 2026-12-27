#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""种子导入器：把 skeleton/data/*.yaml 导入离线 JSON 快照或 PostgreSQL。

用法：
  python db/seed.py --backend json         # 离线种子快照（零外部依赖，纳入构建）
  python db/seed.py --backend postgres     # 需外部注入 MFG_DATABASE_URL，禁止把连接串写入仓库
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SEED_OUT = ROOT / "db" / "seeds"


def load(rel: str):
    return yaml.safe_load((ROOT / rel).read_text(encoding="utf-8"))


def build_seeds():
    manifest = load("skeleton/data/project-manifest.yaml")
    ic = load("skeleton/data/interface-contracts.yaml")
    mdr = load("skeleton/data/master-data-registry.yaml")
    ksb = load("skeleton/data/kpi-standard-baseline.yaml")
    events = load("skeleton/contracts/events.yaml")
    return {
        "md_system_catalog": [
            {"system_id": s["id"], "name": s["name"], "abbr": s.get("abbr"),
             "category_code": s["category"], "layer_code": s.get("layer"),
             "priority": s.get("priority"), "owner_role": (s.get("project") or {}).get("owner"),
             "metadata": {"category_name": s.get("category_name"), "layer_name": s.get("layer_name"),
                          "description": s.get("description"), "weeks": s.get("weeks")}}
            for s in manifest["systems"]
        ],
        "md_data_object": [
            {"object_name": o["name"], "object_en": o.get("en"), "object_kind": o.get("kind"),
             "owner_system": o.get("owner"), "field_defs": o.get("fields", []),
             "dq_rules": o.get("dq_rules", []), "pitfall": o.get("pitfall")}
            for o in mdr["objects"]
        ],
        "if_contract_registry": [
            {"contract_id": e["id"], "from_system": e["from"], "to_system": e["to"],
             "contract_version": "1.0.0", "mode": "EVENT" if e.get("source_resolved") else "DRAFT",
             "field_mapping": {}, "checklist": {k: False for k in e["contract_checklist"]},
             "status": "DRAFT"}
            for e in ic["edges"]
        ],
        "kpi_definition": [
            {"kpi_code": k["name"], "formula": k.get("formula", ""), "unit": k.get("unit"),
             "direction": k.get("direction"), "pitfall": k.get("pitfall"), "version": "1.0.0"}
            for k in ksb["kpis"]
        ],
        "event_catalog": events["events"],
        "standard_catalog": ksb["standards"],
    }


def write_json(seeds):
    SEED_OUT.mkdir(parents=True, exist_ok=True)
    (SEED_OUT / "README.md").write_text(
        "# 数据库种子快照（自动生成）\n\n"
        "由 `python db/seed.py --backend json` 从 `skeleton/data/*.yaml` 派生；"
        "用于离线契约测试与运行态页面，不含真实业务数据。\n", encoding="utf-8")
    for name, rows in seeds.items():
        (SEED_OUT / f"{name}.json").write_text(
            json.dumps({"count": len(rows), "generated_at": datetime.now(timezone.utc).isoformat(), "items": rows},
                       ensure_ascii=False, indent=2), encoding="utf-8")
    print("seeds(json):", {k: len(v) for k, v in seeds.items()})


def write_postgres(seeds):
    import os
    url = os.environ.get("MFG_DATABASE_URL")
    if not url:
        raise SystemExit("缺少环境变量 MFG_DATABASE_URL；连接串只能由部署环境注入，禁止写入仓库")
    import psycopg
    schema = (ROOT / "db" / "schema.sql").read_text(encoding="utf-8")
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute(schema)
        with conn.cursor() as cur:
            cur.executemany(
                """INSERT INTO m7.md_system_catalog (system_id,name,abbr,category_code,layer_code,priority,owner_role,metadata)
                   VALUES (%(system_id)s,%(name)s,%(abbr)s,%(category_code)s,%(layer_code)s,%(priority)s,%(owner_role)s,%(metadata)s)
                   ON CONFLICT (system_id) DO UPDATE SET name=EXCLUDED.name, updated_at=now(), version=m7.md_system_catalog.version+1""",
                [{**r, "metadata": json.dumps(r["metadata"], ensure_ascii=False)} for r in seeds["md_system_catalog"]])
            cur.executemany(
                """INSERT INTO m7.md_data_object (object_name,object_en,object_kind,owner_system,field_defs,dq_rules,pitfall)
                   VALUES (%(object_name)s,%(object_en)s,%(object_kind)s,%(owner_system)s,%(field_defs)s,%(dq_rules)s,%(pitfall)s)
                   ON CONFLICT (object_name) DO UPDATE SET owner_system=EXCLUDED.owner_system, updated_at=now()""",
                [{**r, "field_defs": json.dumps(r["field_defs"], ensure_ascii=False),
                  "dq_rules": json.dumps(r["dq_rules"], ensure_ascii=False)} for r in seeds["md_data_object"]])
            cur.executemany(
                """INSERT INTO m7.if_contract_registry (contract_id,from_system,to_system,mode,checklist,status)
                   VALUES (%(contract_id)s,%(from_system)s,%(to_system)s,%(mode)s,%(checklist)s,%(status)s)
                   ON CONFLICT (contract_id) DO NOTHING""",
                [{**r, "checklist": json.dumps(r["checklist"], ensure_ascii=False)} for r in seeds["if_contract_registry"]])
            cur.executemany(
                """INSERT INTO m7.kpi_definition (kpi_code,formula,unit,direction,pitfall,version)
                   VALUES (%(kpi_code)s,%(formula)s,%(unit)s,%(direction)s,%(pitfall)s,%(version)s)
                   ON CONFLICT (kpi_code) DO NOTHING""", seeds["kpi_definition"])
    print("seeds(postgres): applied")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=["json", "postgres"], default="json")
    args = ap.parse_args()
    data = build_seeds()
    if args.backend == "json":
        write_json(data)
    else:
        write_postgres(data)
