# -*- coding: utf-8 -*-
"""M3-01 模板子系统 · 独立五位数端口启动器（默认 22079）。

用法：
  python subsystems/M3-01/deploy/start.py              # 127.0.0.1:22079
  python subsystems/M3-01/deploy/start.py --show       # 仅打印模板元数据，不启动
  python subsystems/M3-01/deploy/start.py --port 22079 --host 127.0.0.1

端口单一事实源：subsystems/M3-01/template.yaml → config/port-registry.yaml（22079）
安全边界：默认仅绑定 127.0.0.1，仅 dev/test 环境开放 DEV 占位令牌。
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
TPL_DIR = HERE.parent
ROOT = TPL_DIR.parent.parent


def load_app():
    p = TPL_DIR / "app" / "main.py"
    spec = importlib.util.spec_from_file_location("m3_01_template_app", p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod.app


def main():
    tpl = yaml.safe_load((TPL_DIR / "template.yaml").read_text(encoding="utf-8")) or {}
    sys_cfg = tpl.get("system", {})
    ap = argparse.ArgumentParser(description="启动 M3-01 模板子系统")
    ap.add_argument("--host", default="127.0.0.1", help="绑定地址，默认 127.0.0.1")
    ap.add_argument("--port", type=int, default=int(sys_cfg.get("port", 22079)), help="五位数端口，默认 22079")
    ap.add_argument("--env", default="dev", choices=["dev", "test", "staging", "prod"])
    ap.add_argument("--show", action="store_true", help="仅打印模板元数据")
    args = ap.parse_args()
    if not 10000 <= args.port <= 65535:
        raise SystemExit(f"端口 {args.port} 非五位数，违反端口规范")
    if args.show:
        print(json.dumps({"system": sys_cfg, "template_version": tpl.get("version"),
                          "bind": f"{args.host}:{args.port}", "env": args.env,
                          "status": tpl.get("status"), "approved_for_batch": tpl.get("approved_for_batch")},
                         ensure_ascii=False, indent=2))
        return
    os.environ["MFG_ENV"] = args.env
    os.environ["MFG_SITE_LOOPBACK"] = "1" if args.host in ("127.0.0.1", "localhost", "::1") else "0"
    os.environ.setdefault("M3_01_DB_PATH", str(TPL_DIR / "data" / "mes_demo.sqlite3"))
    try:
        import uvicorn
    except ImportError:
        raise SystemExit("缺少 uvicorn，请先执行：python -m pip install -e \".[dev]\"")
    print(f"M3-01 示范子系统已就绪：http://{args.host}:{args.port}/ （示范 Web）/docs（OpenAPI）")
    uvicorn.run(load_app(), host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
