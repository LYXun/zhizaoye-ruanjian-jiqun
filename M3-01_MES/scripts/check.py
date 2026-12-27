"""商业交付门禁自检：语法、配置、导入、迁移、审计链、OpenAPI 与验收结果。"""
from __future__ import annotations

import json
import py_compile
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

ERRORS: list[str] = []
PASSES: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if cond:
        PASSES.append(name)
        print(f"[PASS] {name}" + (f" · {detail}" if detail else ""))
    else:
        ERRORS.append(f"{name}: {detail}")
        print(f"[ERROR] {name} · {detail}")


def main() -> int:
    py_files = sorted(ROOT.rglob("*.py"))
    py_files = [p for p in py_files if ".runtime" not in p.parts]
    bad = []
    for p in py_files:
        try:
            py_compile.compile(str(p), doraise=True)
        except Exception as exc:  # noqa: BLE001
            bad.append(f"{p.name}: {exc}")
    check("Python 语法编译", not bad, f"{len(py_files)} 文件 · 异常={bad}")

    yamls = sorted(list((ROOT / "config").glob("*.yaml")) + list((ROOT / "db" / "seeds").glob("*.yaml")))
    bad_yaml = []
    for p in yamls:
        try:
            yaml.safe_load(p.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            bad_yaml.append(f"{p.name}: {exc}")
    check("YAML 配置解析", not bad_yaml, f"{len(yamls)} 文件")

    from app.config import load_settings
    from app.db import Database
    from app.audit import verify_chain
    from app.main import create_app
    from db.migrations.runner import status

    settings = load_settings()
    app = create_app(settings)
    spec = app.openapi()
    operations = sum(len(v) for v in spec["paths"].values())
    check("OpenAPI 路由注册", operations >= 45, f"{len(spec['paths'])} 路径 / {operations} 操作")

    st = status(settings)
    check("数据库迁移版本", st["pending"] == [] and len(st["applied"]) >= 8,
          f"已应用={len(st['applied'])} 待应用={st['pending']}")

    db = Database(settings)
    try:
        with db.read() as (conn, _):
            chain = verify_chain(conn)
        check("ALCOA+ 审计哈希链", chain["intact"], f"{chain['entries']} 条")
    finally:
        db.close()

    report = ROOT / "docs" / "验收结果.json"
    if report.exists():
        data = json.loads(report.read_text(encoding="utf-8"))
        check("HTTP 端到端验收报告", data["failed"] == 0,
              f"{data['passed']}/{data['total']} PASS")
    else:
        check("HTTP 端到端验收报告", False, "缺少 docs/验收结果.json")

    print(f"\nGATE: ERROR {len(ERRORS)} / PASS {len(PASSES)}")
    return 0 if not ERRORS else 1


if __name__ == "__main__":
    raise SystemExit(main())
