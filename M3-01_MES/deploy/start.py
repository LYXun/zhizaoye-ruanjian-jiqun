"""M3-01 MES 本地启动入口（默认 127.0.0.1:23079）。

用法：python deploy/start.py [--port 23079] [--host 127.0.0.1]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import uvicorn  # noqa: E402

from app.config import load_settings  # noqa: E402


def main() -> int:
    settings = load_settings()
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default=settings["api"]["host"])
    ap.add_argument("--port", type=int, default=settings["api"]["port"])
    ap.add_argument("--reload", action="store_true")
    args = ap.parse_args()
    uvicorn.run("app.main:app", host=args.host, port=args.port,
                log_level=settings["observability"]["log_level"].lower(),
                reload=args.reload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
