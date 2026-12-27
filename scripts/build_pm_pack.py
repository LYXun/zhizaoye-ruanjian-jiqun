#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""子系统建设总纲资料包派生器（改源不改生成物）。

单一事实源：pm/index.yaml、pm/templates/checklist.yaml、skeleton/data/*.yaml、contracts/interfaces/index.yaml
产物：pm/projects/<ID>-<名称>/（11 阶段目录 + 资料卡 + README）、pm/projects/_INDEX.md、
      pm/projects/index.yaml、app/pm-data.js
约定：重建时保留各阶段资料卡「④ 决策与签字区」中的人工填写内容。
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from port_plan import load_registry, load_systems, system_port_map  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PORT_MAP = system_port_map(load_systems(), load_registry())
TS = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
HEAD = "> 自动生成 · 由 scripts/build_pm_pack.py 从 pm/index.yaml 与系统台账派生，请勿手改\n"
YAML_HEAD = "# 自动生成 · 由 scripts/build_pm_pack.py 从 pm/index.yaml 与系统台账派生，请勿手改\n"
MANUAL_MARK = "## ④ 决策与签字区（人工填写，重建时保留）"
AUTO_START = "<!-- AUTO_BASELINE_START -->"
AUTO_END = "<!-- AUTO_BASELINE_END -->"
MANUAL_PLACEHOLDER = "（此处填写真实决策、资源规格、责任人与签字记录；未签字保持 `<待填>` 占位）"


def load(rel: str):
    return yaml.safe_load((ROOT / rel).read_text(encoding="utf-8"))


def dump_yaml(path: Path, data, header: str = YAML_HEAD):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(header + yaml.safe_dump(data, allow_unicode=True, sort_keys=False, default_flow_style=False),
                    encoding="utf-8")


def write_keep_manual(path: Path, text: str):
    """重建资料卡时保留 ④ 区的人工填写内容；自动参考基线块可随源更新。"""
    if path.exists():
        old = path.read_text(encoding="utf-8")
        if MANUAL_MARK in old and MANUAL_MARK in text:
            tail = old.split(MANUAL_MARK, 1)[1]
            manual = re.sub(re.escape(AUTO_START) + r".*?" + re.escape(AUTO_END), "", tail, flags=re.S)
            manual = re.sub(r"^### 人工决策与签字（重建时保留）\s*", "", manual.strip()).strip()
            if manual and manual != MANUAL_PLACEHOLDER:
                text = text.rstrip() + "\n\n" + manual + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def safe_folder(sid: str, name: str) -> str:
    """替换 Windows/跨平台非法路径字符（如名称中的 '/'）。"""
    clean = re.sub(r'[/\\:*?"<>|]', '-', name).strip()
    return f"{sid}-{clean}"


def wave_of(prio: str, phase: str) -> str:
    if prio == "P0":
        return "Wave 1（P0 核心执行）"
    if prio == "P1":
        return "Wave 2（P1 扩展）"
    return "Wave 3（P2 优化）"


def known_block(s: dict, stage: dict, stat: dict) -> list[str]:
    p = s.get("project") or {}
    layer = s.get("layer", "")
    layer_name = s.get("layer_name", "")
    if layer_name.startswith(layer + " "):
        layer_name = layer_name[len(layer) + 1:]
    cat = s.get("category", "")
    cat_name = s.get("category_name", "")
    if cat_name.startswith(cat + " "):
        cat_name = cat_name[len(cat) + 1:]
    lines = [
        f"- 系统标识：`{s['id']}` · {s['name']}（{s.get('abbr', '')}）",
        f"- ISA-95 层级：{layer} {layer_name} · 大类：{cat} {cat_name}",
        f"- 建设优先级：{s.get('priority', '')} · Wave 归属：{wave_of(s.get('priority', ''), p.get('phase', ''))}",
        f"- 归口部门：{p.get('owner', '<待填>')} · 部署形态：{s.get('deploy', '<待填>')}",
        f"- 参考周期：{s.get('weeks', '<待填>')} · 预算量级（参考）：{s.get('budget', '<待填>')}",
        f"- 登记状态（模拟）：{p.get('status', '')} · 进度 {p.get('progress', 0)}% · {p.get('phase', '')}",
        f"- 上下游：上游 {len(s.get('upstream', []))} 个 / 下游 {len(s.get('downstream', []))} 个 · 涉及接口 {stat['contracts']} 条",
        f"- 主数据对象：{len(s.get('data_objects', []))} 个 · KPI：{len(s.get('kpis', []))} 个 · 标准：{len(s.get('standards', []))} 项",
        f"- 档案与知识包：`systems/{s['id']}/README.md` · 详情面板 `app/index.html#sys={s['id']}`",
    ]
    if stage["code"] == "S00":
        lines.append(f"- 下一步里程碑（登记）：{p.get('milestone', '<待填>')}")
    elif stage["code"] == "S02":
        objs = s.get("data_objects", [])
        lines.append("- 关联数据对象：" + ("、".join(objs) if objs else "见 contracts/schemas/"))
        lines.append("- 主责校验：逐一核对 `contracts/schemas/O-NN.yaml` 的 `owner_system`，非本系统主责只读或通过接口申请")
    elif stage["code"] == "S03":
        lines.append(f"- 部署形态基线：{s.get('deploy', '<待填>')}；分区与规格按 `infra/network-zones/zones.yaml` 核对")
    elif stage["code"] == "S06":
        lines.append(f"- 依赖接口数量：{stat['contracts']} 条 `IF-NNNN`；按上下游先后推导 WBS 前置依赖")
    elif stage["code"] == "S07":
        kpis = s.get("kpis", [])
        lines.append("- 验收绑定 KPI：" + ("、".join(kpis) if kpis else "见 S00 业务目标"))
    elif stage["code"] == "S08":
        lines.append(f"- 归口业务方：{p.get('owner', '<待填>')}；上线需 SRE / QA / BUSINESS / PMO 四角色齐签")
    return lines


def baseline_block(s: dict, stage: dict, stat: dict) -> list[str]:
    """按系统台账与总纲规则生成 ④ 区参考基线草案（自动块，可随源更新）。"""
    code, sid = stage["code"], s["id"]
    objs = "、".join(s.get("data_objects", [])[:4]) or "见 contracts/schemas/"
    kpis = "、".join(s.get("kpis", [])) or "见 S00 业务目标"
    up = "、".join(s.get("upstream", [])[:4]) or "无"
    dn = "、".join(s.get("downstream", [])[:4]) or "无"
    common = [
        f"- 阶段规范：`pm/stages/{code}-{stage['name']}.md`；门禁 `{stage['gate']}`（{stage['approve']}）；主责 A = `{stage['primary']}`（RACI 唯一 A，见 `pm/03-角色责任与权限分工.md`）",
        f"- 建议事项编号：`PM-{sid}-{code}`；周期基线：{stage['cycle_rule']}",
    ]
    per = {
        "S00": [
            f"- 范围建议：以 `systems/{sid}/README.md` 的核心功能为申请范围；明确不做清单（历史全量迁移、周边改造、未纳入产线 `<待填>`）",
            f"- 量化目标：绑定 KPI {kpis}；现状基线与目标值由 DATA_OWNER 核定 `<待填>`",
            f"- 依赖核对：上游 {up}；下游 {dn}；涉及 {stat['contracts']} 条 IF 契约；Wave 归属 {wave_of(s.get('priority', ''), (s.get('project') or {}).get('phase', ''))}",
            "- 企业待确认：工厂/产线范围、预算与审批单号、停机窗口与 OT 合规边界、业务/PMO 签字 `<待填>`",
        ],
        "S01": [
            "- 工程基线：沿用 `shared/mfg_common` + `services/{gateway,identity,integration}` 目录与 CI G0~G8（`ci/checks.yaml`）",
            "- 参考栈裁决：ADR-0001~0009（Python 3.12/FastAPI、零构建前端、Compose+K8s、OIDC/JWT、CloudEvents）；偏离须新立 ADR 由 ARCH 签字",
            f"- 配置与端口（全五位数）：`config/{{base,dev,test,staging,prod}}.yaml` 零明文凭据；本地网站 20010、核心 20000-20002、MES 20012、12 业务域 21001-21012；本系统 {sid} 登记端口 `{PORT_MAP.get(sid, '<待填>')}`（180 子系统 22001-22180 一对一，见 `config/port-registry.yaml`）",
            "- 企业待确认：代码仓库与分支策略、CI 平台、生产/OT 侧端口放行与 ARCH 签字 `<待填>`",
        ],
        "S02": [
            "- 存储组合建议（ADR-0003）：PostgreSQL 16 事务主数据 + TimescaleDB 时序 + Redis 7 幂等/缓存 + S3 归档；`db/schema.sql` 与 Alembic 迁移链",
            f"- 主数据对象（{len(s.get('data_objects', []))} 个）：{objs}；逐一核对 `contracts/schemas/O-NN.yaml` 的唯一 `owner_system`，非主责只读/走接口",
            "- 门禁要点：选型矩阵含许可/HA/备份/成本；敏感字段分级加密；备份 RPO/RTO 对齐 `infra/backup-restore/policy.yaml`",
            "- 企业待确认：容量与备份参数、DBA 与 DATA_OWNER 实名签字 `<待填>`",
        ],
        "S03": [
            f"- 部署基线（ADR-0004）：dev/test Compose、staging/prod K8s；本系统登记部署形态 {s.get('deploy', '<待填>')}",
            "- 分区与安全：按 `infra/network-zones/zones.yaml` 划 OT/DMZ/IT，白名单五元组；不填真实 IP/主机名/账号",
            "- SLO 基线（ADR-0008）：P0 0.999 / p95 300ms / RTO 2h / RPO 15min；P1 0.995 / 500ms / 8h / 60min；P2 0.990 / 800ms / 24h / 1440min",
            "- 企业待确认：并发/设备点数/日单量、资源规格与副本数、防火墙策略单、SRE/SECURITY 签字 `<待填>`",
        ],
        "S04": [
            "- 依赖基线：版本锁定于 `pyproject.toml`，SBOM + 漏洞扫描，禁用不明二进制/传染性许可/明文口令插件",
            f"- 扩展点：接口走 `IF-NNNN` + `contracts/openapi.yaml`（本系统 {stat['contracts']} 条）；事件走 CloudEvents 1.0（`contracts/events/events.yaml`）",
            "- 红线：禁止直写他系统主数据或绕过 append-only 审计（ADR-0006/0007）",
            "- 企业待确认：第三方商业插件清单与许可、ARCH/SECURITY 签字 `<待填>`",
        ],
        "S05": [
            "- RACI 基线：`pm/03-角色责任与权限分工.md` 定义每阶段唯一 A；S00 PMO、S01 ARCH、S02 DATA_OWNER、S03 SRE、S04 ARCH、S07 QA、S08 SRE、S09 PMO、S10 PMO",
            "- 权限基线：OIDC/JWT + mTLS + RBAC/ABAC 默认 DENY（ADR-0006）；范围签字人 ≠ QA 验收签字人",
            "- 代理与升级：A 缺席书面指定代理并在 S10 登记；分歧升级 PMO + ARCH 形成 ADR",
            "- 企业待确认：各角色实名、事项关注人、主数据 Owner 映射、PMO 签字 `<待填>`",
        ],
        "S06": [
            "- WBS 基线：任务包粒度 ≤ 5 人日，按 `skeleton/21-实施路线图与WBS.md` 与 `pm/04-任务分配与验收周期基线.md` 拆解",
            f"- 前置依赖：由上下游 {up} / {dn} 与 {stat['contracts']} 条 IF 契约推导关键路径",
            "- 里程碑（模板 M1~M6）：范围冻结 G0 → 骨架就绪 G1 → 数据服务 G2~G5 → 验收 G6 → 上线 G7 → 交接复盘 G8",
            "- 企业待确认：任务实名责任人、排期日期、事项编号绑定、PMO/技术负责人签字 `<待填>`",
        ],
        "S07": [
            f"- 验收节奏（P0 双周 / P1 月 / P2 里程碑）；阶段门禁 G0~G8 与 `ci/checks.yaml` 同源",
            f"- 绑定 KPI：{kpis}；Must 覆盖核心流程、唯一主责写入、鉴权、契约幂等与回退演练",
            "- 准出标准：Must 100%、阻断缺陷 0、对账差异 0、证据归档；阻断判定见 `pm/05`",
            "- 企业待确认：测试用例集、验收证据路径、QA/PMO 实名签字 `<待填>`",
        ],
        "S08": [
            "- 发布基线：预检 → test/staging → 灰度 5%/25%/100% → 全量；观察错误率/P95/对账，触发条件即回退",
            "- 数据与对账：迁移与回退脚本预发演练；上下游契约对账零未闭环差异；备份快照对齐 `infra/backup-restore/policy.yaml`",
            "- 上线放行：SRE + QA + BUSINESS + PMO 四角色齐签；Runbook 见 `skeleton/17`",
            "- 企业待确认：发布窗口、版本号、演练记录、四角色实名签字 `<待填>`",
        ],
        "S09": [
            "- 交接清单：监控告警（`observability/`）、Runbook、备份回退、接口与主数据口径、单系统知识包",
            f"- 知识包入口：`systems/{sid}/README.md` · `app/index.html#sys={sid}` · `S.download` 导出",
            "- 复盘五问：KPI 达成、范围变更与 ADR、进度偏差、事故与回退、可复用经验；后续优化入 S10 台账/需求池",
            "- 企业待确认：接收责任人、指标观察清单、PMO/SRE/BUSINESS 签字 `<待填>`",
        ],
        "S10": [
            "- 全程治理：风险/变更/问题台账每周更新、门禁前必更；范围与技术变更均须 ADR 或变更单",
            "- 留痕要求：签字证据、版本快照、敏感扫描报告（`_scratch/台账巡检报告.md`）一并归档",
            f"- 联动入口：总纲工作台 `app/ops/playbook.html#sys={sid}` · 项目文件夹 `pm/projects/`",
            "- 企业待确认：风险编号与红黄绿状态、问题责任人与截止日、PMO/ARCH/SECURITY 签字 `<待填>`",
        ],
    }
    return common + per.get(code, [])


def card_text(s: dict, stage: dict, stat: dict, folder_rel: str) -> str:
    code = stage["code"]
    guide = f"pm/stages/{code}-{stage['name']}.md"
    outputs = "、".join(f"`{o}`" for o in stage["outputs"])
    tmpls = "、".join(f"`{t}`" for t in stage["templates"]) or "见阶段作业指导书"
    inputs = "、".join(f"`{i}`" for i in stage["inputs"])
    checks = "\n".join(f"- [ ] {c}" for c in stage["checklist"])
    lines = [
        f"# PM-{s['id']}-{code} · {stage['name']}资料卡",
        "",
        HEAD.strip(),
        f"> 阶段 {code} · 门禁 {stage['gate']} · 主责角色 {stage['primary']} · 周期基线：{stage['cycle_rule']}",
        f"> 作业指导书：[{guide}](../../../stages/{code}-{stage['name']}.md) · 项目文件夹：`{folder_rel}`",
        "",
        "## ① 已知登记信息（自动派生，请勿手改）",
        *known_block(s, stage, stat),
        "",
        "## ② 本阶段必备资料与模板",
        f"- 必备交付物：{outputs}",
        f"- 填写模板：{tmpls}",
        f"- 准入输入：{inputs}",
        "",
        "## ③ 检查表与门禁",
        f"- 门禁编号：{stage['gate']} · 审批/签字：{stage['approve']}",
        checks,
        "",
        MANUAL_MARK,
        "",
        AUTO_START,
        "### 参考基线草案（自动派生，待责任角色签字；可按企业实际修改）",
        *baseline_block(s, stage, stat),
        AUTO_END,
        "",
        "### 人工决策与签字（重建时保留）",
        "",
        MANUAL_PLACEHOLDER,
        "",
    ]
    return "\n".join(lines)


def readme_text(s: dict, stages: list[dict], stat: dict, folder_rel: str) -> str:
    p = s.get("project") or {}
    board = "\n".join(
        f"| {st['code']} | {st['name']} | {st['folder']}/ | {st['primary']} | {st['gate']} | {st['cycle_rule']} | <待启动> |"
        for st in stages
    )
    links = "\n".join(
        f"| {st['code']} | [{st['name']}资料卡]({st['folder']}/S{st['code'][1:]}-{st['name']}-资料卡.md) |"
        for st in stages
    )
    return "\n".join([
        f"# PM-{s['id']} · {s['name']}（{s.get('abbr', '')}）建设项目总纲",
        "",
        HEAD.strip(),
        "",
        "## 1. 已知登记信息（来自 180 系统台账，不手改）",
        *known_block(s, {"code": "S00"}, stat),
        f"- 内部上下游：上游 {('、'.join(s.get('upstream', [])) or '无')}；下游 {('、'.join(s.get('downstream', [])) or '无')}",
        "",
        "## 2. 十一阶段进度看板（人工回填状态）",
        "| 阶段 | 名称 | 资料目录 | 主责角色 | 门禁 | 周期基线 | 状态 |",
        "|---|---|---|---|---|---|---|",
        board,
        "",
        "## 3. 阶段资料卡直达",
        "| 阶段 | 资料卡 |",
        "|---|---|",
        links,
        "",
        "## 4. 启动与联动入口",
        f"- 总纲规范：`pm/00-建设总纲与执行规范.md` · 模板目录：`pm/templates/`",
        f"- 面板视图：[建设总纲工作台](../../../app/ops/playbook.html#sys={s['id']}) · [系统全景详情](../../../app/index.html#sys={s['id']})",
        f"- 业务知识档案：`systems/{s['id']}/README.md`",
        f"- 建议事项编号：`PM-{s['id']}-S00` ~ `PM-{s['id']}-S10`（关联本文件夹与门禁结论）",
        "",
    ])


def main():
    cfg = load("pm/index.yaml")
    chk = load("pm/templates/checklist.yaml")
    manifest = load("skeleton/data/project-manifest.yaml")
    ic = load("skeleton/data/interface-contracts.yaml")
    mdr = load("skeleton/data/master-data-registry.yaml")
    chains = load("data/business_chains.yaml")
    stages = cfg["stages"]
    assert [st["code"] for st in stages] == [f"S{i:02d}" for i in range(11)], "阶段编号必须 S00~S10 连续"
    assert chk["required_stage_dirs"] == [st["folder"] for st in stages], "齐套清单目录与流程定义不一致"
    assert sum(st["outputs"].__len__() for st in stages) >= 16

    # 按系统汇总接口/链路统计
    if_cnt: dict[str, int] = {}
    for e in ic["edges"]:
        if_cnt[e["from"]] = if_cnt.get(e["from"], 0) + 1
        if_cnt.setdefault(e["to"], 0)
    chain_cnt: dict[str, int] = {}
    for c in chains.get("chains", []):
        for step in c.get("steps", []):
            sid = step.get("system") or step.get("system_id")
            if sid:
                chain_cnt[sid] = chain_cnt.get(sid, 0) + 1
    obj_by_sys: dict[str, list[str]] = {}
    for o in mdr["objects"]:
        if o.get("owner"):
            obj_by_sys.setdefault(o["owner"], []).append(o["name"])

    projects_dir = ROOT / "pm" / "projects"
    projects_dir.mkdir(parents=True, exist_ok=True)
    proj_rows = []
    file_count = 0
    for s in manifest["systems"]:
        sid = s["id"]
        stat = {
            "contracts": if_cnt.get(sid, 0),
            "objects": len(obj_by_sys.get(sid, [])),
            "chains": chain_cnt.get(sid, 0),
        }
        folder = safe_folder(sid, s["name"])
        folder_rel = f"pm/projects/{folder}"
        root = projects_dir / folder
        root.mkdir(parents=True, exist_ok=True)
        (root / "README.md").write_text(readme_text(s, stages, stat, folder_rel), encoding="utf-8")
        file_count += 1
        for st in stages:
            d = root / st["folder"]
            d.mkdir(parents=True, exist_ok=True)
            card_name = f"S{st['code'][1:]}-{st['name']}-资料卡.md"
            write_keep_manual(d / card_name, card_text(s, st, stat, folder_rel))
            file_count += 1
        p = s.get("project") or {}
        proj_rows.append({
            "id": sid, "name": s["name"], "abbr": s.get("abbr", ""),
            "category": s["category"], "category_name": s.get("category_name", ""),
            "layer": s.get("layer", ""), "layer_name": s.get("layer_name", ""),
            "priority": s.get("priority", ""), "wave": wave_of(s.get("priority", ""), p.get("phase", "")),
            "deploy": s.get("deploy", ""), "weeks": s.get("weeks", ""), "budget": s.get("budget", ""),
            "owner": p.get("owner", ""), "status": p.get("status", ""), "progress": p.get("progress", 0),
            "phase": p.get("phase", ""), "milestone": p.get("milestone", ""),
            "upstream": s.get("upstream", []), "downstream": s.get("downstream", []),
            "kpis": s.get("kpis", []), "standards": s.get("standards", []),
            "data_objects": s.get("data_objects", []),
            "folder": folder_rel, "contracts": stat["contracts"],
            "owned_objects": stat["objects"], "chain_steps": stat["chains"],
            "checklist_total": sum(len(st["checklist"]) for st in stages),
        })

    # 机读索引 + 人类索引
    dump_yaml(projects_dir / "index.yaml", {
        "meta": {"generated_at": TS, "version": cfg["version"], "count": len(proj_rows),
                 "stages": len(stages), "files": file_count, "source": "pm/index.yaml + skeleton/data/project-manifest.yaml"},
        "stages": stages,
        "projects": proj_rows,
    })
    idx_lines = [
        "# 子系统项目管理文件夹总索引", "", HEAD.strip(), "",
        f"> 共 **{len(proj_rows)}** 套子系统项目文件夹 × **{len(stages)}** 阶段目录 = "
        f"**{len(proj_rows) * len(stages)}** 个阶段目录、**{file_count}** 份自动生成资料。",
        "> 阶段定义见 `pm/index.yaml`；面板视图 `app/ops/playbook.html`；总纲规范 `pm/00-建设总纲与执行规范.md`。", "",
        "| 系统 | 名称 | 优先级 | 归口部门 | 参考周期 | 接口 | 阶段 | 项目文件夹 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in proj_rows:
        idx_lines.append(
            f"| {r['id']} | {r['name']}（{r['abbr']}） | {r['priority']} | {r['owner']} | "
            f"{r['weeks']} | {r['contracts']} | {len(stages)} | [{r['folder']}]({r['folder']}/README.md) |")
    (projects_dir / "_INDEX.md").write_text("\n".join(idx_lines) + "\n", encoding="utf-8")

    # 面板数据 app/pm-data.js
    payload = {
        "meta": {
            "version": cfg["version"], "generated_at": TS, "mode": "offline-snapshot",
            "source": "pm/index.yaml + skeleton/data/*.yaml",
            "notice": "总纲资料为离线快照：登记字段自动带入，真实选型/资源/责任人与签字由项目组在子项目文件夹填写",
            "principles": cfg["principle"],
            "gates_ref": cfg["gates_ref"], "raci_ref": cfg["raci_ref"],
        },
        "stages": stages,
        "stats": {
            "systems": len(proj_rows), "p0": sum(1 for r in proj_rows if r["priority"] == "P0"),
            "stage_dirs": len(proj_rows) * len(stages), "files": file_count,
            "templates": len(list((ROOT / "pm" / "templates").glob("*.template"))),
            "checklist_items": sum(len(st["checklist"]) for st in stages),
            "categories": len({r["category"] for r in proj_rows}),
        },
        "projects": proj_rows,
    }
    js = "/* 自动生成 · 子系统建设总纲面板数据，由 scripts/build_pm_pack.py 派生，请勿手改 */\n"
    js += "window.MFG_PM = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (ROOT / "app" / "pm-data.js").write_text(js, encoding="utf-8")

    # 齐套与敏感信息自检
    bad = []
    for r in proj_rows:
        root = ROOT / r["folder"]
        for st in stages:
            d = root / st["folder"]
            cards = list(d.glob(f"S{st['code'][1:]}-*-资料卡.md"))
            if len(cards) != 1:
                bad.append(f"{r['id']}/{st['folder']} 资料卡数 {len(cards)}")
    rx = [re.compile(p) for p in chk["forbidden_patterns"]]
    hits = []
    for f in (projects_dir / "_INDEX.md", ROOT / "app" / "pm-data.js"):
        t = f.read_text(encoding="utf-8", errors="replace")
        for r in rx:
            if r.search(t):
                hits.append(str(f.name))
    if bad:
        raise SystemExit("齐套校验失败：" + str(bad[:5]))
    if hits:
        raise SystemExit("敏感信息扫描命中：" + str(hits))
    print(f"build_pm_pack: {len(proj_rows)} 项目文件夹 / {len(proj_rows)*len(stages)} 阶段目录 / "
          f"{file_count} 资料文件 / app/pm-data.js {len(js)//1024} KB / 齐套与敏感扫描通过")


if __name__ == "__main__":
    main()
