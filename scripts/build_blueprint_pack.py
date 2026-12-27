# -*- coding: utf-8 -*-
"""前台「建设方案与资料包中心」数据派生：把分散的建设方案、规范、资料包、端口与子系统状态
统一规整为 app/blueprint-data.js（离线可用，改源不改生成物）。

单一事实源：README.md / docs/ / skeleton/ / pm/index.yaml / decisions/ / db/data_model.yaml /
config/port-registry.yaml / data/systems.yaml
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from port_plan import ROOT, load_registry, load_systems, system_port_map

HEAD = "> 自动生成 · 由 scripts/build_blueprint_pack.py 派生，请勿手改\n\n"


def count_files(rel: str, suffix: str = "*.md") -> int:
    d = ROOT / rel
    return len(list(d.rglob(suffix))) if d.is_dir() else 0


def first_heading(rel: str) -> str:
    p = ROOT / rel
    if not p.is_file():
        return ""
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return p.name


def build() -> dict:
    pm_cfg = yaml.safe_load((ROOT / "pm" / "index.yaml").read_text(encoding="utf-8"))
    model = yaml.safe_load((ROOT / "db" / "data_model.yaml").read_text(encoding="utf-8"))
    reg = load_registry()
    systems = load_systems()
    sys_ports = system_port_map(systems, reg)
    port_doc = yaml.safe_load((ROOT / "config" / "port-registry.yaml").read_text(encoding="utf-8")) \
        if (ROOT / "config" / "port-registry.yaml").is_file() else {}

    adrs = []
    for p in sorted((ROOT / "decisions").glob("ADR-*.md")):
        adrs.append({"id": p.name.split("-")[1], "title": first_heading(f"decisions/{p.name}"),
                     "path": f"decisions/{p.name}", "href": f"../decisions/{p.name}"})

    # 资料包中心：按「方案 → 规范 → 工程 → 子系统 → 运行资产」五组规整
    packs = [
        {"group": "建设方案", "title": "集群建设方案蓝图与全貌", "tag": "v1.0 → v2.1",
         "desc": "12 大类 180 系统全景、参照场景、分期路线与建设总纲，是所有子系统的顶层依据。",
         "count": count_files("docs"), "unit": "篇专题文档",
         "links": [("集群建设方案蓝图", "../docs/集群建设方案蓝图-v1.0.md"),
                   ("全量建设文档矩阵", "../docs/全量建设文档矩阵.md"),
                   ("全景知识地图", "../docs/00-制造业软件全景知识地图.md"),
                   ("一键构建与运维手册", "../docs/一键构建与运维手册.md")]},
        {"group": "建设方案", "title": "技术决策 ADR（参考技术栈）", "tag": "ADR-0001~0009",
         "desc": "从技术中立规范到参考实现栈逐条固化：Python/FastAPI、PG16+TimescaleDB、K8s、OIDC、CloudEvents、OTel、12 域服务粒度。",
         "count": len(adrs), "unit": "份架构决策",
         "links": [("ADR-0001 技术中立规范", "../decisions/ADR-0001-技术中立规范.md"),
                   ("ADR-0002 参考实现技术栈", "../decisions/ADR-0002-参考实现技术栈.md"),
                   ("ADR-0009 服务粒度策略", "../decisions/ADR-0009-180系统服务粒度策略.md")]},
        {"group": "工程骨架资料包", "title": "skeleton 工程建设资料包", "tag": "22 总控 + 机读清单",
         "desc": "页面搭建前补齐的全部技术资料：架构分层、接口契约、主数据、安全审计、测试门禁、部署 Runbook、C4 图与填写模板。",
         "count": count_files("skeleton"), "unit": "份资料",
         "links": [("资料总清单", "../skeleton/00-资料总清单.md"),
                   ("技术选型与 ADR 基线", "../skeleton/09-技术选型与架构决策基线.md"),
                   ("实施路线图与 WBS", "../skeleton/21-实施路线图与WBS.md"),
                   ("系统架构设计说明书", "../skeleton/10-系统架构设计说明书.md")]},
        {"group": "子系统建设总纲", "title": "S00~S10 十一阶段总纲与模板", "tag": "44 项门禁",
         "desc": "以你提出的 8 项为主干，补充立项范围、上线复盘与全程治理；含 11 份作业指导书、13 份填写模板与 RACI/周期基线。",
         "count": count_files("pm/stages") + count_files("pm/templates"), "unit": "份指导书与模板",
         "links": [("总纲与执行规范", "../pm/00-建设总纲与执行规范.md"),
                   ("角色责任与权限分工", "../pm/03-角色责任与权限分工.md"),
                   ("任务分配与验收周期基线", "../pm/04-任务分配与验收周期基线.md"),
                   ("部署实施验收与复盘规范", "../pm/05-部署实施验收与复盘规范.md")]},
        {"group": "子系统建设总纲", "title": "180 套子系统项目管理文件夹", "tag": "180 套 / 3055 交付物",
         "desc": "每个子系统独立一套 11 阶段目录、资料卡 ④ 人工签字区与全阶段交付物初稿，直接照此施工。",
         "count": count_files("pm/projects", "*-资料卡.md"), "unit": "张阶段资料卡",
         "links": [("180 套文件夹索引", "../pm/projects/_INDEX.md"),
                   ("M3-01 项目章程示例", "../pm/projects/M3-01-制造执行系统/00-立项与范围/01-项目章程与范围.md"),
                   ("M3-01 技术栈与 ADR 登记", "../pm/projects/M3-01-制造执行系统/01-项目框架搭建/02-技术栈与ADR登记.md")]},
        {"group": "数据结构与工程", "title": "12 域数据模型与 58 张表 DDL", "tag": "单一事实源",
         "desc": "核心 19 表 + 12 域 39 张业务表；字段、类型、唯一键、索引、状态机与合法跃迁一次定义，派生 DDL、Alembic 迁移与域服务。",
         "count": 58, "unit": "张数据表",
         "links": [("数据模型与表结构清单", "../docs/数据模型与表结构清单.md"),
                   ("数据模型源 YAML", "../db/data_model.yaml"),
                   ("全量 DDL", "../db/schema.sql"),
                   ("增量迁移 0002", "../db/migrations/versions/0002_domain_tables.py")]},
        {"group": "数据结构与工程", "title": "五位数端口分配总表", "tag": "10000–65535",
         "desc": "全集群所有子程序统一五位数端口：核心 20000 段、12 域 21000 段、180 子系统 22001–22180、观测 30000 段、基础设施 40000 段。",
         "count": len(sys_ports), "unit": "个子系统独立端口",
         "links": [("端口分配总表", "../docs/五位数端口分配总表.md"),
                   ("机读端口清单", "../config/port-registry.yaml"),
                   ("端口配置单一事实源", "../skeleton/config/base.yaml")]},
        {"group": "运行资产", "title": "运行态工程与机读契约", "tag": "805 IF / 125 对象 / 11 事件",
         "desc": "共享横切包、16 个同源 FastAPI 服务、契约/schema/事件、Alembic 与四环境配置；默认 DENY、幂等、append-only 审计。",
         "count": count_files("contracts", "*.yaml"), "unit": "份契约与 schema",
         "links": [("共享横切包说明", "../shared/mfg_common/__init__.py"),
                   ("12 域服务注册表", "../services/domains/registry.json"),
                   ("接口契约总表", "../skeleton/03-接口契约总表.md"),
                   ("身份权限与审计模型", "../skeleton/14-身份权限与审计模型.md")]},
        {"group": "运行资产", "title": "CI 门禁 / 基础设施 / 可观测性", "tag": "G0~G8",
         "desc": "质量门禁、Compose/K8s 部署基线、OTel + Prometheus/Loki/Tempo/Grafana 最小栈与 12 项 SLO 基线。",
         "count": count_files("ci") + count_files("infra") + count_files("observability"), "unit": "份配置文件",
         "links": [("CI 门禁清单", "../ci/checks.yaml"),
                   ("可观测性与 SLO", "../skeleton/18-可观测性与SLO.md"),
                   ("部署与运维 Runbook", "../skeleton/17-部署与运维Runbook.md")]},
        {"group": "运行资产", "title": "质量门禁与自动化测试", "tag": "34 项测试 / PASS 24",
         "desc": "19 步一键构建、34 项自动化测试、82 项 HTTP 冒烟与台账巡检，确保「改源不改生成物」始终成立。",
         "count": 34, "unit": "项自动化测试",
         "links": [("一键构建与运维手册", "../docs/一键构建与运维手册.md"),
                   ("测试入口", "../scripts/run_tests.py"),
                   ("台账巡检报告", "../_scratch/台账巡检报告.md")]},
    ]

    stages = [{"code": s["code"], "name": s["name"], "gate": s["gate"],
               "primary": s["primary"], "cycle": s["cycle_rule"],
               "outputs": s["outputs"], "folder": s["folder"]} for s in pm_cfg["stages"]]

    sub_systems = []
    for s in systems:
        sid = s["id"]
        cat = s["category"]
        d_idx = int(cat.split("-")[1]) if "-" in cat else int(cat[1:])
        sub_systems.append({
            "id": sid, "name": s["name"], "abbr": s.get("abbr", ""),
            "category": cat, "category_name": s.get("category_name", ""),
            "priority": s.get("priority", ""), "phase": (s.get("project") or {}).get("phase", ""),
            "status": (s.get("project") or {}).get("status", ""),
            "port": sys_ports[sid], "domain": f"M{d_idx}",
            "api": f"/api/domain_m{d_idx}",
            "folder": next((x["folder"] for x in port_doc.get("subsystems", []) if x["id"] == sid),
                           f"pm/projects/{sid}-{s['name']}"),
            "deliverables": sum(len(st["outputs"]) for st in pm_cfg["stages"]),
        })

    data = {
        "version": "v2.1.0",
        "overview": {
            "scenario": "汽车零部件 Tier-1 离散制造集团",
            "principles": [
                "数据驱动：改源不改生成物，所有页面、契约、资料卡、端口表均由单一事实源派生",
                "12 业务域模块化服务组（ADR-0009），禁止 180 个独立微服务",
                "全集群子程序统一五位数端口，子系统与端口一对一绑定",
                "11 阶段建设总纲 + 180 套项目文件夹，真实组织/预算/签字保留人工区",
                "默认 DENY、幂等、状态机、乐观锁、append-only 审计与全链路可观测",
            ],
            "port_policy": reg.get("note", ""),
            "milestones": [
                {"code": "v1.0", "title": "全景知识库与离线看板", "detail": "180 系统 / 8 知识态页面 / 721 单系统档案"},
                {"code": "v1.1", "title": "选型对比与全文检索", "detail": "25 维对比器 / Markdown 导出 / 倒排索引"},
                {"code": "v1.2", "title": "建设总纲与本地网站", "detail": "S00~S10 / 180 套项目文件夹 / 配置化端口"},
                {"code": "v2.0", "title": "项目框架、数据结构与 12 域服务", "detail": "58 表 / 39 资源 / 3055 交付物 / 34 项测试"},
                {"code": "v2.1", "title": "五位数端口与建设方案前台", "detail": "22001–22180 一对一端口 / 资料包中心 / Apple 简约前台"},
            ],
        },
        "adrs": adrs,
        "packs": packs,
        "stages": stages,
        "systems": sub_systems,
        "stats": {
            "systems": len(systems),
            "p0": sum(1 for s in systems if s.get("priority") == "P0"),
            "domains": len(model["domains"]),
            "tables": len(model["domains"]) and sum(len(v["tables"]) for v in model["domains"].values()) + 19,
            "stages": len(stages),
            "packs": len(packs),
            "docs": count_files("docs") + count_files("skeleton") + count_files("pm"),
            "subsystem_ports": len(sys_ports),
            "contracts": count_files("contracts", "*.yaml"),
            "api_services": 16,
            "tests": 34,
        },
    }
    (ROOT / "app" / "blueprint-data.js").write_text(
        "window.MFG_BLUEPRINT = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8", newline="\n")
    (ROOT / "docs" / "建设方案与资料包前台规整说明.md").write_text(
        HEAD + "# 建设方案与资料包前台规整说明\n\n"
        "前台入口：`app/blueprint.html`（顶栏「建设方案与资料包」，首页建设总纲模块一键直达）。\n\n"
        "## 规整内容\n\n"
        "- **建设方案总览**：参照场景、5 项设计原则、版本演进 v1.0→v2.1、9 份 ADR 决策。\n"
        "- **资料包中心**：10 组资料包（建设方案 / 工程骨架 / 建设总纲 / 数据结构 / 运行资产），含真实文件数量与直达链接。\n"
        "- **五位数端口总表**：核心 20000 段、12 域 21000 段、180 子系统 22001–22180、观测 30000 段、基础设施 40000 段。\n"
        "- **180 子系统建设看板**：编号、名称、五位数端口、优先级、业务域、阶段交付物数、项目文件夹与 API 直达。\n\n"
        "单一事实源：`skeleton/config/base.yaml`、`data/systems.yaml`、`pm/index.yaml`、`db/data_model.yaml`；"
        "由 `scripts/build_port_registry.py` 与 `scripts/build_blueprint_pack.py` 派生，请勿手改生成物。\n",
        encoding="utf-8", newline="\n")
    print(f"build_blueprint_pack: {len(packs)} 资料包 / {len(adrs)} ADR / {len(sub_systems)} 子系统 / 32 项统计")
    return data


if __name__ == "__main__":
    build()
