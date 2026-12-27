# -*- coding: utf-8 -*-
"""把 wiki_mfg 的人工知识源与系统清单交叉校验，输出：
  - data/wiki.yaml
  - app/wiki-data.js  (window.MFG_WIKI)
  - docs/附录-A..E 五篇由数据生成的参考文档（不覆盖手写文档）
"""
import json
import pathlib
import sys

import yaml

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import catalog_mfg as catalog  # noqa: E402
import wiki_mfg as w  # noqa: E402
import mdoc as M  # noqa: E402

TODAY = '2026-12-26'
VALID_IDS = {s['id'] for s in catalog.ALL}
CODE_BY_NAME = {name: code for code, name in catalog.CATEGORIES}


def _norm_std(code):
    return w.STANDARD_ALIASES.get(code, code)


def _norm_obj(name):
    return w.OBJECT_ALIASES.get(name, name)


def build():
    by_id = catalog.BY_ID
    kpi_sys, std_sys, obj_sys = {}, {}, {}
    for s in catalog.ALL:
        for k in s['kpis']:
            kpi_sys.setdefault(k, []).append(s['id'])
        for k in s['standards']:
            std_sys.setdefault(_norm_std(k), []).append(s['id'])
        for k in s['data_objects']:
            obj_sys.setdefault(_norm_obj(k), []).append(s['id'])

    errors, warns = [], []

    # ---- KPI ----
    kpis = []
    wiki_kpi_names = {k[0] for k in w.KPIS}
    for name in kpi_sys:
        if name not in wiki_kpi_names:
            errors.append(f'KPI 缺定义: {name}')
    seen = set()
    for i, (name, en, cat, formula, unit, direction, caliber, pitfall) in enumerate(w.KPIS, 1):
        if name in seen:
            errors.append(f'KPI 重复: {name}')
        seen.add(name)
        if name not in kpi_sys:
            warns.append(f'KPI 定义未在清单中出现（忽略）: {name}')
            continue
        kpis.append({'id': f'K-{len(kpis) + 1:02d}', 'name': name, 'en': en, 'cat': cat, 'formula': formula,
                     'unit': unit, 'direction': direction, 'caliber': caliber, 'pitfall': pitfall,
                     'systems': kpi_sys[name]})

    # ---- 标准 ----
    standards = []
    std_codes = list(std_sys.keys())
    wiki_std = {}
    for i, (code, name, org, region, level, what, why) in enumerate(w.STANDARDS, 1):
        if code in wiki_std:
            errors.append(f'标准重复: {code}')
        wiki_std[code] = (code, name, org, region, level, what, why)
    for code in std_codes:
        if code not in wiki_std:
            errors.append(f'标准缺定义: {code}')
    for code in wiki_std:
        if code not in std_sys:
            warns.append(f'标准定义未在清单中出现（忽略）: {code}')
            continue
        c, name, org, region, level, what, why = wiki_std[code]
        standards.append({'code': c, 'name': name, 'org': org, 'region': region, 'level': level,
                          'what': what, 'why': why, 'systems': std_sys[code]})
    # 排序：按关联系统数降序
    standards.sort(key=lambda x: (-len(x['systems']), x['code']))
    for i, s in enumerate(standards, 1):
        s['id'] = f'S-{i:02d}'

    # ---- 数据对象 ----
    objects = []
    wiki_obj_names = {o[0] for o in w.OBJECTS}
    for name in wiki_obj_names:
        if name not in obj_sys:
            warns.append(f'数据对象人工词条不在清单标签中: {name}')
    for name, en, kind, owner, defi, fields, pitfall in w.OBJECTS:
        if owner not in VALID_IDS:
            errors.append(f'数据对象归属系统不存在: {name} -> {owner}')
        objects.append({'id': f'O-{len(objects) + 1:02d}', 'name': name, 'en': en, 'kind': kind, 'owner': owner,
                        'owner_name': by_id.get(owner, {}).get('name', ''),
                        'def': defi, 'fields': [x.strip() for x in fields.split('/') if x.strip()],
                        'pitfall': pitfall, 'systems': obj_sys.get(name, [])})
    objects.sort(key=lambda x: (-len(x['systems']), x['id']))
    for i, o in enumerate(objects, 1):
        o['id'] = f'O-{i:02d}'

    # ---- 术语 ----
    glossary = []
    for i, row in enumerate(w.GLOSSARY, 1):
        row = list(row) + [''] * (6 - len(row))
        term, en, cat, defi, analogy, related = row[:6]
        ids = [x.strip() for x in str(related).split(',') if x.strip()]
        bad = [x for x in ids if x not in VALID_IDS]
        if bad:
            errors.append(f'术语关联系统不存在: {term} -> {bad}')
        glossary.append({'id': f'G-{i:03d}', 'term': term, 'en': en, 'cat': cat, 'def': defi,
                         'analogy': analogy, 'related': ids})

    # ---- 层级 / 大类 附上系统清单 ----
    layers = []
    for L in w.LAYERS:
        ids = [s['id'] for s in catalog.ALL if s['layer'] == L['code']]
        layers.append({**L, 'count': len(ids), 'systems': ids})
    cats = []
    for C in w.CATEGORY_META:
        ids = [s['id'] for s in catalog.ALL if CODE_BY_NAME.get(s['category'], s['category']) == C['code']]
        cats.append({**C, 'count': len(ids), 'systems': ids})

    # ---- 行业 / 模式 / 厂商 / 路线 / 角色 校验 ----
    def chk_ids(ids, where):
        bad = [x for x in ids if x not in VALID_IDS]
        if bad:
            errors.append(f'{where} 引用了不存在的系统: {bad}')

    industries = []
    for ind in w.INDUSTRIES:
        chk_ids(ind['must'], f'行业 {ind["key"]}')
        industries.append(dict(ind))

    patterns = []
    for i, (pid, name, scenario, how, keys, pitfalls, systems) in enumerate(w.PATTERNS, 1):
        ids = [x.strip() for x in systems.split(',') if x.strip()]
        chk_ids(ids, f'集成模式 {pid}')
        patterns.append({'id': pid, 'name': name, 'scenario': scenario, 'how': how, 'keys': keys,
                         'pitfalls': pitfalls, 'systems': ids})

    vendors = []
    for name, country, camp, tracks, products, note, fit in w.VENDORS:
        tracks_list = [x.strip() for x in tracks.split(',') if x.strip()]
        bad = [t for t in tracks_list if t not in {c['code'] for c in w.CATEGORY_META}]
        if bad:
            errors.append(f'厂商赛道不存在: {name} -> {bad}')
        vendors.append({'name': name, 'country': country, 'camp': camp, 'tracks': tracks_list,
                        'products': products, 'note': note, 'fit': fit})

    roadmap = []
    for (day, title, goal, tasks, output, systems, kind) in w.ROADMAP:
        chk_ids(systems, f'学习路线 Day {day}')
        roadmap.append({'day': day, 'week': 1 if day <= 6 else 2 if day <= 13 else 3 if day <= 19 else 4 if day <= 25 else 5,
                        'title': title, 'goal': goal, 'tasks': tasks, 'output': output, 'systems': systems, 'kind': kind})
    if [d['day'] for d in roadmap] != list(range(1, 31)):
        errors.append('学习路线必须连续覆盖 Day 1-30')

    roles = []
    for r in w.ROLES:
        chk_ids(r['must'], f'角色 {r["key"]}')
        kbad = [k for k in r['kpis'] if k not in kpi_sys]
        if kbad:
            errors.append(f'角色 {r["key"]} KPI 不存在: {kbad}')
        roles.append(dict(r))

    if errors:
        print('❌ 校验失败：')
        for e in errors:
            print('  -', e)
        raise SystemExit(1)

    wiki = {
        'meta': {
            'version': '1.0', 'updated_at': TODAY,
            'counts': {'layers': len(layers), 'categories': len(cats), 'glossary': len(glossary), 'kpis': len(kpis),
                       'objects': len(objects), 'standards': len(standards), 'industries': len(industries),
                       'patterns': len(patterns), 'vendors': len(vendors), 'roadmap_days': len(roadmap),
                       'roles': len(roles)},
            'note': '百科知识源由 scripts/wiki_mfg 人工编写，并与 180 个系统清单交叉校验（KPI/标准/数据对象与系统互链）；引用的指标公式为行业常见口径，企业落地时请以自身《指标定义》为准。',
            'data_mode': 'learning_simulation',
        },
        'layers': layers, 'categories': cats, 'glossary': glossary, 'kpis': kpis, 'objects': objects,
        'standards': standards, 'industries': industries, 'patterns': patterns, 'vendors': vendors,
        'weeks': w.ROADMAP_WEEKS, 'roadmap': roadmap, 'roles': roles,
    }
    return wiki, warns


def _write_app_js(wiki):
    js = 'window.MFG_WIKI = ' + json.dumps(wiki, ensure_ascii=False, separators=(',', ':')) + ';\n'
    (ROOT / 'app' / 'wiki-data.js').write_text(js, encoding='utf-8')


def _write_docs(wiki):
    """附录 A–E：用 mdoc 设计系统生成（Hero + 徽标 + callout + 目录 + 表格 + 页脚）。"""
    d = ROOT / 'docs'
    meta = wiki.get('meta', {})
    updated = meta.get('updated_at', TODAY)
    foot = f"本篇由 `scripts/build_wiki_data.py` + `scripts/mdoc.py` 从知识源自动生成（{updated}），请勿手改；要改请改 `scripts/wiki_mfg/` 后重跑 `scripts/build_all.py`。"

    # ---------- 附录 A 术语词典 ----------
    cats = {}
    for g in wiki['glossary']:
        cats.setdefault(g['cat'], []).append(g)
    A = M.hero("📖 附录 A · 制造业信息化术语词典（全量）",
               f"共 {len(wiki['glossary'])} 条术语，按 {len(cats)} 个知识域分组。每条给四样东西：英文、大白话解释、一个生活化比喻。看不懂行业黑话时，先来这里查。",
               [f"术语 {len(wiki['glossary'])} 条", f"分组 {len(cats)} 个", "交互版 app/glossary.html"])
    A += M.callout("tip", "怎么用这本词典", [
        "第一次接触制造业软件：先扫「基础认知」一组，把 ERP / MES / PLM / BOM / ISA-95 混个脸熟；",
        "开会听到不认识的缩写：直接搜本页（Ctrl+F）；",
        "想要更好体验：打开离线看板 `app/glossary.html`（可搜索、带分类筛选）。"])
    A += M.toc("本文目录", [(2, f"{cat}（{len(items)} 条）") for cat, items in cats.items()])
    for cat, items in cats.items():
        A += M.section(f"{cat}（{len(items)} 条）")
        A += M.table(["术语", "英文", "大白话解释", "打个比方"], [
            [f"**{g['term']}**", g['en'] or '—', g['def'], g['analogy']] for g in items])
    A += M.footer(foot)
    (d / '附录-A-术语词典全量.md').write_text(M.render(A), encoding='utf-8')

    # ---------- 附录 B 指标字典（平铺版：每个指标一块，不挤宽表格） ----------
    cats_b = {}
    for k in wiki['kpis']:
        cats_b.setdefault(k.get('cat') or '未分类', []).append(k)
    dirmap = {'up': '📈 越高越好', 'down': '📉 越低越好'}
    B = M.hero("📊 附录 B · 制造业指标字典（全量公式与口径）",
               f"共 {len(wiki['kpis'])} 个制造业核心指标，按 {len(cats_b)} 个知识域平铺成卡片块：每个指标给公式、单位与方向、口径说明、最常见的算错方式、相关系统。指标是项目的验收尺子，口径不统一，后面全是扯皮。",
               [f"指标 {len(wiki['kpis'])} 个", f"分组 {len(cats_b)} 个", "含公式 + 口径 + 误区", "交互版 app/glossary.html#kpi"])
    B += M.callout("warn", "先对齐口径再用", "公式为行业通行口径，不同企业边界不同；落地前务必形成企业自己的《指标定义》，把公式、分子分母、数据来源、刷新频率四方会签。")
    B += M.callout("tip", "三个最常用的先记住", [
        "**OEE** = 可用率(A) × 性能率(P) × 质量率(Q)，衡量设备综合效率；",
        "**一次交检合格率（FPY）** = 首次送检即合格的批次 ÷ 送检总批次，衡量过程质量；",
        "**订单准时交付率（OTD）** = 按客户要求日期交付的订单 ÷ 总订单，衡量交付能力。"])
    B += M.toc("本文目录", [(2, f"{cat}（{len(items)} 个）") for cat, items in cats_b.items()])
    for cat, items in cats_b.items():
        B += M.section(f"{cat}（{len(items)} 个）")
        for k in items:
            title = f"{k['name']}" + (f"（{k['en']}）" if k.get('en') else "")
            B += ["", f"### 📐 {title}", ""]
            B += M.chips([f"单位 {k['unit']}", dirmap.get(k['direction'], k['direction']), k.get('id', '')])
            B += [f"- **🧮 公式**：{k['formula']}"]
            B += [f"- **🧭 口径说明**：{k['caliber']}"]
            B += [f"- **⚠️ 常见误区**：{k['pitfall']}"]
            if k.get('systems'):
                B += [f"- **🧩 相关系统**：{'、'.join(f'`{x}`' for x in k['systems'])}"]
            B += [""]
    B += M.section("🧭 相关入口")
    B += M.table(["入口", "说明"], [
        ["`app/glossary.html#kpi`", "可搜索的指标卡片（含公式与坑）"],
        ["`app/lab.html`", "交互实验室：亲手算一遍 OEE、安全库存 / 再订货点"],
        ["`docs/00-制造业软件全景知识地图.md`", "全景知识地图总入口"]])
    B += M.footer(foot)
    (d / '附录-B-指标字典全量.md').write_text(M.render(B), encoding='utf-8')

    # ---------- 附录 C 数据对象 ----------
    C = M.hero("🗂️ 附录 C · 核心数据对象字典",
               f"共 {len(wiki['objects'])} 个数据对象：定义、类型、主责系统、关键字段、常见坑。系统之间对不对得平，最后都落到这些对象上。",
               [f"对象 {len(wiki['objects'])} 个", "含主责 / 字段 / 易错点", "交互版 app/glossary.html#obj"])
    C += M.callout("tip", "数据对象是什么", "业务在系统里流转的「名词」：工单、物料、批次、BOM、检验单…… 每个对象只认一个主责系统（数据源头），其它系统只能引用，不能自造，否则就出现「一物多码」。")
    C += M.section("📋 全部数据对象总表")
    C += M.table(["对象", "类型", "主责系统", "定义", "关键字段", "⚠️ 常见坑"], [
        [f"**{o['name']}**", o['kind'], f"{o['owner']} {o['owner_name']}", o['def'], '、'.join(o['fields']), o['pitfall']]
        for o in wiki['objects']])
    C += M.section("🧭 相关入口")
    C += M.table(["入口", "说明"], [
        ["`app/glossary.html#obj`", "可搜索的数据对象卡片"],
        ["`docs/核心数据对象与主数据.md`", "主数据治理专题（谁说了算、怎么编码、怎么分发）"],
        ["`data/knowledge_graph.yaml`", "对象与系统的 owns_object 关系图"]])
    C += M.footer(foot)
    (d / '附录-C-数据对象字典.md').write_text(M.render(C), encoding='utf-8')

    # ---------- 附录 D 标准合规 ----------
    D = M.hero("📜 附录 D · 合规与标准清单（全量）",
               f"共 {len(wiki['standards'])} 项标准与法规：全称、发布组织、适用范围、约束力、管什么、为什么和你有关。",
               [f"标准 {len(wiki['standards'])} 项", "含为什么和你有关", "交互版 app/glossary.html#std"])
    D += M.callout("note", "约束力分三档", ["**强制法规**：不合规不能开业 / 不能交付（如 GMP、等保）；", "**行业准入**：客户审厂、招投标的硬门槛（如 IATF 16949、AS9100）；", "**推荐 / 参考标准**：国际通行口径，用来统一语言（如 ISA-95、ISO 22400）。"])
    D += M.section("📋 全部标准总表")
    D += M.table(["标准", "全称", "发布组织", "适用", "约束力", "管什么", "为什么和你有关"], [
        [f"**{s['code']}**", s['name'], s['org'], s['region'], s['level'], s['what'], s['why']]
        for s in wiki['standards']])
    D += M.section("🧭 相关入口")
    D += M.table(["入口", "说明"], [
        ["`app/glossary.html#std`", "可搜索的标准卡片"],
        ["`docs/合规与标准清单.md`", "按行业与建设阶段组织的标准专题"]])
    D += M.footer(foot)
    (d / '附录-D-标准合规清单.md').write_text(M.render(D), encoding='utf-8')

    # ---------- 附录 E 厂商名录 ----------
    E = M.hero("🏢 附录 E · 制造业软件厂商名录（本地图）",
               f"共 {len(wiki['vendors'])} 家国内外制造业软件厂商：国家、阵营、赛道、代表产品、一句话定位、适合谁。",
               [f"厂商 {len(wiki['vendors'])} 家", "国际 + 国产 + 开源", "交互版 app/vendors.html"])
    E += M.callout("warn", "名录 ≠ 推荐", "本名录是行业常见代表的整理（学习用，非推荐排名）；实际选型务必做 POC 验证 + TCO 测算 + 客户案例回访。")
    E += M.section("📋 全部厂商总表")
    E += M.table(["厂商", "国家", "阵营", "赛道", "代表产品", "一句话定位", "适合谁"], [
        [f"**{v['name']}**", v['country'], v['camp'], ' / '.join(v['tracks']), v['products'], v['note'], v['fit']]
        for v in wiki['vendors']])
    E += M.section("🧭 相关入口")
    E += M.table(["入口", "说明"], [
        ["`app/vendors.html`", "按 12 大类赛道聚合的厂商格局看板"],
        ["`docs/08-项目实施方法论.md` 第 2 节", "选型与 POC 怎么做"]])
    E += M.footer(foot)
    (d / '附录-E-厂商名录.md').write_text(M.render(E), encoding='utf-8')


def main():
    wiki, warns = build()
    (ROOT / 'data' / 'wiki.yaml').write_text(yaml.safe_dump(wiki, allow_unicode=True, sort_keys=False, width=1000), encoding='utf-8')
    _write_app_js(wiki)
    _write_docs(wiki)
    print('wiki 构建完成：', wiki['meta']['counts'])
    for x in warns:
        print('  warn:', x)


if __name__ == '__main__':
    main()