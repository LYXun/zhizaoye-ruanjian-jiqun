# -*- coding: utf-8 -*-
"""制造业软件集群 · 一键构建
按序执行全部数据/文档构建脚本，最后运行台账巡检（可选跳过）。
用法:
  python scripts/build_all.py              # 全量构建 + 巡检
  python scripts/build_all.py --no-audit   # 全量构建，不巡检
"""
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

STEPS = [
    ("公开资源台账", "build_public_resources.py"),
    ("百科词典与附录 A-E", "build_wiki_data.py"),
    ("词条全文检索倒排索引", "build_search_index.py"),
    ("业务链路与依赖边", "build_chains.py"),
    ("系统台账 systems.yaml/json/js", "build_systems_yaml.py"),
    ("公开资源链接分配", "fill_public_links.py"),
    ("知识图谱与单系统知识包", "build_knowledge_graph.py"),
    ("工程骨架建设资料包", "build_skeleton_pack.py"),
    ("子系统建设总纲资料包（180 套项目文件夹 + 1980 参考基线）", "build_pm_pack.py"),
    ("子系统阶段交付物初稿（180 系统全量 S00~S10）", "build_project_deliverables.py"),
    ("12 业务域数据模型与增量迁移派生", "build_data_model.py"),
    ("12 域模块化服务组派生", "build_domain_services.py"),
    ("运行态工程骨架与契约派生", "build_runtime_skeleton.py"),
    ("五位数端口分配总表（206 个唯一端口）", "build_port_registry.py"),
    ("前台建设方案与资料包规整数据", "build_blueprint_pack.py"),
    ("M3-01 模板子系统资料与前台验收数据", "build_template_subsystem.py"),
    ("数据库离线种子快照", "../db/seed.py"),
    ("180 套单系统档案", "generate_system_archives.py"),
    ("文档排版美化（目录/导航/空行）", "beautify_docs.py"),
    ("文档中心索引 docs-data.js", "build_docs_index.py"),
    ("工程骨架与示范版本测试门禁（42 项）", "../scripts/run_tests.py"),
]


def run(name, script):
    print(f"\n=== [{name}] {script}")
    t0 = time.time()
    r = subprocess.run([sys.executable, str((HERE / script).resolve())], cwd=str(ROOT))
    ok = r.returncode == 0
    print(f"--- {'OK' if ok else 'FAIL'} ({time.time() - t0:.1f}s)")
    if not ok:
        print(f"构建中止：{script} 失败（退出码 {r.returncode}）")
        sys.exit(r.returncode)


def main():
    t0 = time.time()
    for name, script in STEPS:
        run(name, script)
    if "--no-audit" not in sys.argv:
        run("台账巡检（质量门禁）", "audit_ledger.py")
    print(f"\n全部完成，用时 {time.time() - t0:.1f}s")
    print("打开 app/index.html 查看全景看板；文档入口 README.md")


if __name__ == "__main__":
    main()