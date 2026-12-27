# -*- coding: utf-8 -*-
"""五位数端口分配总表派生：skeleton/config/base.yaml + data/systems.yaml
  → config/port-registry.yaml（机读）、docs/五位数端口分配总表.md、app/ports-data.js（前台）

全部 180 个子系统一对一分配唯一五位数端口（22001..22180），核心/域/观测/基础设施均五位数。
用法：python scripts/build_port_registry.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from port_plan import (CORE_KEYS, INFRA_KEYS, OBS_KEYS, ROOT, assert_five_digit_unique,
                       load_registry, load_systems, service_ports, system_port_map)

HEAD_YAML = "# 自动生成 · 由 scripts/build_port_registry.py 从 skeleton/config/base.yaml 与 data/systems.yaml 派生，请勿手改\n"
HEAD_MD = "> 自动生成 · 由 scripts/build_port_registry.py 派生，请勿手改\n\n"
NAMES = {
    "gateway": ("API 网关", "统一入口 / 鉴权 / 限流", "services/gateway/app.py"),
    "identity": ("身份与审计", "OIDC/JWT、RBAC/ABAC、append-only 审计", "services/identity/app.py"),
    "integration": ("集成底座", "IF 契约 / Outbox / CloudEvents", "services/integration/app.py"),
    "local_site": ("本地网站控制面", "18 页看板 + 16 个同源 API", "scripts/serve_site.py"),
    "mes": ("MES 样板独立实例", "T-102 工单状态机 / 报工幂等 / 批次追溯", "services/mes/app.py"),
    "loki": ("Loki", "日志聚合", "observability/"),
    "tempo": ("Tempo", "链路追踪", "observability/"),
    "prometheus": ("Prometheus", "指标采集", "observability/"),
    "grafana": ("Grafana", "仪表盘", "observability/"),
    "postgresql": ("PostgreSQL 16", "OLTP 主库", "infra/"),
    "redis": ("Redis 7", "幂等与缓存", "infra/"),
    "rabbitmq": ("RabbitMQ 3.13", "事件总线", "infra/"),
    "mqtt": ("MQTT Broker", "OT 设备接入", "infra/"),
    "object_storage": ("S3 对象存储", "归档与附件", "infra/"),
}


def folder_of(s: dict) -> str:
    return f"pm/projects/{s['id']}-{s['name']}"


def build() -> dict:
    reg = load_registry()
    systems = load_systems()
    sys_ports = system_port_map(systems, reg)
    svc_ports = service_ports(reg)
    all_ports = {**svc_ports, **sys_ports}
    assert_five_digit_unique(all_ports)

    core = [{"key": k, "name": NAMES[k][0], "port": svc_ports[k],
             "purpose": NAMES[k][1], "path": NAMES[k][2]} for k in CORE_KEYS]
    domains = [{"key": f"domain_m{i}", "code": f"M{i}", "port": svc_ports[f"domain_m{i}"],
                "api": f"/api/domain_m{i}", "path": f"services/domains/m{i}/app.py"} for i in range(1, 13)]
    subsystems = []
    for s in systems:
        sid = s["id"]
        port = sys_ports[sid]
        cat = s["category"]
        d_idx = int(cat.split("-")[1]) if "-" in cat else int(cat[1:])
        subsystems.append({
            "id": sid, "name": s["name"], "abbr": s.get("abbr", ""),
            "category": cat, "category_name": s.get("category_name", ""),
            "priority": s.get("priority", ""), "phase": (s.get("project") or {}).get("phase", ""),
            "status": (s.get("project") or {}).get("status", ""),
            "port": port, "domain": f"domain_m{d_idx}", "api": f"/api/domain_m{d_idx}",
            "folder": folder_of(s), "archive": f"systems/{sid}/README.md",
        })
    observability = [{"key": k, "name": NAMES[k][0], "port": svc_ports[k], "purpose": NAMES[k][1]} for k in OBS_KEYS]
    infra = [{"key": k, "name": NAMES[k][0], "port": svc_ports[k], "purpose": NAMES[k][1]} for k in INFRA_KEYS]

    doc = {
        "meta": {
            "version": "2.1.0",
            "policy": "全集群所有子程序/服务统一五位数端口（10000-65535），禁止四位数",
            "source": "skeleton/config/base.yaml → config/base.yaml 的 local_site.port_registry",
            "allocation": "180 子系统按 data/systems.yaml 稳定顺序一对一分配 22001..22180",
            "total_services": len(svc_ports),
            "total_subsystems": len(subsystems),
            "total_ports": len(all_ports),
            "all_five_digit_unique": True,
        },
        "ranges": {
            "platform_core": [20000, 20012], "domain_services": [21001, 21012],
            "subsystems": [reg["subsystem_local_from"], reg["subsystem_local_to"]],
            "subsystem_reserved": [reg["subsystem_reserved_from"], reg["subsystem_reserved_to"]],
            "observability": [30000, 30003], "infrastructure": [40001, 40005],
        },
        "core": core, "domains": domains, "subsystems": subsystems,
        "observability": observability, "infrastructure": infra,
    }

    (ROOT / "config").mkdir(exist_ok=True)
    (ROOT / "config" / "port-registry.yaml").write_text(
        HEAD_YAML + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8", newline="\n")

    # 前台机读数据（离线可直接打开）
    js = "window.MFG_PORTS = " + json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (ROOT / "app" / "ports-data.js").write_text(js, encoding="utf-8", newline="\n")

    # 人类可读总表
    lines = [HEAD_MD, "# 五位数端口分配总表（全集群子程序 / 180 子系统）", "",
             f"> 单一事实源：`skeleton/config/base.yaml` → `config/base.yaml`；机读全表：`config/port-registry.yaml`；前台看板：`app/blueprint.html#view=ports`。",
             "", "## 分配原则", "",
             "- 全集群所有子程序、服务、可观测性与基础设施端口**统一五位数（10000–65535）**，不再出现四位数端口。",
             "- `22001–22180` 按 `data/systems.yaml` 稳定顺序一对一分配给 180 个子系统，`22181–22999` 为新增子系统预留。",
             "- 端口与子系统编号、项目文件夹、域 API 三者绑定，重建不漂移；`--port` / `MFG_SITE_PORT` 仅限本机临时覆盖。",
             "", "| 端口段 | 用途 | 数量 |", "|---|---|---|",
             "| 20000–20012 | 平台核心：网关 / 身份 / 集成 / 本地网站 / MES 独立实例 | 5 |",
             "| 21001–21012 | 12 业务域模块化服务组（ADR-0009） | 12 |",
             "| 22001–22180 | 180 子系统一对一本地实例端口 | 180 |",
             "| 22181–22999 | 子系统扩容预留 | 819 |",
             "| 30000–30003 | 可观测性栈（Loki / Tempo / Prometheus / Grafana） | 4 |",
             "| 40001–40005 | 基础设施（PostgreSQL / Redis / RabbitMQ / MQTT / S3） | 5 |",
             "", "## 平台核心（5）", "", "| 端口 | 名称 | 用途 | 路径 |", "|---|---|---|---|"]
    for x in core:
        lines.append(f"| `{x['port']}` | {x['name']} | {x['purpose']} | `{x['path']}` |")
    lines += ["", "## 12 业务域模块化服务组（12）", "", "| 端口 | 业务域 | 同源 API | 路径 |", "|---|---|---|---|"]
    for x in domains:
        lines.append(f"| `{x['port']}` | {x['code']} | `{x['api']}/v1/meta` | `{x['path']}` |")
    lines += ["", "## 180 子系统端口分配", "",
              "| 端口 | 编号 | 子系统 | 缩写 | 优先级 | 业务域 | 项目文件夹 |", "|---|---|---|---|---|---|---|"]
    for x in subsystems:
        lines.append(f"| `{x['port']}` | {x['id']} | {x['name']} | {x['abbr']} | {x['priority']} | "
                     f"{x['category_name']} | `{x['folder']}/` |")
    lines += ["", "## 可观测性与基础设施（9）", "", "| 端口 | 名称 | 用途 |", "|---|---|---|"]
    for x in observability + infra:
        lines.append(f"| `{x['port']}` | {x['name']} | {x['purpose']} |")
    lines.append("")
    (ROOT / "docs" / "五位数端口分配总表.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"build_port_registry: {len(svc_ports)} 服务 + {len(subsystems)} 子系统 = {len(all_ports)} 个唯一五位数端口")
    return doc


if __name__ == "__main__":
    build()
