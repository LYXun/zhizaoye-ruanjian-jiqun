"""测试公共路径与环境变量（pytest / unittest 通用）。"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT / "shared", ROOT / "services" / "gateway", ROOT / "services" / "identity",
          ROOT / "services" / "integration"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
os.environ.setdefault("MFG_ENV", "test")
