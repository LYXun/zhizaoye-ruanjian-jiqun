"""项目内 PostgreSQL 实例初始化与启动（全部数据落在 M3-01_MES/.runtime 内）。

用法：python scripts/init_db.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import psycopg2  # noqa: E402

from app.config import load_settings, resolve_path  # noqa: E402


def can_connect(host: str, port: int, user: str, password: str, dbname: str = "postgres") -> bool:
    try:
        conn = psycopg2.connect(
            host=host, port=port, user=user, password=password or None,
            dbname=dbname, connect_timeout=2,
        )
        conn.close()
        return True
    except Exception:
        return False


def ensure_server(settings: dict) -> dict:
    db = settings["database"]
    host, port, user, password = db["host"], int(db["port"]), db["user"], db["password"]
    pg_bin = Path(db["pg_bin"])
    pgdata = resolve_path(db["pgdata"])
    logfile = ROOT / ".runtime" / "postgres.log"

    if can_connect(host, port, user, password):
        return {"server": "ALREADY_RUNNING", "port": port, "pgdata": str(pgdata)}

    if not (pg_bin / "pg_ctl.exe").exists():
        raise RuntimeError(f"未找到 pg_ctl: {pg_bin}")

    if not (pgdata / "PG_VERSION").exists():
        pgdata.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [str(pg_bin / "initdb.exe"), "-D", str(pgdata), "-U", user,
             "--auth=trust", "-E", "UTF8", "--no-locale"],
            check=True, capture_output=True, text=True,
        )

    logfile.parent.mkdir(parents=True, exist_ok=True)
    flags = 0
    if sys.platform == "win32":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    subprocess.Popen(
        [str(pg_bin / "pg_ctl.exe"), "-D", str(pgdata), "-l", str(logfile),
         "-o", f"-p {port} -h {host} -c timezone=Asia/Shanghai", "-w", "start"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL, close_fds=True, creationflags=flags,
    )

    for _ in range(60):
        if can_connect(host, port, user, password):
            return {"server": "STARTED", "port": port, "pgdata": str(pgdata)}
        time.sleep(0.5)
    raise RuntimeError(f"PostgreSQL 启动超时，查看日志 {logfile}")


def ensure_database(settings: dict) -> dict:
    db = settings["database"]
    host, port, user, password = db["host"], int(db["port"]), db["user"], db["password"]
    name = db["name"]
    conn = psycopg2.connect(host=host, port=port, user=user, password=password or None,
                            dbname="postgres", connect_timeout=5)
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname=%s", (name,))
            exists = cur.fetchone() is not None
            if not exists:
                cur.execute(f'CREATE DATABASE "{name}"')
    finally:
        conn.close()
    return {"database": name, "created": not exists}


def main() -> int:
    settings = load_settings()
    out = ensure_server(settings)
    out.update(ensure_database(settings))
    conn = psycopg2.connect(
        host=settings["database"]["host"], port=settings["database"]["port"],
        user=settings["database"]["user"], password=settings["database"]["password"] or None,
        dbname=settings["database"]["name"],
    )
    with conn.cursor() as cur:
        cur.execute("SELECT current_database(), current_setting('server_version'), current_setting('timezone')")
        out["verify"] = cur.fetchone()
    conn.close()
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
