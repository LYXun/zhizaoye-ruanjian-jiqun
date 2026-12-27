"""配置加载与安全校验：base.yaml + <env>.yaml 深度合并，敏感项仅允许占位引用。"""
from __future__ import annotations

import copy
import re
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
SECRET_REF = re.compile(r"^<[A-Z0-9_]+(_SECRET_REF|_URL|_HOST)?>$")
SENSITIVE_KEY = re.compile(r"(password|passwd|secret|token|api[_-]?key|private[_-]?key)", re.I)
IPV4 = re.compile(r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3})\b")


def deep_merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def scan_sensitive(obj: Any, path: str = "") -> list[str]:
    """返回疑似敏感值路径；仅占位引用 <...> 视为合规。"""
    hits: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}.{k}" if path else str(k)
            if SENSITIVE_KEY.search(str(k)) and isinstance(v, str) and v and not SECRET_REF.fullmatch(v):
                hits.append(p)
            hits.extend(scan_sensitive(v, p))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hits.extend(scan_sensitive(v, f"{path}[{i}]"))
    elif isinstance(obj, str):
        if IPV4.search(obj):
            hits.append(path or "<str>")
    return hits


def load_config(env: str = "dev", root: Path | None = None) -> dict:
    if env not in {"dev", "test", "staging", "prod"}:
        raise ValueError(f"非法环境：{env}")
    base_dir = root or ROOT / "config"
    base = yaml.safe_load((base_dir / "base.yaml").read_text(encoding="utf-8"))
    overlay = yaml.safe_load((base_dir / f"{env}.yaml").read_text(encoding="utf-8"))
    cfg = deep_merge(base, overlay)
    for section in ("runtime", "http", "integration", "storage", "security", "observability"):
        if section not in cfg:
            raise ValueError(f"配置缺段：{section}")
    bad = scan_sensitive(cfg)
    if bad:
        raise ValueError(f"配置含疑似真实敏感值（必须改为密钥服务引用名）：{bad}")
    return cfg


__all__ = ["load_config", "deep_merge", "scan_sensitive", "ROOT"]
