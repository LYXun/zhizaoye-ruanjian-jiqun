# -*- coding: utf-8 -*-
"""制造业软件集群 · 本地网站服务

把离线知识态看板、运行态控制面、项目文档目录与四个参考 FastAPI 服务
以同一个 localhost 原点（同源）跑起来，便于本地演示与联调。

用法：
  python scripts/serve_site.py                 # 按 config/base.yaml 的 local_site.port（默认 20010，五位数）
  python scripts/serve_site.py --port 20011    # 临时覆盖端口
  python scripts/serve_site.py --show          # 只打印访问地址与页面清单，不启动

端口单一事实源：skeleton/config/base.yaml → config/base.yaml 与 config/port-registry.yaml；
优先级：--port > 环境变量 MFG_SITE_PORT > config/base.yaml > 20010。
安全边界：默认仅绑定 127.0.0.1；静态目录白名单；仅本机模式开放 dev 占位令牌。
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import mimetypes
import os
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "shared"))

ALLOW_DIRS = (
    "app", "docs", "systems", "skeleton", "pm",
    "config", "contracts", "db", "shared", "services",
    "decisions", "ci", "infra", "observability", "tests",
)
ALLOW_FILES = {"README.md", "Makefile", "systems.example.yaml", "pyproject.toml"}
DENY_PARTS = {".git", ".workbuddy", "_scratch", "__pycache__", ".pytest_cache",
              ".mypy_cache", ".ruff_cache", ".venv"}

PAGES = [
    ("知识态看板", "系统全景（180 系统 / Apple 简约前台 / 建设总纲模块）", "app/index.html"),
    ("知识态看板", "建设方案与资料包中心（方案 / 10 组资料包 / 五位数端口 / 180 子系统）", "app/blueprint.html"),
    ("知识态看板", "M3-01 示范版本验收中心（端口 22079 / 示范应用 / 11 阶段 / 复制规范）", "app/template.html"),
    ("知识态看板", "ISA-95 七层全景", "app/map.html"),
    ("知识态看板", "知识图谱与知识包导出", "app/knowledge.html"),
    ("知识态看板", "术语·指标·标准与全文检索", "app/glossary.html"),
    ("知识态看板", "厂商格局", "app/vendors.html"),
    ("知识态看板", "30 天学习路线", "app/learn.html"),
    ("知识态看板", "交互实验室（5 个工具）", "app/lab.html"),
    ("知识态看板", "文档中心（445 篇）", "app/docs.html"),
    ("运行态控制面", "运行总览（12 域 / Wave 进度）", "app/ops/overview.html"),
    ("运行态控制面", "子系统建设总纲（11 阶段 / 44 门禁）", "app/ops/playbook.html"),
    ("运行态控制面", "契约工作台（805 IF 契约）", "app/ops/contracts.html"),
    ("运行态控制面", "主数据字典（125 对象）", "app/ops/master-data.html"),
    ("运行态控制面", "集成与事件（11 类 CloudEvents）", "app/ops/integration.html"),
    ("运行态控制面", "KPI 与标准基线", "app/ops/kpi-standard.html"),
    ("运行态控制面", "业务链路拓扑（16 条）", "app/ops/topology.html"),
    ("运行态控制面", "版本与 Wave 发布", "app/ops/releases.html"),
    ("运行态控制面", "审计台账", "app/ops/audit.html"),
    ("运行态控制面", "v2.0 建设控制台（12 域 / 58 表 / 180 子系统）", "app/ops/v2.html"),
]

DATA_ASSETS = [
    "app/systems-data.js", "app/wiki-data.js", "app/knowledge-data.js",
    "app/docs-data.js", "app/search-index.js", "app/ops-data.js", "app/pm-data.js",
    "app/common.js", "app/common.css", "app/apple.css",
    "app/ops/ops-common.js", "app/ops/ops.css", "app/v2-data.js",
    "app/ports-data.js", "app/blueprint-data.js", "app/js/blueprint.js",
    "app/template-data.js", "app/js/template.js",
]

SERVICES = {
    "gateway": "services/gateway/app.py",
    "identity": "services/identity/app.py",
    "integration": "services/integration/app.py",
    "mes": "services/mes/app.py",
    "m3-01": "subsystems/M3-01/app/main.py",
    **{f"domain_m{i}": f"services/domains/m{i}/app.py" for i in range(1, 13)},
}


def load_service(name: str, path: str):
    # 同源站点挂载的 M3-01 使用独立演示快照库，避免与 22079 示范实例互相写扰
    old_db = os.environ.get("M3_01_DB_PATH")
    if name == "m3-01":
        os.environ["M3_01_DB_PATH"] = str(ROOT / "subsystems" / "M3-01" / "data" / "mes_site.sqlite3")
    try:
        spec = importlib.util.spec_from_file_location(f"mfg_site_{name}", ROOT / path)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"无法加载服务模块：{path}")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        return mod.app
    finally:
        if old_db is None:
            os.environ.pop("M3_01_DB_PATH", None)
        else:
            os.environ["M3_01_DB_PATH"] = old_db


def load_local_site_config() -> dict:
    """读取由 skeleton/config/base.yaml 派生的本地站点配置。"""
    p = ROOT / "config" / "base.yaml"
    if not p.is_file():
        return {}
    try:
        import yaml
        return (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("local_site", {}) or {}
    except Exception:
        return {}


def resolve_host_port(cli_host: str | None, cli_port: int | None, cfg: dict):
    """按 CLI > 环境变量 > 配置文件 > 内置默认值的顺序解析绑定地址与端口。"""
    env_port = os.environ.get("MFG_SITE_PORT", "").strip()
    if cli_port is not None:
        host, port, src = cli_host, cli_port, "命令行 --port"
    elif env_port.isdigit():
        host, port, src = cli_host, int(env_port), "环境变量 MFG_SITE_PORT"
    elif isinstance(cfg.get("port"), int):
        host, port, src = cli_host, cfg["port"], "config/base.yaml (local_site.port)"
    else:
        host, port, src = cli_host, 20010, "内置默认 20010"
    host = host or os.environ.get("MFG_SITE_HOST", "").strip() or cfg.get("bind_host") or "127.0.0.1"
    return host, port, src


def manifest() -> dict:
    groups: dict[str, list] = {}
    for group, title, rel in PAGES:
        p = ROOT / rel
        groups.setdefault(group, []).append({
            "title": title, "path": "/" + rel,
            "bytes": p.stat().st_size if p.is_file() else 0,
            "ok": p.is_file(),
        })
    return {
        "site": "制造业软件集群 · 本地网站",
        "root": str(ROOT),
        "pages": groups,
        "page_count": sum(len(v) for v in groups.values()),
        "api": {k: "/api/" + k for k in SERVICES},
        "port_plan": load_local_site_config().get("port_registry", {}),
        "port_registry_file": "/config/port-registry.yaml",
        "site_endpoints": ["/site", "/site/health", "/site/manifest.json", "/site/dev-token"],
    }


SITE_HTML = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>本地网站导航 · 制造业软件集群</title>
<style>
:root{--bg:#f6f8fb;--card:#fff;--ink:#17212f;--muted:#5d6b7e;--line:#dfe6ef;--accent:#1d5fd6;--ok:#0e8a54}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.6 "Microsoft YaHei",system-ui,sans-serif}
.wrap{max-width:1040px;margin:0 auto;padding:32px 20px 60px}h1{margin:0 0 6px;font-size:26px}
.sub{color:var(--muted);margin:0 0 24px}.bar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:24px}
.btn{display:inline-block;padding:8px 14px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink);text-decoration:none;font-weight:600}
.btn:hover{border-color:var(--accent);color:var(--accent)}.btn.primary{background:var(--accent);border-color:var(--accent);color:#fff}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:20px;margin-bottom:18px}
.card h2{margin:0 0 12px;font-size:16px}ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px}
li{border:1px solid var(--line);border-radius:8px;padding:10px 12px}a{color:var(--accent);text-decoration:none;font-weight:600}a:hover{text-decoration:underline}
.meta{color:var(--muted);font-size:12px;margin-top:2px}code{background:#eef2f8;padding:2px 5px;border-radius:4px;font-size:12px}
.ok{color:var(--ok);font-weight:600}.foot{color:var(--muted);font-size:12px;margin-top:28px}
</style></head><body><div class="wrap">
<h1>制造业软件集群 · 本地网站</h1>
<p class="sub">同源托管 20 个页面、项目文档目录与 17 个参考服务 API（4 核心 + 12 业务域 + M3-01 模板子系统）；全集群统一五位数端口，仅绑定 127.0.0.1。</p>
<div class="bar">
<a class="btn primary" href="/app/index.html">进入系统全景</a>
<a class="btn" href="/app/blueprint.html">建设方案与资料包中心</a>
<a class="btn" href="/app/template.html">模板子系统 M3-01</a>
<a class="btn" href="/app/ops/v2.html">v2.0 建设控制台</a>
<a class="btn" href="/app/ops/playbook.html">建设总纲</a>
<a class="btn" href="/site/health">健康检查</a>
<a class="btn" href="/site/manifest.json">页面清单 JSON</a>
<a class="btn" href="/docs/00-制造业软件全景知识地图.md">全景知识地图</a>
</div>
<div class="card"><h2>v2.0 · 项目框架 / 数据结构 / 12 域子系统</h2><ul>
<li><a href="/app/ops/v2.html">v2.0 建设控制台</a><div class="meta">12 域服务组 · 58 张数据表 · 180 套子系统建设状态</div></li>
<li><a href="/docs/数据模型与表结构清单.md">12 域数据模型与表结构清单</a><div class="meta">单一事实源 db/data_model.yaml → schema.sql / Alembic 0002</div></li>
<li><a href="/services/domains/registry.json">12 域服务注册表（机读）</a><div class="meta">39 资源 / 状态机 / 五位数端口 21001-21012</div></li>
<li><a href="/app/blueprint.html#view=ports">五位数端口分配总表</a><div class="meta">20000 核心 / 21000 域 / 22001-22180 子系统 / 206 个唯一端口</div></li>
<li><a href="/docs/五位数端口分配总表.md">端口分配总表（Markdown）</a><div class="meta">单一事实源 skeleton/config/base.yaml → config/port-registry.yaml</div></li>
<li><a href="/app/ops/playbook.html">子系统建设总纲 S00~S10</a><div class="meta">180 套项目文件夹 · 44 项门禁检查</div></li>
</ul></div>
<div class="card"><h2>Wave 1 样板 · M3-01 制造执行系统（MES）</h2><ul>
<li><a href="/app/ops/playbook.html#sys=M3-01">建设总纲工作台 · S00~S10</a><div class="meta">11 阶段 / 44 门禁检查 / 项目文件夹路径</div></li>
<li><a href="/pm/projects/M3-01-制造执行系统/README.md">项目文件夹总纲 README</a><div class="meta">pm/projects/M3-01-制造执行系统/</div></li>
<li><a href="/pm/projects/M3-01-制造执行系统/00-立项与范围/01-项目章程与范围.md">S00 项目章程与范围</a><div class="meta">参考建议草案 · 真实预算/签字 <code>&lt;待填&gt;</code></div></li>
<li><a href="/pm/projects/M3-01-制造执行系统/01-项目框架搭建/03-框架搭建检查表.md">S01 框架搭建检查表</a><div class="meta">沿用 ADR-0001~0009 与四环境配置基线</div></li>
<li><a href="/pm/projects/M3-01-制造执行系统/02-数据库选型/02-主数据与DDL清单.md">S02 主数据与 DDL 清单</a><div class="meta">7 对象唯一主责由主数据登记派生</div></li>
<li><a href="/pm/projects/M3-01-制造执行系统/08-部署实施验收/01-部署与回退方案.md">S08 部署与回退方案</a><div class="meta">灰度 5%→25%→100% 与四角色放行</div></li>
<li><a href="/api/mes/docs">MES 工单状态机 API（T-102）</a><div class="meta">/api/mes/v1/work-orders · 报工幂等 · 批次正反向追溯</div></li>
<li><a href="/app/template.html">M3-01 示范版本验收中心</a><div class="meta">端口 22079 · 示范应用 / 四步剧本 / 11 阶段门禁 / 复制规范</div></li>
<li><a href="http://127.0.0.1:22079/" target="_blank">M3-01 独立示范应用 ↗</a><div class="meta">可操作 Web · SQLite 持久化 · 工序报工 / 质检 / 批次谱系</div></li>
<li><a href="/api/m3-01/docs">M3-01 示范服务同源 OpenAPI</a><div class="meta">/api/m3-01/v1/metrics · /v1/trace · /v1/audit · 22 端点</div></li>
</ul></div>
<div id="out"></div>
<p class="foot">数据为学习模拟，不涉及任何真实企业。DEV 占位令牌仅本机可用，禁止用于生产环境。</p>
</div><script>
fetch('/site/manifest.json').then(r=>r.json()).then(m=>{
  const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  let h='';
  for(const [g,items] of Object.entries(m.pages)){
    h+='<div class="card"><h2>'+esc(g)+'（'+items.length+'）</h2><ul>';
    for(const it of items){
      h+='<li><a href="'+esc(it.path)+'">'+esc(it.title)+'</a><div class="meta">'+
         (it.ok?'<span class="ok">就绪</span>':'缺失')+' · '+esc(it.path)+' · '+(it.bytes/1024).toFixed(1)+' KB</div></li>';
    }
    h+='</ul></div>';
  }
  h+='<div class="card"><h2>参考服务 API（同源挂载）</h2><ul>'+
     Object.entries(m.api).map(([k,v])=>'<li><a href="'+v+'/docs">/api/'+k+'</a><div class="meta">FastAPI OpenAPI 文档 · '+v+'/healthz</div></li>').join('')+
     '</ul><p class="meta" style="margin-top:12px">本机联调：先取 <code>/site/dev-token</code>，再在请求头携带 <code>Authorization: Bearer …</code> 调用 <code>/api/gateway/v1/systems</code>。</p></div>';
  document.getElementById('out').innerHTML=h;
}).catch(e=>{document.getElementById('out').textContent='清单加载失败：'+e});
</script></body></html>"""


def resolve_static(rel: str) -> Path | None:
    """白名单 + 防穿越解析静态文件路径。"""
    try:
        from urllib.parse import unquote
        clean = unquote(rel).lstrip("/")
    except Exception:
        return None
    parts = Path(clean).parts
    if not parts or any(p in DENY_PARTS or p.startswith(".") for p in parts):
        return None
    top = parts[0]
    if top not in ALLOW_DIRS and clean not in ALLOW_FILES:
        return None
    target = (ROOT / clean).resolve()
    if not target.is_relative_to(ROOT.resolve()):
        return None
    if target.is_dir():
        index = target / "index.html"
        return index if index.is_file() else None
    return target if target.is_file() else None


def create_app():
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse

    from mfg_common.auth import PERMISSIONS, Principal, issue_dev_token

    app = FastAPI(title="制造业软件集群 · 本地网站", version="2.0.0",
                  description="同源托管知识态看板、运行态控制面、项目文档与 16 个参考服务 API")
    is_loopback = os.environ.get("MFG_SITE_LOOPBACK", "1") == "1"

    @app.get("/", include_in_schema=False)
    def home():
        return RedirectResponse("/app/index.html", status_code=302)

    @app.get("/site", include_in_schema=False)
    @app.get("/site/", include_in_schema=False)
    def site_index():
        return HTMLResponse(SITE_HTML)

    @app.get("/site/health")
    def site_health():
        health = {}
        for name in SERVICES:
            try:
                sub = sys.modules[f"mfg_site_{name}"]
                if hasattr(sub, "healthz"):
                    health[name] = sub.healthz()
                else:
                    spec = getattr(getattr(sub, "app", None), "state", None)
                    spec = getattr(spec, "spec", None) or {}
                    health[name] = {"status": "alive", "service": name,
                                    "domain": spec.get("code", ""), "resources": len(spec.get("resources", [])),
                                    "systems": len(spec.get("systems", []))}
            except Exception as e:
                health[name] = {"status": "error", "detail": str(e)}
        missing = [p for _, _, p in PAGES if not (ROOT / p).is_file()]
        missing_data = [p for p in DATA_ASSETS if not (ROOT / p).is_file()]
        return {
            "status": "ok" if not missing and not missing_data else "degraded",
            "site": "mfg-atlas-local",
            "pages": len(PAGES) - len(missing),
            "pages_expected": len(PAGES),
            "missing_pages": missing,
            "missing_data_assets": missing_data,
            "services": health,
            "dev_token_enabled": is_loopback,
        }

    @app.get("/site/manifest.json")
    def site_manifest():
        return manifest()

    @app.get("/site/dev-token")
    def site_dev_token():
        if not is_loopback:
            raise HTTPException(status_code=403, detail="DEV 占位令牌仅允许本机回环地址")
        roles = list(PERMISSIONS.keys())
        tok = issue_dev_token(Principal("local-dev", roles, actor_type="USER"))
        return {
            "notice": "DEV-ONLY 占位 JWT，仅用于本机联调，禁止用于生产",
            "roles": roles,
            "authorization_header": "Bearer " + tok,
            "example": f"curl -H 'Authorization: Bearer <上列值>' http://{os.environ.get('MFG_SITE_HOST', '127.0.0.1')}:{load_local_site_config().get('port', 20010)}/api/gateway/v1/systems",
        }

    for name, path in SERVICES.items():
        app.mount("/api/" + name, load_service(name, path))

    mimetypes.add_type("text/javascript", ".js")
    mimetypes.add_type("text/markdown; charset=utf-8", ".md")
    mimetypes.add_type("text/yaml; charset=utf-8", ".yaml")

    @app.get("/{rel:path}", include_in_schema=False)
    def static_files(rel: str):
        target = resolve_static(rel)
        if target is None:
            raise HTTPException(status_code=404, detail="不在本地网站白名单内或文件不存在")
        media = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if target.suffix in {".js", ".css", ".html", ".md", ".yaml", ".json", ".svg", ".mmd"}:
            media += "; charset=utf-8"
        return FileResponse(target, media_type=media, headers={"Cache-Control": "no-cache"})

    return app


def pick_port(start: int, host: str, limit: int = 20) -> int:
    for port in range(start, start + max(1, limit)):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((host, port))
                return port
            except OSError:
                continue
    raise RuntimeError(f"端口 {start}~{start + 19} 均被占用，请通过 --port 指定其他端口")


def main():
    parser = argparse.ArgumentParser(description="启动制造业软件集群本地网站")
    parser.add_argument("--host", default=None, help="绑定地址，默认取 config/base.yaml 的 local_site.bind_host")
    parser.add_argument("--port", type=int, default=None, help="临时覆盖端口，默认取 config/base.yaml 的 local_site.port")
    parser.add_argument("--show", action="store_true", help="仅打印站点清单，不启动服务")
    args = parser.parse_args()
    cfg = load_local_site_config()
    host, want_port, src = resolve_host_port(args.host, args.port, cfg)
    os.environ["MFG_ENV"] = "dev"
    os.environ["MFG_SITE_LOOPBACK"] = "1" if host in ("127.0.0.1", "localhost", "::1") else "0"

    m = manifest()
    if args.show:
        print(json.dumps(m, ensure_ascii=False, indent=2))
        return
    try:
        import uvicorn  # noqa: F401
    except ImportError:
        print("缺少 FastAPI/Uvicorn，请先执行：python -m pip install -e \".[dev]\"", file=sys.stderr)
        sys.exit(1)
    port = pick_port(want_port, host, int(cfg.get("port_scan_limit", 20)))
    base = f"http://{host}:{port}"
    print("=" * 68)
    print("制造业软件集群 · 本地网站已就绪")
    print(f"  绑定地址：{host}:{port}（端口来源：{src}）")
    if port != want_port:
        print(f"  ⚠ 登记端口 {want_port} 被占用，已顺延至 {port}；建议在 config/base.yaml 调整登记")
    print(f"  系统全景：{base}/app/index.html")
    print(f"  建设方案与资料包：{base}/app/blueprint.html")
    print(f"  M3-01 模板验收中心：{base}/app/template.html")
    print(f"  站点导航：{base}/site")
    print(f"  建设总纲：{base}/app/ops/playbook.html")
    print(f"  v2 控制台：{base}/app/ops/v2.html")
    print(f"  健康检查：{base}/site/health")
    print(f"  页面数量：{m['page_count']}（知识态 10 + 运行态 10）")
    print(f"  API 挂载：{base}/api/{{gateway,identity,integration,mes,m3-01,domain_m1..domain_m12}}（共 {len(SERVICES)} 个）")
    print("  停止服务：Ctrl+C")
    print("=" * 68)
    uvicorn.run(create_app(), host=host, port=port, log_level="warning")


if __name__ == "__main__":
    main()
