#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""集群工程骨架测试入口（unittest，pytest 亦可直接收集）。"""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))


def _subsystem_suites() -> unittest.TestSuite:
    """加载 subsystems/<ID>/tests/test_*.py（模板子系统及后续批量建设子系统共用）。"""
    extra = unittest.TestSuite()
    for path in sorted((ROOT / "subsystems").glob("*/tests/test_*.py")):
        name = "tpl_" + path.parent.parent.name.replace("-", "_") + "_" + path.stem
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        extra.addTests(unittest.defaultTestLoader.loadTestsFromModule(mod))
    return extra


def main() -> int:
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern="test_*.py", top_level_dir=str(ROOT))
    suite.addTests(_subsystem_suites())
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
