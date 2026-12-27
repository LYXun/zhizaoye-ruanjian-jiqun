"""测试基座：独立测试库 m3_01_mes_test，执行迁移与种子，绝不污染演示库。"""
from __future__ import annotations

import sys
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_settings  # noqa: E402
from app.db import Database  # noqa: E402

TEST_DB = "m3_01_mes_test"


def build_test_settings() -> dict:
    settings = load_settings()
    settings["env"] = "test"
    settings["database"]["name"] = TEST_DB
    return settings


def setup_test_database(settings: dict) -> None:
    db = settings["database"]
    conn = psycopg2.connect(host=db["host"], port=int(db["port"]),
                            user=db["user"], password=db["password"] or None,
                            dbname="postgres")
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname=%s", (TEST_DB,))
            if cur.fetchone() is None:
                cur.execute(f'CREATE DATABASE "{TEST_DB}"')
    finally:
        conn.close()

    from db.migrations.runner import upgrade
    from db.seed_loader import load
    upgrade(settings)
    load(settings)


def make_db(settings: dict) -> Database:
    return Database(settings)
