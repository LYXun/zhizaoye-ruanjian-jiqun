# -*- coding: utf-8 -*-
"""文档排版美化：统一给 docs/*.md、docs/模板/*.md、README.md 加「文档外壳」
- 规范化段落/表格/代码块/列表/引用之间的空行
- H2 标题自动配一个主题 emoji
- 正文前插入「🗺️ 本文目录」（GitHub 风格锚点，docs.html 会改用右侧悬浮目录）
- 文末追加「🧭 文档导航」（上一篇 / 总入口 / 下一篇）
- 所有追加块用 <!-- bf:xxx --> 包裹，可重复运行（幂等）
用法: python scripts/beautify_docs.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"

ORDER = [
    "00-制造业软件全景知识地图.md",
    "30天学习路线.md",
    "08-项目实施方法论.md",
    "09-新手30问.md",
    "行业解决方案差异.md",
    "核心数据对象与主数据.md",
    "集成场景与接口模式.md",
    "合规与标准清单.md",
    "集群建设方案蓝图-v1.0.md",
    "公开资源与知识图谱建设说明.md",
    "单系统建设档案规范.md",
    "全量建设文档矩阵.md",
    "一键构建与运维手册.md",
    "附录-A-术语词典全量.md",
    "附录-B-指标字典全量.md",
    "附录-C-数据对象字典.md",
    "附录-D-标准合规清单.md",
    "附录-E-厂商名录.md",
]

EMOJI_RULES = [
    (r"本文目录", ""),
    (r"文档导航", ""),
    (r"反直觉|真相|误区|最容易想当然", "💡"),
    (r"30\s*问|问答|问题|FAQ", "❓"),
    (r"先上|优先|顺序|节奏|路线|学习|30\s*天", "🚀"),
    (r"钱|成本|预算|报价|ROI|投入", "💰"),
    (r"坑|翻车|风险", "⚠️"),
    (r"趋势|未来|演进|展望", "🔭"),
    (r"厂商|格局|市场|玩家|选型", "🏢"),
    (r"指标|KPI|度量", "📊"),
    (r"标准|合规|法规|认证", "📜"),
    (r"对象|主数据|字典", "🗂️"),
    (r"术语|词典|词汇|名词", "📖"),
    (r"接口|集成|对接", "🔌"),
    (r"实施|方法论|落地|项目", "🛠️"),
    (r"模板|清单|矩阵|checklist", "📋"),
    (r"附录|全量", "📎"),
    (r"行业", "🏭"),
    (r"数据.*流|链路|主线|依赖|图谱", "🔀"),
    (r"架构|全景|七层|分层|地图|总览", "🏗️"),
    (r"岗位|角色|组织|团队|人", "👥"),
    (r"直觉|是什么|定义|认识|入门", "🧭"),
    (r"案例|实战|示例|演练|实验", "🧪"),
    (r"总结|结语|写在最后|收尾|回顾", "🎯"),
]

M = "<!-- bf:%s -->"
END = "<!-- /bf:%s -->"


def block(kind: str, body: str) -> str:
    return f"{M % kind}\n{body.strip()}\n{END % kind}"


def strip_blocks(text: str) -> str:
    for k in ("toc", "nav"):
        text = re.sub(re.escape(M % k) + r".*?" + re.escape(END % k) + r"\n?", "", text, flags=re.S)
    return text


def slugify(t: str) -> str:
    t = t.strip().lower()
    t = re.sub(r"[^\w\u4e00-\u9fff\-\s]", "", t)
    t = re.sub(r"\s+", "-", t).strip("-")
    return t


def add_emoji(text: str) -> str:
    m = re.match(r"^((?:\d+(?:\.\d+)*\.?)\s*)?(.*)$", text)
    num, body = (m.group(1) or ""), m.group(2).strip()
    if not body:
        return text
    first = body[0]
    if not re.match(r"[\w\u4e00-\u9fff]", first):
        return text  # 已有 emoji / 符号开头，不重复加
    for pat, em in EMOJI_RULES:
        if em and re.search(pat, body):
            return f"{num}{em} {body}"
    return f"{num}📌 {body}"


def is_fence(s: str) -> bool:
    return s.strip().startswith("```")


def is_table(s: str) -> bool:
    return bool(re.match(r"^\s*\|.*\|\s*$", s))


def normalize_spacing(lines):
    out = []
    in_code = False
    prev = ""

    def blank():
        if out and out[-1] != "":
            out.append("")

    for raw in lines:
        ln = raw.rstrip()
        if is_fence(ln):
            blank()
            out.append(ln)
            in_code = not in_code
            prev = "fence"
            continue
        if in_code:
            out.append(ln)
            prev = "code"
            continue
        if ln.strip() == "":
            if out and out[-1] != "":
                out.append("")
            prev = ""
            continue
        # 标题前空行
        if re.match(r"^#{1,4}\s", ln):
            blank()
            out.append(ln)
            prev = "h"
            continue
        # 分隔线前后空行
        if re.match(r"^\s*---+\s*$", ln):
            blank()
            out.append(ln)
            blank()
            prev = "hr"
            continue
        # 表格：连续块前后空行
        if is_table(ln):
            if prev != "table":
                blank()
            out.append(ln)
            prev = "table"
            continue
        if prev == "table":
            blank()
        # 引用前空行
        if re.match(r"^>\s?", ln):
            if prev not in ("quote", "q-cont"):
                blank()
            out.append(ln)
            prev = "quote"
            continue
        # 列表前空行
        if re.match(r"^\s*[-*+]\s+", ln) or re.match(r"^\s*\d+[.)]\s+", ln):
            if prev not in ("li",):
                blank()
            out.append(ln)
            prev = "li"
            continue
        if prev == "li" and re.match(r"^\s{2,}\S", ln):
            out.append(ln)  # 列表续行
            continue
        if prev in ("hr", "h", "fence", ""):
            out.append(ln)
        else:
            out.append(ln)
        prev = "p"
    return out


def callout_touch(lines):
    """给以关键词开头的引用块首行加 emoji 标签（已带 emoji 的跳过）"""
    out = []
    for ln in lines:
        m = re.match(r"^>\s*(注意|警告|避坑|风险|坑)[：:]\s*(.+)$", ln)
        if m:
            ln = f"> ⚠️ **{m.group(1)}**｜{m.group(2)}"
        else:
            m = re.match(r"^>\s*(提示|技巧|建议|窍门)[：:]\s*(.+)$", ln)
            if m:
                ln = f"> 💡 **{m.group(1)}**｜{m.group(2)}"
            else:
                m = re.match(r"^>\s*(用法|适用|说明|填写说明)[：:]\s*(.+)$", ln)
                if m:
                    ln = f"> 📌 **{m.group(1)}**｜{m.group(2)}"
                else:
                    m = re.match(r"^>\s*(交互版|配套交互版|配套|入口)[：:]\s*(.*)$", ln)
                    if m:
                        ln = f"> 🔗 **{m.group(1)}**｜{m.group(2)}".rstrip("｜")
        out.append(ln)
    return out


def heading_emoji(lines):
    out, in_code = [], False
    for ln in lines:
        if is_fence(ln):
            in_code = not in_code
        if not in_code and re.match(r"^##\s+", ln):
            ln = "## " + add_emoji(ln[3:].strip())
        out.append(ln)
    return out


def build_toc(lines):
    entries, seen = [], {}
    in_code = False
    for ln in lines:
        if is_fence(ln):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = re.match(r"^(#{2,3})\s+(.*)$", ln)
        if not m:
            continue
        lvl, txt = len(m.group(1)), m.group(2).strip()
        if "本文目录" in txt or "文档导航" in txt:
            continue
        s = slugify(txt)
        if s in seen:
            seen[s] += 1
            s = f"{s}-{seen[s] - 1}"
        else:
            seen[s] = 0
        entries.append((lvl, txt, s))
    return entries


def render_toc(entries):
    h2n = sum(1 for l, _, _ in entries if l == 2)
    h3n = sum(1 for l, _, _ in entries if l == 3)
    if h2n < 2:
        return ""
    show_h3 = h3n <= 18
    rows = []
    for lvl, txt, s in entries:
        if lvl == 2:
            rows.append(f"- [{txt}](#{s})")
        elif show_h3:
            rows.append(f"  - [{txt}](#{s})")
    return block("toc", "## 🗺️ 本文目录\n\n" + "\n".join(rows))


def title_map():
    titles = {}
    for fn in ORDER:
        p = DOCS / fn
        if not p.exists():
            continue
        t = fn.replace(".md", "")
        for ln in p.read_text(encoding="utf-8").splitlines():
            if ln.startswith("# "):
                t = ln[2:].strip()
                break
        titles[fn] = t
    return titles


def render_nav(fn: str, titles):
    if fn not in ORDER:
        return ""
    i = ORDER.index(fn)
    parts = []
    if i > 0 and ORDER[i - 1] in titles:
        parts.append(f"⬅️ 上一篇：[{titles[ORDER[i - 1]]}]({ORDER[i - 1]})")
    else:
        parts.append("🏠 [返回总入口 README](../README.md)")
    if i > 0:
        parts.append("🏠 [总入口](../README.md)")
    else:
        parts.append("🚀 [30 天学习路线](30天学习路线.md)")
    if i < len(ORDER) - 1 and ORDER[i + 1] in titles:
        parts.append(f"➡️ 下一篇：[{titles[ORDER[i + 1]]}]({ORDER[i + 1]})")
    else:
        parts.append("🧪 [交互实验室](../app/lab.html) · [文档中心](../app/docs.html)")
    return block("nav", "---\n\n**🧭 文档导航**　" + "　｜　".join(parts))


def process(path: Path, titles, is_readme=False):
    fn = path.name
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    text = strip_blocks(text)
    lines = text.split("\n")

    lines = heading_emoji(lines)
    lines = callout_touch(lines)
    lines = normalize_spacing(lines)

    # 去掉首尾多余空行
    while lines and lines[0] == "":
        lines.pop(0)
    while lines and lines[-1] == "":
        lines.pop()

    has_toc = any(ln.startswith("## ") and "本文目录" in ln for ln in lines)
    has_nav = any("文档导航" in ln for ln in lines[-25:])
    toc = "" if (is_readme or has_toc) else render_toc(build_toc(lines))
    if toc:
        # 插入点：H1 之后、第一段导语（blockquote）与紧随的第一个 --- 之后
        idx = 0
        for i, ln in enumerate(lines[:60]):
            if ln.strip() == "---" and i > 0:
                idx = i + 1
                break
        if not idx:
            for i, ln in enumerate(lines[:20]):
                if i > 0 and not ln.startswith(">") and ln.strip() != "" and not ln.startswith("# "):
                    idx = i
                    break
        lines = lines[:idx] + ["", toc, ""] + lines[idx:]

    nav = "" if (is_readme and has_nav) else (render_nav(fn, titles) if not is_readme else block(
        "nav",
        "---\n\n**📚 延伸阅读**　🗺️ [全景知识地图](docs/00-制造业软件全景知识地图.md)　｜　🚀 [30 天学习路线](docs/30天学习路线.md)　｜　🛠️ [实施方法论](docs/08-项目实施方法论.md)　｜　❓ [新手 30 问](docs/09-新手30问.md)　｜　🖥️ [离线看板入口](app/index.html)",
    ))
    if nav:
        lines = lines + ["", nav]

    out = "\n".join(lines)
    out = re.sub(r"\n{3,}", "\n\n", out).strip() + "\n"
    path.write_text(out, encoding="utf-8")
    return len(toc) > 0


def main():
    titles = title_map()
    n = 0
    files = [ROOT / "README.md"] + [DOCS / fn for fn in ORDER if (DOCS / fn).exists()]
    for f in files:
        if not f.exists():
            continue
        process(f, titles, is_readme=(f.name == "README.md"))
        n += 1
    # 模板：只做间距规范化 + 回链
    tpl_dir = DOCS / "模板"
    for f in sorted(tpl_dir.glob("*.md")):
        text = f.read_text(encoding="utf-8").replace("\r\n", "\n")
        text = strip_blocks(text)
        lines = normalize_spacing(callout_touch(text.split("\n")))
        out = "\n".join(lines).strip() + "\n"
        out += "\n" + block("nav", "---\n\n**🧭 模板导航**　📖 [配套方法论文档](../08-项目实施方法论.md)　｜　📋 [全部模板目录](README.md)　｜　🏠 [总入口](../../README.md)") + "\n"
        f.write_text(re.sub(r"\n{3,}", "\n\n", out), encoding="utf-8")
        n += 1
    # 模板目录说明
    tpl_readme = tpl_dir / "README.md"
    if not tpl_readme.exists():
        rows = []
        desc = {
            "01": ("立项可研模板", "立项审批：痛点量化、ROI、预算与里程碑"),
            "02": ("需求规格说明书模板", "蓝图与需求：业务流程、功能清单、接口与验收标准"),
            "03": ("接口集成说明书模板", "接口清单、字段映射、频率、失败重试与对账"),
            "04": ("数据字典与主数据模板", "主数据编码规则、字段口径、清洗与责任矩阵"),
            "05": ("测试验收方案模板", "UAT 用例、异常场景、缺陷分级与签字验收"),
            "06": ("上线切换与运维交接模板", "切换步骤、回退预案、上线值守与运维交接"),
        }
        for f in sorted(tpl_dir.glob("0*.md")):
            k = f.name[:2]
            name, d = desc.get(k, (f.stem, ""))
            rows.append(f"| [{name}]({f.name}) | {d} |")
        tpl_readme.write_text(
            "# 📋 文档模板目录（6 份，直接复制填写）\n\n"
            "> 📌 **用法**｜项目里每个系统都按这 6 份文档走一遍，覆盖「立项 → 需求 → 接口 → 数据 → 验收 → 上线」全流程，与 `docs/08-项目实施方法论.md` 的 9 个阶段一一对应。\n\n"
            "| 模板 | 适用场景 |\n|---|---|\n" + "\n".join(rows) + "\n\n"
            + block("nav", "---\n\n**🧭 模板导航**　📖 [配套方法论文档](../08-项目实施方法论.md)　｜　🗺️ [全景知识地图](../00-制造业软件全景知识地图.md)　｜　🏠 [总入口](../../README.md)") + "\n",
            encoding="utf-8",
        )
        n += 1
    print(f"beautify_docs: {n} 篇文档已统一排版外壳")


if __name__ == "__main__":
    main()