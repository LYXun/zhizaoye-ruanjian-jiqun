"""契约校验：IF-NNNN 登记、805 边引用、8 项必备条款、CloudEvents 1.0。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]

REQUIRED_CLOUDEVENT_FIELDS = {"specversion", "id", "source", "type", "time", "data"}


class ContractRegistry:
    def __init__(self, root: Path | None = None):
        base = root or ROOT
        self.ops = yaml.safe_load((base / "skeleton/data/interface-contracts.yaml").read_text(encoding="utf-8"))
        self.openapi = yaml.safe_load((base / "contracts/openapi.yaml").read_text(encoding="utf-8"))
        self.events = yaml.safe_load((base / "skeleton/contracts/events.yaml").read_text(encoding="utf-8"))
        self.system_ids = {s["id"] for s in
                           yaml.safe_load((base / "skeleton/data/project-manifest.yaml").read_text(encoding="utf-8"))["systems"]}
        self.contracts = {e["id"]: e for e in self.ops["edges"]}
        self.event_types = {e["type"] for e in self.events["events"]}
        self.checklist = list(self.ops["contract_checklist"])

    def validate_contract_id(self, contract_id: str, from_system: str | None = None,
                             to_system: str | None = None) -> list[str]:
        errs = []
        c = self.contracts.get(contract_id)
        if not c:
            return [f"未登记的契约编号：{contract_id}"]
        if from_system and c["from"] != from_system:
            errs.append(f"{contract_id} 源系统应为 {c['from']}，实际 {from_system}")
        if to_system and c["to"] != to_system:
            errs.append(f"{contract_id} 目标系统应为 {c['to']}，实际 {to_system}")
        return errs

    def validate_system_ids(self, *ids: str) -> list[str]:
        return [f"未知系统编号：{i}" for i in ids if i not in self.system_ids]

    def validate_checklist(self, checklist: dict) -> list[str]:
        return [f"缺少必备条款：{k}" for k in self.checklist if k not in checklist]

    def validate_cloud_event(self, event: dict) -> list[str]:
        errs = []
        missing = REQUIRED_CLOUDEVENT_FIELDS - set(event or {})
        if missing:
            errs.append("CloudEvents 缺必填字段：" + ",".join(sorted(missing)))
        if event.get("specversion") != "1.0":
            errs.append("specversion 必须为 1.0")
        if event.get("type") and event["type"] not in self.event_types:
            errs.append(f"未登记的事件类型：{event['type']}")
        return errs

    def verify_integrity(self) -> list[str]:
        errs = []
        if len(self.contracts) != 805:
            errs.append(f"契约数量应为 805，实际 {len(self.contracts)}")
        if len(self.system_ids) != 180:
            errs.append(f"系统数量应为 180，实际 {len(self.system_ids)}")
        for cid, c in self.contracts.items():
            errs.extend(self.validate_system_ids(c["from"], c["to"]))
            if len(c.get("contract_checklist", [])) != 8:
                errs.append(f"{cid} 8 项必备条款缺失")
        if len(self.openapi.get("paths", {})) < 14:
            errs.append("openapi.yaml 路径不足 14 条")
        return errs
