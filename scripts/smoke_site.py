# -*- coding: utf-8 -*-
"""本地网站端到端冒烟测试（HTTP 层）。

用法：
  python scripts/smoke_site.py                       # 默认读取 config/base.yaml 的 local_site（20010）
  python scripts/smoke_site.py --base http://127.0.0.1:20010
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from serve_site import DATA_ASSETS, PAGES, SERVICES  # noqa: E402


def fetch(base: str, path: str, headers: dict | None = None, method: str = "GET", payload=None):
    url = base + urllib.parse.quote(path, safe="/?#=&%")
    hdrs = dict(headers or {})
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    if data is not None:
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    for attempt in range(2):  # 仅对启动瞬间连接失败做一次即时重试
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return r.status, r.read().decode("utf-8", errors="replace"), {k.lower(): v for k, v in r.headers.items()}
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8", errors="replace"), {k.lower(): v for k, v in e.headers.items()}
        except Exception as e:
            if attempt:
                return 0, str(e), {}
    return 0, "", {}


def default_base() -> str:
    import os
    env = os.environ.get("MFG_SITE_BASE", "").strip()
    if env:
        return env.rstrip("/")
    try:
        import yaml
        cfg = (yaml.safe_load((ROOT / "config" / "base.yaml").read_text(encoding="utf-8")) or {}).get("local_site", {})
        return f"http://{cfg.get('bind_host', '127.0.0.1')}:{cfg.get('port', 20010)}"
    except Exception:
        return "http://127.0.0.1:20010"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=None, help="站点地址，默认从 config/base.yaml 的 local_site 读取")
    ap.add_argument("--report", default=str(ROOT / "_scratch" / "本地网站冒烟报告.md"))
    args = ap.parse_args()
    base = (args.base or default_base()).rstrip("/")
    ok_items: list[str] = []
    bad_items: list[str] = []

    def check(name: str, cond: bool, detail: str = ""):
        (ok_items if cond else bad_items).append(f"{name}：{detail}" if detail else name)

    # 1. 入口与站点接口
    st, body, hdr = fetch(base, "/")
    check("根路径跳转", st in (200, 302) and (hdr.get("location", "").endswith("/app/index.html") or "180" in body),
          f"HTTP {st} -> {hdr.get('location', '')}")
    st, body, _ = fetch(base, "/site")
    check("站点导航页", st == 200 and "制造业软件集群 · 本地网站" in body, f"HTTP {st}")
    st, body, _ = fetch(base, "/site/manifest.json")
    man = json.loads(body) if st == 200 else {}
    check("页面清单接口", st == 200 and man.get("page_count") == len(PAGES) and len(man.get("api", {})) == len(SERVICES),
          f"HTTP {st} / {man.get('page_count')} 页 / {len(man.get('api', {}))} API")
    st, body, _ = fetch(base, "/site/health")
    health = json.loads(body) if st == 200 else {}
    check("站点健康检查", st == 200 and health.get("status") == "ok" and health.get("pages") == len(PAGES) and
          len(health.get("services", {})) == len(SERVICES),
          f"HTTP {st} / status={health.get('status')} / services={len(health.get('services', {}))}")
    # 五位数端口与 180 子系统一对一分配校验
    st, body, _ = fetch(base, "/config/port-registry.yaml")
    import yaml as _yaml
    pr = _yaml.safe_load(body) if st == 200 else {}
    ports = [x["port"] for x in pr.get("subsystems", [])] + \
            [x["port"] for k in ("core", "domains", "observability", "infrastructure") for x in pr.get(k, [])]
    check("五位数端口总表（206 个唯一）", st == 200 and len(pr.get("subsystems", [])) == 180 and
          len(ports) == 206 and len(set(ports)) == 206 and all(10000 <= p <= 65535 for p in ports),
          f"HTTP {st} / 子系统 {len(pr.get('subsystems', []))} / 端口 {len(set(ports))}")
    check("本机站点使用五位数端口", 10000 <= urllib.parse.urlparse(base).port <= 65535, base)
    st, body, _ = fetch(base, "/site/dev-token")
    token_doc = json.loads(body) if st == 200 else {}
    auth = token_doc.get("authorization_header", "")
    check("DEV 占位令牌接口", st == 200 and auth.startswith("Bearer "), f"HTTP {st}")

    # 2. 全部 18 个页面
    for _g, title, rel in PAGES:
        st, body, hdr = fetch(base, "/" + rel)
        good = st == 200 and "<!DOCTYPE HTML>" in body.upper() and "text/html" in hdr.get("content-type", "")
        check("页面 " + rel, good, f"HTTP {st} / {len(body)}B / {title}")

    # 3. 关键静态资源
    for rel in DATA_ASSETS:
        st, body, _ = fetch(base, "/" + rel)
        check("资源 " + rel, st == 200 and len(body) > 100, f"HTTP {st} / {len(body)}B")

    # 4. 文档与项目文件夹
    for rel in ("README.md", "docs/00-制造业软件全景知识地图.md", "docs/数据模型与表结构清单.md",
                "docs/五位数端口分配总表.md", "docs/建设方案与资料包前台规整说明.md",
                "config/port-registry.yaml", "pm/projects/_INDEX.md", "skeleton/README.md",
                "systems/M3-01/README.md", "services/domains/registry.json"):
        st, body, _ = fetch(base, "/" + rel)
        check("文档 " + rel, st == 200 and len(body) > 100, f"HTTP {st} / {len(body)}B")

    # 5. 同源 API（携带 dev 占位令牌）
    h = {"Authorization": auth} if auth else {}
    st, body, _ = fetch(base, "/api/gateway/v1/systems?page_size=5", h)
    try:
        data = json.loads(body)
        total = data.get("data", {}).get("total") if isinstance(data.get("data"), dict) else None
    except Exception:
        total = None
    check("API /api/gateway/v1/systems", st == 200 and total == 180, f"HTTP {st} / total={total}")
    st, body, _ = fetch(base, "/api/gateway/readyz")
    check("API 网关就绪", st == 200 and '"ready"' in body, f"HTTP {st} / {body[:120]}")
    st, body, _ = fetch(base, "/api/gateway/v1/contracts?page_size=1", h)
    check("API 契约清单", st == 200 and '"total":805' in body.replace(" ", ""), f"HTTP {st}")
    for svc in ("identity", "integration", "mes"):
        st, body, _ = fetch(base, f"/api/{svc}/healthz")
        check(f"API {svc} 存活", st == 200 and '"alive"' in body, f"HTTP {st}")
    st, body, _ = fetch(base, "/api/mes/readyz")
    check("API MES 工单状态机就绪", st == 200 and '"M3-01"' in body, f"HTTP {st}")
    st, body, _ = fetch(base, "/api/mes/v1/work-orders", h)
    check("API MES 工单列表", st == 200 and '"transitions"' in body, f"HTTP {st}")
    st, body, _ = fetch(base, "/api/m3-01/healthz")
    check("API M3-01 模板服务存活", st == 200 and '"port":22079' in body.replace(" ", ""), f"HTTP {st}")
    st, body, _ = fetch(base, "/api/m3-01/v1/template/meta")
    check("API M3-01 模板元数据", st == 200 and '"approved_for_batch":false' in body.replace(" ", ""), f"HTTP {st}")
    st, _, _ = fetch(base, "/api/m3-01/v1/work-orders")
    check("API M3-01 默认 DENY", st in (401, 403), f"无令牌 HTTP {st}")
    st, _, _ = fetch(base, "/api/gateway/v1/systems")
    check("默认 DENY 鉴权", st == 401 or st == 403, f"无令牌 HTTP {st}")

    # 5b. v2.0 12 域模块化服务组
    import uuid as _uuid
    tag = _uuid.uuid4().hex[:8]
    sys_cover = 0
    for i in range(1, 13):
        dm = f"domain_m{i}"
        st, body, _ = fetch(base, f"/api/{dm}/healthz")
        check(f"API {dm} 存活", st == 200 and '"alive"' in body, f"HTTP {st}")
        st, body, _ = fetch(base, f"/api/{dm}/v1/meta", h)
        try:
            meta = json.loads(body)["data"]
            sys_cover += len(meta["systems"])
            good = st == 200 and meta["schema"] == f"m{i}" and bool(meta["resources"])
        except Exception:
            good = False
        check(f"API {dm} 元数据", good, f"HTTP {st} / 域 m{i}")
    check("12 域覆盖 180 系统", sys_cover == 180, f"合计 {sys_cover}")
    wh = {**h, "Idempotency-Key": f"smoke-v2-{tag}", "X-Contract-Id": "IF-0001"}
    bno = f"BOM-SMOKE-{tag}"
    st, body, _ = fetch(base, "/api/domain_m1/v1/eng_bom", wh, "POST",
                        {"bom_no": bno, "parent_code": "P-SMOKE", "child_code": "C-SMOKE",
                         "qty_per": 1, "bom_type": "EBOM"})
    check("域服务业务写入（M1 BOM）", st == 201 and bno in body, f"HTTP {st}")
    st, body, _ = fetch(base, f"/api/domain_m1/v1/eng_bom/{bno}/transition",
                        {**wh, "Idempotency-Key": f"smoke-v2-tr-{tag}"}, "POST",
                        {"status": "REVIEW", "version": 1})
    check("域服务状态机流转", st == 200 and '"REVIEW"' in body, f"HTTP {st}")
    st, _, _ = fetch(base, "/api/domain_m1/v1/eng_bom")
    check("域服务默认 DENY", st in (401, 403), f"无令牌 HTTP {st}")

    # 6. 安全白名单
    for rel in ("/.workbuddy/memory/MEMORY.md", "/_scratch/台账巡检报告.md", "/../README.md"):
        st, _, _ = fetch(base, rel)
        check("越权拦截 " + rel, st in (403, 404), f"HTTP {st}")

    lines = [
        "# 本地网站冒烟报告", "",
        f"> 检测地址：`{base}` · 时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        f"**结论：{'通过' if not bad_items else '未通过'}** · 通过 {len(ok_items)} 项 / 失败 {len(bad_items)} 项",
        "",
        "## 通过项", "",
    ] + [f"- [x] {x}" for x in ok_items]
    if bad_items:
        lines += ["", "## 失败项", ""] + [f"- [ ] {x}" for x in bad_items]
    out = Path(args.report)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"smoke_site: 通过 {len(ok_items)} / 失败 {len(bad_items)} · 报告 {out}")
    for x in bad_items:
        print("  FAIL " + x)
    return 1 if bad_items else 0


if __name__ == "__main__":
    sys.exit(main())
