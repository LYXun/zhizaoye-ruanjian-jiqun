# -*- coding: utf-8 -*-
"""子系统阶段交付物生成器（模板驱动，数据同源）。

从 pm/templates/*.template + pm/index.yaml + data/systems.yaml + 技术基线
派生各阶段必备交付物初稿；企业真实字段保持 <待填> / 模板占位，不编造结论。

用法：
  python scripts/build_project_deliverables.py                         # 默认：M3-01 全套 + 全部 P0 的 S00/S01
  python scripts/build_project_deliverables.py --systems M3-01,M2-01   # 指定系统全阶段
  python scripts/build_project_deliverables.py --p0                    # 全部 21 个 P0 系统
  python scripts/build_project_deliverables.py --p0 --stages S00,S01   # P0 的 S00/S01
  python scripts/build_project_deliverables.py --all                   # 全部 180 系统

保护规则：目标文件若已存在且不含 AUTO_MARK（即人工撰写/修改过），一律跳过不覆盖。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from port_plan import load_registry, load_systems, system_port_map  # noqa: E402

PORT_MAP = system_port_map(load_systems(), load_registry())
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from build_pm_pack import AUTO_END, AUTO_START, baseline_block, safe_folder, wave_of  # noqa: E402

AUTO_MARK = "<!-- AUTO_GENERATED: build_project_deliverables.py -->"
PM = ROOT / "pm"
TPL = PM / "templates"
PROJECTS = PM / "projects"

# 模板 → 阶段交付物文件名（与 pm/index.yaml 的 outputs 对应）
TEMPLATE_OUTPUTS: dict[str, list[tuple[str, str]]] = {
    "S00": [("01-项目章程与范围.md.template", "01-项目章程与范围.md"),
            ("02-干系人与业务目标.md.template", "02-干系人与业务目标.md")],
    "S01": [("03-框架搭建检查表.md.template", "03-框架搭建检查表.md")],
    "S02": [("04-数据库选型决策表.md.template", "01-数据库选型决策表.md")],
    "S03": [("05-服务器资源与部署选型表.md.template", "01-服务器与部署规格.md")],
    "S04": [("06-插件与依赖选型表.md.template", "01-插件与依赖清单.md")],
    "S05": [("07-RACI责任分工表.md.template", "01-RACI与签字矩阵.md")],
    "S06": [("08-WBS任务分配表.md.template", "01-WBS与里程碑.md")],
    "S07": [("09-验收周期与检查表.md.template", "01-验收周期与检查表.md")],
    "S08": [("10-部署实施与回退方案.md.template", "01-部署与回退方案.md"),
            ("11-上线验收签字单.md.template", "02-上线验收签字单.md")],
    "S09": [("12-运维交接与复盘报告.md.template", "01-交接与复盘清单.md")],
    "S10": [("13-风险变更问题台账.md.template", "01-风险变更问题台账.md")],
}


def substitutions(s: dict, stat: dict) -> dict[str, str]:
    layer = s.get("layer", "")
    layer_name = s.get("layer_name", "")
    if layer_name.startswith(layer + " "):
        layer_name = layer_name[len(layer) + 1:]
    cat = s.get("category", "")
    cat_name = s.get("category_name", "")
    if cat_name.startswith(cat + " "):
        cat_name = cat_name[len(cat) + 1:]
    wave = wave_of(s.get("priority", ""), (s.get("project") or {}).get("phase", ""))
    m = re.search(r"Wave (\d+)", wave)
    return {
        "<ID>": s["id"],
        "<名称>": s["name"],
        "<缩写>": s.get("abbr", ""),
        "<层级>": f"{layer} {layer_name}".strip(),
        "<大类名称>": cat_name,
        "<P0|P1|P2>": s.get("priority", ""),
        "<Wave N>": "Wave " + (m.group(1) if m else "1"),
        "<归口部门>": (s.get("project") or {}).get("owner", "<待填>"),
        "<部署形态>": s.get("deploy", "<待填>"),
        "<参考周期>": s.get("weeks", "<待填>"),
        "<预算量级（参考）>": s.get("budget", "<待填>"),
        "<对象1>": (s.get("data_objects") or ["<对象1>"])[0],
    }


def apply_template(text: str, s: dict, stage: dict, stat: dict, owner_by_obj: dict) -> str:
    for old, new in substitutions(s, stat).items():
        text = text.replace(old, new)
    # 主数据表：按系统实际登记的对象与唯一主责展开
    objs = s.get("data_objects") or []
    if objs and "| <对象1> | <owner_system> | <权限> | <规则> |" in text:
        rows = []
        for o in objs[:4]:
            own = owner_by_obj.get(o, {})
            own_txt = f"{own['owner']}（{own['owner_name']}）" if own else "<待填核对唯一主责>"
            perm = "读/写（主责）" if own.get("owner") == s["id"] else "只读/接口申请"
            rows.append(f"| {o} | {own_txt} | {perm} | <编码规则待填> |")
        text = text.replace("| <对象1> | <owner_system> | <权限> | <规则> |", "\n".join(rows))
    return text


def dedicated_output(code: str, filename: str, s: dict, stage: dict, stat: dict, owner_by_obj: dict) -> str:
    """生成模板未覆盖的补充交付物（S01×2 / S02×1 / S03×1）。"""
    sid, name, abbr = s["id"], s["name"], s.get("abbr", "")
    objs = "、".join(s.get("data_objects", [])) or "<待填>"
    kpis = "、".join(s.get("kpis", [])) or "见 S00 业务目标"
    wave = wave_of(s.get("priority", ""), (s.get("project") or {}).get("phase", ""))
    deploy = s.get("deploy", "<待填>")
    owner = (s.get("project") or {}).get("owner", "<待填>")
    if code == "S01" and filename == "01-工程目录与配置基线.md":
        return f"""# PM-{sid}-S01 · 工程目录与配置基线

> 阶段：S01 项目框架搭建 · 门禁：G1 · 依据：`skeleton/02-架构分层与目录规范.md`、`skeleton/20-工程代码规范与依赖基线.md`
> 状态：**参考建议草案（自动生成，待 ARCH 签字）**；真实仓库与实例地址保持 `<待填>`。

## 1. 目录与工程种子
- 工程根：`config/`、`contracts/`、`db/`、`shared/mfg_common/`、`services/`、`app/`、`ci/`、`infra/`、`observability/`、`tests/`、`pm/projects/`
- 共享包：`shared/mfg_common` 横切能力（配置/日志脱敏/追踪/错误/幂等/契约校验/鉴权/审计/仓储）
- 服务粒度：ADR-0009 十二业务域模块化服务组，禁止按 180 系统拆微服务
- 代码仓库 / 分支策略：`<待填>`；提交规范见 `skeleton/templates/CONTRIBUTING.md`

## 2. 四环境与端口基线
| 环境 | 配置文件 | 部署形态 |
|---|---|---|
| dev | `config/dev.yaml` | Compose |
| test | `config/test.yaml` | Compose |
| staging | `config/staging.yaml` | Kubernetes |
| prod | `config/prod.yaml` | Kubernetes |

- 密钥仅 `<..._SECRET_REF>` 引用，仓库零明文凭据；敏感扫描见 `scripts/audit_ledger.py`
- 端口登记（全五位数，`config/port-registry.yaml`）：20000 gateway / 20001 identity / 20002 integration / 20010 本地网站 / 20012 MES 独立实例 / 21001-21012 12 业务域服务组 / 22001-22180 180 子系统一对一 / 30000-30003 可观测性 / 40001-40005 基础设施
- {name}（{sid}）本地实例登记端口：`{PORT_MAP.get(sid, '<待填>')}`（五位数，按总表一对一分配；生产放行端口 `<待填>`）

## 3. CI 最小门禁
- `ci/checks.yaml` G0~G8；`make check`（派生 → 语法 → 测试 → 契约 → 全量构建与巡检）
- CI 平台（GitHub Actions / GitLab CI）：`<待填>`

## 4. 签字
- ARCH：`<待填>` / `<待填>` · DEV：`<待填>` / `<待填>`
"""
    if code == "S01" and filename == "02-技术栈与ADR登记.md":
        return f"""# PM-{sid}-S01 · 技术栈与 ADR 登记

> 阶段：S01 · 门禁：G1 · 状态：**参考建议草案（自动生成，沿用 ADR-0001~0009，偏离须新立 ADR）**。

## 1. 参考技术栈裁决
| 层 | 参考选型 | ADR |
|---|---|---|
| 后端 | Python 3.12 + FastAPI + Pydantic v2 + SQLAlchemy 2 + Alembic | ADR-0002 |
| 前端 | 原生 ES Modules 零构建 | ADR-0002 / 0005 |
| 存储与消息 | PostgreSQL 16 + TimescaleDB + Redis 7 + RabbitMQ 3.13 + MQTT + S3 | ADR-0003 |
| 部署 | Compose（dev/test）+ K8s（staging/prod） | ADR-0004 |
| 身份权限审计 | OIDC/JWT + mTLS + RBAC/ABAC 默认 DENY + append-only 审计 | ADR-0006 |
| API 与集成 | OpenAPI 3.1 + CloudEvents 1.0 + Outbox/Inbox + 幂等/死信/对账 | ADR-0007 |
| 可观测性与 SLO | OTel + Prometheus/Loki/Tempo/Grafana | ADR-0008 |
| 服务粒度 | 12 业务域模块化服务组 | ADR-0009 |
| 规范中立 | 总纲技术中立，参考栈仅作裁决基线 | ADR-0001 |

## 2. {name}（{sid}）专属决策
- Wave 归属：{wave} · 优先级 `{s.get('priority', '')}` · 归口 `{owner}` · 部署形态 `{deploy}`
- 接口机制：`contracts/interfaces/IF-NNNN.yaml`（本系统 {stat['contracts']} 条）；本期启用清单 `<待填>`
- 主数据对象（{len(s.get('data_objects', []))} 个）：{objs}；唯一主责以 `contracts/schemas/O-NN.yaml` 为准
- 商业/既有平台适配（如有）：`<待填>`（按 ADR-0001 登记适配层与契约边界）

## 3. 偏离 ADR 登记
| 编号 | 偏离内容 | 理由 | 审批 |
|---|---|---|---|
| `<待填>` | `<待填>` | `<待填>` | ARCH `<待填>` |

## 4. 签字
- ARCH：`<待填>` / `<待填>` · DEV：`<待填>` / `<待填>`
"""
    if code == "S02" and filename == "02-主数据与DDL清单.md":
        obj_lines = []
        for o in (s.get("data_objects") or [])[:10]:
            own = owner_by_obj.get(o, {})
            own_txt = f"{own['owner']}（{own['owner_name']}）" if own else "<待填核对唯一主责>"
            perm = "读/写（主责）" if own.get("owner") == s["id"] else "只读/接口申请"
            obj_lines.append(f"| {o} | {own_txt} | {perm} | <编码规则待填> |")
        rows = "\n".join(obj_lines) or "| `<待填>` | `<待填>` | `<待填>` | `<待填>` |"
        return f"""# PM-{sid}-S02 · 主数据与 DDL 清单

> 阶段：S02 数据库选型 · 门禁：G2 · 依据：`skeleton/11-数据库与数据字典设计.md`、`db/schema.sql`、`contracts/schemas/`
> 状态：**参考建议草案（自动生成，待 DATA_OWNER / DBA / ARCH 签字）**。

## 1. 主数据对象唯一主责核对
| 数据对象 | 唯一主责系统（owner_system） | 本系统权限 | 编码规则 |
|---|---|---|---|
{rows}

- 唯一主责判定：以 `contracts/schemas/O-NN.yaml` 与 `app/ops/master-data.html` 为准；非主责系统只读或通过接口申请，禁止直写（ADR-0006/0007）
- 字段级校验：`db/schema.sql` 19 张基线表 + Alembic 迁移链 `db/migrations/versions/0001_initial.py`

## 2. DDL 与迁移
- 增量迁移脚本 / 回退脚本：`<待填>`
- 敏感字段分级与加密方案：`<待填>`（对齐 `skeleton/19-安全合规与威胁建模.md`）
- 备份周期 / RPO / RTO：`<待填>`（对齐 `infra/backup-restore/policy.yaml`）

## 3. 签字
- DATA_OWNER：`<待填>` / `<待填>` · DBA：`<待填>` / `<待填>` · ARCH：`<待填>` / `<待填>`
"""
    if code == "S03" and filename == "02-分区容量与SLO.md":
        return f"""# PM-{sid}-S03 · 分区容量与 SLO

> 阶段：S03 服务器选型 · 门禁：G3 · 依据：`infra/network-zones/zones.yaml`、`skeleton/18-可观测性与SLO.md`、`ADR-0004/0008`
> 状态：**参考建议草案（自动生成，待 SRE / SECURITY 签字）**；不填真实 IP、主机名与账号。

## 1. 网络分区与边界
- 所属分区：`<OT / DMZ / IT 待确认>` · 防火墙策略单：`<待填>`
- 边界约束：默认拒绝跨区；白名单按（源区、目标区、协议、端口、服务身份）五元组登记
- 是否访问 PLC / 边缘网关：`<待填>`；若访问，须经 DMZ 单向隔离，禁止生产网直连扫描

## 2. 容量测算输入（企业填写）
| 输入项 | 数值 | 来源 |
|---|---|---|
| 峰值并发 | `<待填>` | `<待填>` |
| 设备 / 采集点数 | `<待填>` | `<待填>` |
| 日单量 / 数据量 | `<待填>` | `<待填>` |
| 峰值系数与冗余系数 | `<待填>` | `<待填>` |

- 本系统登记部署形态：`{deploy}` · 参考周期：`{s.get('weeks', '<待填>')}`

## 3. SLO / 告警 / 容灾
| 优先级 | 可用性 | P95 延迟 | RTO | RPO |
|---|---|---|---|---|
| P0 | 99.9% | 300 ms | 2 h | 15 min |
| P1 | 99.5% | 500 ms | 8 h | 60 min |
| P2 | 99.0% | 800 ms | 24 h | 1440 min |

- 本系统优先级：`{s.get('priority', '')}`；告警规则路径 / 值班责任人：`<待填>`
- 备份与容灾策略：`infra/backup-restore/policy.yaml`（企业参数 `<待填>`）

## 4. 签字
- SRE：`<待填>` / `<待填>` · SECURITY：`<待填>` / `<待填>`
"""
    return ""


def write_protected(path: Path, text: str) -> str:
    """存在且非本生成器产出的文件一概不覆盖，保护人工撰写内容。"""
    if path.exists():
        old = path.read_text(encoding="utf-8")
        if AUTO_MARK not in old:
            return "skip-manual"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return "write"


def main():
    ap = argparse.ArgumentParser(description="生成子系统阶段交付物初稿")
    ap.add_argument("--systems", default="", help="逗号分隔的系统编号；默认执行全部 180 系统 × S00~S10")
    ap.add_argument("--p0", action="store_true", help="仅全部 21 个 P0 系统")
    ap.add_argument("--all", action="store_true", help="全部 180 个系统（默认）")
    ap.add_argument("--stages", default="", help="逗号分隔的阶段编号，默认全部 S00~S10")
    args = ap.parse_args()

    cfg = yaml.safe_load((PM / "index.yaml").read_text(encoding="utf-8"))
    all_stages = cfg["stages"]
    stages = all_stages
    if args.stages:
        want = {x.strip() for x in args.stages.split(",") if x.strip()}
        stages = [x for x in all_stages if x["code"] in want]
    systems = yaml.safe_load((ROOT / "data" / "systems.yaml").read_text(encoding="utf-8"))["systems"]
    ic = yaml.safe_load((ROOT / "skeleton" / "data" / "interface-contracts.yaml").read_text(encoding="utf-8"))
    mdr = yaml.safe_load((ROOT / "skeleton" / "data" / "master-data-registry.yaml").read_text(encoding="utf-8"))
    if_cnt: dict[str, int] = {}
    for e in ic["edges"]:
        if_cnt[e["from"]] = if_cnt.get(e["from"], 0) + 1
        if_cnt.setdefault(e["to"], 0)
    owner_by_obj = {o["name"]: {"owner": o.get("owner"), "owner_name": o.get("owner_name", "")}
                    for o in mdr["objects"]}
    owned_by_sys: dict[str, int] = {}
    for o in mdr["objects"]:
        if o.get("owner"):
            owned_by_sys[o["owner"]] = owned_by_sys.get(o["owner"], 0) + 1
    by_id = {s["id"]: s for s in systems}
    p0 = [s for s in systems if s.get("priority") == "P0"]
    if args.all:
        jobs = [(systems, all_stages)]
    elif args.p0 or args.systems or args.stages:
        if args.stages and not (args.p0 or args.systems):
            jobs = [(p0, stages)]
        else:
            selected = p0 if args.p0 else [by_id[x.strip()] for x in args.systems.split(",") if x.strip() in by_id]
            jobs = [(selected, stages)]
    else:
        jobs = [(systems, all_stages)]

    tpl_cache = {name: (TPL / name).read_text(encoding="utf-8")
                 for pair in TEMPLATE_OUTPUTS.values() for name, _ in pair}
    stats = {"write": 0, "skip-manual": 0}
    for selected, stages in jobs:
        for s in selected:
            sid = s["id"]
            proj_dir = PROJECTS / safe_folder(sid, s["name"])
            for st in stages:
                code, folder = st["code"], st["folder"]
                stat = {"contracts": if_cnt.get(sid, 0), "objects": owned_by_sys.get(sid, 0)}
                pairs = {t[0]: t[1] for t in TEMPLATE_OUTPUTS.get(code, [])}
                for tpl_name, out_name in TEMPLATE_OUTPUTS.get(code, []):
                    tpl = tpl_cache[tpl_name]
                    body = apply_template(tpl, s, st, stat, owner_by_obj)
                    text = (AUTO_MARK + "\n" + body.rstrip() + "\n\n" +
                            AUTO_START + "\n### 参考基线建议（自动派生，待责任角色签字）\n" +
                            "\n".join(baseline_block(s, st, stat)) + "\n" + AUTO_END + "\n")
                    stats[write_protected(proj_dir / folder / out_name, text)] += 1
                covered = set(pairs.values())
                for out_name in st["outputs"]:
                    if out_name in covered:
                        continue
                    body = dedicated_output(code, out_name, s, st, stat, owner_by_obj)
                    if not body:
                        continue
                    text = (AUTO_MARK + "\n" + body.rstrip() + "\n\n" +
                            AUTO_START + "\n### 参考基线建议（自动派生，待责任角色签字）\n" +
                            "\n".join(baseline_block(s, st, stat)) + "\n" + AUTO_END + "\n")
                    stats[write_protected(proj_dir / folder / out_name, text)] += 1
    print(f"build_project_deliverables: {sum(len(x[0]) for x in jobs)} 系统 / "
          f"{sum(len(x[1]) * len(x[0]) for x in jobs)} 系统阶段 → "
          f"新增/重建 {stats['write']} 份、保留人工文件 {stats['skip-manual']} 份")


if __name__ == "__main__":
    main()
