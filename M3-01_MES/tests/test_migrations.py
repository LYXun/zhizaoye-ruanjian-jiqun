"""迁移与数据库模式单元测试。"""
from __future__ import annotations

import unittest

from db.migrations.runner import discover, status
from tests.base import build_test_settings, setup_test_database


class TestMigrations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.settings = build_test_settings()
        setup_test_database(cls.settings)

    def test_all_migrations_applied(self):
        st = status(self.settings)
        self.assertEqual(st["pending"], [])
        self.assertEqual(st["total"], len(discover()))
        self.assertGreaterEqual(len(st["applied"]), 8)

    def test_schema_objects(self):
        import psycopg2
        conn = psycopg2.connect(**self._pg_kwargs())
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT count(*) FILTER (WHERE table_type='BASE TABLE') AS tables,
                           count(*) FILTER (WHERE table_type='VIEW') AS views
                    FROM information_schema.tables WHERE table_schema='public'
                """)
                tables, views = cur.fetchone()
        finally:
            conn.close()
        self.assertGreaterEqual(tables, 50)
        self.assertGreaterEqual(views, 5)

    def _pg_kwargs(self):
        d = self.settings["database"]
        return {"host": d["host"], "port": int(d["port"]), "user": d["user"],
                "password": d["password"] or None, "dbname": d["name"]}


if __name__ == "__main__":
    unittest.main()
