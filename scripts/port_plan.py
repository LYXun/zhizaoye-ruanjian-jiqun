# -*- coding: utf-8 -*-
"""五位数端口规划公共模块（单一事实源：skeleton/config/base.yaml → config/base.yaml）。

全集群所有子程序/服务统一使用五位数端口（10000-65535）：
  20000-20012  平台核心（gateway / identity / integration / 本地网站 / MES 独立实例）
  21001-21012  12 业务域模块化服务组（ADR-0009）
  22001-22180  180 个子系统一对一本地实例端口（22181-22999 预留）
  30000-30003  可观测性栈（Loki / Tempo / Prometheus / Grafana）
  40001-40005  基础设施（PostgreSQL / Redis / RabbitMQ / MQTT / 对象存储）
"""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
BASE_CFG = ROOT / "skeleton" / "config" / "base.yaml"
SYSTEMS_YAML = ROOT / "data" / "systems.yaml"

CORE_KEYS = ("gateway", "identity", "integration", "local_site", "mes")
OBS_KEYS = ("loki", "tempo", "prometheus", "grafana")
INFRA_KEYS = ("postgresql", "redis", "rabbitmq", "mqtt", "object_storage")


def load_registry() -> dict:
    cfg = yaml.safe_load(BASE_CFG.read_text(encoding="utf-8")) or {}
    return (cfg.get("local_site") or {}).get("port_registry") or {}


def load_systems() -> list[dict]:
    return (yaml.safe_load(SYSTEMS_YAML.read_text(encoding="utf-8")) or {}).get("systems") or []


def system_port_map(systems: list[dict] | None = None, reg: dict | None = None) -> dict[str, int]:
    """按 data/systems.yaml 的稳定顺序为每个子系统分配唯一五位数端口。"""
    systems = load_systems() if systems is None else systems
    reg = load_registry() if reg is None else reg
    start = int(reg["subsystem_local_from"])
    end = int(reg["subsystem_local_to"])
    if len(systems) > end - start + 1:
        raise ValueError(f"子系统数量 {len(systems)} 超出五位数端口段 {start}-{end}")
    return {s["id"]: start + idx for idx, s in enumerate(systems)}


def assert_five_digit_unique(ports: dict[str, int]) -> None:
    bad = {k: v for k, v in ports.items() if not (isinstance(v, int) and 10000 <= v <= 65535)}
    if bad:
        raise ValueError(f"存在非五位数端口：{bad}")
    dup = {}
    for k, v in ports.items():
        dup.setdefault(v, []).append(k)
    clash = {v: ks for v, ks in dup.items() if len(ks) > 1}
    if clash:
        raise ValueError(f"存在重复端口：{clash}")


def service_ports(reg: dict | None = None) -> dict[str, int]:
    reg = load_registry() if reg is None else reg
    return {k: int(reg[k]) for k in (*CORE_KEYS, *(f"domain_m{i}" for i in range(1, 13)),
                                     *OBS_KEYS, *INFRA_KEYS)}
