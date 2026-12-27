# -*- coding: utf-8 -*-
"""M3-01 示范版本 HTTP 层验收冒烟（隔离临时端口 29079 + 临时 SQLite 库）。

逐条验证 subsystems/M3-01/template.yaml 的 acceptance_checks.automated，
使用独立临时端口与临时数据库，绝不污染 22079 示范实例与演示库。
输出：
  - subsystems/M3-01/docs/模板验收结果.json（前台模板页数据源）
  - subsystems/M3-01/docs/模板验收结果.md（人读报告）

用法：
  python scripts/smoke_template.py
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from smoke_site import fetch  # noqa: E402

TPL_DIR = ROOT / "subsystems" / "M3-01"
SMOKE_PORT = 29079
SMOKE_DB = TPL_DIR / "data" / "_smoke_temp.sqlite3"


def start_instance(port: int) -> subprocess.Popen:
    base = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env["M3_01_DB_PATH"] = str(SMOKE_DB)
    env["MFG_ENV"] = "dev"
    cmd = [sys.executable, str(TPL_DIR / "deploy" / "start.py"), "--env", "dev", "--port", str(port)]
    proc = subprocess.Popen(cmd, cwd=str(ROOT), env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(120):
        st, body, _ = fetch(base, "/healthz")
        if st == 200 and '"service":"M3-01"' in body.replace(" ", ""):
            return proc
        if proc.poll() is not None:
            raise RuntimeError("M3-01 隔离验收实例启动失败")
        time.sleep(0.2)
    stop_instance(proc)
    raise RuntimeError(f"M3-01 隔离验收实例在 {port} 端口启动超时")


def stop_instance(proc: subprocess.Popen | None):
    if proc is None or proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except Exception:
        proc.kill()


def main() -> int:
    import yaml
    tpl = yaml.safe_load((TPL_DIR / "template.yaml").read_text(encoding="utf-8"))
    sys_port = int(tpl["system"]["port"])
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=SMOKE_PORT,
                    help=f"隔离验收端口，默认 {SMOKE_PORT}（不占用示范端口 {sys_port}）")
    ap.add_argument("--site-base", default="http://127.0.0.1:20010")
    args = ap.parse_args()

    if SMOKE_DB.exists():
        SMOKE_DB.unlink()
    for suffix in ("-wal", "-shm"):
        p = Path(str(SMOKE_DB) + suffix)
        if p.exists():
            p.unlink()
    base = f"http://127.0.0.1:{args.port}"
    proc = start_instance(args.port)
    tag = uuid.uuid4().hex[:8]
    auth = {"Authorization": "Bearer dev-local-template-smoke"}
    # dev 占位令牌必须由站点或共享包签发，取站点 /site/dev-token
    st, body, _ = fetch(args.site_base.rstrip("/"), "/site/dev-token")
    site_auth = {}
    if st == 200:
        site_auth = {"Authorization": json.loads(body)["authorization_header"]}
    hdr = {**auth, **site_auth}

    def wh(key: str):
        return {**hdr, "Idempotency-Key": key, "X-Contract-Id": "IF-0001"}

    results: list[dict] = []

    def check(name: str, cond: bool, detail: str = ""):
        results.append({"name": name, "status": "pass" if cond else "fail", "detail": detail})
        print(f"  [{'PASS' if cond else 'FAIL'}] {name}" + (f" · {detail}" if detail else ""))

    names = tpl["acceptance_checks"]["automated"]

    try:
        # 1. 独立端口探针与元数据
        st, b1, _ = fetch(base, "/healthz")
        st2, b2, _ = fetch(base, "/readyz")
        st3, b3, _ = fetch(base, "/v1/template/meta")
        check(names[0], st == 200 and f'"port":{sys_port}' in b1.replace(" ", "")
              and st2 == 200 and '"ready"' in b2 and st3 == 200 and '"copy_rules"' in b3,
              f"{sys_port} 登记端口 healthz={st} readyz={st2} meta={st3}（隔离验收 {args.port}）")

        # 2. 默认 DENY
        body_wo = {"work_order_no": f"WO-SMK-{tag}", "product_code": "P-SMOKE", "planned_qty": 10}
        s_noauth_get, _, _ = fetch(base, "/v1/work-orders")
        s_noauth_post, _, _ = fetch(base, "/v1/work-orders", method="POST", payload=body_wo)
        check(names[1], s_noauth_get in (401, 403) and s_noauth_post in (401, 403),
              f"GET={s_noauth_get} POST={s_noauth_post}")

        # 3. 契约头与幂等键 + 重放/冲突
        s_no_hdr, _, _ = fetch(base, "/v1/work-orders", hdr, "POST", body_wo)
        s_no_contract, _, _ = fetch(base, "/v1/work-orders",
                                    {**hdr, "Idempotency-Key": f"idem-smk-{tag}"}, "POST", body_wo)
        key = f"idem-smk-{tag}-ok"
        s_ok, b_ok, _ = fetch(base, "/v1/work-orders", wh(key), "POST", body_wo)
        s_rep, b_rep, _ = fetch(base, "/v1/work-orders", wh(key), "POST", body_wo)
        s_conf, b_conf, _ = fetch(base, "/v1/work-orders", wh(key), "POST", {**body_wo, "planned_qty": 99})
        replay_same = json.loads(b_ok)["data"] == json.loads(b_rep)["data"]
        check(names[2], s_no_hdr == 400 and s_no_contract == 400 and s_ok == 201 and s_rep == 201
              and s_conf == 409 and '"IDEMPOTENCY_CONFLICT"' in b_conf and replay_same,
              f"无头={s_no_hdr} 无契约={s_no_contract} 重放={s_rep}(data一致={replay_same}) 冲突={s_conf}")

        # 4. 状态机、非法跃迁、乐观锁
        no = f"WO-STATE-{tag}"
        st_body = {**body_wo, "work_order_no": no, "material_batches": ["MAT-SMK-01"]}
        s_c, _, _ = fetch(base, "/v1/work-orders", wh(f"idem-state-c-{tag}"), "POST", st_body)
        s_bad, b_bad, _ = fetch(base, f"/v1/work-orders/{no}/transition",
                                wh(f"idem-state-b-{tag}"), "POST", {"status": "COMPLETED"})
        s_tr1, _, _ = fetch(base, f"/v1/work-orders/{no}/transition",
                            wh(f"idem-state-1-{tag}"), "POST", {"status": "RELEASED", "version": 1})
        s_stale, b_stale, _ = fetch(base, f"/v1/work-orders/{no}/transition",
                                   wh(f"idem-state-s-{tag}"), "POST", {"status": "IN_PROGRESS", "version": 1})
        s_tr2, _, _ = fetch(base, f"/v1/work-orders/{no}/transition",
                            wh(f"idem-state-2-{tag}"), "POST", {"status": "IN_PROGRESS", "version": 2})
        s_done, b_done, _ = fetch(base, f"/v1/work-orders/{no}/transition",
                                  wh(f"idem-state-3-{tag}"), "POST", {"status": "COMPLETED", "version": 3})
        s_close, _, _ = fetch(base, f"/v1/work-orders/{no}/transition",
                              wh(f"idem-state-4-{tag}"), "POST", {"status": "CLOSED", "version": 4})
        check(names[3], all([s_c == 201, s_bad == 400, '"VALIDATION_ERROR"' in b_bad,
                             s_tr1 == 200, s_stale == 409, '"VERSION_CONFLICT"' in b_stale,
                             s_tr2 == 200, s_done == 200, '"COMPLETED"' in b_done, s_close == 200]),
              f"非法={s_bad} 过期版本={s_stale} 全链路=CREATED→CLOSED({s_close})")

        # 5. 报工幂等与超量拒绝
        no2 = f"WO-REPORT-{tag}"
        st_body2 = {**body_wo, "work_order_no": no2, "material_batches": ["MAT-SMK-02"]}
        fetch(base, "/v1/work-orders", wh(f"idem-rep-c-{tag}"), "POST", st_body2)
        fetch(base, f"/v1/work-orders/{no2}/transition", wh(f"idem-rep-t-{tag}"), "POST", {"status": "RELEASED"})
        rep = {"operation_no": "OP20", "qty": 4, "batch_no": f"FG-SMK-A-{tag}", "operator": "OP-SMOKE"}
        s_r1, b_r1, _ = fetch(base, f"/v1/work-orders/{no2}/report", wh(f"idem-rep-1-{tag}"), "POST", rep)
        s_r2, b_r2, _ = fetch(base, f"/v1/work-orders/{no2}/report", wh(f"idem-rep-1-{tag}"), "POST", rep)
        s_over, _, _ = fetch(base, f"/v1/work-orders/{no2}/report", wh(f"idem-rep-2-{tag}"), "POST",
                             {"qty": 7, "batch_no": f"FG-SMK-B-{tag}"})
        s_fin, b_fin, _ = fetch(base, f"/v1/work-orders/{no2}/report", wh(f"idem-rep-3-{tag}"), "POST",
                                {"qty": 6, "batch_no": f"FG-SMK-B-{tag}"})
        replay_rep = json.loads(b_r1)["data"] == json.loads(b_r2)["data"]
        check(names[4], s_r1 == 200 and replay_rep and s_over == 400
              and '"produced_qty":10' in b_fin.replace(" ", "") and '"COMPLETED"' in b_fin,
              f"重放一致={replay_rep} 超量={s_over} 完工={s_fin}")

        # 6. 批次正反向追溯
        s_t1, b_t1, _ = fetch(base, f"/v1/trace/FG-SMK-A-{tag}", hdr)
        s_t2, b_t2, _ = fetch(base, f"/v1/trace/FG-SMK-A-{tag}?aspect=backward", hdr)
        s_t3, _, _ = fetch(base, "/v1/trace/NO-SUCH-BATCH", hdr)
        ok_trace = (s_t1 == 200 and '"MAT-SMK-02"' in b_t1 and f'"FG-SMK-B-{tag}"' in b_t1
                    and s_t2 == 200 and '"forward":[]' in b_t2.replace(" ", "") and s_t3 == 404)
        check(names[5], ok_trace, f"all={s_t1} backward={s_t2} 404={s_t3}")

        # 7. append-only 审计
        s_a, b_a, _ = fetch(base, f"/v1/audit?target_id={no2}", hdr)
        acts = [x["action"] for x in json.loads(b_a).get("data", {}).get("items", [])] if s_a == 200 else []
        check(names[6], s_a == 200 and '"append_only":true' in b_a.replace(" ", "")
              and acts == ["CREATE_WORK_ORDER", "TRANSITION_WORK_ORDER", "REPORT_PROGRESS", "REPORT_PROGRESS"],
              f"审计动作={acts}")

        # 8. 同源挂载与模板页
        site = args.site_base.rstrip("/")
        s_api, _, _ = fetch(site, "/api/m3-01/v1/template/meta")
        s_page, b_page, _ = fetch(site, "/app/template.html")
        check(names[7], s_api == 200 and s_page == 200 and "template-data.js" in b_page
              and "M3-01" in b_page and "示范版本" in b_page,
              f"同源 API={s_api} 示范版本验收页={s_page}（全量测试门禁见 build_all.py）")

        # 9. 示范种子与 SQLite 持久化（重启后数据不丢）
        s_rst, _, _ = fetch(base, "/v1/demo/reset", {**hdr, "Content-Type": "application/json"}, "POST", {})
        s_m, b_m, _ = fetch(base, "/v1/metrics", hdr)
        seed = json.loads(b_m)["data"] if s_m == 200 else {}
        persist_no = f"WO-PERSIST-{tag}"
        s_pc, _, _ = fetch(base, "/v1/work-orders", wh(f"idem-p-{tag}"), "POST",
                           {**body_wo, "work_order_no": persist_no})
        stop_instance(proc)
        proc = start_instance(args.port)
        s_pg, _, _ = fetch(base, f"/v1/work-orders/{persist_no}", hdr)
        check(names[8], s_rst == 200 and s_m == 200 and seed.get("work_orders") == 8 and seed.get("batches") == 5
              and s_pc == 201 and s_pg == 200,
              f"复位={s_rst} 种子 工单={seed.get('work_orders')} 批次={seed.get('batches')} · 重启后新建工单={s_pg}")

        # 10. 示范指标与工序/质检/异常闭环
        s_ops, b_ops, _ = fetch(base, "/v1/operations?wo_no=WO-2612-003", hdr)
        s_e0, b_e0, _ = fetch(base, "/v1/exceptions", hdr)
        ins_no = f"QC-SMK-{tag}"
        s_ins, _, _ = fetch(base, "/v1/inspections", wh(f"idem-ins-{tag}"), "POST",
                            {"inspection_no": ins_no, "batch_no": "FG-2612-A061", "result": "PASS",
                             "qty_checked": 6, "qty_defect": 0, "inspector": "OP-SMOKE"})
        ex_body = {"wo_no": "WO-2612-005", "kind": "EQUIPMENT", "severity": "MEDIUM", "reason": "冒烟演练"}
        s_ex, b_ex, _ = fetch(base, "/v1/exceptions", wh(f"idem-ex-{tag}"), "POST", ex_body)
        ex_no = json.loads(b_ex).get("data", {}).get("exception_no", "") if s_ex == 201 else ""
        s_res, b_res, _ = fetch(base, f"/v1/exceptions/{ex_no}/resolve", wh(f"idem-res-{tag}"), "POST",
                                {"resolution": "冒烟闭环"})
        check(names[9], s_ops == 200 and '"OP20"' in b_ops and s_e0 == 200 and '"EX-2612-001"' in b_e0
              and s_ins == 201 and s_ex == 201 and s_res == 200 and '"RESOLVED"' in b_res,
              f"工序={s_ops} 质检={s_ins} 异常上报={s_ex} 闭环={s_res}")

        # 11. 批次谱系图与召回影响
        s_c1, b_c1, _ = fetch(base, "/v1/trace/FG-2612-C041", hdr)
        j_c1 = json.loads(b_c1).get("data", {}) if s_c1 == 200 else {}
        s_c2, b_c2, _ = fetch(base, "/v1/trace/FG-2612-A031", hdr)
        j_c2 = json.loads(b_c2).get("data", {}) if s_c2 == 200 else {}
        s_c3, b_c3, _ = fetch(base, "/v1/trace/FG-2612-A061?aspect=backward", hdr)
        check(names[10], s_c1 == 200 and j_c1.get("recall_impact", {}).get("risk_level") == "HIGH"
              and '"DIM-OUT"' in b_c1 and '"nodes"' in b_c1 and '"edges"' in b_c1
              and s_c2 == 200 and "WO-2612-006" in j_c2.get("recall_impact", {}).get("downstream_work_orders", [])
              and "FG-2612-A061" in j_c2.get("recall_impact", {}).get("downstream_batches", [])
              and s_c3 == 200 and '"FG-2612-A031"' in b_c3 and '"forward":[]' in b_c3.replace(" ", ""),
              f"FAIL风险={j_c1.get('recall_impact', {}).get('risk_level')} "
              f"下游工单={j_c2.get('recall_impact', {}).get('downstream_work_orders')}")

        # 12. 独立示范 Web 与本机演示令牌
        s_home, b_home, _ = fetch(base, "/")
        s_js, _, _ = fetch(base, "/web/app.js")
        s_css, _, _ = fetch(base, "/web/style.css")
        s_bad, _, _ = fetch(base, "/web/template.yaml")
        s_tok, b_tok, _ = fetch(base, "/v1/demo/token")
        demo_hdr = {}
        if s_tok == 200:
            demo_hdr = {"Authorization": json.loads(b_tok)["data"]["authorization_header"]}
        s_dm, _, _ = fetch(base, "/v1/metrics", demo_hdr)
        check(names[11], s_home == 200 and "把一张工单" in b_home and s_js == 200 and s_css == 200
              and s_bad == 404 and s_tok == 200 and '"authorization_header"' in b_tok and s_dm == 200,
              f"首页={s_home} 资源={s_js}/{s_css} 越权={s_bad} 令牌={s_tok} 令牌调用={s_dm}")

        # 13. 演示剧本端到端与复位
        scen_no = f"WO-SCEN-{tag}"
        scen_batch = f"FG-SCEN-{tag}"
        s1, _, _ = fetch(base, "/v1/work-orders", wh(f"idem-s1-{tag}"), "POST",
                         {**body_wo, "work_order_no": scen_no, "planned_qty": 60,
                          "product_name": "示范剧本工单", "material_batches": ["MAT-2612-A01"]})
        s2, _, _ = fetch(base, f"/v1/work-orders/{scen_no}/transition", wh(f"idem-s2-{tag}"),
                         "POST", {"status": "RELEASED", "version": 1})
        s3, _, _ = fetch(base, f"/v1/work-orders/{scen_no}/report", wh(f"idem-s3-{tag}"),
                         "POST", {"operation_no": "OP20", "qty": 40, "batch_no": scen_batch, "operator": "演示剧本"})
        s4, _, _ = fetch(base, "/v1/inspections", wh(f"idem-s4-{tag}"), "POST",
                         {"inspection_no": f"QC-SCEN-{tag}", "batch_no": scen_batch, "result": "PASS",
                          "qty_checked": 8, "qty_defect": 0, "inspector": "演示剧本"})
        s5, _, _ = fetch(base, "/v1/exceptions/EX-2612-001/resolve", wh(f"idem-s5-{tag}"),
                         "POST", {"resolution": "剧本演示闭环"})
        s6, _, _ = fetch(base, f"/v1/trace/{scen_batch}", hdr)
        s7, b7, _ = fetch(base, "/v1/demo/reset", {**hdr, "Content-Type": "application/json"}, "POST", {})
        after = json.loads(b7).get("data", {}).get("metrics", {}) if s7 == 200 else {}
        s8, b8, _ = fetch(base, "/v1/exceptions?status=OPEN", hdr)
        check(names[12], all([s1 == 201, s2 == 200, s3 == 200, s4 == 201, s5 == 200, s6 == 200, s7 == 200])
              and after.get("work_orders") == 8 and '"EX-2612-001"' in b8,
              f"剧本={s1}/{s2}/{s3}/{s4}/{s5}/{s6} 复位工单={after.get('work_orders')} 异常恢复={'EX-2612-001' in b8}")

        # 14. 标准 MES 只读 API 与 ISO 22400 OEE 三因子
        mes_paths = [
            "/v1/mes/master-data", "/v1/mes/dashboard", "/v1/mes/dispatch",
            "/v1/mes/station/DO-2612-001", "/v1/mes/andon", "/v1/mes/downtime",
            "/v1/mes/inspections", "/v1/mes/ncr", "/v1/mes/oee", "/v1/mes/kpi",
            "/v1/mes/kit/WO-2612-001", "/v1/mes/materials", "/v1/mes/handovers",
            "/v1/mes/ebr/FG-2612-C041", "/v1/mes/epcis", "/v1/mes/recall/FG-2612-C041",
            "/v1/mes/compliance", "/v1/mes/integration",
        ]
        mes_statuses = [fetch(base, p, hdr)[0] for p in mes_paths]
        s_oee, b_oee, _ = fetch(base, "/v1/mes/oee", hdr)
        oee = json.loads(b_oee).get("data", {}).get("overall", {}) if s_oee == 200 else {}
        check(names[13], len(mes_paths) == 18 and all(x == 200 for x in mes_statuses)
              and abs(oee.get("oee", 0) - 68.5) < 0.1
              and abs(oee.get("availability", 0) - 93.1) < 0.1
              and abs(oee.get("performance", 0) - 74.0) < 0.1
              and abs(oee.get("quality", 0) - 99.4) < 0.1,
              f"只读={sum(1 for x in mes_statuses if x == 200)}/18 OEE={oee.get('oee')} "
              f"A/P/Q={oee.get('availability')}/{oee.get('performance')}/{oee.get('quality')}")

        # 15. 标准工位防错链（FAI / 跳序 / 参数越限 / 质量锁定 / 正向报工）
        s_bfai, b_bfai, _ = fetch(base, "/v1/mes/station/report", wh(f"idem-bfai-{tag}"), "POST",
                                  {"dispatch_no": "DO-2612-002", "qty": 10, "operator": "EMP-001"})
        s_fai, _, _ = fetch(base, "/v1/mes/fai", wh(f"idem-fai-{tag}"), "POST",
                            {"dispatch_no": "DO-2612-002", "result": "PASS", "inspector": "EMP-003"})
        s_seq, _, _ = fetch(base, "/v1/mes/station/report", wh(f"idem-seq-{tag}"), "POST",
                            {"dispatch_no": "DO-2612-002", "qty": 10, "operator": "EMP-001"})
        s_hold, _, _ = fetch(base, "/v1/mes/station/report", wh(f"idem-hold-{tag}"), "POST",
                             {"dispatch_no": "DO-2612-003", "qty": 5, "operator": "EMP-001"})
        s_ok, b_ok_rep, _ = fetch(base, "/v1/mes/station/report", wh(f"idem-stok-{tag}"), "POST",
                                  {"dispatch_no": "DO-2612-005", "qty": 10, "operator": "EMP-001"})
        rep = json.loads(b_ok_rep).get("data", {}) if s_ok == 200 else {}
        check(names[14], s_bfai == 400 and "FAI" in b_bfai and s_fai == 200
              and s_seq == 400 and s_hold == 400 and s_ok == 200
              and bool(rep.get("wip_no")) and len(rep.get("poka_yoke", [])) == 4,
              f"FAI阻断={s_bfai} FAI={s_fai} 跳序阻断={s_seq} 锁定阻断={s_hold} 正向报工={s_ok} "
              f"WIP={rep.get('wip_no')} 防错={rep.get('poka_yoke')}")

        # 16. MESA-11 / ALCOA+ / SHA-256 审计哈希链
        s_comp, b_comp, _ = fetch(base, "/v1/mes/compliance", hdr)
        comp = json.loads(b_comp).get("data", {}) if s_comp == 200 else {}
        chain = comp.get("audit_chain", {})
        check(names[15], s_comp == 200 and len(comp.get("mesa11", [])) == 11
              and len(comp.get("alcoa_plus", [])) == 9
              and all(x.get("status") == "PASS" for x in comp.get("alcoa_plus", []))
              and chain.get("intact") is True and chain.get("total", 0) >= 57
              and not chain.get("errors"),
              f"MESA-11={len(comp.get('mesa11', []))} ALCOA+={len(comp.get('alcoa_plus', []))} "
              f"哈希链={chain.get('total')} intact={chain.get('intact')}")
    finally:
        stop_instance(proc)
        if SMOKE_DB.exists():
            SMOKE_DB.unlink()
        for suffix in ("-wal", "-shm"):
            p = Path(str(SMOKE_DB) + suffix)
            if p.exists():
                p.unlink()

    passed = sum(1 for x in results if x["status"] == "pass")
    failed = len(results) - passed
    checked_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    payload = {"status": "pass" if not failed else "fail", "passed": passed, "failed": failed,
               "checked_at": checked_at, "port": sys_port, "smoke_port": args.port, "items": results}
    (TPL_DIR / "docs" / "模板验收结果.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# M3-01 示范版本 · HTTP 层验收结果", "",
             f"> 检测时间：{checked_at} · 登记端口 `{sys_port}` · 隔离验收端口 `{args.port}` · "
             f"**结论：{'通过' if not failed else '未通过'}**（通过 {passed} / 失败 {failed}）", "",
             "## 自动化验收项", ""]
    lines += [f"- [{'x' if x['status'] == 'pass' else ' '}] {x['name']}"
              + (f" · {x['detail']}" if x["detail"] else "") for x in results]
    lines += ["", "## 人工签字", "",
              "> 企业真实预算、排期、组织、资源规格与主数据签字见 "
              "`pm/projects/M3-01-制造执行系统/模板验收清单.md` 第 ④ 区，保持 `<待填>`。", ""]
    (TPL_DIR / "docs" / "模板验收结果.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"smoke_template: 通过 {passed} / 失败 {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
