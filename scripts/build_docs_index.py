# -*- coding: utf-8 -*-
"""文档中心索引生成：扫描 README.md / docs/**/*.md / systems/**/README.md → app/docs-data.js
用法: python scripts/build_docs_index.py
"""
import json
import os
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_JS = ROOT / "app" / "docs-data.js"


def classify(rel: str) -> str:
    p = rel.replace("\\", "/")
    name = p.split("/")[-1]
    if p == "README.md":
        return "00 总入口"
    if p.startswith("pm/projects/"):
        return "11 子系统项目总纲（180）"
    if p.startswith("pm/"):
        return "10 建设总纲规范与阶段指南"
    if p.startswith("skeleton/"):
        return "04 骨架建设资料包"
    if p.startswith("docs/模板/"):
        return "06 文档模板"
    if p == "systems/README.md":
        return "07 系统档案索引"
    if p.startswith("systems/"):
        return "08 单系统档案"
    if p.startswith("docs/"):
        if "附录" in name:
            return "05 全量附录"
        if name.startswith("00-"):
            return "01 知识地图与路线"
        if any(k in name for k in ("建设方案蓝图", "全量建设文档矩阵", "单系统建设档案规范", "公开资源与知识图谱", "一键构建与运维", "端口分配", "前台规整", "数据模型与表结构")):
            return "02 建设蓝图与规范"
        return "03 方法论与专题"
    return "09 其他"


def title_of(text: str, fallback: str) -> str:
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def collect():
    paths = []
    readme = ROOT / "README.md"
    if readme.exists():
        paths.append(readme)
    docs_dir = ROOT / "docs"
    if docs_dir.exists():
        for f in sorted(docs_dir.rglob("*.md")):
            if f.is_file():
                paths.append(f)
    skel_dir = ROOT / "skeleton"
    if skel_dir.exists():
        for f in sorted(skel_dir.rglob("*.md")):
            if f.is_file():
                paths.append(f)
    pm_dir = ROOT / "pm"
    if pm_dir.exists():
        for f in sorted(pm_dir.glob("*.md")):
            paths.append(f)
        for f in sorted((pm_dir / "stages").glob("*.md")):
            paths.append(f)
        idx = pm_dir / "projects" / "_INDEX.md"
        if idx.exists():
            paths.append(idx)
        for f in sorted((pm_dir / "projects").glob("*/README.md")):
            paths.append(f)
    sys_dir = ROOT / "systems"
    if sys_dir.exists():
        idx = sys_dir / "README.md"
        if idx.exists():
            paths.append(idx)
        for f in sorted(sys_dir.glob("*/README.md")):
            paths.append(f)
    docs = []
    seen = set()
    for f in paths:
        rel = f.relative_to(ROOT).as_posix()
        if rel in seen:
            continue
        seen.add(rel)
        text = f.read_text(encoding="utf-8", errors="replace")
        words = len(re.sub(r"\s+", "", text))
        docs.append({
            "id": rel.replace("/", "__").replace(".md", ""),
            "path": rel,
            "title": title_of(text, f.stem),
            "group": classify(rel),
            "words": words,
            "mtime": time.strftime("%Y-%m-%d %H:%M", time.localtime(f.stat().st_mtime)),
            "content": text,
        })
    docs.sort(key=lambda d: (d["group"], d["path"]))
    return docs


def main():
    docs = collect()
    payload = {"generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "count": len(docs), "docs": docs}
    js = "// 自动生成，请勿手改；重新生成: python scripts/build_docs_index.py\nwindow.MFG_DOCS = " + json.dumps(payload, ensure_ascii=False) + ";\n"
    OUT_JS.write_text(js, encoding="utf-8")
    groups = {}
    for d in docs:
        groups[d["group"]] = groups.get(d["group"], 0) + 1
    print(f"build_docs_index: {len(docs)} 篇文档 → {OUT_JS.relative_to(ROOT)} ({OUT_JS.stat().st_size / 1024:.0f} KB)")
    for g in sorted(groups):
        print(f"  {g}: {groups[g]}")


if __name__ == "__main__":
    main()