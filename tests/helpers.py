"""按路径加载各服务 app 与构造 dev 令牌（避免多服务同名模块冲突）。"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "shared"))

from mfg_common.auth import Principal, issue_dev_token  # noqa: E402


def load_service(name: str):
    p = ROOT / "services" / name / "app.py"
    spec = importlib.util.spec_from_file_location(f"mfg_service_{name.replace('-', '_')}", p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod.app


def token(*roles: str, sub: str = "test-user") -> str:
    return "Bearer " + issue_dev_token(Principal(sub, list(roles), actor_type="SERVICE_DEV"))


def valid_event(event_type: str = "mfg.mes.work-order.released.v1", eid: str = "evt-test-0001") -> dict:
    return {
        "specversion": "1.0", "id": eid, "source": "M3-MES", "type": event_type,
        "time": "2026-12-26T00:00:00Z", "subject": "WO-TEST-0001",
        "data": {"work_order_no": "WO-TEST-0001", "plant_code": "DEFAULT"},
    }
