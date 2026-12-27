# -*- coding: utf-8 -*-
"""v2.0 12 域模块化服务组派生器（单一事实源 db/data_model.yaml + data/systems.yaml）。

派生产物：services/domains/<m*>/app.py（12 个可运行 FastAPI 域服务）、
services/domains/registry.json（机读服务注册表）、services/domains/__init__.py。
禁止手改生成物；业务语义由 db/data_model.yaml 的表、状态机与必填约束驱动。
"""
from __future__ import annotations

import json
import pprint
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
MODEL = ROOT / "db" / "data_model.yaml"
DOMAINS = ROOT / "services" / "domains"
HEAD = "# 自动生成 · 由 scripts/build_domain_services.py 从 db/data_model.yaml 派生，请勿手改\n"


def state_column(t: dict) -> str | None:
    if not t.get("states"):
        return None
    cols = list(t["columns"])
    for name in ("status", "revision_state", "report_state", "stock_state", "gate_code", "disposition"):
        if name in cols:
            return name
    for name in cols:
        if name.endswith("_state") or name.endswith("_status"):
            return name
    raise ValueError(f"{t['name']} 声明了 states 但未找到对应状态列")


def build_spec(schema: str, dom: dict, systems: list[dict]) -> dict:
    resources = []
    tables = []
    for t in dom["tables"]:
        scol = state_column(t)
        cols = []
        for cname, cdef in t["columns"].items():
            cols.append({
                "name": cname, "type": cdef["type"],
                "required": bool(cdef.get("null", True) is False) and cname != scol,
                "note": cdef.get("note", ""),
            })
        tables.append(f"{schema}.{t['name']}")
        resources.append({
            "name": t["name"], "table": f"{schema}.{t['name']}", "key": t["key"],
            "comment": t["comment"], "columns": cols,
            "state_col": scol, "states": t.get("states", []),
            "transitions": t.get("transitions", {}),
        })
    return {
        "code": dom["code"], "schema": schema, "name": dom["name"],
        "port": dom["port"], "owner_role": dom.get("owner_role", "<待填>"),
        "api": f"/api/domain-{schema}",
        "systems": [s["id"] for s in systems],
        "p0": [s["id"] for s in systems if s.get("priority") == "P0"],
        "tables": tables, "resources": resources,
    }


def main():
    model = yaml.safe_load(MODEL.read_text(encoding="utf-8"))
    systems = yaml.safe_load((ROOT / "data" / "systems.yaml").read_text(encoding="utf-8"))["systems"]
    DOMAINS.mkdir(parents=True, exist_ok=True)
    (DOMAINS / "__init__.py").write_text(HEAD + '"""v2.0 12 业务域模块化服务组（由脚本派生）。"""\n', encoding="utf-8")
    registry = {"version": "2.0.0", "adr": "ADR-0009", "domains": []}
    for schema, dom in model["domains"].items():
        spec = build_spec(schema, dom, [s for s in systems if s.get("category") == dom["code"]])
        registry["domains"].append({k: spec[k] for k in
                                    ("code", "schema", "name", "port", "api", "owner_role",
                                     "systems", "p0", "tables")} |
                                   {"resources": [r["name"] for r in spec["resources"]]})
        folder = DOMAINS / schema
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "__init__.py").write_text(HEAD, encoding="utf-8")
        body = (HEAD + '"""' + f"{dom['code']} {dom['name']} · 域服务入口（WBS Wave 1 / v2.0）。" + '"""\n'
                "from __future__ import annotations\n\n"
                "import sys\nfrom pathlib import Path\n\n"
                "ROOT = Path(__file__).resolve().parents[3]\n"
                'sys.path.insert(0, str(ROOT / "services"))\n\n'
                "from domains.common import make_domain_app  # noqa: E402\n\n"
                "SPEC = " + pprint.pformat(spec, width=110, sort_dicts=False) + "\n\n"
                "app = make_domain_app(SPEC)\n")
        (folder / "app.py").write_text(body, encoding="utf-8", newline="\n")
    registry = {"_generated": "scripts/build_domain_services.py · db/data_model.yaml", **registry}
    (DOMAINS / "registry.json").write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n",
                                           encoding="utf-8", newline="\n")
    print(f"build_domain_services: {len(registry['domains'])} 域服务 / "
          f"{sum(len(d['resources']) for d in registry['domains'])} 资源 / "
          f"端口 {min(model['domains'][k]['port'] for k in model['domains'])}-"
          f"{max(model['domains'][k]['port'] for k in model['domains'])}")


if __name__ == "__main__":
    sys.exit(main())
