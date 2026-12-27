"""项目内 PostgreSQL 常驻守护：检测宕机自动拉起，日志写入 .runtime/postgres.log。"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.init_db import can_connect, ensure_database, ensure_server  # noqa: E402
from app.config import load_settings  # noqa: E402


def main() -> int:
    settings = load_settings()
    db = settings["database"]
    host, port, user, password = db["host"], int(db["port"]), db["user"], db["password"]
    print(f"[pg-supervisor] start host={host} port={port} db={db['name']}", flush=True)
    while True:
        try:
            if not can_connect(host, port, user, password):
                info = ensure_server(settings)
                ensure_database(settings)
                print(f"[pg-supervisor] recovered {info}", flush=True)
            time.sleep(3)
        except KeyboardInterrupt:
            print("[pg-supervisor] stopped", flush=True)
            return 0
        except Exception as exc:  # noqa: BLE001
            print(f"[pg-supervisor] error: {exc}", flush=True)
            time.sleep(3)


if __name__ == "__main__":
    raise SystemExit(main())
