# -*- coding: utf-8 -*-
"""骨架建设资料包生成：从 data/*.yaml 汇总生成 skeleton/ 下的机器可读清单与总控文档。

技术中立，仅做资料汇总与确定性推导，不编造真实企业排期/技术选型。
用法: python scripts/build_skeleton_pack.py
"""
import time
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PACK = ROOT / "skeleton"
GEN = PACK / "data"
TS = time.strftime("%Y-%m-%d %H:%M:%S")


def load(name):
    return yaml.safe_load((DATA / name).read_text(encoding="utf-8"))


def dump_yaml(obj, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# 自动生成，请勿手改；重新生成: python scripts/build_skeleton_pack.py\n"
                    + yaml.safe_dump(obj, allow_unicode=True, sort_keys=False, width=140), encoding="utf-8")


def write_md(name, lines):
    PACK.mkdir(parents=True, exist_ok=True)
    (PACK / name).write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def cell(v):
    return str("—" if v is None or v == "" else v).replace("|", "\\|").replace("\n", " ").strip()


def md_table(head, rows):
    return ["| " + " | ".join(cell(x) for x in head) + " |",
            "| " + " | ".join(["---"] * len(head)) + " |"] + [
        "| " + " | ".join(cell(x) for x in r) + " |" for r in rows]


CONTRACT_CHECKLIST = ["主数据与口径归属", "触发方式与频率", "主键/幂等键", "失败重试与死信处理",
                      "对账与差异修复", "鉴权与审计留痕", "版本兼容与变更通知", "监控告警与 SLA"]


def main():
    sysdoc = load("systems.yaml")
    wiki = load("wiki.yaml")
    dep = load("dependencies.yaml")
    ch = load("business_chains.yaml")
    kg = load("knowledge_graph.yaml")
    res = load("public_resources.yaml")

    systems = sysdoc["systems"]
    by_id = {s["id"]: s for s in systems}
    edges = dep["edges"]
    objects = wiki["objects"]
    kpis = wiki["kpis"]
    standards = wiki["standards"]
    patterns = wiki["patterns"]
    res_by_id = {r["id"]: r for r in res["resources"]}

    GEN.mkdir(parents=True, exist_ok=True)

    # ---------- 1. 机器可读总清单 ----------
    manifest = {
        "meta": {"version": "1.1-skeleton-pack", "generated_at": TS, "systems": len(systems),
                 "sources": ["data/systems.yaml", "data/wiki.yaml", "data/dependencies.yaml",
                             "data/business_chains.yaml", "data/knowledge_graph.yaml", "data/public_resources.yaml"],
                 "disclaimer": "学习模拟数据，不涉及任何真实企业；排期/预算/归口/厂商为确定性模拟值"},
        "scope": {
            "categories": [{"code": c["code"], "name": c["name"], "count": c["count"]} for c in wiki["categories"]],
            "layers": [{"code": l["code"], "name": l["name"], "count": l["count"]} for l in wiki["layers"]],
            "priorities": dict(Counter(s["priority"] for s in systems)),
            "status": dict(Counter(s["project"]["status"] for s in systems)),
        },
        "systems": [{
            "id": s["id"], "name": s["name"], "abbr": s["abbr"],
            "category": s["category"], "category_name": s["category_name"],
            "layer": s["layer"], "layer_name": s["layer_name"],
            "priority": s["priority"], "description": s["description"],
            "deploy": s["deploy"], "weeks": s["weeks"], "budget": s["budget"],
            "industries": s["industries"],
            "project": {k: s["project"].get(k) for k in ("owner", "status", "progress", "phase", "vendor_sim", "milestone")},
            "upstream": s["upstream"], "downstream": s["downstream"],
            "kpis": s["kpis"], "standards": s["standards"], "data_objects": s["data_objects"],
            "links_count": len(s.get("links", [])),
            "archive_dir": "systems/" + s["id"],
            "archive_files": [d.get("path") for d in s.get("docs", [])],
        } for s in systems],
    }
    dump_yaml(manifest, GEN / "project-manifest.yaml")

    contracts = {
        "meta": {"generated_at": TS, "edges": len(edges), "patterns": len(patterns),
                 "disclaimer": "依赖边为知识库推导的系统间数据流，具体字段映射/频率/SLA 必须在各系统 03 接口集成文档中落定"},
        "contract_checklist": CONTRACT_CHECKLIST,
        "integration_patterns": [{"id": p["id"], "name": p["name"], "scenario": p["scenario"],
                                  "how": p["how"], "keys": p["keys"], "pitfalls": p["pitfalls"]} for p in patterns],
        "edges": [dict({"id": f"IF-{i:04d}", "from": e["from"], "to": e["to"],
                        "direction": f"{e['from']} → {e['to']}",
                        "from_name": e.get("from_name"), "to_name": e.get("to_name"),
                        "from_layer": e.get("from_layer"), "to_layer": e.get("to_layer"),
                        "from_cat": e.get("from_cat"), "to_cat": e.get("to_cat"),
                        "contract_checklist": CONTRACT_CHECKLIST}, **(
                           {"source_resolved": True} if e["from"] in by_id and e["to"] in by_id
                           else {"source_resolved": False}))
                  for i, e in enumerate(edges, 1)],
    }
    dump_yaml(contracts, GEN / "interface-contracts.yaml")

    obj_sys = Counter()
    for s in systems:
        for o in s.get("data_objects", []):
            obj_sys[o] += 1
    master = {
        "meta": {"generated_at": TS, "objects": len(objects),
                 "owner_unique": len({o.get("owner") for o in objects if o.get("owner")}) == len([o for o in objects if o.get("owner")]),
                 "disclaimer": "主责系统为词典口径，项目落地需由数据 Owner 签字确认唯一性"},
        "naming_rules": [
            "对象名与词典严格同名同义，禁止同义异名",
            "字段命名采用业务域_实体_属性，版本与生效时间必须显式建模",
            "主数据主责系统唯一；读写系统通过接口契约引用，不得各自落库另造一套",
            "所有对象须配置数据质量规则（完整性/唯一性/时效性/一致性）与责任人",
        ],
        "objects": [{"id": o.get("id"), "name": o.get("name"), "en": o.get("en"), "kind": o.get("kind"),
                     "unit": o.get("unit"), "owner": o.get("owner"), "owner_name": o.get("owner_name"),
                     "def": o.get("def"), "fields": o.get("fields"), "pitfall": o.get("pitfall"),
                     "systems": o.get("systems", []), "referenced_by_systems_count": obj_sys.get(o["name"], 0)}
                    for o in objects],
    }
    dump_yaml(master, GEN / "master-data-registry.yaml")

    kpi_sys = Counter()
    std_sys = Counter()
    for s in systems:
        for k in s.get("kpis", []):
            kpi_sys[k] += 1
        for st in s.get("standards", []):
            std_sys[st] += 1
    baseline = {
        "meta": {"generated_at": TS, "kpis": len(kpis), "standards": len(standards),
                 "disclaimer": "公式为行业常见口径，以发布机构原文及企业《指标定义》为准"},
        "kpis": [dict(k, systems_count=kpi_sys.get(k["name"], 0)) for k in kpis],
        "standards": [dict(s, systems_count=std_sys.get(s["code"], 0)) for s in standards],
    }
    dump_yaml(baseline, GEN / "kpi-standard-baseline.yaml")

    # ---------- 2. 00 资料总清单 ----------
    dirs = ["app", "app/ops", "app/ops/js", "data", "docs", "docs/模板", "scripts",
            "scripts/catalog_mfg", "scripts/wiki_mfg", "config", "contracts", "contracts/interfaces",
            "contracts/schemas", "contracts/events", "contracts/kpi-standard", "db", "db/seeds",
            "db/migrations/versions", "shared/mfg_common", "services/gateway", "services/identity",
            "services/integration", "ci", "infra/network-zones", "infra/ot", "infra/topologies",
            "infra/backup-restore", "observability/prometheus/rules", "observability/grafana/dashboards",
            "decisions", "tests", "tests/unit", "tests/api", "tests/security", "tests/contract",
            "systems", "_scratch", "skeleton", "skeleton/data", "skeleton/templates",
            "skeleton/architecture", "skeleton/config", "skeleton/contracts", "skeleton/db",
            "skeleton/decisions", "skeleton/templates/ci", "skeleton/templates/decisions",
            "pm", "pm/stages", "pm/templates", "pm/projects"]
    inv = []
    for rel in dirs:
        p = ROOT / rel
        if not p.exists():
            continue
        files = [f for f in p.iterdir() if f.is_file()]
        md = sum(1 for f in files if f.suffix.lower() == ".md")
        inv.append([rel, len(files), md, ", ".join(sorted({f.suffix or "(无扩展名)" for f in files}))])
    source_rows = [
        ["README.md", "总入口与使用导览", "手工维护", "已完成", "产品/项目经理"],
        ["systems.example.yaml", "系统台账字段样例", "手工维护", "已完成", "数据治理"],
        ["data/systems.yaml", "180 系统台账（28+ 字段）", "build_systems_yaml.py", "已完成", "数据 Owner"],
        ["data/wiki.yaml", "词典：术语/KPI/对象/标准/行业/模式/厂商/路线/角色", "build_wiki_data.py", "已完成", "数据 Owner"],
        ["data/business_chains.yaml", "16 条业务链路 / 113 步", "build_chains.py", "已完成", "业务架构"],
        ["data/dependencies.yaml", "805 条系统依赖边", "build_chains.py", "已完成", "集成架构"],
        ["data/knowledge_graph.yaml", "802 节点 / 4710 关系 / 180 知识包", "build_knowledge_graph.py", "已完成", "架构/知识治理"],
        ["data/public_resources.yaml", "122 条实测可达公开资源", "build_public_resources.py", "已完成", "资料维护"],
        ["app/*.html + *-data.js", "8 个离线交互页面 + 5 份数据脚本", "build_all.py", "已完成", "前端/知识工程"],
        ["docs/模板/01~06", "6 份项目文档模板", "手工维护", "已完成", "项目经理/QA"],
        ["docs/集群建设方案蓝图-v1.0.md", "架构、数据模型、页面、流水线、版本规划", "手工维护", "已完成（v1.1 已交付）", "架构负责人"],
        ["docs/单系统建设档案规范.md", "四件套档案结构与 8 条评审标准", "手工维护", "已完成", "架构/文档管理员"],
        ["docs/全量建设文档矩阵.md", "180 套 × 6 类文档 × 4 文件矩阵", "手工维护", "已完成", "项目经理/QA"],
        ["docs/一键构建与运维手册.md", "构建顺序、故障排查、Definition of Done", "手工维护", "已完成", "工程维护者"],
        ["systems/M{1-12}-NN/", "180 套 × 4 件套 = 721 个 Markdown", "generate_system_archives.py", "已完成", "各系统业务/IT Owner"],
        ["scripts/catalog_mfg + wiki_mfg", "系统清单与词典结构化数据源", "手工维护", "已完成", "数据 Owner"],
        ["scripts/build_all.py 等", "构建/派生/测试/巡检流水线与数据源助手", "手工维护", "已完成", "工程维护者"],
        ["_scratch/台账巡检报告.md", "质量门禁结论（ERROR 0 / WARN 0）", "audit_ledger.py", "已完成", "QA"],
        ["skeleton/data/*.yaml", "骨架总清单 / 接口契约 / 主数据 / 指标标准基线", "build_skeleton_pack.py", "已完成", "架构负责人"],
        ["skeleton/templates/*", "工程种子模板（忽略/配置/CI/ADR/容器/测试/页面）", "手工维护", "已完成", "工程维护者"],
        ["skeleton/09-技术选型与架构决策基线.md", "参考技术栈与 ADR-0002~0009 决策总表", "手工维护", "已完成（参考基线）", "架构负责人"],
        ["skeleton/10-系统架构设计说明书.md", "C4 四层视图、容器/组件职责、质量属性与红线", "手工维护", "已完成（参考基线）", "架构负责人"],
        ["skeleton/11~14、15~21 技术资料", "数据库/API/事件/权限/前端/测试/运维/可观测/安全/代码/WBS", "手工维护", "已完成（参考基线）", "架构/运维/数据 Owner"],
        ["skeleton/architecture/*.mmd", "C4 Context / Container / Component 三张架构图", "手工维护", "已完成", "架构负责人"],
        ["skeleton/contracts/openapi.yaml + events.yaml", "OpenAPI 3.1 与 CloudEvents 1.0 机读契约", "手工维护", "已完成", "集成架构"],
        ["skeleton/db/schema.sql", "PostgreSQL 16 + TimescaleDB 参考 DDL", "手工维护", "已完成", "数据 Owner"],
        ["skeleton/config/base.yaml", "全环境公共配置基线（全占位）", "手工维护", "已完成", "工程维护者"],
        ["skeleton/decisions/ADR-0002..0009", "技术栈/存储/部署/CI/身份/契约/可观测/粒度决策", "手工维护", "已接受（参考基线）", "架构负责人"],
        ["config/*.yaml", "四环境配置层与配置样例（零明文凭据）", "build_runtime_skeleton.py", "已完成（Wave 0）", "工程维护者/运维"],
        ["contracts/**", "805 IF 契约 + 125 对象 schema + 11 事件 + OpenAPI 3.1 + KPI/标准", "build_runtime_skeleton.py", "已完成（Wave 0）", "集成架构/数据 Owner"],
        ["db/schema.sql + migrations + seeds/", "19 表 DDL、Alembic 迁移链与离线种子快照", "db/seed.py + Alembic", "已完成（Wave 0）", "数据 Owner"],
        ["shared/mfg_common/", "配置/日志脱敏/追踪/错误/幂等/契约/鉴权/审计/仓储共享包", "手工维护", "已完成（Wave 0）", "平台工程"],
        ["services/{gateway,identity,integration}/", "3 个 FastAPI 参考服务（最小可用版）", "手工维护", "已完成（Wave 0）", "后端负责人"],
        ["app/ops/*.html + ops-data.js", "8 个运行态控制面页面与离线快照（深链/筛选/导出）", "build_runtime_skeleton.py + 手工维护", "已完成（Wave 0）", "前端负责人"],
        ["ci/ infra/ observability/ decisions/", "G0~G8 流水线映射、分区/OT/备份、5 仪表盘与告警、9 ADR", "手工维护", "已完成（Wave 0）", "SRE/架构/安全"],
        ["tests/", "23 项单元/API/安全/契约自动化测试", "scripts/run_tests.py", "已完成（Wave 0）", "QA/后端"],
        ["pm/index.yaml + 00~06", "子系统建设总纲：11 阶段流程、RACI、周期、部署验收复盘治理", "手工维护", "已完成（v1.2）", "PMO/架构"],
        ["pm/stages/ + pm/templates/", "11 份阶段作业指导书 + 13 份可填写模板 + 齐套清单", "手工维护", "已完成（v1.2）", "PMO/QA"],
        ["pm/projects/<ID>-<名称>/", "180 套子系统项目管理文件夹（11 阶段目录 + 资料卡 + README）", "build_pm_pack.py", "已完成（v1.2）", "各子项目负责人"],
        ["app/pm-data.js + app/ops/playbook.html", "建设总纲面板模块与运行态工作台（深链/筛选/导出）", "build_pm_pack.py + 手工维护", "已完成（v1.2）", "前端/PMO"],
    ]
    generated_docs = ["00-资料总清单.md", "01-工程范围与分期基线.md", "03-接口契约总表.md",
                      "04-主数据归属与编码规范.md", "05-指标与标准合规基线.md"]
    static_docs = ["02-架构分层与目录规范.md", "06-配置·环境·安全与运维基线.md",
                   "07-角色RACI与评审验收清单.md", "08-待补齐信息与决策清单.md",
                   "09-技术选型与架构决策基线.md", "10-系统架构设计说明书.md",
                   "11-数据库与数据字典设计.md", "12-API接口规范.md",
                   "13-集成与事件契约规范.md", "14-身份权限与审计模型.md",
                   "15-前端架构与页面规范.md", "16-测试策略与质量门禁.md",
                   "17-部署与运维Runbook.md", "18-可观测性与SLO.md",
                   "19-安全合规与威胁建模.md", "20-工程代码规范与依赖基线.md",
                   "21-实施路线图与WBS.md", "README.md"]
    lines = ["# 00 · 项目骨架建设资料总清单", "",
             f"> 生成时间：{TS} · 用途：搭建「工程代码骨架」前的资料齐套性核对（含参考实现技术基线 ADR-0002~0009）。",
             "> 所有数据为学习整理与模拟，不涉及任何真实企业；标注「待确认」的项见 `08-待补齐信息与决策清单.md`。", "",
             "## 1. 仓库资料分布", ""]
    lines += md_table(["目录", "直接文件数", "Markdown 数", "文件类型"], inv)
    lines += ["", "## 2. 核心资料索引（按用途）", ""]
    lines += md_table(["路径", "内容/用途", "来源", "状态", "建议责任人"], source_rows)
    lines += ["", "## 3. 本资料包文件清单", ""]
    lines += md_table(["文件", "类型", "生成方式"],
                      [[f, "自动生成", "build_skeleton_pack.py"] for f in generated_docs] +
                      [[f, "规范手写", "架构/工程维护者"] for f in static_docs] +
                      [["data/project-manifest.yaml", "机器可读总清单", "build_skeleton_pack.py"],
                       ["data/interface-contracts.yaml", "机器可读接口契约（805 条）", "build_skeleton_pack.py"],
                       ["data/master-data-registry.yaml", "机器可读主数据登记（125 条）", "build_skeleton_pack.py"],
                       ["data/kpi-standard-baseline.yaml", "机器可读指标与标准基线", "build_skeleton_pack.py"],
                       ["architecture/c4-context.mmd 等", "C4 三张架构图（Mermaid）", "手工维护"],
                       ["contracts/openapi.yaml", "OpenAPI 3.1 REST 机读契约", "手工维护"],
                       ["contracts/events.yaml", "CloudEvents 1.0 事件契约目录（11 类）", "手工维护"],
                       ["config/base.yaml", "全环境公共配置基线（全占位）", "手工维护"],
                       ["db/schema.sql", "PostgreSQL 16 + TimescaleDB 参考 DDL", "手工维护"],
                       ["decisions/ADR-0002..0009", "8 份参考实现架构决策记录", "手工维护"],
                       ["templates/gitignore.base", "通用忽略与安全红线", "手工维护"],
                       ["templates/env.example.yaml", "配置样例（全占位）", "手工维护"],
                       ["templates/ci/checks.yaml", "G0~G8 CI 质量门禁清单", "手工维护"],
                       ["templates/ci/github-actions.yml.base 等", "两平台流水线映射模板", "手工维护"],
                       ["templates/decisions/ADR-0001.md", "架构决策记录样板", "手工维护"],
                       ["templates/decisions/ADR-NNNN-template.md", "ADR 编写模板", "手工维护"],
                       ["templates/pyproject.base.toml 等", "Python/容器/编排/lint 工程种子", "手工维护"],
                       ["templates/contracts/ / db/ / runbooks/ / tests/ / ops/", "契约/迁移/事件/测试/页面种子模板", "手工维护"],
                       ["templates/CONTRIBUTING.md", "协作与提交规范", "手工维护"],
                       ["templates/CHANGELOG.md", "变更日志样板", "手工维护"],
                       ["templates/tests/acceptance-checklist.md", "骨架验收清单", "手工维护"]])
    lines += ["", "## 4. 齐套性结论", "",
              "- 业务知识层：**齐套**（180 系统 / 721 档案 / 449 词条 / 805 依赖边 / 16 链路 / 122 资源 / 6 模板）。",
              "- 工程规范层：**齐套**（技术中立分层与目录、配置/环境/安全基线、接口与主数据契约、CI 门禁、RACI、验收清单）。",
              "- 参考技术资料层：**齐套**（09~21 共 13 篇技术设计文档 + ADR-0002~0009 + C4 三图 + OpenAPI/CloudEvents 契约 + DDL + 配置基线 + 工程种子模板）。",
              "- Wave 0 工程骨架层：**已施工落地**（T-001~T-010：四环境配置、805 IF/125 schema/11 事件契约、19 表 DDL 与迁移/种子、共享包、3 个 FastAPI 参考服务、8 个运行态页面、CI G0~G8 与可观测性最小栈、23 项自动化测试全绿）。",
              "- 真实落地信息：**待签字**（企业真实组织与责任人、OT 分区与合规适用范围、排期与预算、监控平台与保留期、805 条接口字段级映射），见 `08-待补齐信息与决策清单.md`；参考基线不替代企业签字与生产放行门禁。",
              "- 数据驱动约定：**改源不改生成物**；所有自动生成文件由 `python scripts/build_all.py` 统一刷新。"]
    write_md("00-资料总清单.md", lines)

    # ---------- 3. 01 工程范围与分期基线 ----------
    fan = Counter()
    for e in edges:
        fan[e["from"]] += 1
        fan[e["to"]] += 1
    p0 = [s for s in systems if s["priority"] == "P0"]
    lines = ["# 01 · 工程范围与分期基线", "",
             f"> 生成时间：{TS} · 范围来源：`data/systems.yaml`（180 系统，学习模拟数据）。",
             "> 分期为基于「优先级 + 依赖扇出 + 参考周期」的**建议推导**，不是已批准的真实项目排期；实际排期须由业务与 PMO 确认。", "",
             "## 1. 范围总览", "",
             f"- 系统总数 **{len(systems)}**；业务大类 **{len(wiki['categories'])}**；ISA-95 层级 **{len(wiki['layers'])}**；业务链路 **{len(ch['chains'])}** 条 / {sum(len(c['steps']) for c in ch['chains'])} 步。",
             f"- 优先级：P0 必建 **{sum(s['priority']=='P0' for s in systems)}** / P1 重要 **{sum(s['priority']=='P1' for s in systems)}** / P2 优化 **{sum(s['priority']=='P2' for s in systems)}**。",
             f"- 模拟建设状态：{', '.join(f'{k} {v}' for k, v in Counter(s['project']['status'] for s in systems).most_common())}。", ""]
    lines += ["### 1.1 按业务大类", ""]
    lines += md_table(["代码", "大类", "系统数", "P0 数", "文档重点（详见全量建设文档矩阵）"],
                      [[c["code"], c["name"], c["count"],
                        sum(s["category"] == c["code"] and s["priority"] == "P0" for s in systems),
                        {"M1": "BOM/图纸版本与 ECN、APQP 交付物", "M2": "预测与订单优先级、MRP 参数、供应商对账",
                         "M3": "工单状态机、防错首件、批次追溯、OEE 口径", "M4": "库位/批次/FIFO、AGV/立库异常、盘点差异",
                         "M5": "检验计划、不合格处置、8D/CAPA 闭环", "M6": "设备台账、点检保养、停机编码、能源分摊",
                         "M7": "主数据主责、接口规范、时序保留、指标治理", "M8": "数据标签、模型验收指标、上线后监控",
                         "M9": "安全分区与边界、等保/IEC 62443 证据、应急演练", "M10": "科目/成本中心/预算口径、期初期末切换",
                         "M11": "客户/价格/合同主数据、报价审批、保修索赔", "M12": "行业合规（GMP/HACCP）、成熟度证据链"}.get(c["code"], "—")]
                       for c in wiki["categories"]])
    lines += ["", "### 1.2 按 ISA-95 层级", ""]
    lines += md_table(["代码", "层级", "系统数"], [[l["code"], l["name"], l["count"]] for l in wiki["layers"]])
    lines += ["", "## 2. P0 必建系统清单（21 个）", ""]
    lines += md_table(["编号", "名称", "缩写", "大类", "层级", "参考周期", "归口部门（模拟）", "上下游扇出"],
                      [[s["id"], s["name"], s["abbr"], s["category_name"], s["layer"],
                        s["weeks"], s["project"]["owner"], fan.get(s["id"], 0)] for s in p0])
    lines += ["", "## 3. 建议分批策略（待评审）", ""]
    lines += md_table(["批次", "范围定义（确定性推导）", "包含系统数", "进入条件 / 交付物"], [
        ["Wave 0 · 底座与治理", "M7 工业数据与集成底座 + M9 工厂 OT 安全中 P0/P1 系统",
         sum(s["category"] in ("M7", "M9") and s["priority"] in ("P0", "P1") for s in systems),
         "先定主数据主责、接口契约规范、安全分区基线；产出数据字典 + 接口规范 + 安全基线"],
        ["Wave 1 · P0 核心执行", "全部 P0 必建系统（含 MES/ERP/WMS/QMS 等核心）", len(p0),
         "Wave 0 契约模板就绪；每系统交付 6 阶段文档与 UAT 验收签字"],
        ["Wave 2 · P1 重要扩展", "全部 P1 系统", sum(s["priority"] == "P1" for s in systems),
         "Wave 1 主数据稳定；按业务域分批上线并完成接口对账"],
        ["Wave 3 · P2 优化增强", "全部 P2 系统", sum(s["priority"] == "P2" for s in systems),
         "核心指标可达；按 ROI 与预算逐项立项"],
    ])
    lines += ["", "## 4. 依赖枢纽（优先做接口契约的系统）", "",
              "按 805 条依赖边的「上游 + 下游」出现次数排序，前 20 个系统是接口治理的高优先级对象：", ""]
    lines += md_table(["排名", "编号", "名称", "缩写", "依赖边数", "优先级"],
                      [[i, sid, by_id[sid]["name"], by_id[sid]["abbr"], n, by_id[sid]["priority"]]
                       for i, (sid, n) in enumerate(fan.most_common(20), 1)])
    write_md("01-工程范围与分期基线.md", lines)

    # ---------- 4. 03 接口契约总表 ----------
    layer_pair = Counter((e.get("from_layer"), e.get("to_layer")) for e in edges)
    lines = ["# 03 · 接口契约总表", "",
             f"> 生成时间：{TS} · 全量 {len(edges)} 条依赖边见 `skeleton/data/interface-contracts.yaml`（`IF-0001` ~ `IF-{len(edges):04d}`）。",
             "> 依赖边回答「谁给谁供数据」，不代替字段级映射；实际接口须按 `docs/模板/03-接口集成说明书模板.md` 逐条补齐字段、频率、幂等、重试与对账。", "",
             "## 1. 契约必备条款（所有接口统一适用）", ""]
    lines += md_table(["#", "条款", "落地要点"], [[i, c, {"主数据与口径归属": "明确主责系统、数据对象名称与版本；禁止双写两套口径",
                                                  "触发方式与频率": "事件驱动/定时批量/实时查询；幂等窗口与时序保证",
                                                  "主键/幂等键": "业务主键 + 消息唯一 ID + 去重策略",
                                                  "失败重试与死信处理": "退避重试上限、死信队列、人工补偿入口",
                                                  "对账与差异修复": "日/小时级对账报表、差异归因与重推机制",
                                                  "鉴权与审计留痕": "最小权限、服务身份、调用日志与留存周期",
                                                  "版本兼容与变更通知": "契约版本号、向下兼容策略、变更提前通知",
                                                  "监控告警与 SLA": "成功率/时延/积压告警、责任人与响应时限"}.get(c, "")]
                                     for i, c in enumerate(CONTRACT_CHECKLIST, 1)])
    lines += ["", "## 2. 层间依赖分布（行=上游层，列=下游层）", ""]
    layer_codes = [l["code"] for l in wiki["layers"]]
    lines += md_table(["上游 ↓ / 下游 →"] + layer_codes,
                      [[a] + [layer_pair.get((a, b), 0) for b in layer_codes] for a in layer_codes])
    lines += ["", "## 3. 高扇出系统 Top 30（接口治理优先）", ""]
    lines += md_table(["排名", "编号", "系统", "缩写", "关联依赖边数", "上游", "下游"],
                      [[i, sid, by_id[sid]["name"], by_id[sid]["abbr"], n,
                        sum(e["to"] == sid for e in edges), sum(e["from"] == sid for e in edges)]
                       for i, (sid, n) in enumerate(fan.most_common(30), 1)])
    lines += ["", "## 4. 14 种集成模式（接口设计选型参考）", ""]
    lines += md_table(["编号", "名称", "适用场景", "关键设计要点", "常见踩坑"],
                      [[p["id"], p["name"], p["scenario"], "；".join(p.get("keys", [])), "；".join(p.get("pitfalls", []))]
                       for p in patterns])
    lines += ["", "## 5. 按系统查接口", "",
              "- 机器可读全表：`skeleton/data/interface-contracts.yaml`；按 `from`/`to` 字段检索即可列出某系统的全部上下游接口。",
              "- 业务视图：`app/knowledge.html` 单系统自我网络与 16 条业务链路；`systems/<编号>/README.md` 第 3 节。",
              "- 字段级落定：`systems/<编号>/docs/README.md` → `docs/模板/03-接口集成说明书模板.md`。"]
    write_md("03-接口契约总表.md", lines)

    # ---------- 5. 04 主数据归属与编码规范 ----------
    kinds = Counter(o.get("kind") for o in objects)
    no_owner = [o["name"] for o in objects if not o.get("owner")]
    lines = ["# 04 · 主数据归属与编码规范", "",
             f"> 生成时间：{TS} · 共 {len(objects)} 个核心数据对象，机器可读全表见 `skeleton/data/master-data-registry.yaml`。", "",
             "## 1. 归属总览", "",
             f"- 对象总数 **{len(objects)}**；有明确主责系统 **{len(objects) - len(no_owner)}** 个；缺主责 **{len(no_owner)}** 个"
             + ("（" + "、".join(no_owner[:10]) + "）" if no_owner else "") + "。",
             f"- 字段/类型分布：{', '.join(f'{k} {v}' for k, v in kinds.most_common())}。", "",
             "## 2. 编码与命名规范（技术中立）", ""]
    for i, r in enumerate(master["naming_rules"], 1):
        lines.append(f"{i}. {r}")
    lines += ["", "## 3. 全量数据对象与主责系统", ""]
    lines += md_table(["编号", "对象名", "英文名", "类型", "主责系统", "关键字段数", "使用系统数", "易错点"],
                      [[o.get("id"), o.get("name"), o.get("en"), o.get("kind"),
                        f"{o.get('owner')} {o.get('owner_name') or ''}".strip(),
                        len(o.get("fields") or []), obj_sys.get(o["name"], 0), o.get("pitfall")]
                       for o in objects])
    lines += ["", "## 4. 数据质量检查基线（每个对象必须落定）", "",
              "- **完整性**：主键、必填字段、外键引用不为空；**唯一性**：业务键与编码全局唯一。",
              "- **时效性**：主数据变更同步时延、接口批次是否按时到达；**一致性**：上下游同名同义、汇总与明细对平。",
              "- **责任闭环**：每项 DQ 规则需有责任人、检查频率、阈值与修复 SLA，按 `docs/模板/04-数据字典与主数据模板.md` 第 6 节细化。"]
    write_md("04-主数据归属与编码规范.md", lines)

    # ---------- 6. 05 指标与标准合规基线 ----------
    lines = ["# 05 · 指标与标准合规基线", "",
             f"> 生成时间：{TS} · KPI {len(kpis)} 项 / 标准 {len(standards)} 项；机器可读全表见 `skeleton/data/kpi-standard-baseline.yaml`。",
             "> 公式为行业常见口径，以发布机构原文及企业《指标定义》为准；不构成合规或采购建议。", "",
             "## 1. KPI 指标字典（79 项）", ""]
    lines += md_table(["编号", "指标", "公式", "单位", "方向", "关联系统数", "常见算错"],
                      [[k.get("id"), k.get("name"), k.get("formula"), k.get("unit"),
                        "越低越好 ↓" if k.get("direction") == "down" else "越高越好 ↑",
                        kpi_sys.get(k["name"], 0), k.get("pitfall")] for k in kpis])
    lines += ["", "## 2. 标准与合规清单（67 项）", ""]
    lines += md_table(["代号", "名称", "发布组织", "区域", "级别", "关联系统数", "为什么适用"],
                      [[s.get("code"), s.get("name"), s.get("org"), s.get("region"), s.get("level"),
                        std_sys.get(s["code"], 0), s.get("why")] for s in standards])
    lines += ["", "## 3. 骨架阶段合规处理要求", "",
              "1. 标准按 `level` 区分强制/推荐，强制项在架构决策记录（ADR）中登记证据来源与责任部门；",
              "2. 指标口径在接口与主数据契约中引用本表名称与公式，禁止在项目内另造一套同名不同公式的指标；",
              "3. OT 安全、个人信息和日志留存等红线在 `06-配置·环境·安全与运维基线.md` 与 `skeleton/templates/gitignore.base` 中统一约束。"]
    write_md("05-指标与标准合规基线.md", lines)

    print(f"build_skeleton_pack: {len(systems)} 系统 / {len(edges)} 接口边 / {len(objects)} 对象 / "
          f"{len(kpis)} KPI / {len(standards)} 标准 → {PACK.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
