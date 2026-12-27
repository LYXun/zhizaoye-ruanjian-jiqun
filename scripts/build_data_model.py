# -*- coding: utf-8 -*-
"""v2.0 12 业务域数据模型派生器（单一事实源 db/data_model.yaml）。

派生产物：
  db/schema_domains.sql                    39 张域业务表 DDL
  skeleton/db/schema.sql                   核心 19 表 + 域 39 表全量 DDL
  db/migrations/versions/0002_domain_tables.py  Alembic 增量迁移
  docs/数据模型与表结构清单.md              机读同源文档
  app/v2-data.js                           站点 v2.0 控制台离线快照

原则：改源不改生成物；所有生成物均带统一注释头，禁止手改。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
MODEL = ROOT / "db" / "data_model.yaml"
HEAD_SQL = "-- 自动生成 · 由 scripts/build_data_model.py 从 db/data_model.yaml 派生，请勿手改\n"
HEAD_PY = "# 自动生成 · 由 scripts/build_data_model.py 从 db/data_model.yaml 派生，请勿手改\n"


def dump(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def sql_type(col: dict) -> str:
    return col["type"] + ("" if col.get("null", True) else " NOT NULL")


def build_ddl(model: dict) -> tuple[str, list[dict]]:
    common = model["meta"]["common_columns"]
    lines = [HEAD_SQL, "-- 12 业务域核心业务表（ADR-0003 / ADR-0009）；统一审计列与工厂内业务键唯一\n", ""]
    catalog: list[dict] = []
    for schema, dom in model["domains"].items():
        lines.append(f"-- ============================================================")
        lines.append(f"-- {dom['code']} {dom['name']}（域端口 {dom['port']}；主责 {dom.get('owner_role', '<待填>')}）")
        lines.append(f"-- ============================================================")
        for t in dom["tables"]:
            name, key, cols = t["name"], t["key"], t["columns"]
            lines.append(f"CREATE TABLE IF NOT EXISTS {schema}.{name} (")
            body = [f"  {c['name']:<18} {sql_type(c)}" for c in common]
            for cname, cdef in cols.items():
                body.append(f"  {cname:<18} {sql_type(cdef)}")
            body.append(f"  UNIQUE (plant_code, {key})")
            lines.append(",\n".join(body))
            lines.append(");")
            lines.append(f"COMMENT ON TABLE {schema}.{name} IS '{t['comment']}';")
            for idx in t.get("idx", []):
                lines.append(f"CREATE INDEX IF NOT EXISTS idx_{schema}_{name}_{idx} "
                             f"ON {schema}.{name} ({idx});")
            lines.append("")
            catalog.append({
                "schema": schema, "code": dom["code"], "domain": dom["name"],
                "port": dom["port"], "table": f"{schema}.{name}", "key": key,
                "comment": t["comment"], "columns": [
                    {"name": cname, "type": cdef["type"], "nullable": cdef.get("null", True), "note": cdef.get("note", "")}
                    for cname, cdef in cols.items()
                ],
                "common_columns": [c["name"] for c in common],
                "indexes": t.get("idx", []),
                "states": t.get("states", []),
                "transitions": t.get("transitions", {}),
            })
    return "\n".join(lines).rstrip() + "\n", catalog


def build_migration(model: dict, catalog: list[dict]) -> str:
    tables = [c["table"] for c in reversed(catalog)]
    drop_lines = "\n".join(f'    op.execute("DROP TABLE IF EXISTS {t} CASCADE")' for t in tables)
    return f'''{HEAD_PY}"""0002 12 业务域核心业务表（与 db/schema_domains.sql 同源）。

Revision ID: 0002_domain_tables
Revises: 0001_initial
Create Date: 2026-12-27
"""
from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0002_domain_tables"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

ROOT = Path(__file__).resolve().parents[3]


def upgrade():
    sql = (ROOT / "db" / "schema_domains.sql").read_text(encoding="utf-8")
    for stmt in sql.split(";"):
        s = stmt.strip()
        if s and not s.startswith("--"):
            op.execute(s)


def downgrade():
{drop_lines}
'''


def build_docs(model: dict, catalog: list[dict]) -> str:
    lines = [
        "# 12 业务域数据模型与表结构清单（v2.0）",
        "",
        "> 自动生成 · 由 `scripts/build_data_model.py` 从 `db/data_model.yaml` 派生，请勿手改。",
        f"> 单一事实源：`db/data_model.yaml`；核心 19 表见 `db/schema_core.sql`，域 {len(catalog)} 表见 `db/schema_domains.sql`，全量 DDL 见 `db/schema.sql`。",
        "",
        f"- 模型版本：`{model['meta']['version']}` · 标准：{model['meta']['standard']}",
        f"- 业务域：{len(model['domains'])} 个 · 域业务表：{len(catalog)} 张 · 核心基线表：19 张 · 合计：{len(catalog) + 19} 张",
        "",
        "- 每张业务表统一附带列：" + "、".join(c["name"] for c in model["meta"]["common_columns"]),
        "- 跨域写入约束（ADR-0009）：域服务仅读写本 schema，跨域数据经 IF 契约与 Outbox/Inbox 交换。",
        "",
        "## 域总览",
        "",
        "| 域 | 名称 | 本地端口 | 表数 | 覆盖系统数（数据台账派生） |",
        "|---|---|---:|---:|---:|",
    ]
    systems = yaml.safe_load((ROOT / "data" / "systems.yaml").read_text(encoding="utf-8"))["systems"]
    by_cat = {s["category"]: 0 for s in systems}
    for s in systems:
        by_cat[s["category"]] += 1
    for schema, dom in model["domains"].items():
        lines.append(f"| {dom['code']} | {dom['name']} | {dom['port']} | {len(dom['tables'])} | {by_cat.get(dom['code'], 0)} |")
    lines += ["", "## 表结构明细", ""]
    for schema, dom in model["domains"].items():
        lines += [f"### {dom['code']} · {dom['name']}", "",
                  f"主责角色：{dom.get('owner_role', '<待填>')} · 域端口：`{dom['port']}`", ""]
        for t in dom["tables"]:
            lines += [f"#### `{schema}.{t['name']}` — {t['comment']}", "",
                      f"- 业务键：`{t['key']}`（约束 `UNIQUE (plant_code, {t['key']})`）",
                      f"- 索引：{', '.join('`' + i + '`' for i in t.get('idx', [])) or '无附加索引'}",
                      f"- 状态机：{' → '.join(t.get('states', [])) or '无'}", ""]
            lines += ["| 字段 | 类型 | 必填 | 说明 |", "|---|---|---|---|"]
            for cname, cdef in t["columns"].items():
                lines.append(f"| `{cname}` | `{cdef['type']}` | {'是' if not cdef.get('null', True) else '否'} | {cdef.get('note', '')} |")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build_v2_js(model: dict, catalog: list[dict]) -> str:
    systems = yaml.safe_load((ROOT / "data" / "systems.yaml").read_text(encoding="utf-8"))["systems"]
    cfg = yaml.safe_load((ROOT / "skeleton" / "config" / "base.yaml").read_text(encoding="utf-8"))
    domains = []
    for schema, dom in model["domains"].items():
        dom_systems = [s for s in systems if s.get("category") == dom["code"]]
        tables = [c for c in catalog if c["schema"] == schema]
        domains.append({
            "schema": schema, "code": dom["code"], "name": dom["name"],
            "port": dom["port"], "owner_role": dom.get("owner_role", "<待填>"),
            "api": f"/api/domain-{schema}",
            "system_count": len(dom_systems),
            "p0": [s["id"] for s in dom_systems if s.get("priority") == "P0"],
            "systems": [{"id": s["id"], "name": s["name"], "priority": s.get("priority"), "abbr": s.get("abbr")} for s in dom_systems],
            "tables": tables,
        })
    payload = {
        "version": model["meta"]["version"],
        "port_registry": cfg["local_site"]["port_registry"],
        "core_table_count": 19,
        "domain_table_count": len(catalog),
        "total_table_count": len(catalog) + 19,
        "system_count": len(systems),
        "p0_count": sum(1 for s in systems if s.get("priority") == "P0"),
        "domains": domains,
    }
    return ("/* 自动生成 · 由 scripts/build_data_model.py 从 db/data_model.yaml 派生，请勿手改 */\n"
            "window.MFG_V2 = " + json.dumps(payload, ensure_ascii=False, indent=2) + ";\n")


def validate(model: dict):
    assert len(model["domains"]) == 12, "必须覆盖 M1~M12 十二个业务域"
    ports, names, cols = set(), set(), {c["name"] for c in model["meta"]["common_columns"]}
    for schema, dom in model["domains"].items():
        assert dom["port"] not in ports, f"端口冲突 {dom['port']}"
        ports.add(dom["port"])
        assert dom["code"].lower() == schema
        for t in dom["tables"]:
            key = f"{schema}.{t['name']}"
            assert key not in names, f"表重复 {key}"
            names.add(key)
            assert t["key"] in t["columns"], f"{key} 业务键 {t['key']} 未定义"
            for cname in t["columns"]:
                assert cname not in cols, f"{key} 业务列 {cname} 与审计列冲突"
            for st, targets in t.get("transitions", {}).items():
                assert st in t["states"], f"{key} 状态 {st} 未声明"
                for tg in targets:
                    assert tg in t["states"], f"{key} 目标状态 {tg} 未声明"


def main():
    model = yaml.safe_load(MODEL.read_text(encoding="utf-8"))
    validate(model)
    domain_ddl, catalog = build_ddl(model)
    core = (ROOT / model["meta"]["core_sql"]).read_text(encoding="utf-8")
    full = (HEAD_SQL + "-- 制造业软件集群 v2.0 全量 DDL：核心 19 表 + 12 域 " +
            str(len(catalog)) + " 表（PostgreSQL 16 + TimescaleDB）\n\n" +
            core[core.find("CREATE EXTENSION"):].rstrip() + "\n\n" + domain_ddl)
    dump(ROOT / "db" / "schema_domains.sql", domain_ddl)
    dump(ROOT / "skeleton" / "db" / "schema.sql", full)
    dump(ROOT / "db" / "schema.sql", full)
    dump(ROOT / "db" / "migrations" / "versions" / "0002_domain_tables.py", build_migration(model, catalog))
    dump(ROOT / "docs" / "数据模型与表结构清单.md", build_docs(model, catalog))
    dump(ROOT / "app" / "v2-data.js", build_v2_js(model, catalog))
    print(f"build_data_model: 12 域 / {len(catalog)} 张域表 / 全量 {len(catalog)+19} 表；"
          f"schema.sql {len(full.splitlines())} 行，v2-data.js {(ROOT/'app'/'v2-data.js').stat().st_size//1024} KB")


if __name__ == "__main__":
    sys.exit(main())
