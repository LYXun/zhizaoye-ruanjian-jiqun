#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Wave 0 运行态工程骨架派生器（自动生成，改源不改生成物）。

数据源：skeleton/data/*.yaml、skeleton/contracts/*.yaml、data/business_chains.yaml、ci/checks.yaml
产物：config/<env>.yaml、contracts/**、db/schema.sql、ci/checks.yaml、app/ops-data.js
所有产物均不含真实凭据、内网地址或客户数据。
"""
from __future__ import annotations

import copy
import json
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SKEL = ROOT / "skeleton"
TS = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
HEAD = "# 自动生成 · 由 scripts/build_runtime_skeleton.py 从 skeleton/ 派生，请勿手改\n"


def load(rel: str):
    return yaml.safe_load((ROOT / rel).read_text(encoding="utf-8"))


def dump(path: Path, data, header: str = HEAD):
    path.parent.mkdir(parents=True, exist_ok=True)
    body = yaml.safe_dump(data, allow_unicode=True, sort_keys=False, default_flow_style=False)
    path.write_text(header + body, encoding="utf-8")


def copy_seed(src: str, dst: str, header: str | None = None):
    p = ROOT / dst
    p.parent.mkdir(parents=True, exist_ok=True)
    text = (ROOT / src).read_text(encoding="utf-8")
    if header:
        text = header + text
    p.write_text(text, encoding="utf-8")


def build_config():
    base = load("skeleton/config/base.yaml")
    dump(ROOT / "config" / "base.yaml", base,
         HEAD + "# 公共配置基线：由 skeleton/config/base.yaml 派生，请勿手改\n")
    envs = {
        "dev": {
            "meta": {"environment": "dev", "purpose": "本地/开发联调", "data_policy": "合成占位数据"},
            "runtime": {"log_level": "DEBUG", "trace_sample_ratio": 1.0},
            "integration": {"outbox_poll_interval_ms": 1000, "max_retries": 3, "event_bus": "<DEV_EVENT_BUS_SECRET_REF>"},
            "security": {"tls_min_version": "1.2", "authn_mode": "OIDC_JWT_RS256", "oidc_issuer": "<DEV_IDP_ISSUER_URL>"},
            "observability": {"log_level": "DEBUG", "metrics_enabled": True},
        },
        "test": {
            "meta": {"environment": "test", "purpose": "自动化契约与回归测试", "data_policy": "合成占位数据"},
            "runtime": {"log_level": "INFO", "trace_sample_ratio": 1.0},
            "integration": {"outbox_poll_interval_ms": 200, "max_retries": 2, "event_bus": "<TEST_EVENT_BUS_SECRET_REF>"},
            "security": {"tls_min_version": "1.2", "authn_mode": "OIDC_JWT_RS256", "oidc_issuer": "<TEST_IDP_ISSUER_URL>"},
            "observability": {"log_level": "INFO", "metrics_enabled": True},
        },
        "staging": {
            "meta": {"environment": "staging", "purpose": "预发与 UAT", "data_policy": "脱敏快照"},
            "runtime": {"log_level": "INFO", "trace_sample_ratio": 0.5},
            "integration": {"outbox_poll_interval_ms": 500, "max_retries": 5, "event_bus": "<STAGING_EVENT_BUS_SECRET_REF>"},
            "security": {"tls_min_version": "1.2", "authn_mode": "OIDC_JWT_RS256", "oidc_issuer": "<STAGING_IDP_ISSUER_URL>"},
            "observability": {"log_level": "INFO", "metrics_enabled": True},
        },
        "prod": {
            "meta": {"environment": "prod", "purpose": "生产运行", "data_policy": "真实业务数据（不入本仓库）"},
            "runtime": {"log_level": "WARN", "trace_sample_ratio": 0.1},
            "integration": {"outbox_poll_interval_ms": 500, "max_retries": 5, "event_bus": "<PROD_EVENT_BUS_SECRET_REF>"},
            "security": {"tls_min_version": "1.3", "authn_mode": "OIDC_JWT_RS256", "oidc_issuer": "<PROD_IDP_ISSUER_URL>"},
            "observability": {"log_level": "WARN", "metrics_enabled": True},
        },
    }
    for env, override in envs.items():
        cfg = copy.deepcopy(base)
        cfg["meta"]["environment"] = env
        cfg["meta"]["generated_at"] = TS
        cfg["meta"]["extends"] = "config/base.yaml"
        for k, v in override.items():
            cfg.setdefault(k, {}).update(v)
        dump(ROOT / "config" / f"{env}.yaml", cfg,
             HEAD + f"# 环境层：{env}；敏感项仅保留密钥服务引用名（<..._SECRET_REF>）\n")


def build_contracts(manifest, ic, mdr, ksb, events):
    sys_ids = {s["id"] for s in manifest["systems"]}
    # 1. 805 条 IF-NNNN 契约登记
    idx = []
    for e in ic["edges"]:
        assert e["from"] in sys_ids and e["to"] in sys_ids, f"非法系统引用：{e['id']}"
        doc = {
            "meta": {"generated_at": TS, "source": "skeleton/data/interface-contracts.yaml", "disclaimer": "字段级映射在评审后补充"},
            "contract_id": e["id"],
            "from_system": e["from"],
            "to_system": e["to"],
            "from_name": e["from_name"],
            "to_name": e["to_name"],
            "from_layer": e["from_layer"],
            "to_layer": e["to_layer"],
            "direction": e["direction"],
            "mode": "EVENT" if e.get("source_resolved") else "DRAFT",
            "contract_version": "1.0.0",
            "status": "DRAFT",
            "field_mapping": {},
            "checklist": {k: False for k in e["contract_checklist"]},
        }
        dump(ROOT / "contracts" / "interfaces" / f"{e['id']}.yaml", doc)
        idx.append({"id": e["id"], "from": e["from"], "to": e["to"], "file": f"contracts/interfaces/{e['id']}.yaml"})
    dump(ROOT / "contracts" / "interfaces" / "index.yaml",
         {"meta": {"generated_at": TS, "count": len(idx), "status": "DRAFT", "source": "skeleton/data/interface-contracts.yaml"},
          "contracts": idx})
    # 2. 125 个数据对象字段契约
    obj_idx = []
    for o in mdr["objects"]:
        doc = {
            "meta": {"generated_at": TS, "source": "skeleton/data/master-data-registry.yaml"},
            "id": o["id"], "name": o["name"], "en": o.get("en"), "kind": o.get("kind"),
            "owner_system": o.get("owner"), "owner_name": o.get("owner_name"),
            "definition": o.get("def"), "fields": o.get("fields", []),
            "pitfall": o.get("pitfall"), "dq_rules": o.get("dq_rules", []),
            "effective_policy": {"effective_from": "created_at", "effective_to": "superseded_at", "versioning": "append-only"},
        }
        dump(ROOT / "contracts" / "schemas" / f"{o['id']}.yaml", doc)
        obj_idx.append({"id": o["id"], "name": o["name"], "owner_system": o.get("owner"), "file": f"contracts/schemas/{o['id']}.yaml"})
    dump(ROOT / "contracts" / "schemas" / "index.yaml",
         {"meta": {"generated_at": TS, "count": len(obj_idx)}, "objects": obj_idx})
    # 3. 事件契约 / OpenAPI / KPI 标准基线
    dump(ROOT / "contracts" / "events" / "events.yaml", events, HEAD)
    dump(ROOT / "contracts" / "events" / "index.yaml",
         {"meta": {"generated_at": TS, "count": len(events["events"]), "format": "CloudEvents/1.0"},
          "events": [{"type": e["type"], "domain": e["domain"], "publisher": e["publisher"],
                      "subscribers": e["subscribers"], "routing_key": e.get("routing_key")} for e in events["events"]]})
    copy_seed("skeleton/contracts/openapi.yaml", "contracts/openapi.yaml", HEAD)
    dump(ROOT / "contracts" / "kpi-standard" / "baseline.yaml", ksb, HEAD)
    copy_seed("skeleton/db/schema.sql", "db/schema.sql")
    copy_seed("skeleton/templates/ci/checks.yaml", "ci/checks.yaml", HEAD)


def build_ops_snapshot(manifest, ic, mdr, ksb, events, chains, ci_checks):
    """运行态 8 个页面的离线数据源（与机读契约同源）。"""
    p0 = [s for s in manifest["systems"] if s.get("priority") == "P0"]
    domains = {}
    for s in manifest["systems"]:
        c = s["category"]
        d = domains.setdefault(c, {"code": c, "name": s.get("category_name", ""), "total": 0, "p0": 0, "status": {}})
        d["total"] += 1
        if s.get("priority") == "P0":
            d["p0"] += 1
        st = (s.get("project") or {}).get("status", "未登记")
        d["status"][st] = d["status"].get(st, 0) + 1
    # 扇出统计（仅登记，不虚构真实流量）
    fanout = {}
    for e in ic["edges"]:
        fanout[e["from"]] = fanout.get(e["from"], 0) + 1
        fanout.setdefault(e["to"], 0)
    top_fanout = sorted(fanout.items(), key=lambda x: -x[1])[:20]
    # 角色矩阵（来自 14 节，页面展示用）
    roles = [
        {"code": "PMO", "name": "项目管理办公室", "scope": "范围/排期/门禁放行", "rights": ["READ", "APPROVE_WAVE"]},
        {"code": "ARCH", "name": "架构负责人", "scope": "ADR/契约/分层红线", "rights": ["READ", "APPROVE_CONTRACT", "APPROVE_ADR"]},
        {"code": "DATA_OWNER", "name": "主数据 Owner", "scope": "唯一主责对象与口径签字", "rights": ["READ", "WRITE_MASTER_DATA"]},
        {"code": "INTEGRATION", "name": "集成工程师", "scope": "IF-NNNN 映射/事件/对账", "rights": ["READ", "WRITE_CONTRACT", "RECONCILE"]},
        {"code": "SECURITY", "name": "安全合规", "scope": "RBAC/ABAC/审计/分区", "rights": ["READ", "AUDIT", "APPROVE_POLICY"]},
        {"code": "SRE", "name": "平台运维", "scope": "部署/发布/回退/SLO", "rights": ["READ", "DEPLOY", "ROLLBACK"]},
        {"code": "QA", "name": "测试验收", "scope": "G0~G8 门禁与用例", "rights": ["READ", "SIGN_OFF"]},
        {"code": "AUDITOR", "name": "内外部审计", "scope": "只读审计证据", "rights": ["READ_AUDIT"]},
    ]
    ops = {
        "meta": {
            "version": "1.0.0", "generated_at": TS,
            "mode": "offline-snapshot",
            "notice": "离线快照：展示登记与契约基线，非实时运行数据；在线环境可切换 API 数据源",
            "source": "skeleton/data/*.yaml + contracts/*.yaml + ci/checks.yaml",
        },
        "systems": [
            {"id": s["id"], "name": s["name"], "abbr": s.get("abbr", ""), "category": s["category"],
             "category_name": s.get("category_name", ""), "layer": s.get("layer", ""),
             "layer_name": s.get("layer_name", ""), "priority": s.get("priority", ""),
             "status": (s.get("project") or {}).get("status", ""), "weeks": s.get("weeks", ""),
             "deploy": s.get("deploy", "")}
            for s in manifest["systems"]
        ],
        "domains": list(domains.values()),
        "p0_ids": [s["id"] for s in p0],
        "contracts": [
            {"id": e["id"], "from": e["from"], "to": e["to"], "from_name": e["from_name"],
             "to_name": e["to_name"], "from_layer": e["from_layer"], "to_layer": e["to_layer"],
             "mode": "EVENT" if e.get("source_resolved") else "DRAFT", "status": "DRAFT",
             "checklist": e["contract_checklist"]}
            for e in ic["edges"]
        ],
        "checklist": ic["contract_checklist"],
        "patterns": ic["integration_patterns"],
        "objects": [
            {"id": o["id"], "name": o["name"], "en": o.get("en", ""), "kind": o.get("kind", ""),
             "owner": o.get("owner", ""), "owner_name": o.get("owner_name", ""),
             "def": o.get("def", ""), "fields": o.get("fields", []),
             "pitfall": o.get("pitfall", ""), "unit": o.get("unit")}
            for o in mdr["objects"]
        ],
        "naming_rules": mdr["naming_rules"],
        "kpis": ksb["kpis"],
        "standards": ksb["standards"],
        "events": events["events"],
        "event_delivery": events["delivery"],
        "chains": [
            {"id": c["id"], "name": c["name"], "alias": c.get("alias", ""), "goal": c.get("goal", ""),
             "owner": c.get("owner", ""), "kpis": c.get("kpis", []), "systems": c.get("systems", [])}
            for c in chains["chains"]
        ],
        "top_fanout": [{"system": k, "count": v} for k, v in top_fanout],
        "gates": [{"id": g["id"], "name": g["name"], "blocking": g["blocking"], "checks": g["checks"]}
                  for g in ci_checks["stages"]],
        "roles": roles,
        "audit_categories": ["MASTER_DATA", "CONTRACT_CHANGE", "AUTHN_AUTHZ", "INTEGRATION", "DEPLOY", "CONFIG_CHANGE", "DATA_EXPORT"],
        "release_waves": [
            {"wave": "0", "name": "基座与契约", "tasks": "T-001~T-010", "gate": "G0~G4", "status": "施工中"},
            {"wave": "1", "name": "P0 核心执行", "tasks": "T-101~T-108", "gate": "G0~G6", "status": "待启动"},
            {"wave": "2", "name": "P1 扩展", "tasks": "T-201~T-203", "gate": "G0~G7", "status": "待启动"},
            {"wave": "3", "name": "P2 优化", "tasks": "T-301~T-302", "gate": "G0~G8", "status": "待启动"},
        ],
    }
    js = "/* 自动生成 · 运行态离线快照，由 scripts/build_runtime_skeleton.py 派生，请勿手改 */\n"
    js += "window.MFG_OPS = " + json.dumps(ops, ensure_ascii=False, separators=(",", ":")) + ";\n"
    p = ROOT / "app" / "ops-data.js"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(js, encoding="utf-8")
    return len(js)


def main():
    import build_data_model
    build_data_model.main()
    manifest = load("skeleton/data/project-manifest.yaml")
    ic = load("skeleton/data/interface-contracts.yaml")
    mdr = load("skeleton/data/master-data-registry.yaml")
    ksb = load("skeleton/data/kpi-standard-baseline.yaml")
    events = load("skeleton/contracts/events.yaml")
    chains = load("data/business_chains.yaml")
    ci_checks = load("ci/checks.yaml")
    build_config()
    build_contracts(manifest, ic, mdr, ksb, events)
    size = build_ops_snapshot(manifest, ic, mdr, ksb, events, chains, ci_checks)
    print(f"runtime skeleton: {len(ic['edges'])} contracts, {len(mdr['objects'])} schemas, "
          f"{len(events['events'])} events, {len(manifest['systems'])} systems, ops-data.js {size // 1024} KB")


if __name__ == "__main__":
    main()
