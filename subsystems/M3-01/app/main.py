"""M3-01 制造执行系统（MES 4.0）· 可运行工程入口（五位数端口 22079）。

骨架层（复制到其余子系统时保持不变）：
  - 默认 DENY 鉴权 / IF-NNNN 契约头 / Idempotency-Key 幂等 / 乐观锁 version
  - 统一 envelope + 错误目录 + trace_id / request_id + append-only 审计哈希链
  - healthz / readyz / v1/template/meta 探针与模板元数据

业务域层：app/domain.py + app/m3_01_storage.py + app/mes_model.py（复制时替换）。
示范界面：web/（工业级 MES 工作台，由本服务同源托管，仅本机 dev/test 签发演示令牌）。
"""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import yaml
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse

HERE = Path(__file__).resolve().parent
TEMPLATE_DIR = HERE.parent
ROOT = TEMPLATE_DIR.parent.parent
sys.path.insert(0, str(ROOT / "shared"))

from mfg_common.auth import PERMISSIONS, Principal, issue_dev_token  # noqa: E402
from mfg_common.errors import envelope, error  # noqa: E402
from mfg_common.http import context, guard  # noqa: E402

for _mod, _file in (("m3_01_template_domain", "domain.py"),
                    ("m3_01_template_storage", "m3_01_storage.py"),
                    ("m3_01_template_model", "mes_model.py")):
    _spec = importlib.util.spec_from_file_location(_mod, HERE / _file)
    _m = importlib.util.module_from_spec(_spec)
    sys.modules[_mod] = _m
    _spec.loader.exec_module(_m)
Domain = sys.modules["m3_01_template_domain"].Domain
TRANSITIONS = sys.modules["m3_01_template_domain"].TRANSITIONS

TPL = yaml.safe_load((TEMPLATE_DIR / "template.yaml").read_text(encoding="utf-8")) or {}
SYS = TPL.get("system", {})
WEB_DIR = TEMPLATE_DIR / "web"
WEB_WHITELIST = {"index.html", "app.js", "style.css", "mes.css", "mes-charts.js", "favicon.svg"}

app = FastAPI(
    title=f"制造业软件集群 · {SYS.get('id', 'M3-01')} {SYS.get('name', '制造执行系统')}（MES 4.0）",
    version=TPL.get("version", "4.0.0"),
    description="ISA-95 / MESA-11 / ISO 22400 标准 MES 示范工程；端口 22079，SQLite 持久化 + 工业级工作台",
)
domain = Domain()


def err(t: tuple[int, dict]) -> JSONResponse:
    return JSONResponse(status_code=t[0], content=t[1])


def ok(data, ctx):
    return envelope(data, trace_id=ctx.trace_id, request_id=ctx.request_id, contract_id=ctx.contract_id)


def read_guard(request: Request):
    return guard(request, "READ")


def write_guard(request: Request):
    return guard(request, "INGEST_EVENT", idempotency=True, contract=True)


def do_write(request: Request, fn):
    ctx, e = write_guard(request)
    if e:
        return err(e)
    code, out = fn(ctx, request.headers["Idempotency-Key"])
    if code:
        return err(error(code, out.get("message"), trace_id=ctx.trace_id))
    return ok(out, ctx)


def do_read(request: Request, fn):
    ctx, e = read_guard(request)
    if e:
        return err(e)
    return ok(fn(), ctx)


def demo_local_only(request: Request) -> bool:
    """演示令牌与复位仅允许本机回环 + dev/test 环境；prod 一律禁用。"""
    env = os.environ.get("MFG_ENV", "dev")
    host = (request.client.host if request.client else "")
    return env in ("dev", "test") and host in ("127.0.0.1", "::1", "localhost", "testclient")


# ---- 探针与元数据 ----
@app.get("/healthz")
def healthz():
    return {"status": "alive", "service": SYS.get("id", "M3-01"), "port": SYS.get("port", 22079),
            "template_version": TPL.get("version", "4.0.0"),
            "demo_version": (TPL.get("demo") or {}).get("version", "4.0.0-demo-1"),
            "standard": "ISA-95 / MESA-11 / ISO 22400"}


@app.get("/readyz")
def readyz():
    return {"status": "ready", "service": SYS.get("id", "M3-01"),
            "abbr": SYS.get("abbr", "MES"), "transitions": len(TRANSITIONS),
            "contract_id": SYS.get("contract_id", "IF-0001"),
            "approved_for_batch": bool(TPL.get("approved_for_batch", False)),
            "storage": "sqlite-demo", "web": "/", "mes_version": "4.0.0"}


@app.get("/v1/template/meta")
def template_meta():
    # 单一事实源实时读取，避免 template.yaml 更新后元数据滞后
    tpl = yaml.safe_load((TEMPLATE_DIR / "template.yaml").read_text(encoding="utf-8")) or {}
    return {"status": "ok", "data": {
        "template": tpl, "endpoints": tpl.get("api_endpoints", []),
        "gate_order": ["G0", "G1", "G2", "G3", "G6", "G7", "G8"],
    }}


# ---- 示范 Web 与本机演示令牌 ----
@app.get("/")
def demo_home():
    p = WEB_DIR / "index.html"
    if not p.is_file():
        raise HTTPException(status_code=404, detail="示范前端未就绪")
    return FileResponse(p, media_type="text/html; charset=utf-8", headers={"Cache-Control": "no-store"})


@app.get("/web/{asset}")
def demo_asset(asset: str):
    if asset not in WEB_WHITELIST:
        raise HTTPException(status_code=404, detail="资源不在白名单")
    p = WEB_DIR / asset
    if not p.is_file():
        raise HTTPException(status_code=404, detail="资源不存在")
    media = ("text/html; charset=utf-8" if asset.endswith(".html") else
             "application/javascript; charset=utf-8" if asset.endswith(".js") else
             "image/svg+xml" if asset.endswith(".svg") else "text/css; charset=utf-8")
    return FileResponse(p, media_type=media, headers={"Cache-Control": "no-store"})


@app.get("/v1/demo/token")
def demo_token(request: Request):
    ctx = context(request)
    if not demo_local_only(request):
        return err(error("FORBIDDEN", "演示令牌仅限本机 dev/test 环境", trace_id=ctx.trace_id))
    tok = issue_dev_token(Principal("demo-operator", list(PERMISSIONS.keys()), actor_type="USER"))
    return ok({
        "authorization_header": f"Bearer {tok}", "principal": "demo-operator",
        "scope": "本机演示用 DEV 占位令牌；生产环境须由 OIDC IdP 签发 RS256 JWT",
        "contract_id": SYS.get("contract_id", "IF-0001"),
    }, ctx)


@app.get("/v1/demo/scenario")
def demo_scenario(request: Request):
    return do_read(request, domain.demo_scenario)


@app.post("/v1/demo/reset")
def demo_reset(request: Request):
    if not demo_local_only(request):
        return err(error("FORBIDDEN", "演示数据复位仅限本机 dev/test 环境", trace_id=context(request).trace_id))
    return do_read(request, lambda: domain.demo_reset(context(request)))


# ---- 旧版兼容接口（22 个路径与字段语义不变） ----
@app.get("/v1/metrics")
def metrics(request: Request):
    return do_read(request, domain.metrics)


@app.get("/v1/operations")
def list_operations(request: Request, wo_no: str | None = None):
    return do_read(request, lambda: {"items": domain.list_operations(wo_no),
                                     "total": len(domain.list_operations(wo_no))})


@app.get("/v1/batches")
def list_batches(request: Request):
    return do_read(request, lambda: {"items": domain.list_batches(), "total": len(domain.list_batches())})


@app.get("/v1/exceptions")
def list_exceptions(request: Request, status: str | None = None):
    return do_read(request, lambda: {"items": domain.list_exceptions(status),
                                     "total": len(domain.list_exceptions(status))})


@app.post("/v1/exceptions", status_code=201)
def raise_exception(request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.raise_exception(ctx, key, body))


@app.post("/v1/exceptions/{no}/resolve")
def resolve_exception(no: str, request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.resolve_exception(ctx, key, no, body))


@app.post("/v1/inspections", status_code=201)
def record_inspection(request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.record_inspection(ctx, key, body))


@app.get("/v1/work-orders")
def list_work_orders(request: Request, status: str | None = None, line_code: str | None = None,
                     q: str | None = None):
    return do_read(request, lambda: domain.list_work_orders(status, line_code, q))


@app.post("/v1/work-orders", status_code=201)
def create_work_order(request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.create_work_order(ctx, key, body))


@app.get("/v1/work-orders/{no}")
def get_work_order(no: str, request: Request):
    ctx, e = read_guard(request)
    if e:
        return err(e)
    rec = domain.get_work_order(no)
    if not rec:
        return err(error("NOT_FOUND", f"工单不存在：{no}", trace_id=ctx.trace_id))
    return ok(rec, ctx)


@app.post("/v1/work-orders/{no}/transition")
def transition(no: str, request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.transition(ctx, key, no, body))


@app.post("/v1/work-orders/{no}/report")
def report_progress(no: str, request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.report_progress(ctx, key, no, body))


@app.get("/v1/trace/{batch_no}")
def trace_batch(batch_no: str, request: Request, aspect: str = "all"):
    ctx, e = read_guard(request)
    if e:
        return err(e)
    code, out = domain.trace_batch(batch_no, aspect)
    if code:
        return err(error(code, out.get("message"), trace_id=ctx.trace_id))
    return ok(out, ctx)


@app.get("/v1/audit")
def query_audit(request: Request, target_id: str = "", limit: int = 100):
    return do_read(request, lambda: domain.audit_query(target_id, limit))


# =====================================================================
# 标准 MES 4.0 扩展 API（ISA-95 / MESA-11 / ISO 22400 / GS1 / IATF 16949）
# =====================================================================
@app.get("/v1/mes/master-data")
def mes_master_data(request: Request):
    return do_read(request, domain.master_data)


@app.get("/v1/mes/dashboard")
def mes_dashboard(request: Request):
    return do_read(request, domain.dashboard)


@app.get("/v1/mes/dispatch")
def mes_dispatch_list(request: Request, wo_no: str | None = None, status: str | None = None):
    return do_read(request, lambda: domain.dispatch_list(wo_no, status))


@app.post("/v1/mes/dispatch", status_code=201)
def mes_create_dispatch(request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.create_dispatch(ctx, key, body))


@app.post("/v1/mes/dispatch/{no}/action")
def mes_dispatch_action(no: str, request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.dispatch_action(ctx, key, no, body))


@app.get("/v1/mes/station/{no}")
def mes_station_view(no: str, request: Request):
    ctx, e = read_guard(request)
    if e:
        return err(e)
    rec = domain.station_view(no)
    if not rec:
        return err(error("NOT_FOUND", f"派工单不存在：{no}", trace_id=ctx.trace_id))
    return ok(rec, ctx)


@app.post("/v1/mes/station/report")
def mes_station_report(request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.submit_station_report(ctx, key, body))


@app.post("/v1/mes/parameters", status_code=201)
def mes_record_parameter(request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.record_parameter(ctx, key, body))


@app.post("/v1/mes/fai")
def mes_fai_record(request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.fai_record(ctx, key, body))


@app.get("/v1/mes/andon")
def mes_andon_list(request: Request, status: str | None = None, level: str | None = None):
    return do_read(request, lambda: domain.andon_list(status, level))


@app.post("/v1/mes/andon", status_code=201)
def mes_raise_andon(request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.raise_andon(ctx, key, body))


@app.post("/v1/mes/andon/{no}/action")
def mes_andon_action(no: str, request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.andon_action(ctx, key, no, body))


@app.get("/v1/mes/downtime")
def mes_downtime(request: Request):
    return do_read(request, domain.downtime_list)


@app.post("/v1/mes/downtime", status_code=201)
def mes_record_downtime(request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.record_downtime(ctx, key, body))


@app.get("/v1/mes/inspections")
def mes_inspection_orders(request: Request):
    return do_read(request, domain.inspection_orders_list)


@app.post("/v1/mes/inspections", status_code=201)
def mes_create_inspection(request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.create_inspection_order(ctx, key, body))


@app.get("/v1/mes/ncr")
def mes_ncr_list(request: Request):
    return do_read(request, domain.ncr_list)


@app.post("/v1/mes/ncr/{no}/disposition")
def mes_ncr_disposition(no: str, request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.ncr_disposition(ctx, key, no, body))


@app.post("/v1/mes/holds/{no}/release")
def mes_release_hold(no: str, request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.release_hold(ctx, key, no, body))


@app.get("/v1/mes/oee")
def mes_oee(request: Request, line_code: str | None = None):
    return do_read(request, lambda: domain.oee_report(line_code))


@app.get("/v1/mes/kpi")
def mes_kpi(request: Request):
    return do_read(request, domain.kpi_report)


@app.get("/v1/mes/kit/{wo_no}")
def mes_kit_check(wo_no: str, request: Request):
    return do_read(request, lambda: domain.kit_check(wo_no))


@app.get("/v1/mes/materials")
def mes_materials(request: Request):
    return do_read(request, domain.material_issues_list)


@app.post("/v1/mes/materials/issue", status_code=201)
def mes_material_issue(request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.material_issue(ctx, key, body))


@app.get("/v1/mes/handovers")
def mes_handovers(request: Request):
    return do_read(request, domain.handovers_list)


@app.post("/v1/mes/handovers", status_code=201)
def mes_create_handover(request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.create_handover(ctx, key, body))


@app.get("/v1/mes/ebr/{batch_no}")
def mes_ebr_view(batch_no: str, request: Request):
    ctx, e = read_guard(request)
    if e:
        return err(e)
    rec = domain.ebr_view(batch_no)
    if not rec:
        return err(error("NOT_FOUND", f"批次不存在：{batch_no}", trace_id=ctx.trace_id))
    return ok(rec, ctx)


@app.post("/v1/mes/ebr/sign")
def mes_ebr_sign(request: Request, body: dict):
    return do_write(request, lambda ctx, key: domain.ebr_sign(ctx, key, body))


@app.get("/v1/mes/epcis")
def mes_epcis(request: Request, batch_no: str | None = None):
    return do_read(request, lambda: domain.epcis_events(batch_no))


@app.get("/v1/mes/recall/{batch_no}")
def mes_recall(batch_no: str, request: Request):
    return do_read(request, lambda: domain.recall_report(batch_no))


@app.get("/v1/mes/compliance")
def mes_compliance(request: Request):
    return do_read(request, domain.standard_compliance)


@app.get("/v1/mes/integration")
def mes_integration(request: Request):
    return do_read(request, domain.integration_events)
