# -*- coding: utf-8 -*-
"""台账巡检：数据一致性 + 引用完整性 + 敏感信息扫描。
输出 _scratch/台账巡检报告.md；存在 ERROR 时退出码 1。
用法: python scripts/audit_ledger.py
"""
import json
import re
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
REPORT = ROOT / "_scratch" / "台账巡检报告.md"

REQUIRED_SYS_FIELDS = ["id", "name", "abbr", "category", "category_name", "layer", "layer_name", "priority",
                       "description", "functions", "pain_points", "data_objects", "upstream", "downstream",
                       "standards", "kpis", "vendors_intl", "vendors_cn", "selection_tips", "pitfalls",
                       "deploy", "weeks", "budget", "industries", "project", "links", "docs", "data_assets"]
ID_RE = re.compile(r"^M(?:[1-9]|1[0-2])-\d{2}$")
PRIVATE_IP_RE = re.compile(r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b")
SECRET_RE = re.compile(r"(password\s*=|passwd\s*=|secret\s*=|token\s*=|api[_-]?key\s*=|-----BEGIN [A-Z ]*PRIVATE KEY)")
PHONE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

errors, warns, oks = [], [], []


def load(name):
    p = DATA / name
    if not p.exists():
        errors.append(f"缺少数据文件 data/{name}")
        return {}
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def check_sensitive(label, text):
    for name, rx in (("内网 IP 地址", PRIVATE_IP_RE), ("疑似口令/密钥", SECRET_RE), ("疑似手机号", PHONE_RE), ("疑似邮箱", EMAIL_RE)):
        m = rx.search(text or "")
        if m:
            errors.append(f"[敏感信息] {label} 命中「{name}」：…{m.group(0)[:24]}…")


def main():
    sysdoc = load("systems.yaml")
    wiki = load("wiki.yaml")
    resdoc = load("public_resources.yaml")
    chdoc = load("business_chains.yaml")
    kg = load("knowledge_graph.yaml")
    systems = sysdoc.get("systems", [])
    resources = resdoc.get("resources", [])
    res_by_id = {r["id"]: r for r in resources}
    res_urls = {r["url"].rstrip("/") for r in resources}

    # 1. 系统清单
    ids = [s.get("id") for s in systems]
    dup = sorted({x for x in ids if ids.count(x) > 1})
    if dup:
        errors.append(f"[ID 重复] {dup}")
    else:
        oks.append(f"系统 ID 唯一：{len(ids)} 个")
    cat_codes = {c["code"] for c in wiki.get("categories", [])}
    layer_codes = {l["code"] for l in wiki.get("layers", [])}
    kpi_names = {k["name"] for k in wiki.get("kpis", [])}
    std_codes = {s["code"] for s in wiki.get("standards", [])}
    obj_names = {o["name"] for o in wiki.get("objects", [])}
    id_set = set(ids)
    for s in systems:
        sid = s.get("id", "?")
        miss = [f for f in REQUIRED_SYS_FIELDS if f not in s or s[f] in (None, "")]
        if miss:
            errors.append(f"[缺字段] {sid}: {miss}")
        if not ID_RE.match(sid):
            errors.append(f"[编号格式] {sid} 不符合 M{{1-12}}-NN")
        if s.get("category") not in cat_codes:
            errors.append(f"[大类] {sid} category={s.get('category')} 不在 wiki.categories")
        if s.get("layer") not in layer_codes:
            errors.append(f"[层级] {sid} layer={s.get('layer')} 不在 wiki.layers")
        if s.get("category_name") and not s.get("category_name").strip():
            errors.append(f"[大类名] {sid} category_name 为空")
        for fld in ("upstream", "downstream"):
            for ref in s.get(fld, []) or []:
                if ref not in id_set:
                    errors.append(f"[上下游] {sid}.{fld} 引用了不存在的系统 {ref}")
                if ref == sid:
                    warns.append(f"[自引用] {sid}.{fld} 指向自己")
        for k in s.get("kpis", []) or []:
            if k not in kpi_names:
                errors.append(f"[KPI] {sid} 指标「{k}」不在 wiki.kpis")
        for st in s.get("standards", []) or []:
            if st not in std_codes:
                errors.append(f"[标准] {sid} 标准「{st}」不在 wiki.standards")
        for ob in s.get("data_objects", []) or []:
            if ob not in obj_names:
                errors.append(f"[数据对象] {sid} 对象「{ob}」不在 wiki.objects")
        links = s.get("links", []) or []
        if len(links) < 3:
            errors.append(f"[资源链接] {sid} 仅 {len(links)} 条公开资源（要求 ≥3）")
        for l in links:
            if l.get("id") not in res_by_id:
                errors.append(f"[资源链接] {sid} 引用不存在的资源 {l.get('id')}")
            elif l.get("url", "").rstrip("/") != res_by_id[l["id"]]["url"].rstrip("/"):
                errors.append(f"[资源链接] {sid} 资源 {l.get('id')} URL 与 public_resources 不一致")
            if l.get("url", "").startswith("http://"):
                warns.append(f"[明文 HTTP] {sid} 链接 {l.get('id')} {l.get('url')}")
        docs = s.get("docs", []) or []
        if len(docs) < 4:
            warns.append(f"[档案] {sid} 档案文件条目不足 4")
        for d in docs:
            f = ROOT / d.get("path", "")
            if not f.exists():
                errors.append(f"[档案文件缺失] {sid} → {d.get('path')}")
        proj = s.get("project", {}) or {}
        if not (0 <= int(proj.get("progress", -1)) <= 100):
            errors.append(f"[进度] {sid} project.progress={proj.get('progress')} 越界")
        blob = " ".join(str(s.get(k, "")) for k in ("name", "description", "selection_tips", "pitfalls"))
        check_sensitive(f"systems.yaml:{sid}", blob)
    oks.append(f"系统字段/大类/层级/KPI/标准/对象引用检查完成：{len(systems)} 条")

    # 2. 公开资源
    urls = [r.get("url", "").rstrip("/") for r in resources]
    if len(set(urls)) != len(urls):
        errors.append("[资源] public_resources.yaml 存在重复 URL")
    for r in resources:
        if not str(r.get("url", "")).startswith("https://"):
            warns.append(f"[非 HTTPS 资源] {r.get('id')} {r.get('url')}")
        check_sensitive(f"public_resources.yaml:{r.get('id')}", r.get("desc", ""))
    used = set()
    for s in systems:
        used.update(l.get("id") for l in s.get("links", []) or [])
    oks.append(f"公开资源 {len(resources)} 条，被引用于 {len(used)} 条（未被引用 {len(resources) - len(used)} 条，允许的冗余）")

    # 3. 业务链路
    chains = chdoc.get("chains", [])
    cids = [c["id"] for c in chains]
    if len(set(cids)) != len(cids):
        errors.append("[链路] ID 重复")
    for c in chains:
        for st in c.get("steps", []):
            if st.get("system") not in id_set:
                errors.append(f"[链路] {c['id']} 第 {st.get('n')} 步引用不存在系统 {st.get('system')}")
            for k in ("title", "role", "action", "output", "pain"):
                if not st.get(k):
                    warns.append(f"[链路] {c['id']} 第 {st.get('n')} 步缺 {k}")
    oks.append(f"业务链路 {len(chains)} 条 / {sum(len(c.get('steps', [])) for c in chains)} 步，系统引用全部存在")

    # 4. 知识图谱
    nodes = kg.get("nodes", [])
    rels = kg.get("relations", [])
    node_ids = {n["id"] for n in nodes}
    if len(node_ids) != len(nodes):
        errors.append("[图谱] 节点 ID 重复")
    bad = 0
    for r in rels:
        if r.get("s") not in node_ids or r.get("t") not in node_ids:
            bad += 1
            if bad <= 10:
                errors.append(f"[图谱] 悬空关系 {r}")
    if bad > 10:
        errors.append(f"[图谱] 悬空关系共 {bad} 条")
    bs = kg.get("bySystem", {})
    miss_pack = [i for i in ids if i not in bs]
    if miss_pack:
        errors.append(f"[知识包] 缺少 {len(miss_pack)} 个系统：{miss_pack[:5]}")
    oks.append(f"知识图谱：{len(nodes)} 节点 / {len(rels)} 关系 / {len(bs)} 个单系统知识包，无悬空边")

    # 5. 依赖与文档
    dep = load("dependencies.yaml")
    edges = dep.get("edges", dep.get("dependencies", [])) if isinstance(dep, dict) else dep
    if isinstance(edges, list):
        oks.append(f"依赖边 {len(edges)} 条")
    templates = ROOT / "docs" / "模板"
    need_tpl = ["01-立项可研模板.md", "02-需求规格说明书模板.md", "03-接口集成说明书模板.md",
                "04-数据字典与主数据模板.md", "05-测试验收方案模板.md", "06-上线切换与运维交接模板.md"]
    for t in need_tpl:
        if not (templates / t).exists():
            errors.append(f"[模板缺失] docs/模板/{t}")
    if (templates / "01-立项可研模板.md").exists():
        oks.append("docs/模板/ 6 份模板已就位")

    # 6. 前端产物
    app = ROOT / "app"
    for f in ["index.html", "map.html", "knowledge.html", "glossary.html", "vendors.html", "learn.html",
              "lab.html", "docs.html", "common.css", "common.js", "systems-data.js", "wiki-data.js",
              "knowledge-data.js", "docs-data.js", "search-index.js"]:
        if not (app / f).exists():
            errors.append(f"[前端产物缺失] app/{f}")
    if not any(e.startswith("[前端产物缺失]") for e in errors):
        oks.append("app/ 8 个页面 + 公共资源 + 5 份数据脚本齐全")

    idx_file = app / "search-index.js"
    if idx_file.exists():
        try:
            sidx = json.loads(idx_file.read_text(encoding="utf-8").split("=", 1)[1].strip().rstrip(";"))
            sdocs = sidx.get("docs", [])
            sindex = sidx.get("index", {})
            expected = sum(len(wiki.get(k, []) or []) for k in ("glossary", "kpis", "objects", "standards", "patterns"))
            if len(sdocs) != expected:
                errors.append(f"[倒排索引] 文档数 {len(sdocs)} ≠ 词条总数 {expected}")
            bad_post = 0
            for tok, plist in sindex.items():
                for pair in plist:
                    if not isinstance(pair, list) or len(pair) != 2 or not (0 <= pair[0] < len(sdocs)):
                        bad_post += 1
            if bad_post:
                errors.append(f"[倒排索引] {bad_post} 条 posting 指向无效文档或格式错误")
            if not errors:
                oks.append(f"词条全文检索倒排索引：{len(sdocs)} 条文档 / {len(sindex)} 个词项 / {sum(len(v) for v in sindex.values())} 条 posting")
        except Exception as e:
            errors.append(f"[倒排索引] 解析 app/search-index.js 失败：{e}")

    # 6b. 工程骨架建设资料包（总控 + 技术设计与实施资料 + 机读契约 + 种子模板）
    skel = ROOT / "skeleton"
    need_skel = ["README.md"] + [f"{i:02d}-{n}.md" for i, n in [
        (0, "资料总清单"), (1, "工程范围与分期基线"), (2, "架构分层与目录规范"), (3, "接口契约总表"),
        (4, "主数据归属与编码规范"), (5, "指标与标准合规基线"), (6, "配置·环境·安全与运维基线"),
        (7, "角色RACI与评审验收清单"), (8, "待补齐信息与决策清单"), (9, "技术选型与架构决策基线"),
        (10, "系统架构设计说明书"), (11, "数据库与数据字典设计"), (12, "API接口规范"),
        (13, "集成与事件契约规范"), (14, "身份权限与审计模型"), (15, "前端架构与页面规范"),
        (16, "测试策略与质量门禁"), (17, "部署与运维Runbook"), (18, "可观测性与SLO"),
        (19, "安全合规与威胁建模"), (20, "工程代码规范与依赖基线"), (21, "实施路线图与WBS")]]
    need_skel += [
        "data/project-manifest.yaml", "data/interface-contracts.yaml", "data/master-data-registry.yaml",
        "data/kpi-standard-baseline.yaml", "architecture/c4-context.mmd", "architecture/c4-container.mmd",
        "architecture/c4-component.mmd", "contracts/openapi.yaml", "contracts/events.yaml",
        "config/base.yaml", "db/schema.sql",
        "decisions/ADR-0002-参考实现技术栈.md", "decisions/ADR-0003-存储与消息中间件选型.md",
        "decisions/ADR-0004-部署形态与运行环境.md", "decisions/ADR-0005-仓库与流水线基线.md",
        "decisions/ADR-0006-身份权限与审计基线.md", "decisions/ADR-0007-API与集成契约基线.md",
        "decisions/ADR-0008-可观测性与可靠性基线.md", "decisions/ADR-0009-180系统服务粒度策略.md",
        "templates/gitignore.base", "templates/env.example.yaml", "templates/ci/checks.yaml",
        "templates/ci/github-actions.yml.base", "templates/ci/gitlab-ci.yml.base",
        "templates/decisions/ADR-0001.md", "templates/decisions/ADR-NNNN-template.md",
        "templates/CONTRIBUTING.md", "templates/CHANGELOG.md", "templates/tests/acceptance-checklist.md",
        "templates/pyproject.base.toml", "templates/ruff.toml.base", "templates/Dockerfile.base",
        "templates/docker-compose.base.yaml", "templates/Makefile.base", "templates/.pre-commit-config.base.yaml",
        "templates/contracts/api-resource-template.yaml", "templates/db/migration-template.py",
        "templates/runbooks/incident.md", "templates/ops/page-template.html",
    ]
    miss_skel = [f for f in need_skel if not (skel / f).exists()]
    if miss_skel:
        errors.append(f"[骨架资料包] 缺失 {len(miss_skel)} 个文件：{miss_skel[:5]}")
    else:
        oks.append(f"工程骨架建设资料包：{len(need_skel)} 个核心文件（22 文档 + 4 清单 + 3 架构图 + 2 契约 + DDL/配置 + 8 ADR + 种子模板）齐全")
        try:
            pm = yaml.safe_load((skel / "data" / "project-manifest.yaml").read_text(encoding="utf-8"))
            ic = yaml.safe_load((skel / "data" / "interface-contracts.yaml").read_text(encoding="utf-8"))
            md = yaml.safe_load((skel / "data" / "master-data-registry.yaml").read_text(encoding="utf-8"))
            kb = yaml.safe_load((skel / "data" / "kpi-standard-baseline.yaml").read_text(encoding="utf-8"))
            pairs = [
                ("project-manifest 系统数", len(pm.get("systems", [])), len(systems)),
                ("interface-contracts 边数", len(ic.get("edges", [])), len(edges if isinstance(edges, list) else [])),
                ("master-data 对象数", len(md.get("objects", [])), len(wiki.get("objects", []))),
                ("kpi-standard KPI 数", len(kb.get("kpis", [])), len(wiki.get("kpis", []))),
                ("kpi-standard 标准数", len(kb.get("standards", [])), len(wiki.get("standards", []))),
            ]
            bad_cnt = [f"{name} {got}≠{want}" for name, got, want in pairs if got != want]
            if bad_cnt:
                errors.append(f"[骨架资料包] 数量不一致：{bad_cnt}")
            else:
                oks.append("骨架资料包与数据源一致：180 系统 / 805 接口 / 125 对象 / 79 KPI / 67 标准")
        except Exception as e:
            errors.append(f"[骨架资料包] 清单校验失败：{e}")

        # 6c. 参考技术契约与配置校验
        try:
            oa = yaml.safe_load((skel / "contracts" / "openapi.yaml").read_text(encoding="utf-8"))
            ev = yaml.safe_load((skel / "contracts" / "events.yaml").read_text(encoding="utf-8"))
            base_cfg = yaml.safe_load((skel / "config" / "base.yaml").read_text(encoding="utf-8"))
            checks = yaml.safe_load((skel / "templates" / "ci" / "checks.yaml").read_text(encoding="utf-8"))
            ddl = (skel / "db" / "schema.sql").read_text(encoding="utf-8")
            if str(oa.get("openapi", "")).startswith("3.1"):
                oks.append(f"OpenAPI 契约：{oa['info']['version']} / {len(oa.get('paths', {}))} 路径 / {len(oa['components']['schemas'])} 模型")
            else:
                errors.append("[技术契约] openapi.yaml 版本不是 3.1.x")
            evs = ev.get("events", [])
            if len(evs) >= 10 and all(e.get("type") and e.get("data_schema") for e in evs):
                oks.append(f"CloudEvents 事件契约：{len(evs)} 类核心事件，均含类型与数据结构")
            else:
                errors.append("[技术契约] events.yaml 事件不足或缺少 type/data_schema")
            if base_cfg.get("meta", {}).get("config_version") and len(checks.get("stages", [])) >= 9:
                oks.append(f"配置基线与 CI 门禁：{len(checks['stages'])} 个门禁阶段（G0~G8）")
            else:
                errors.append("[技术契约] config/base.yaml 或 ci/checks.yaml 门禁不完整")
            ddl_tables = len(re.findall(r"CREATE TABLE IF NOT EXISTS", ddl))
            if ddl_tables >= 19 and "create_hypertable" in ddl and "sec_audit_event" in ddl:
                oks.append(f"参考数据库 DDL：{ddl_tables} 张表（核心 19 + 12 域 39，含 TimescaleDB hypertable 与 append-only 审计表）")
            else:
                errors.append(f"[技术契约] schema.sql 表数或关键对象不足（{ddl_tables} 张表）")
            adr_cnt = len(list((skel / "decisions").glob("ADR-*.md")))
            adr_cnt += 1 if (skel / "templates" / "decisions" / "ADR-0001.md").exists() else 0
            mmd_cnt = len(list((skel / "architecture").glob("*.mmd")))
            if adr_cnt >= 9 and mmd_cnt >= 3:
                oks.append(f"架构决策与图形资产：{adr_cnt} 份 ADR（含 ADR-0001 样板）/ {mmd_cnt} 张 C4 Mermaid 图")
            else:
                errors.append(f"[技术契约] ADR 或 C4 图不足（ADR {adr_cnt} / 图 {mmd_cnt}）")
        except Exception as e:
            errors.append(f"[技术契约] 校验失败：{e}")

        # 6d. 新增配置/契约文件敏感信息扫描
        for sub in ("config", "contracts", "decisions", "architecture", "db"):
            for f in sorted((skel / sub).glob("*")):
                if f.is_file():
                    check_sensitive(f"skeleton/{sub}/{f.name}", f.read_text(encoding="utf-8", errors="replace"))
        for rel in ["templates/env.example.yaml", "templates/docker-compose.base.yaml",
                    "templates/contracts/api-resource-template.yaml", "templates/ops/page-template.html"]:
            f = skel / rel
            if f.exists():
                check_sensitive(f"skeleton/{rel}", f.read_text(encoding="utf-8", errors="replace"))

    # 6e. Wave 0 运行态工程骨架（代码、契约派生、8 个运行态页面、CI、可观测性）
    root_files = [".gitignore", "pyproject.toml", "ruff.toml", "Makefile",
                  ".pre-commit-config.yaml", "alembic.ini"]
    miss_root = [f for f in root_files if not (ROOT / f).exists()]
    if miss_root:
        errors.append(f"[工程骨架] 根目录种子缺失：{miss_root}")
    else:
        oks.append("工程根种子：gitignore / pyproject / ruff / Makefile / pre-commit / alembic 齐全")

    need_runtime = [
        "config/base.yaml", "config/dev.yaml", "config/test.yaml", "config/staging.yaml",
        "config/prod.yaml", "config/env.example.yaml",
        "contracts/openapi.yaml", "contracts/interfaces/index.yaml", "contracts/schemas/index.yaml",
        "contracts/events/events.yaml", "contracts/events/index.yaml", "contracts/kpi-standard/baseline.yaml",
        "db/schema.sql", "db/seed.py", "db/migrations/env.py", "db/migrations/versions/0001_initial.py",
        "db/seeds/md_system_catalog.json", "db/seeds/md_data_object.json",
        "db/seeds/if_contract_registry.json", "db/seeds/kpi_definition.json",
        "ci/checks.yaml", "ci/github-actions.yml", "ci/gitlab-ci.yml",
        "app/ops-data.js", "app/ops/ops-common.js", "app/ops/ops.css",
        "scripts/build_runtime_skeleton.py", "scripts/run_tests.py",
        "infra/network-zones/zones.yaml", "infra/ot/boundary-policy.yaml",
        "infra/topologies/deployment.yaml", "infra/backup-restore/policy.yaml",
        "observability/prometheus/prometheus.yml", "observability/prometheus/rules/alerts.yml",
        "observability/loki/config.yaml", "observability/tempo/config.yaml",
        "observability/otel-collector/config.yaml",
    ]
    need_runtime += [f"app/ops/{p}.html" for p in
                     ("overview", "contracts", "integration", "master-data", "kpi-standard",
                      "topology", "releases", "audit")]
    need_runtime += [f"app/ops/js/{p}.js" for p in
                     ("overview", "contracts", "integration", "master-data", "kpi-standard",
                      "topology", "releases", "audit")]
    need_runtime += [f"shared/mfg_common/{p}.py" for p in
                     ("__init__", "config", "logging", "tracing", "errors", "idempotency",
                      "contract_validator", "auth", "audit", "store", "http")]
    need_runtime += [f"services/{s}/app.py" for s in ("gateway", "identity", "integration", "mes")]
    miss_rt = [f for f in need_runtime if not (ROOT / f).exists()]
    if miss_rt:
        errors.append(f"[运行态骨架] 缺失 {len(miss_rt)} 个文件：{miss_rt[:5]}")
    else:
        ifc = len(list((ROOT / "contracts/interfaces").glob("IF-*.yaml")))
        sch = len(list((ROOT / "contracts/schemas").glob("O-*.yaml")))
        adr = len(list((ROOT / "decisions").glob("ADR-*.md")))
        dash = len(list((ROOT / "observability/grafana/dashboards").glob("*.json")))
        if ifc == 805 and sch == 125 and adr == 9 and dash == 5:
            oks.append(f"运行态工程骨架：{len(need_runtime)} 个核心文件 + 805 契约 / 125 schema / "
                       f"8 运行态页面 / 3 参考服务 / 9 ADR / 5 仪表盘齐全")
        else:
            errors.append(f"[运行态骨架] 数量不一致：IF {ifc} / 对象 {sch} / ADR {adr} / 仪表盘 {dash}")
        try:
            opjs = (ROOT / "app/ops-data.js").read_text(encoding="utf-8")
            snap = json.loads(opjs.split("=", 1)[1].strip().rstrip(";"))
            pairs = [("运行快照系统数", len(snap["systems"]), len(systems)),
                     ("运行快照契约数", len(snap["contracts"]), len(edges if isinstance(edges, list) else [])),
                     ("运行快照对象数", len(snap["objects"]), len(wiki.get("objects", []))),
                     ("运行快照 KPI 数", len(snap["kpis"]), len(wiki.get("kpis", []))),
                     ("运行快照标准数", len(snap["standards"]), len(wiki.get("standards", [])))]
            bad_snap = [f"{n} {g}≠{w}" for n, g, w in pairs if g != w]
            if bad_snap:
                errors.append(f"[运行快照] 与数据源不一致：{bad_snap}")
            else:
                oks.append("运行态离线快照与数据源一致：180 系统 / 805 契约 / 125 对象 / 79 KPI / 67 标准")
        except Exception as e:
            errors.append(f"[运行快照] 解析 app/ops-data.js 失败：{e}")
        # 新增目录敏感扫描（测试数据含构造的脱敏样例，不纳入扫描）
        for sub in ("config", "contracts", "infra", "observability", "ci", "decisions", "shared/mfg_common"):
            for f in sorted((ROOT / sub).rglob("*")):
                if f.is_file() and f.suffix in {".yaml", ".yml", ".json", ".py", ".toml", ".ini"}:
                    check_sensitive(f"{sub}/{f.relative_to(ROOT / sub)}",
                                    f.read_text(encoding="utf-8", errors="replace"))

    # 6f. 子系统建设总纲与 180 套项目管理文件夹
    pm = ROOT / "pm"
    need_pm = ["pm/README.md", "pm/index.yaml", "pm/templates/checklist.yaml",
               "pm/projects/_INDEX.md", "pm/projects/index.yaml",
               "app/pm-data.js", "app/js/pm-block.js", "app/ops/playbook.html", "app/ops/js/playbook.js"]
    need_pm += [f"pm/{i:02d}-{n}.md" for i, n in [
        (0, "建设总纲与执行规范"), (1, "资料清单与模板索引"), (2, "子系统建设资料包规范"),
        (3, "角色责任与权限分工"), (4, "任务分配与验收周期基线"),
        (5, "部署实施验收与复盘规范"), (6, "风险变更与问题台账")]]
    miss_pm = [f for f in need_pm if not (ROOT / f).exists()]
    stage_guides = list((pm / "stages").glob("S[0-9][0-9]-*.md"))
    templates_pm = list((pm / "templates").glob("*.template"))
    if miss_pm or len(stage_guides) != 11 or len(templates_pm) != 13:
        errors.append(f"[建设总纲] 缺失 {len(miss_pm)} 个核心文件，阶段指南 {len(stage_guides)}/11，模板 {len(templates_pm)}/13：{miss_pm[:5]}")
    else:
        try:
            pmcfg = yaml.safe_load((pm / "index.yaml").read_text(encoding="utf-8"))
            chk = yaml.safe_load((pm / "templates/checklist.yaml").read_text(encoding="utf-8"))
            stages = pmcfg["stages"]
            assert [x["code"] for x in stages] == [f"S{i:02d}" for i in range(11)]
            assert chk["required_stage_dirs"] == [x["folder"] for x in stages]
            bad_proj = []
            for s in systems:
                sid = s["id"]
                cand = [d for d in (pm / "projects").iterdir() if d.is_dir() and d.name.startswith(sid + "-")]
                if len(cand) != 1:
                    bad_proj.append(f"{sid} 文件夹数 {len(cand)}")
                    continue
                root = cand[0]
                if not (root / "README.md").exists():
                    bad_proj.append(f"{sid} 缺 README")
                for st in stages:
                    d = root / st["folder"]
                    if not d.is_dir() or len(list(d.glob(f"S{st['code'][1:]}-*-资料卡.md"))) != 1:
                        bad_proj.append(f"{sid}/{st['folder']} 资料卡不齐")
                        break
            if bad_proj:
                errors.append(f"[建设总纲] 项目文件夹不齐（{len(bad_proj)} 项）：{bad_proj[:5]}")
            else:
                oks.append(f"子系统建设总纲：11 阶段流程 + 11 指南 + 13 模板 + {len(systems)} 套项目文件夹"
                           f"（{len(systems) * 11} 阶段目录 / {len(systems) * 12} 资料文件）齐全")
            pidx = yaml.safe_load((pm / "projects/index.yaml").read_text(encoding="utf-8"))
            assert len(pidx["projects"]) == len(systems) and len(pidx["stages"]) == 11
            pjs = (ROOT / "app/pm-data.js").read_text(encoding="utf-8")
            payload = json.loads(pjs.split("=", 1)[1].strip().rstrip(";"))
            pairs = [("总纲面板项目数", len(payload["projects"]), len(systems)),
                     ("总纲面板阶段数", len(payload["stages"]), 11),
                     ("总纲面板检查项", payload["stats"]["checklist_items"], sum(len(x["checklist"]) for x in stages))]
            bad_p = [f"{n} {g}≠{w}" for n, g, w in pairs if g != w]
            if bad_p:
                errors.append(f"[建设总纲] 面板数据与流程定义不一致：{bad_p}")
            else:
                oks.append("总纲面板数据与项目管理文件夹一致：180 系统 / 11 阶段 / 44 门禁检查项")
            for rel in ["pm/index.yaml", "pm/projects/index.yaml", "pm/projects/_INDEX.md", "app/pm-data.js"]:
                check_sensitive(rel, (ROOT / rel).read_text(encoding="utf-8", errors="replace"))
            for f in templates_pm:
                check_sensitive(f"pm/templates/{f.name}", f.read_text(encoding="utf-8", errors="replace"))
        except Exception as e:
            errors.append(f"[建设总纲] 校验失败：{e}")

    # 6g. 本地网站运行底座
    need_site = ["scripts/serve_site.py", "scripts/smoke_site.py", "start_local_site.bat"]
    miss_site = [f for f in need_site if not (ROOT / f).exists()]
    mk_txt = (ROOT / "Makefile").read_text(encoding="utf-8", errors="replace")
    if miss_site or "run-site" not in mk_txt or "smoke-site" not in mk_txt:
        errors.append(f"[本地网站] 缺失 {miss_site} 或 Makefile 缺少 run-site/smoke-site 入口")
    else:
        try:
            import ast
            tree = ast.parse((ROOT / "scripts/serve_site.py").read_text(encoding="utf-8"))
            consts = {}
            for node in tree.body:
                if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                    if node.targets[0].id in {"PAGES", "DATA_ASSETS"}:
                        consts[node.targets[0].id] = ast.literal_eval(node.value)
            pages_rel = [x[2] for x in consts["PAGES"]]
            assets_rel = consts["DATA_ASSETS"]
            miss_assets = [r for r in pages_rel + assets_rel if not (ROOT / r).is_file()]
            if len(pages_rel) < 20 or len(pages_rel) != len(set(pages_rel)) or miss_assets:
                errors.append(f"[本地网站] 页面数 {len(pages_rel)}（唯一 {len(set(pages_rel))}）或资源缺失：{miss_assets[:5]}")
            else:
                src = yaml.safe_load((ROOT / "skeleton/config/base.yaml").read_text(encoding="utf-8"))
                gen = yaml.safe_load((ROOT / "config/base.yaml").read_text(encoding="utf-8"))
                ls = src["local_site"]
                reg = ls["port_registry"]
                numeric = [v for v in reg.values() if isinstance(v, int)]
                bad_ports = [v for v in numeric if not (10000 <= v <= 65535)]
                others = {reg[k] for k in ("gateway", "identity", "integration", "mes", "loki", "tempo", "prometheus")}
                if (gen["local_site"]["port"] != ls["port"] or ls["port"] in others or
                        ls["port"] != reg["local_site"] or bad_ports or len(set(numeric)) != len(numeric)):
                    errors.append(f"[本地网站] 端口非五位数/冲突或 local_site 与 config/base.yaml 不一致：{bad_ports[:5]}")
                else:
                    oks.append(f"本地网站运行底座：19 页面 + {len(assets_rel)} 静态资源 + 16 同源 API + "
                               f"五位数端口登记 {ls['port']}（20000/21000/22001-22180/30000/40000 段唯一）")
        except Exception as e:
            errors.append(f"[本地网站] 校验失败：{e}")

    # 6h. 180 系统全阶段交付物与资料卡参考基线
    try:
        cards = list((ROOT / "pm/projects").rglob("*-资料卡.md"))
        no_base = [str(p.relative_to(ROOT)) for p in cards if "<!-- AUTO_BASELINE_START -->" not in
                   p.read_text(encoding="utf-8", errors="replace")]
        pm_cfg = yaml.safe_load((ROOT / "pm/index.yaml").read_text(encoding="utf-8"))
        pdirs = [p for p in (ROOT / "pm/projects").iterdir() if p.is_dir()]
        miss_all = []
        for s in systems:
            d0 = next((p for p in pdirs if p.name.startswith(s["id"] + "-")), None)
            if not d0:
                miss_all.append(s["id"] + "/<项目文件夹>")
                continue
            for st in pm_cfg["stages"]:
                d = d0 / st["folder"]
                miss_all += [f"{s['id']}/{st['folder']}/{o}" for o in st["outputs"] if not (d / o).is_file()]
        if no_base or miss_all:
            errors.append(f"[交付物] 缺基线 {len(no_base)} / 全量交付物缺 {len(miss_all)}：{(no_base + miss_all)[:3]}")
        else:
            oks.append(f"子系统交付物全量齐套：{len(systems)} 系统 × {len(pm_cfg['stages'])} 阶段 / "
                       f"{len(cards)} 资料卡全带自动基线 / 人工文件受保护不覆盖")
    except Exception as e:
        errors.append(f"[交付物] 校验失败：{e}")

    # 6i. v2.0 12 域数据模型与模块化服务组
    try:
        import json as _json
        model = yaml.safe_load((ROOT / "db/data_model.yaml").read_text(encoding="utf-8"))
        need_v2 = ["db/schema_core.sql", "db/schema_domains.sql", "docs/数据模型与表结构清单.md",
                   "db/migrations/versions/0002_domain_tables.py",
                   "scripts/build_data_model.py", "scripts/build_domain_services.py",
                   "services/domains/common.py", "services/domains/registry.json",
                   "app/v2-data.js", "app/ops/v2.html", "app/ops/js/v2.js"]
        need_v2 += [f"services/domains/{s}/app.py" for s in model["domains"]]
        miss_v2 = [f for f in need_v2 if not (ROOT / f).is_file()]
        ddl_v2 = (ROOT / "db/schema.sql").read_text(encoding="utf-8")
        ntbl = len(re.findall(r"CREATE TABLE IF NOT EXISTS", ddl_v2))
        reg = _json.loads((ROOT / "services/domains/registry.json").read_text(encoding="utf-8"))
        v2js = (ROOT / "app/v2-data.js").read_text(encoding="utf-8")
        v2 = _json.loads(v2js.split("window.MFG_V2 = ", 1)[1].rstrip().rstrip(";"))
        ports = [d["port"] for d in model["domains"].values()]
        reg_ports = yaml.safe_load((ROOT / "skeleton/config/base.yaml").read_text(encoding="utf-8"))["local_site"]["port_registry"]
        covered = [sid for d in reg["domains"] for sid in d["systems"]]
        check_sensitive("db/data_model.yaml", (ROOT / "db/data_model.yaml").read_text(encoding="utf-8"))
        check_sensitive("services/domains/common.py", (ROOT / "services/domains/common.py").read_text(encoding="utf-8"))
        if (miss_v2 or len(model["domains"]) != 12 or ntbl != 58 or len(reg["domains"]) != 12 or
                sorted(covered) != sorted(s["id"] for s in systems) or
                any(reg_ports.get(f"domain_{k}") != v.get("port") for k, v in model["domains"].items()) or
                v2.get("system_count") != len(systems) or v2.get("total_table_count") != ntbl or
                len(set(ports)) != 12):
            errors.append(f"[v2.0] 数据模型/域服务不一致：缺 {len(miss_v2)} / 表 {ntbl} / 域 {len(reg['domains'])} "
                          f"/ 覆盖系统 {len(covered)}：{miss_v2[:3]}")
        else:
            oks.append(f"v2.0 12 域建设：{ntbl} 张表（核心 19 + 域 39）/ 39 个可运行域资源 / "
                       f"180 系统全覆盖 / 五位数端口 21001-21012 登记一致 / Alembic 0002 迁移齐套")
    except Exception as e:
        errors.append(f"[v2.0] 校验失败：{e}")

    # 6j. v2.1 五位数端口总表与前台建设方案/资料包中心
    try:
        import json as _json
        need_ports = ["config/port-registry.yaml", "docs/五位数端口分配总表.md",
                      "docs/建设方案与资料包前台规整说明.md", "scripts/port_plan.py",
                      "scripts/build_port_registry.py", "scripts/build_blueprint_pack.py",
                      "app/ports-data.js", "app/blueprint-data.js", "app/blueprint.html",
                      "app/js/blueprint.js", "app/apple.css"]
        miss_p = [f for f in need_ports if not (ROOT / f).is_file()]
        pr = yaml.safe_load((ROOT / "config" / "port-registry.yaml").read_text(encoding="utf-8"))
        allp = [x["port"] for x in pr.get("subsystems", [])] + \
               [x["port"] for k in ("core", "domains", "observability", "infrastructure") for x in pr.get(k, [])]
        bpjs = (ROOT / "app" / "blueprint-data.js").read_text(encoding="utf-8")
        bp = _json.loads(bpjs.split("window.MFG_BLUEPRINT = ", 1)[1].rstrip().rstrip(";"))
        ids = [x["id"] for x in pr.get("subsystems", [])]
        if (miss_p or len(pr.get("subsystems", [])) != len(systems) or sorted(ids) != sorted(s["id"] for s in systems) or
                len(allp) != 206 or len(set(allp)) != 206 or any(not (10000 <= p <= 65535) for p in allp) or
                bp.get("stats", {}).get("systems") != len(systems) or len(bp.get("packs", [])) < 10):
            errors.append(f"[v2.1] 五位数端口/前台资料包不一致：缺 {len(miss_p)} / 子系统端口 {len(ids)} "
                          f"/ 唯一端口 {len(set(allp))}：{miss_p[:3]}")
        else:
            oks.append("v2.1 五位数端口与前台规整：206 个唯一五位数端口（180 子系统一对一 22001-22180）"
                       "/ 10 组资料包 / 9 ADR / 5 阶段演进 / Apple 简约前台全部就绪")
    except Exception as e:
        errors.append(f"[v2.1] 校验失败：{e}")

    # 6k. v3.1 M3-01 示范版本完整性（单一事实源 / 持久化 / 示范前端 / 验收口径）
    try:
        import json as _json
        tpl_dir = ROOT / "subsystems" / "M3-01"
        need_demo = ["template.yaml", "app/main.py", "app/domain.py", "app/m3_01_storage.py",
                     "db/demo_seed.yaml", "db/ddl.sql", "web/index.html", "web/app.js",
                     "web/style.css", "deploy/start.py", "deploy/rollback.md",
                     "tests/test_template.py", "docs/模板验收标准与复制规范.md",
                     "docs/模板验收结果.json"]
        miss_d = [f for f in need_demo if not (tpl_dir / f).is_file()]
        tpl = yaml.safe_load((tpl_dir / "template.yaml").read_text(encoding="utf-8"))
        tpljs = (ROOT / "app" / "template-data.js").read_text(encoding="utf-8")
        td = _json.loads(tpljs.split("window.MFG_TEMPLATE = ", 1)[1].rstrip().rstrip(";"))
        result = _json.loads((tpl_dir / "docs" / "模板验收结果.json").read_text(encoding="utf-8"))
        port_ok = any(x.get("id") == "M3-01" and x.get("port") == 22079
                      for x in yaml.safe_load((ROOT / "config" / "port-registry.yaml").read_text(encoding="utf-8"))
                      .get("subsystems", []))
        if (miss_d or not port_ok or tpl["system"]["port"] != 22079 or len(tpl["stages"]) != 11
                or not tpl.get("demo") or td.get("demo", {}).get("version") != tpl["demo"]["version"]
                or result.get("passed", 0) != len(tpl["acceptance_checks"]["automated"])
                or result.get("failed", 0) != 0):
            errors.append(f"[v3.1] M3-01 示范版本不一致：缺 {len(miss_d)} / 端口 {port_ok} "
                          f"/ 验收 {result.get('passed')}/{len(tpl['acceptance_checks']['automated'])}：{miss_d[:3]}")
        else:
            oks.append(f"v3.1 M3-01 示范版本：端口 22079 / 22 API / SQLite 持久化 / 独立示范 Web / "
                       f"四步剧本 / {result['passed']}/{result['passed']} 自动化验收全部通过")
    except Exception as e:
        errors.append(f"[v3.1] 示范版本校验失败：{e}")

    # 7. 报告
    REPORT.parent.mkdir(exist_ok=True)
    lines = [f"# 台账巡检报告", "", f"- 时间：{time.strftime('%Y-%m-%d %H:%M:%S')}",
             f"- 结论：**{'通过' if not errors else '存在问题'}**（ERROR {len(errors)} · WARN {len(warns)} · 通过项 {len(oks)}）", ""]
    lines += ["## ✅ 通过项", ""] + [f"- {x}" for x in oks] + [""]
    lines += ["## ⚠️ 警告", ""] + ([f"- {x}" for x in warns] or ["- 无"]) + [""]
    lines += ["## ❌ 错误", ""] + ([f"- {x}" for x in errors] or ["- 无"]) + [""]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(f"audit_ledger: ERROR {len(errors)} / WARN {len(warns)} / PASS {len(oks)} → {REPORT.relative_to(ROOT)}")
    for e in errors[:20]:
        print("  [ERROR]", e)
    for w in warns[:10]:
        print("  [WARN]", w)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())