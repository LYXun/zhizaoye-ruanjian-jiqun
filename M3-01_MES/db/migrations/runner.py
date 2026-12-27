"""事务化、幂等、防篡改的 PostgreSQL 迁移执行器。"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from app.config import dsn, load_settings  # noqa: E402

DDL_DIR = ROOT / "db" / "ddl"
MIGRATION_LOCK = 81023079


def discover() -> list[tuple[str, str, str]]:
    files = sorted(DDL_DIR.glob("*.sql"))
    out = []
    for f in files:
        out.append((f.stem, f.name, hashlib.sha256(f.read_bytes()).hexdigest()))
    return out


def connect(settings: dict):
    db = settings["database"]
    return psycopg2.connect(
        host=db["host"], port=int(db["port"]), user=db["user"],
        password=db["password"] or None, dbname=db["name"],
    )


def status(settings: dict) -> dict:
    conn = connect(settings)
    try:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version text PRIMARY KEY, name text NOT NULL,
                    sha256 text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now()
                )
            """)
            cur.execute("SELECT version, name, sha256, applied_at::text FROM schema_migrations")
            applied = {r[0]: {"name": r[1], "sha256": r[2], "applied_at": r[3]} for r in cur.fetchall()}
        conn.commit()
    finally:
        conn.close()
    pending = [v for v, _, _ in discover() if v not in applied]
    return {"applied": applied, "pending": pending, "total": len(discover())}


def upgrade(settings: dict) -> dict:
    files = discover()
    conn = connect(settings)
    applied_now: list[str] = []
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(%s)", (MIGRATION_LOCK,))
            cur.execute("""
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version text PRIMARY KEY, name text NOT NULL,
                    sha256 text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now()
                )
            """)
            cur.execute("SELECT version, sha256 FROM schema_migrations")
            applied = dict(cur.fetchall())
            for version, name, sha in files:
                if version in applied:
                    if applied[version] != sha:
                        raise RuntimeError(f"迁移文件 {name} 已被修改，拒绝继续执行（SHA-256 不匹配）")
                    continue
                sql = (DDL_DIR / name).read_text(encoding="utf-8")
                cur.execute(sql)
                cur.execute(
                    "INSERT INTO schema_migrations(version, name, sha256) VALUES (%s,%s,%s)",
                    (version, name, sha),
                )
                applied_now.append(version)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return {"applied_now": applied_now, "total": len(files)}


def main() -> int:
    import json
    settings = load_settings()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "status":
        print(json.dumps(status(settings), ensure_ascii=False, indent=2))
    elif cmd in ("up", "upgrade"):
        print(json.dumps(upgrade(settings), ensure_ascii=False, indent=2))
    else:
        print("用法: python db/migrations/runner.py [status|up]", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
