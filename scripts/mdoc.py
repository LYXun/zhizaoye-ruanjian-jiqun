# -*- coding: utf-8 -*-
"""mdoc —— 制造业软件集群的 Markdown 设计系统（所有生成器共用）

目标：让「程序生成出来的每一篇 .md」天然具备统一、好看的版式：
  · 头部 Hero：H1 + 一句话定位 callout + 徽标行（chips）
  · 语义化 callout：💡提示 / ⚠️避坑 / 📌说明 / 🔗入口 / ✅清单
  · 表格、目录（带锚点）、进度条、卡片列表、导航页脚
  · 章节标题带 emoji，层级一致

用法（生成器里）:
    from mdoc import *
    L = hero("🏭 M3-01 制造执行系统（MES）", "一句话定位…", ["L3 制造运营层", "P0"])
    L += callout("tip", "选型建议", "先定清楚 MES 做哪五件事…")
    L += section("1. 🩹 业务痛点 → 系统价值") + bullets([...])
    write(path, L)
"""
import re

# ---------------- 基础 ----------------
def slugify(t: str) -> str:
    t = t.strip().lower()
    t = re.sub(r"[^\w\u4e00-\u9fff\-\s]", "", t)
    t = re.sub(r"\s+", "-", t).strip("-")
    return t


def h1(title: str):
    return [f"# {title}", ""]


def hero(title: str, quote: str = "", badges=None, title_prefix: str = None):
    """H1 + 导语 blockquote（含徽标 chips 行）"""
    L = [f"# {title}", ""]
    if quote or badges:
        L.append(f"> {quote}" if quote else ">")
        if badges:
            L.append(">")
            L.append("> " + "　".join(f"`{b}`" for b in badges))
        L.append("")
    return L


def chips(items):
    """一行行内徽标（用 · 分隔，适合放在 callout 内或段落后）"""
    return [" · ".join(f"**{x}**" for x in items), ""]


def section(title: str):
    return ["", f"## {title}", ""]


def sub(title: str):
    return ["", f"### {title}", ""]


def para(text: str):
    return [text, ""]


def callout(kind: str, title: str, body):
    """语义化提示框
    kind: tip(💡琥珀) / warn(⚠️红) / note(📌紫) / link(🔗青) / ok(✅绿)
    body 可为 str 或 list[str]
    """
    icons = {"tip": "💡", "warn": "⚠️", "note": "📌", "link": "🔗", "ok": "✅"}
    ic = icons.get(kind, "📌")
    lines = body if isinstance(body, (list, tuple)) else [body]
    out = [f"> {ic} **{title}**｜{lines[0]}" if lines else f"> {ic} **{title}**"]
    for b in lines[1:]:
        out.append(f"> {b}" if b else ">")
    out.append("")
    return out


def table(headers, rows, empty: str = "—"):
    rows = [["" if c is None else str(c) for c in r] for r in rows]
    out = ["| " + " | ".join(str(h) for h in headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        r = (r + [""] * len(headers))[: len(headers)]
        out.append("| " + " | ".join(c if c.strip() else empty for c in r) + " |")
    out.append("")
    return out


def bullets(items, icon: str = ""):
    pre = (icon + " ") if icon else ""
    return [f"- {pre}{x}" for x in items] + [""]


def checks(items):
    return [f"- [ ] {x}" for x in items] + [""]


def numbered(items):
    return [f"{i}. {x}" for i, x in enumerate(items, 1)] + [""]


def toc(title: str, entries):
    """entries: list[(level:int, text:str)]，返回带锚点的目录"""
    used, out = {}, [f"## 🗺️ {title}", ""]
    for lv, txt in entries:
        s = slugify(txt)
        if s in used:
            used[s] += 1
            s = f"{s}-{used[s] - 1}"
        else:
            used[s] = 0
        out.append(("  " * (lv - 2)) + f"- [{txt}](#{s})")
    out.append("")
    return out


def mermaid(code: str):
    return ["```mermaid", code.strip(), "```", ""]


def progress_bar(pct: int, width: int = 12) -> str:
    pct = max(0, min(100, int(pct)))
    n = round(pct / 100 * width)
    return "█" * n + "░" * (width - n) + f" {pct}%"


def footer(note: str):
    return ["", "---", "", f"*{note}*", ""]


# ---------------- 业务语义映射 ----------------
PRIORITY_BADGE = {"P0": "🔴 P0 必建基础", "P1": "🟠 P1 重要提升", "P2": "⚪ P2 锦上添花"}
STATUS_ICON = {
    "已上线": "🟢", "验收中": "🟢", "试运行": "🟡", "试点中": "🟡", "建设中": "🔵",
    "实施中": "🔵", "选型中": "🟣", "立项中": "⚪", "规划中": "⚪", "未开始": "⚪",
}
STAGE_STATUS = {
    "未开始": "⬜ 未开始", "编制中": "🟡 编制中", "已评审": "🔵 已评审",
    "已归档": "✅ 已归档",
}
DIR_BADGE = {"up": "📈 越高越好", "down": "📉 越低越好"}


def status_badge(status: str) -> str:
    return f"{STATUS_ICON.get(status, '⚪')} {status}"

def render(lines):
    """拼接行列表并规范化空行（最多保留一个空行）"""
    t = "\n".join(lines)
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip() + "\n"
