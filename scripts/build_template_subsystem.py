# -*- coding: utf-8 -*-
"""M3-01 模板子系统前台数据与验收资料派生（改源不改生成物）。

单一事实源：subsystems/M3-01/template.yaml + config/port-registry.yaml + pm/index.yaml
派生：
  - app/template-data.js（前台模板验收展示页数据）
  - pm/projects/M3-01-制造执行系统/模板验收清单.md（含受保护人工签字区）
  - subsystems/M3-01/docs/模板验收标准与复制规范.md
若 subsystems/M3-01/docs/模板验收结果.json 存在，则合并真实自动化验收结果到前台数据。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

from build_pm_pack import MANUAL_MARK  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

TPL_DIR = ROOT / "subsystems" / "M3-01"
TPL_PATH = TPL_DIR / "template.yaml"
RESULT_PATH = TPL_DIR / "docs" / "模板验收结果.json"
HEAD = "> 自动生成 · 由 scripts/build_template_subsystem.py 从 subsystems/M3-01/template.yaml 派生，请勿手改\n\n"
MANUAL_START = "<!-- MANUAL_START -->"
MANUAL_END = "<!-- MANUAL_END -->"


def write_checklist_keep_manual(path: Path, text: str):
    """仅保留 MANUAL_START/END 标记内的人工填写内容，避免重建累积重复文本。"""
    pat = re.escape(MANUAL_START) + r"(.*?)" + re.escape(MANUAL_END)
    if path.exists():
        old = path.read_text(encoding="utf-8")
        m = re.search(pat, old, re.S)
        if m and m.group(1).strip():
            text = re.sub(pat, MANUAL_START + m.group(1) + MANUAL_END, text, count=1, flags=re.S)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    tpl = yaml.safe_load(TPL_PATH.read_text(encoding="utf-8"))
    sys_cfg = tpl["system"]
    reg = yaml.safe_load((ROOT / "config" / "port-registry.yaml").read_text(encoding="utf-8"))
    pm = yaml.safe_load((ROOT / "pm" / "index.yaml").read_text(encoding="utf-8"))

    # 一致性校验：端口唯一绑定 + 11 阶段齐备 + 人工维护源完整
    match = [x for x in reg.get("subsystems", []) if x.get("id") == sys_cfg["id"]]
    assert len(match) == 1, "模板子系统必须在端口总表中唯一登记"
    assert match[0]["port"] == sys_cfg["port"] and 10000 <= sys_cfg["port"] <= 65535, "五位数端口不一致"
    assert len(tpl["stages"]) == len(pm["stages"]) == 11, "模板阶段必须覆盖 S00~S10"
    assert [s["code"] for s in tpl["stages"]] == [s["code"] for s in pm["stages"]], "阶段编号不一致"

    verification = json.loads(RESULT_PATH.read_text(encoding="utf-8")) if RESULT_PATH.is_file() else {
        "status": "pending", "passed": 0, "failed": 0, "items": [], "checked_at": "<待执行>"
    }
    data = {
        "version": tpl["version"], "status": tpl["status"],
        "approved_for_batch": bool(tpl.get("approved_for_batch", False)),
        "system": sys_cfg, "selection_reasons": tpl["selection_reasons"],
        "architecture": tpl["architecture"], "api_endpoints": tpl["api_endpoints"],
        "stages": tpl["stages"], "copy_rules": tpl["copy_rules"],
        "acceptance_checks": tpl["acceptance_checks"], "verification": verification,
        "demo": tpl.get("demo", {}),
        "stats": {
            "port": sys_cfg["port"], "stages": len(tpl["stages"]),
            "endpoints": len(tpl["api_endpoints"]),
            "automated_checks": len(tpl["acceptance_checks"]["automated"]),
            "manual_signoffs": len(tpl["acceptance_checks"]["manual_signoff"]),
        },
    }
    js = "// 自动生成 · 由 scripts/build_template_subsystem.py 派生，请勿手改\n" \
         f"window.MFG_TEMPLATE = {json.dumps(data, ensure_ascii=False, indent=2)};\n"
    (ROOT / "app" / "template-data.js").write_text(js, encoding="utf-8")

    # 项目文件夹：模板验收清单（人工签字区受保护）
    auto_lines = "\n".join(f"- [x] {x}" for x in tpl["acceptance_checks"]["automated"])
    manual_lines = "\n".join(f"- [ ] {x}" for x in tpl["acceptance_checks"]["manual_signoff"])
    stage_lines = "\n".join(
        f"| {s['code']} | {s['name']} | {s['gate']} | {s['primary']} | {s['built']} | {s['manual']} |"
        for s in tpl["stages"])
    checklist = "\n".join([
        "# PM-M3-01 · 示范版本验收清单（全集群 180 子系统复制基线）", "",
        HEAD.strip(), "",
        "## ① 已知登记信息（自动派生，不手改）", "",
        f"- 示范版本：`{tpl['version']}` · 状态：**{tpl['status']}** · 允许批量建设：`{tpl['approved_for_batch']}`",
        f"- 系统标识：`{sys_cfg['id']}` · {sys_cfg['name']}（{sys_cfg['abbr']}） · {sys_cfg['priority']} / {sys_cfg['wave']} / {sys_cfg['isa95']}",
        f"- 独立端口：**{sys_cfg['port']}**（五位数，一对一绑定） · 同源挂载：`{sys_cfg['site_mount']}` · 契约：`{sys_cfg['contract_id']}`",
        f"- 模板工程：`subsystems/M3-01/` · 项目管理文件夹：`{sys_cfg['pm_folder']}` · 业务档案：`{sys_cfg['archive']}`",
        f"- 示范应用：`{(tpl.get('demo') or {}).get('url', '')}` · 种子源 `{(tpl.get('demo') or {}).get('seed_source', '')}` · 演示库 `{(tpl.get('demo') or {}).get('storage', '')}`",
        f"- 自动化验收：通过 {verification.get('passed', 0)} 项 / 失败 {verification.get('failed', 0)} 项 · 检测时间 {verification.get('checked_at', '<待执行>')}",
        "", "## ② 十一阶段实建与待签字对照", "",
        "| 阶段 | 名称 | 门禁 | 主责 | 模板已实建 | 待人工确认 |",
        "|---|---|---|---|---|---|", stage_lines, "",
        "## ③ 自动化验收项（由 scripts/smoke_template.py 与测试门禁验证）", "", auto_lines, "",
        MANUAL_MARK, "",
        "### 待人工确认清单（自动派生自 template.yaml）", "", manual_lines, "",
        MANUAL_START,
        "### 人工决策与签字（重建时保留）", "",
        "| 角色 | 结论 | 签字人 | 日期 |",
        "|---|---|---|---|",
        "| 架构负责人（模板工程与 ADR 基线） | <待填> | <待填> | <待填> |",
        "| 数据 Owner（主数据与 DDL） | <待填> | <待填> | <待填> |",
        "| QA（验收与测试口径） | <待填> | <待填> | <待填> |",
        "| 业务/产品负责人（同意批量建设其余 179 个子系统） | <待填> | <待填> | <待填> |",
        "", "> 说明：本模板验收通过后，将 `template.yaml` 的 `approved_for_batch` 改为 `true` 并重新运行本脚本，",
        "> 再按 `subsystems/M3-01/docs/模板验收标准与复制规范.md` 启动全量建设。",
        MANUAL_END, "",
    ])
    write_checklist_keep_manual(ROOT / sys_cfg["pm_folder"] / "模板验收清单.md", checklist)

    # 复制规范文档
    repr_lines = "\n".join(f"- `{x}`" for x in tpl["copy_rules"]["replace"])
    keep_lines = "\n".join(f"- `{x}`" for x in tpl["copy_rules"]["keep"])
    adapt_lines = "\n".join(f"- {x}" for x in tpl["copy_rules"]["adapt"])
    forbid_lines = "\n".join(f"- {x}" for x in tpl["copy_rules"]["forbid"])
    auto_acc = "\n".join(f"- [x] {x}" for x in tpl["acceptance_checks"]["automated"])
    spec = "\n".join([
        "# M3-01 示范版本 · 验收标准与复制规范", "", HEAD.strip(), "",
        "## 1. 为什么先把一个子系统做成示范版本", "",
        "180 个子系统并行开工最容易放大三类系统性错误：端口冲突、契约/鉴权口径不一致、项目文件夹与代码脱节。",
        "先把 M3-01 做成可操作、有业务数据、能走完端到端剧本的示范版本，打通「资料 → 工程 → 数据 → 接口 → 界面 → 测试 → 部署 → 验收」全链路；示范验收同意后再冻结基线批量复制。", "",
        "## 1.1 示范应用入口与剧本", "",
        f"- 独立示范应用：**{(tpl.get('demo') or {}).get('url', '')}**（端口 {sys_cfg['port']}，ISA-101 工业 MES 工作台，调用真实 API 并展示契约治理）",
        f"- 种子事实源：`{(tpl.get('demo') or {}).get('seed_source', '')}` · 演示库：`{(tpl.get('demo') or {}).get('storage', '')}`",
        f"- 演示剧本（{len((tpl.get('demo') or {}).get('scenario', []))} 步）：" + "；".join(f"{s['step']}. {s['title']}（{s['api']}）" for s in (tpl.get('demo') or {}).get("scenario", [])) + "", "",
        "## 2. 模板选型", "",
        f"- `{sys_cfg['id']} {sys_cfg['name']}（{sys_cfg['abbr']}）`，{sys_cfg['priority']} / {sys_cfg['wave']} / {sys_cfg['isa95']}，独立五位数端口 **{sys_cfg['port']}**。",
    ] + [f"- {r}" for r in tpl["selection_reasons"]] + [
        "", "## 3. 模板工程结构", "",
        "```text", "subsystems/M3-01/",
        "├── template.yaml           # 单一事实源：系统信息、端口、阶段、示范剧本、复制与验收口径",
        "├── app/main.py             # 骨架层：默认 DENY / 幂等 / 契约头 / 审计 / 探针 + 示范端点（复制时保留骨架）",
        "├── app/domain.py           # 业务域层：工单/工序/报工/质检/异常/追溯/指标（复制时替换）",
        "├── app/m3_01_storage.py    # SQLite 演示仓储与种子装配（复制时按目标业务替换）",
        "├── config/base.yaml + dev|test|staging|prod.yaml  # 四环境配置，零明文凭据",
        "├── db/ddl.sql + seed.sql   # 生产目标业务表子集与离线种子",
        "├── db/demo_seed.yaml       # 示范场景事实源：3 产线 / 8 工单 / 批次谱系 / 质检与异常",
        "├── data/mes_demo.sqlite3   # 可运行演示库（WAL，进程重启数据不丢）",
        "├── web/                    # ISA-101 工业工作台：index.html / app.js / style.css / mes.css / mes-charts.js",
        "├── deploy/start.py         # 五位数端口 22079 独立启动器",
        "├── deploy/rollback.md      # 灰度与回退手册",
        "├── tests/test_template.py  # 模板与示范验收测试（已纳入 scripts/run_tests.py）",
        "└── docs/                   # 本规范与自动化验收结果",
        "```", "",
        "## 4. 复制到其他 179 个子系统的标准动作", "",
        "### 4.1 必须替换", "", repr_lines, "",
        "### 4.2 必须保持", "", keep_lines, "",
        "### 4.3 按单一事实源适配", "", adapt_lines, "",
        "### 4.4 禁止事项", "", forbid_lines, "",
        "## 5. 验收口径", "",
        "### 5.1 自动化门禁（全量必须 100% 通过）", "", auto_acc, "",
        f"最新检测结果：`subsystems/M3-01/docs/模板验收结果.json`（通过 {verification.get('passed', 0)} / 失败 {verification.get('failed', 0)}）", "",
        "### 5.2 人工签字（保持 `<待填>`，不得代签）", "",
    ] + [f"- [ ] {x}" for x in tpl["acceptance_checks"]["manual_signoff"]] + [
        "", "签字记录见 `pm/projects/M3-01-制造执行系统/模板验收清单.md` 第 ④ 区（重建时保留人工内容）。", "",
        "## 6. 全量建设启动条件", "",
        "1. 用户在本页或 `模板验收清单.md` 明确同意模板；",
        "2. 将 `template.yaml` 的 `approved_for_batch` 置为 `true`；",
        "3. 运行 `python scripts/build_template_subsystem.py` 同步前台状态；",
        "4. 以 `pm/00-建设总纲与执行规范.md` 的 G0→G1→G2→G3→G6→G7→G8 顺序门禁逐批推进其余 179 个子系统。", "",
    ])
    (TPL_DIR / "docs" / "模板验收标准与复制规范.md").write_text(spec, encoding="utf-8")

    print(f"build_template_subsystem: OK · {sys_cfg['id']} port={sys_cfg['port']} "
          f"· 阶段 {len(tpl['stages'])} · 接口 {len(tpl['api_endpoints'])} "
          f"· 验收 {verification.get('passed', 0)}/{verification.get('passed', 0) + verification.get('failed', 0)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
