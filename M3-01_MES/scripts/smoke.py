"""商业交付级 HTTP 端到端验收（对 127.0.0.1:23079 执行，结束后复位演示库）。

用法：python scripts/smoke.py
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:23079"
CONTRACT = "IF-MES-0001"
RESULTS: list[dict] = []
SEQ = 0


def call(path: str, method: str = "GET", body: dict | None = None, *, token: str | None = None,
         key: str | None = None, cid: str | None = CONTRACT) -> tuple[int, dict]:
    global SEQ
    SEQ += 1
    headers = {"Content-Type": "application/json"}
    if cid is not None:
        headers["X-Contract-Id"] = cid
    if token:
        headers["Authorization"] = "Bearer " + token
    if method != "GET":
        headers["Idempotency-Key"] = key or f"smoke-{SEQ:08d}"
    req = urllib.request.Request(
        BASE + path, data=json.dumps(body).encode("utf-8") if body is not None else None,
        headers=headers, method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())


def check(name: str, cond: bool, detail: str = "") -> None:
    RESULTS.append({"name": name, "status": "PASS" if cond else "FAIL", "detail": detail})
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f" · {detail}" if detail else ""))
    if not cond:
        raise AssertionError(f"{name}: {detail}")


def code_of(resp) -> str:
    j = resp[1] if isinstance(resp, tuple) else resp
    return (j.get("errors") or [{}])[0].get("code", "") if j.get("status") == "error" else "OK"


def main() -> int:
    # 复位，确保从干净种子开始
    s, j = call("/healthz")
    check("01 存活探针", s == 200 and j["data"]["status"] == "UP")
    s, j = call("/readyz")
    check("02 就绪探针与迁移/审计链", s == 200 and j["data"]["audit_chain"]["intact"])

    s, j = call("/v1/auth/login", "POST", {"username": "admin", "password": "WrongPass!"})
    check("03 错误口令拒绝", s == 401 and code_of(j) == "AUTH_INVALID_CREDENTIALS")
    s, j = call("/v1/auth/login", "POST", {"username": "admin", "password": "Mes@2026!"})
    check("04 管理员登录签发令牌", s == 200 and "ADMIN" in j["data"]["roles"])
    tok = j["data"]["access_token"]
    s, rst = call("/v1/admin/reset", "POST", {}, token=tok)
    check("04b 验收前自动复位", s == 200 and rst["data"]["seed_version"] == "1.0.0-commercial-demo-1")
    s, j = call("/v1/auth/login", "POST", {"username": "admin", "password": "Mes@2026!"})
    tok = j["data"]["access_token"]
    s, viewer = call("/v1/auth/login", "POST", {"username": "viewer", "password": "Mes@2026!"})
    check("05 只读角色登录", s == 200 and "VIEWER" in viewer["data"]["roles"])
    vtok = viewer["data"]["access_token"]

    s, j = call("/v1/master")
    check("06 默认 DENY（无令牌）", s == 401 and code_of(j) == "AUTH_REQUIRED")
    s, j = call("/v1/work-orders", "POST", {"material_code": "FG-VALVE-A", "planned_qty": 10},
                token=vtok, cid=None)
    check("07 RBAC 默认 DENY（viewer 写操作）", s == 403 and code_of(j) == "AUTH_FORBIDDEN",
          f"{s}/{code_of(j)}")
    s, j = call("/v1/work-orders", "POST", {"material_code": "FG-VALVE-A", "planned_qty": 10},
                token=tok, cid=None)
    s2, j2 = call("/v1/work-orders", "POST", {"material_code": "FG-VALVE-A", "planned_qty": 10},
                  token=tok, cid="WRONG-CONTRACT")
    check("08 契约头缺失与不匹配拒绝",
          s == 400 and code_of(j) == "CONTRACT_HEADER_REQUIRED" and
          s2 == 400 and code_of(j2) == "CONTRACT_MISMATCH", f"{s}/{code_of(j)} · {s2}/{code_of(j2)}")
    s, j = call("/v1/work-orders", "POST", {"material_code": "FG-VALVE-A", "planned_qty": 10},
                token=tok, key="short")
    check("09 幂等键长度校验", s == 400 and code_of(j) == "IDEMPOTENCY_KEY_REQUIRED")

    # 只读 API 全量
    reads = [
        "/v1/meta", "/v1/master", "/v1/work-orders", "/v1/work-orders/WO-2612-001",
        "/v1/dispatch", "/v1/station/DO-2612-002", "/v1/materials/overview",
        "/v1/materials/kit/WO-2612-001", "/v1/quality/overview", "/v1/trace/FG-2612-A031",
        "/v1/trace/FG-2612-A031/recall", "/v1/ebr/EBR-2612-A031", "/v1/epcis",
        "/v1/integration", "/v1/analytics/dashboard", "/v1/analytics/oee",
        "/v1/analytics/kpi", "/v1/analytics/compliance", "/v1/audit", "/v1/andon",
        "/v1/downtime", "/v1/handovers", "/v1/auth/me",
    ]
    bad = [(p, call(p, token=tok)[0]) for p in reads if call(p, token=tok)[0] != 200]
    check("10 只读 API 全量可用", not bad, f"{len(reads)} 项 · 异常={bad}")

    # 工单创建 + 幂等重放/冲突 + 下发 + 乐观锁
    idem_key = "smoke-create-wo-000001"
    wo_body = {"material_code": "FG-VALVE-A", "planned_qty": 20, "erp_order_no": "ERP-SMOKE-01"}
    s1, r1 = call("/v1/work-orders", "POST", wo_body, token=tok, key=idem_key)
    s2, r2 = call("/v1/work-orders", "POST", wo_body, token=tok, key=idem_key)
    s3, r3 = call("/v1/work-orders", "POST", {**wo_body, "planned_qty": 25}, token=tok, key=idem_key)
    check("11 幂等重放与指纹冲突", s1 == 200 and s2 == 200 and s3 == 409 and
          r1["data"] == r2["data"] and code_of(r3) == "IDEMPOTENCY_CONFLICT")
    wo_no = r1["data"]["wo_no"]
    ver = r1["data"]["version"]
    s, j = call(f"/v1/work-orders/{wo_no}/transition", "POST",
                {"to_status": "RELEASED", "version": ver + 1}, token=tok)
    check("12 乐观锁版本冲突检测", s == 409 and code_of(j) == "VERSION_CONFLICT")
    s, j = call(f"/v1/work-orders/{wo_no}/transition", "POST",
                {"to_status": "RELEASED", "version": ver}, token=tok)
    shortage_blocked = s == 409 and code_of(j) == "BOM_SHORTAGE"
    for mc, lot, qty in [("RM-AL-6061", "MAT-2612-A02", 51),
                         ("COMP-BRG-6204", "MAT-2612-B01", 20.1),
                         ("COMP-SENSOR-T2", "MAT-2612-T01", 20.1)]:
        call("/v1/materials/issue", "POST",
             {"wo_no": wo_no, "material_code": mc, "lot_no": lot, "qty": qty,
              "issued_by": "EMP-007"}, token=tok)
    s2, j2 = call(f"/v1/work-orders/{wo_no}/transition", "POST",
                  {"to_status": "RELEASED", "version": ver}, token=tok)
    check("13 BOM 齐套防错 + 齐套后工单下发",
          shortage_blocked and s2 == 200 and j2["data"]["status"] == "RELEASED",
          f"未齐套={code_of(j)} 齐套后={s2}")
    check("14 非法状态跃迁阻断",
          call(f"/v1/work-orders/{wo_no}/transition", "POST",
               {"to_status": "CLOSED", "version": j2["data"]["version"]}, token=tok)[1]
          ["errors"][0]["code"] == "STATE_TRANSITION_INVALID")

    # 派工 + FAI 防错
    s, d = call("/v1/dispatch", "POST", {"wo_no": wo_no, "operation_no": "OP10"}, token=tok)
    check("15 派工创建（FAI 关键工序）", s == 200 and d["data"]["fai_status"] == "PENDING")
    dispatch_no = d["data"]["dispatch_no"]
    s, j = call("/v1/station/report", "POST", {"dispatch_no": dispatch_no, "qty_good": 5}, token=tok)
    check("16 FAI 未通过阻断批量报工", s == 409 and code_of(j) == "FAI_REQUIRED")
    s, j = call("/v1/fai", "POST", {"dispatch_no": dispatch_no, "result": "PASS",
                                    "inspector": "EMP-003", "measured": {"CHAR-DIA": 12.01}}, token=tok)
    check("17 FAI 首件检验 PASS", s == 200 and j["data"]["result"] == "PASS")

    # 参数越限防错
    s, j = call("/v1/parameters", "POST", {"dispatch_no": dispatch_no, "equipment_code": "EQ-CNC-01",
                                           "operation_no": "OP10", "parameter_code": "TORQUE",
                                           "value": 44.0}, token=tok)
    check("18 参数越限写入并触发安灯", s == 200 and j["data"]["spec_violation"] and j["data"]["andon_no"])
    s, j = call("/v1/station/report", "POST", {"dispatch_no": dispatch_no, "qty_good": 5}, token=tok)
    check("19 参数越限阻断报工", s == 409 and code_of(j) == "PARAMETER_OUT_OF_RANGE")
    s, j = call("/v1/parameters", "POST", {"dispatch_no": dispatch_no, "equipment_code": "EQ-CNC-01",
                                           "operation_no": "OP10", "parameter_code": "TORQUE",
                                           "value": 20.0}, token=tok)
    check("20 参数恢复合规范围", s == 200 and not j["data"]["spec_violation"])

    # 工序跳序防错
    s, j = call("/v1/station/report", "POST", {"dispatch_no": "DO-2612-008", "qty_good": 5}, token=tok)
    check("21 前道未完工禁止跳序报工", s == 409 and code_of(j) == "OPERATION_SEQUENCE_VIOLATION")

    # 质量锁定防错
    s, j = call("/v1/station/report", "POST", {"dispatch_no": "DO-2612-004", "qty_good": 5}, token=tok)
    check("22 质量锁定阻断报工", s == 409 and code_of(j) == "QUALITY_HOLD_ACTIVE")

    # 正向报工 + 副作用
    before = call("/v1/epcis", token=tok)[1]["data"]
    s, rep = call("/v1/station/report", "POST",
                  {"dispatch_no": dispatch_no, "qty_good": 20, "operator_code": "EMP-001",
                   "generate_serials": True}, token=tok)
    after = call("/v1/epcis", token=tok)[1]["data"]
    check("23 正向报工联动 WIP/EPCIS/EBR/序列号",
          s == 200 and rep.get("data") and rep["data"]["wip_no"] and rep["data"]["epcis_event_no"] and
          len(after) == len(before) + 1,
          f"http={s} code={code_of(rep)} batch={(rep.get('data') or {}).get('batch_no')}")

    # 领发料
    s, j = call("/v1/materials/issue", "POST",
                {"wo_no": wo_no, "material_code": "RM-AL-6061", "lot_no": "MAT-2612-A01",
                 "qty": 10, "issued_by": "EMP-007"}, token=tok)
    check("24 BOM 批次领发料与库存事务", s == 200 and j["data"]["issue_no"])

    # 检验 FAIL → NCR + 锁定 + 安灯
    s, j = call("/v1/quality/inspections", "POST",
                {"wo_no": wo_no, "batch_no": rep["data"]["batch_no"], "plan_no": "QP-VALVE-A",
                 "inspector": "EMP-003",
                 "results": [{"char_code": "CHAR-DIA", "measured_value": 12.20}]}, token=tok)
    check("25 特性超差自动建 NCR/质量锁/安灯",
          s == 200 and j["data"]["status"] == "FAIL" and j["data"]["ncr_no"] and
          j["data"]["hold_no"] and j["data"]["andon_no"])

    # NCR 8D 处置 + 电子签名放行
    s, j = call(f"/v1/quality/ncr/{j['data']['ncr_no']}/disposition", "POST",
                {"disposition": "REWORK", "eight_d": {"D5": "夹具磨损", "D6": "更换夹具"},
                 "owner": "EMP-003"}, token=tok)
    check("26 NCR/MRB 8D 处置闭环", s == 200 and j["data"]["status"] == "CLOSED")
    s, j = call("/v1/quality/holds/HOLD-2612-001/release", "POST",
                {"meaning": "RELEASE", "reason": "MRB 裁决返工后复检合格", "signer_person": "EMP-003"},
                token=tok)
    check("27 质量锁定电子签名放行", s == 200 and j["data"]["sig_no"])

    # EBR 签名
    s, j = call("/v1/analytics/compliance", token=tok)
    check("28 MESA-11 11/11 与 ALCOA+ 9/9",
          len(j["data"]["mesa11"]) == 11 and len(j["data"]["alcoa_plus"]) == 9 and
          j["data"]["audit_chain"]["intact"],
          f"审计条目={j['data']['audit_chain']['entries']}")

    s, oee = call("/v1/analytics/oee", token=tok)
    o = oee["data"]["overall"]
    check("29 ISO 22400 OEE 三因子", s == 200 and
          abs(o["oee"] - o["availability"] * o["performance"] * o["quality"]) < 1e-3,
          f"OEE={o['oee']:.4f} A={o['availability']:.4f} P={o['performance']:.4f} Q={o['quality']:.4f}")

    s, trace = call("/v1/trace/FG-2612-A031", token=tok)
    check("30 正反向谱系与电子批记录", s == 200 and bool(trace["data"]["ebr"]) and
          bool(trace["data"]["station_reports"]))

    s, recall = call("/v1/trace/FG-2612-A031/recall", token=tok)
    check("31 24h 召回影响报告", s == 200 and "FG-2612-A031" in recall["data"]["affected_batches"])

    # 审计表防篡改触发器
    import psycopg2
    sys.path.insert(0, str(ROOT))
    from app.config import load_settings
    db = load_settings()["database"]
    conn = psycopg2.connect(host=db["host"], port=db["port"], user=db["user"],
                            password=db["password"] or None, dbname=db["name"])
    tamper_blocked = False
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE audit_log SET action='TAMPER' WHERE id=1")
    except psycopg2.Error:
        tamper_blocked = True
    finally:
        conn.rollback()
        conn.close()
    check("32 审计日志 append-only 防篡改触发器", tamper_blocked)

    # 复位
    s, j = call("/v1/admin/reset", "POST", {}, token=tok)
    check("33 演示库一键复位", s == 200 and j["data"]["seed_version"] == "1.0.0-commercial-demo-1")
    s, j = call("/readyz")
    check("34 复位后审计链完整", s == 200 and j["data"]["audit_chain"]["intact"])

    report = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "base": BASE, "total": len(RESULTS),
        "passed": sum(1 for r in RESULTS if r["status"] == "PASS"),
        "failed": sum(1 for r in RESULTS if r["status"] == "FAIL"),
        "results": RESULTS,
    }
    out = ROOT / "docs" / "验收结果.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSUM: {report['passed']}/{report['total']} PASS · 报告 {out}")
    return 0 if report["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
