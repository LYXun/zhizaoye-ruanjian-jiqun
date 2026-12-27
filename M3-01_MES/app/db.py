"""PostgreSQL 连接池与事务边界：写操作同事务提交业务 + 幂等 + 审计。"""
from __future__ import annotations

from contextlib import contextmanager
from decimal import Decimal
from typing import Any, Iterator

import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2.pool import ThreadedConnectionPool

from app.errors import MesError


def to_jsonable(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {k: to_jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_jsonable(v) for v in value]
    return value


def row_dict(row: Any) -> dict[str, Any]:
    return to_jsonable(dict(row)) if row is not None else {}


def rows_dict(rows: list[Any]) -> list[dict[str, Any]]:
    return [row_dict(r) for r in rows]


class Database:
    def __init__(self, settings: dict[str, Any]):
        db = settings["database"]
        self.settings = settings
        self.pool = ThreadedConnectionPool(
            int(db["minconn"]), int(db["maxconn"]),
            host=db["host"], port=int(db["port"]), user=db["user"],
            password=db["password"] or None, dbname=db["name"],
            cursor_factory=RealDictCursor,
        )

    def _configure(self, cur) -> None:
        db = self.settings["database"]
        cur.execute("SET LOCAL statement_timeout = %s", (int(db["statement_timeout_ms"]),))
        cur.execute("SET LOCAL lock_timeout = %s", (int(db["lock_timeout_ms"]),))

    @contextmanager
    def transaction(self, *, for_update: str = "") -> Iterator[tuple[Any, Any]]:
        conn = self.pool.getconn()
        try:
            conn.autocommit = False
            with conn.cursor() as cur:
                self._configure(cur)
                if for_update:
                    cur.execute(f"SELECT pg_advisory_xact_lock(hashtext(%s))", (for_update,))
                yield conn, cur
            conn.commit()
        except MesError:
            conn.rollback()
            raise
        except psycopg2.Error as exc:
            conn.rollback()
            raise MesError("DB_ERROR", {"pgcode": exc.pgcode, "message": str(exc).strip()}) from exc
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.autocommit = True
            self.pool.putconn(conn)

    @contextmanager
    def read(self) -> Iterator[tuple[Any, Any]]:
        conn = self.pool.getconn()
        try:
            conn.autocommit = True
            with conn.cursor() as cur:
                self._configure(cur)
                yield conn, cur
        except psycopg2.Error as exc:
            raise MesError("DB_ERROR", {"pgcode": exc.pgcode, "message": str(exc).strip()}) from exc
        finally:
            self.pool.putconn(conn)

    def close(self) -> None:
        self.pool.closeall()
