# -*- coding: utf-8 -*-
"""词条全文检索倒排索引：由 data/wiki.yaml 生成 app/search-index.js（window.MFG_SEARCH_INDEX）。

分词策略（零依赖，前后端一致）：
- 中文：连续汉字串的 2-gram + 单字（单字权重较低，保证单字查询可用）
- 英文/数字：小写连续字母数字整词
字段加权：标题/代号 3 · 分类/口径/字段 2 · 正文 1，每条词项-文档权重封顶 6。
用法: python scripts/build_search_index.py
"""
import json
import math
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WIKI = ROOT / "data" / "wiki.yaml"
OUT = ROOT / "app" / "search-index.js"

CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]+")
WORD_RE = re.compile(r"[a-z0-9]+")

# (wiki 键, 类型码, 页签, 深链参数, 主键字段, 标题字段, 副标题字段, 摘要字段)
SOURCES = [
    ("glossary", "term", "glossary", "term", "term", "term", "en", "def"),
    ("kpis", "kpi", "kpis", "kpi", "name", "name", "en", "formula"),
    ("objects", "object", "objects", "obj", "name", "name", "en", "def"),
    ("standards", "standard", "standards", "std", "code", "code", "name", "what"),
    ("patterns", "pattern", "patterns", "pat", "id", "name", "id", "scenario"),
]

# 字段权重
W_TITLE = 3
W_META = 2
W_BODY = 1


def tokens(text):
    """返回 {词项: 字段权重贡献}；中文 2-gram + 单字、英文整词。"""
    s = str(text or "").lower()
    out = {}
    for run in CJK_RE.findall(s):
        if len(run) == 1:
            out[run] = max(out.get(run, 0), 1)
        else:
            for i in range(len(run) - 1):
                out[run[i:i + 2]] = max(out.get(run[i:i + 2], 0), 2)
            # 单字仅作低权重补充（避免单字查询落空且不干扰二元词排序）
            for ch in set(run):
                out[ch] = max(out.get(ch, 0), 1)
    for w in WORD_RE.findall(s):
        out[w] = max(out.get(w, 0), 2 if len(w) > 1 else 1)
    return out


def add_field(bucket, text, weight):
    for tok, _ in tokens(text).items():
        bucket[tok] = min(6, bucket.get(tok, 0) + weight)


def field_str(v):
    if v is None:
        return ""
    if isinstance(v, list):
        return " ".join(field_str(x) for x in v)
    if isinstance(v, dict):
        return " ".join(field_str(x) for x in v.values())
    return str(v)


def doc_fields(cfg, it):
    _, _, _, _, key_f, title_f, sub_f, briefly_f = cfg
    return {
        "title": field_str(it.get(title_f)),
        "sub": field_str(it.get(sub_f)),
        "snippet": field_str(it.get(briefly_f)),
        "meta": " ".join(field_str(it.get(k)) for k in ("cat", "kind", "unit", "direction", "org", "region", "level", "owner", "owner_name", "en", "code", "id")),
        "body": " ".join(field_str(it.get(k)) for k in ("def", "analogy", "formula", "caliber", "pitfall", "what", "why", "scenario", "how", "keys", "pitfalls", "fields", "systems", "related")),
    }


def main():
    wiki = yaml.safe_load(WIKI.read_text(encoding="utf-8"))
    docs, postings = [], {}

    for cfg in SOURCES:
        src, dtype, tab, href_key, key_f, title_f, sub_f, _ = cfg
        for it in wiki.get(src, []) or []:
            f = doc_fields(cfg, it)
            bucket = {}
            add_field(bucket, f["title"], W_TITLE)
            add_field(bucket, f["sub"], W_TITLE)
            add_field(bucket, field_str(it.get(key_f)), W_TITLE)
            add_field(bucket, f["meta"], W_META)
            add_field(bucket, f["body"], W_BODY)
            idx = len(docs)
            docs.append({
                "t": dtype, "tab": tab, "k": href_key,
                "key": field_str(it.get(key_f)),
                "title": f["title"],
                "sub": f["sub"][:80],
                "snippet": f["snippet"][:160],
            })
            for tok, w in bucket.items():
                postings.setdefault(tok, []).append([idx, w])

    index = {tok: plist for tok, plist in sorted(postings.items())}
    obj = {
        "meta": {"version": "1.1", "docs": len(docs), "terms": len(index),
                 "postings": sum(len(v) for v in index.values()),
                 "sources": [c[0] for c in SOURCES]},
        "docs": docs,
        "index": index,
    }
    OUT.write_text("window.MFG_SEARCH_INDEX=" + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"build_search_index: {len(docs)} 条文档 / {len(index)} 个词项 / {obj['meta']['postings']} 条 posting → {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
