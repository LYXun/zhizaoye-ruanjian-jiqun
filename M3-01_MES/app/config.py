"""配置加载：单一事实源 config/*.yaml + M3MES_* 环境变量覆盖。"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"

_ENV_MAP: dict[str, tuple[str, ...]] = {
    "M3MES_ENV": ("env",),
    "M3MES_API_HOST": ("api", "host"),
    "M3MES_API_PORT": ("api", "port"),
    "M3MES_DB_HOST": ("database", "host"),
    "M3MES_DB_PORT": ("database", "port"),
    "M3MES_DB_USER": ("database", "user"),
    "M3MES_DB_PASSWORD": ("database", "password"),
    "M3MES_DB_NAME": ("database", "name"),
    "M3MES_JWT_SECRET": ("security", "jwt_secret"),
    "M3MES_CONTRACT_ID": ("security", "contract_id"),
    "M3MES_LOG_LEVEL": ("observability", "log_level"),
}


def load_yaml(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_settings() -> dict[str, Any]:
    s = load_yaml(CONFIG_DIR / "settings.yaml")
    for env_name, keys in _ENV_MAP.items():
        if env_name not in os.environ:
            continue
        raw = os.environ[env_name]
        node = s
        for key in keys[:-1]:
            node = node[key]
        key = keys[-1]
        node[key] = int(raw) if isinstance(node[key], int) else raw
    return s


def load_errors() -> dict[str, dict[str, Any]]:
    return {item["code"]: item for item in load_yaml(CONFIG_DIR / "errors.yaml")}


def dsn(settings: dict[str, Any], dbname: str | None = None, *, admin: bool = False) -> str:
    db = settings["database"]
    user = db["user"]
    password = db["password"]
    host = db["host"]
    port = db["port"]
    name = dbname or db["name"]
    auth = f"{user}:{password}@" if password else f"{user}@"
    return f"postgresql://{auth}{host}:{port}/{name}"


def resolve_path(p: str | Path) -> Path:
    path = Path(p)
    return path if path.is_absolute() else ROOT / path
