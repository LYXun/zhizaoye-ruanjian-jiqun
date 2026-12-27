# -*- coding: utf-8 -*-
"""生成 systems/<id>/ 四件套建设档案（README.md / docs/README.md / data/README.md / files/README.md）与 systems/README.md。

全部版式由 scripts/mdoc.py（Markdown 设计系统）产出：Hero + 徽标、30 秒读懂卡、目录、
语义 callout、Mermaid 上下游图、checklist、导航页脚。内容全部由 data/systems.yaml +
data/wiki.yaml + data/knowledge_graph.yaml 派生，保证与台账一致。
"""
import pathlib
import sys

import yaml

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import mdoc as M  # noqa: E402

DOC_STAGES = [
    ('① 立项与可研', '模板/01-立项可研模板.md', '业务痛点量化、ROI 测算、预算与里程碑', '业务负责人 + IT 项目经理'),
    ('② 需求规格', '模板/02-需求规格说明书模板.md', '业务流程现状图→未来流程图、功能清单、角色与权限、验收标准', '业务分析师 + 关键用户'),
    ('③ 接口集成', '模板/03-接口集成说明书模板.md', '上下游接口清单、字段映射、触发频率、异常处理与对账', '集成工程师 + 上游/下游系统负责人'),
    ('④ 数据字典与主数据', '模板/04-数据字典与主数据模板.md', '核心数据对象、字段、编码规则、主数据来源与清洗计划', '数据 Owner + 主数据管理员'),
    ('⑤ 测试验收', '模板/05-测试验收方案模板.md', '单元/集成/UAT 用例、数据准备、验收标准与签字', '测试负责人 + 业务验收人'),
    ('⑥ 上线切换', '模板/06-上线切换与运维交接模板.md', '切换方案、应急预案、培训与考试、上线后 30 天跟踪指标', '项目经理 + 运维负责人'),
]


def rel(path, up=2):
    return '../' * up + path


def build():
    systems_doc = yaml.safe_load((ROOT / 'data' / 'systems.yaml').read_text(encoding='utf-8'))
    wiki = yaml.safe_load((ROOT / 'data' / 'wiki.yaml').read_text(encoding='utf-8'))
    kg = yaml.safe_load((ROOT / 'data' / 'knowledge_graph.yaml').read_text(encoding='utf-8'))
    systems = systems_doc['systems']
    by_sys = kg['bySystem']
    updated = systems_doc['meta']['updated_at']
    obj_by_name = {o['name']: o for o in wiki['objects']}
    kpi_by_name = {k['name']: k for k in wiki['kpis']}
    cat_by_code = {c['code']: c for c in wiki['categories']}

    base = ROOT / 'systems'
    base.mkdir(exist_ok=True)
    written = 0

    # 同大类兄弟系统（用于上一篇/下一篇）
    siblings = {}
    for s in systems:
        siblings.setdefault(s['category'], []).append(s)

    for s in systems:
        sid = s['id']
        d = base / sid
        (d / 'docs').mkdir(parents=True, exist_ok=True)
        (d / 'data').mkdir(parents=True, exist_ok=True)
        (d / 'files').mkdir(parents=True, exist_ok=True)
        pack = by_sys[sid]
        p = s['project']
        sibs = siblings[s['category']]
        idx = [x['id'] for x in sibs].index(sid)
        prev_sib = sibs[idx - 1] if idx > 0 else None
        next_sib = sibs[idx + 1] if idx < len(sibs) - 1 else None

        # =========================================================
        # 1) README.md —— 系统总览身份证
        # =========================================================
        badges = [
            s['layer_name'],
            f"{s['category']} {s['category_name']}",
            M.PRIORITY_BADGE.get(s['priority'], s['priority']),
            f"{M.status_badge(p['status'])} · {p['progress']}%",
            f"⏱ {s['weeks']}",
            f"💰 {s['budget']}",
        ]
        L = M.hero(f"🏭 {sid} {s['name']}（{s['abbr']}）", s['description'], badges)

        L += M.section("⚡ 30 秒读懂")
        roles_txt = '、'.join(r['name'] for r in pack.get('roles', [])) or '—'
        L += M.table(
            ["维度", "说明"],
            [
                ["🎯 它是做什么的", s['description']],
                ["🩹 不解决会怎样", '；'.join(s['pain_points'])],
                ["🧩 核心抓手", '、'.join(s['functions'])],
                ["🔌 在系统中的位置", f"上游 {len(pack['upstream'])} 个 · 下游 {len(pack['downstream'])} 个（见第 3 节）"],
                ["📊 用什么衡量", '、'.join(f"**{k['name']}**" for k in pack.get('kpis_info', [])) or '—'],
                ["👥 谁天天在用它", roles_txt],
                ["📦 核心数据对象", '、'.join(o['name'] for o in pack.get('objects_info', [])) or '、'.join(s['data_objects']) or '—'],
                ["🗓 建设进度（模拟）", f"`{M.progress_bar(p['progress'])}`　{M.status_badge(p['status'])} · {p['phase']}"],
                ["🧭 下一步里程碑（模拟）", p['milestone']],
                ["🏢 归口部门（模拟）", p['owner']],
            ],
        )

        # 目录
        toc_entries = [
            (2, "⚡ 30 秒读懂"),
            (2, "1. 🩹 业务痛点 → 系统价值"),
            (2, "2. 🧩 核心功能（能做什么）"),
            (2, "3. 🔌 上下游关系（数据从哪来、到哪去）"),
            (3, "3.1 一张图看懂上下游"),
            (3, "3.2 上游系统"),
            (3, "3.3 下游系统"),
            (2, "4. 🗂️ 核心数据对象"),
            (2, "5. 📊 关键指标（如何衡量成败）"),
            (2, "6. 📜 标准与合规"),
            (2, "7. 🏢 厂商与选型要点"),
            (2, "8. ⚠️ 常见坑（踩过的都懂）"),
            (2, "9. 🔀 它出现在哪些业务链路里"),
            (2, "10. 📚 公开学习资源（已验证可访问）"),
            (2, "11. 🧭 档案导航与在线入口"),
        ]
        L += M.toc("本文目录", toc_entries)

        # 1 痛点
        L += M.section("1. 🩹 业务痛点 → 系统价值")
        if len(s['pain_points']) == 1:
            L += M.callout("warn", "核心痛点", s['pain_points'][0])
        else:
            L += M.bullets(s['pain_points'], "🩹")

        # 2 功能
        L += M.section("2. 🧩 核心功能（能做什么）")
        L += M.table(["序号", "核心功能", "验收时可以怎么问"], [
            [f"{i:02d}", f, "「这个功能谁在用？用完产出哪张单据/哪条数据？」"] for i, f in enumerate(s['functions'], 1)
        ])

        # 3 上下游
        L += M.section("3. 🔌 上下游关系（数据从哪来、到哪去）")
        L += M.sub("3.1 一张图看懂上下游")
        if pack['upstream'] or pack['downstream']:
            mm = ["flowchart LR"]
            if pack['upstream']:
                mm.append('  subgraph SUP["⬆️ 上游：给我数据 / 指令"]')
                mm.append("    direction TB")
                for i, u in enumerate(pack['upstream']):
                    mm.append(f'    u{i}["{u["id"]} {u["name"]}（{u["abbr"]}）"]')
                mm.append("  end")
            mm.append(f'  ME(["{sid} {s["abbr"]}"]):::me')
            if pack['downstream']:
                mm.append('  subgraph DN["⬇️ 下游：消费我的输出"]')
                mm.append("    direction TB")
                for i, dn in enumerate(pack['downstream']):
                    mm.append(f'    d{i}["{dn["id"]} {dn["name"]}（{dn["abbr"]}）"]')
                mm.append("  end")
            for i in range(len(pack['upstream'])):
                mm.append(f"  u{i} --> ME")
            for i in range(len(pack['downstream'])):
                mm.append(f"  ME --> d{i}")
            mm.append("  classDef me fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#78350f;")
            L += M.mermaid("\n".join(mm))
            L += M.callout("note", "怎么看这张图", "箭头方向 = 数据/指令的流向；左边是「喂给我」的系统，右边是「靠我吃饭」的系统。实际项目里每条边都要落成具体接口（API / 中间表 / 文件 / MQ），并在《接口集成说明书》登记。")
        else:
            L += M.callout("note", "位置说明", "本系统在知识图谱中没有上下游边，通常是数据源头、边缘采集或独立工具型系统。")

        L += M.sub("3.2 上游系统")
        if pack['upstream']:
            L += M.table(["上游系统", "层级", "关系"], [
                [f"[{u['id']} {u['name']}（{u['abbr']}）](../{u['id']}/README.md)", u['layer'], f"`{u['id']}` → `{sid}`"] for u in pack['upstream']
            ])
        else:
            L += M.callout("link", "无上游", "数据源头 / 边缘系统，直接对接设备或外部数据。")
        L += M.sub("3.3 下游系统")
        if pack['downstream']:
            L += M.table(["下游系统", "层级", "关系"], [
                [f"[{dn['id']} {dn['name']}（{dn['abbr']}）](../{dn['id']}/README.md)", dn['layer'], f"`{sid}` → `{dn['id']}`"] for dn in pack['downstream']
            ])
        else:
            L += M.callout("link", "无下游", "链路末端 / 仅被查询的系统。")

        # 4 数据对象
        L += M.section("4. 🗂️ 核心数据对象")
        if pack['objects_info']:
            L += M.table(["数据对象", "类型", "通俗解释"], [
                [f"**{o['name']}**", o['kind'], o['def']] for o in pack['objects_info']
            ])
            L += M.callout("link", "字段与易错点", "字段清单、主责系统、常见踩坑见 [`data/README.md`](data/README.md) 与 `docs/附录-C-数据对象字典.md`。")
        else:
            L += M.para("本系统涉及的标签对象：" + ('、'.join(s['data_objects']) if s['data_objects'] else '无') + "。详见 `data/README.md`。")

        # 5 指标
        L += M.section("5. 📊 关键指标（如何衡量成败）")
        if pack['kpis_info']:
            L += M.table(["指标", "公式 / 口径", "单位", "方向"], [
                [f"**{k['name']}**", k['formula'], k['unit'], M.DIR_BADGE.get(k['direction'], '越高越好' if k['direction'] == 'up' else '越低越好')] for k in pack['kpis_info']
            ])
        else:
            L += M.para("清单未绑定专门 KPI，按项目立项时约定的验收指标执行。")
        L += M.callout("tip", "口径先对齐", "同一个指标，生产部、财务部、IT 算出来常常不一样。上线前一定把公式、分子分母、数据来源、更新频率四方会签；完整口径见 `app/glossary.html#kpi` 与 `docs/附录-B-指标字典全量.md`。")

        # 6 标准
        L += M.section("6. 📜 标准与合规")
        if pack['standards_info']:
            L += M.table(["标准", "约束力", "为什么和你有关"], [
                [f"**{st['code']}**", st['level'], st['why']] for st in pack['standards_info']
            ])
        else:
            L += M.para("清单未标注专门标准，通用参考 ISO 9001 的「过程方法与记录留痕」要求。")

        # 7 厂商
        L += M.section("7. 🏢 厂商与选型要点")
        L += M.table(["阵营", "代表厂商"], [
            ["🌍 国际代表", '、'.join(s['vendors_intl']) if s['vendors_intl'] else "无（以国产 / 开源为主）"],
            ["🇨🇳 国产代表", '、'.join(s['vendors_cn']) if s['vendors_cn'] else "暂无成熟国产替代（谨慎选型，优先开源 + 自研）"],
        ])
        L += M.callout("tip", "选型要点", s['selection_tips'])
        L += M.callout("warn", "别只看 PPT", "厂商名单是行业常见代表（学习用，非推荐排名）。实际选型务必做 POC 验证 + TCO 测算 + 客户案例回访，方法见 `docs/08-项目实施方法论.md`。")

        # 8 常见坑
        L += M.section("8. ⚠️ 常见坑（踩过的都懂）")
        for i, pit in enumerate(s['pitfalls'], 1):
            L += M.callout("warn", f"坑 {i}", pit)

        # 9 链路
        L += M.section("9. 🔀 它出现在哪些业务链路里")
        if pack['chains']:
            for c in pack['chains']:
                out = c.get('output', '') if isinstance(c, dict) else ''
                L += M.sub(f"🔹 {c['chain_id']} {c['chain_name']} · 第 {c['step_no']} 步「{c['title']}」")
                L += M.table(["要素", "内容"], [
                    ["👤 谁来做", c.get('role', '—')],
                    ["🛠 做什么", c.get('action', '—')],
                    ["📦 产出什么", out or '—'],
                    ["⚠️ 常见卡点", c.get('pain', '—')],
                ])
        else:
            L += M.callout("note", "链路引用较少", "本系统更多是「被其它系统调用 / 支撑」的基础能力，可结合第 3 节上下游理解它的位置。")
        if pack.get('patterns'):
            L += M.sub("🧩 相关集成模式")
            L += M.table(["编号", "集成模式"], [[pt['id'], pt['name']] for pt in pack['patterns']])
        if pack.get('industries') or pack.get('roles') or pack.get('terms'):
            L += M.sub("🏷 标签速览")
            L += M.table(["标签", "内容"], [
                ["🏭 行业必选场景", '、'.join(i['name'] for i in pack.get('industries', [])) or '—'],
                ["👥 重点关注角色", '、'.join(r['name'] for r in pack.get('roles', [])) or '—'],
                ["📖 相关术语", '、'.join(t['term'] for t in pack.get('terms', [])[:12]) or '—'],
            ])

        # 10 公开资源
        L += M.section("10. 📚 公开学习资源（已验证可访问）")
        if s['links']:
            L += M.table(["资源", "类型", "推荐理由", "链接"], [
                [f"**{l['name']}**", l['type'], l['why'], f"[打开]({l['url']})"] for l in s['links']
            ])
        else:
            L += M.para("暂无（参见 `data/public_resources.yaml`）。")

        # 11 导航
        L += M.section("11. 🧭 档案导航与在线入口")
        L += M.table(["📁 建设文档清单", "🗂 数据资产与口径", "📎 文件目录规范"], [
            ["[docs/README.md](docs/README.md)", "[data/README.md](data/README.md)", "[files/README.md](files/README.md)"]
        ])
        L += M.table(["🖥 在线入口", "地址（本地双击可用）"], [
            ["系统全景详情", f"`app/index.html#sys={sid}`"],
            ["单系统知识图谱", f"`app/knowledge.html#sys={sid}`"],
        ])
        nav = []
        if prev_sib:
            nav.append(f"⬅️ 同大类上一个：[{prev_sib['id']} {prev_sib['name']}](../{prev_sib['id']}/README.md)")
        if next_sib:
            nav.append(f"➡️ 同大类下一个：[{next_sib['id']} {next_sib['name']}](../{next_sib['id']}/README.md)")
        nav.append(f"📚 所属大类：{s['category']} {s['category_name']}（共 {len(sibs)} 个系统）")
        nav.append("🏠 [系统建设档案总索引](../README.md)　｜　🗺️ [全景知识地图](../../docs/00-制造业软件全景知识地图.md)")
        L += ["", "　｜　".join(nav[:2]) if len(nav) >= 2 else nav[0], "", nav[-1], ""] if nav else []

        L += M.footer(f"本档案由 `scripts/generate_system_archives.py` + `scripts/mdoc.py` 从 `data/systems.yaml` 自动生成（{updated}）。项目状态 / 进度 / 归口部门 / 模拟厂商为学习模拟数据；其余为行业通用知识整理，落地请以企业实际为准。")
        (d / 'README.md').write_text(M.render(L), encoding='utf-8')
        written += 1

        # =========================================================
        # 2) docs/README.md —— 六阶段建设文档清单
        # =========================================================
        prog = p['progress']

        def stage_state(i):
            if prog == 0:
                return '未开始'
            if prog < 50:
                return '编制中' if i <= 2 else '未开始'
            if prog < 100:
                return '已评审' if i <= 3 else ('编制中' if i <= 5 else '未开始')
            return '已归档'

        D = M.hero(
            f"📋 {sid} {s['name']}（{s['abbr']}）· 建设文档清单",
            "把本系统从「想上」到「上线」要产出的文档，按 6 个阶段列成清单：每一份文档的完成标准是「业务负责人签字认可、且能作为验收依据」。",
            [s['layer_name'], f"{s['category']} {s['category_name']}", M.PRIORITY_BADGE.get(s['priority'], s['priority']), f"建设进度 {prog}%"],
        )
        D += M.section("🧭 六阶段路线图")
        flow = " → ".join(f"{st.split(' ')[0]} {M.STAGE_STATUS[stage_state(i)][:1]} {st.split(' ', 1)[1]}" for i, (st, *_ ) in enumerate(DOC_STAGES, 1))
        D += ["```text", flow, "```", ""]
        D += M.table(["阶段", "本阶段交付文档", "模板", "必须写清什么", "责任人", "状态（模拟）"], [
            [stage, f"《{sid} {s['name']} {stage.split(' ', 1)[1]}文档》", f"[{pathlib.Path(tpl).name}](../../../docs/{tpl})", must, owner, M.STAGE_STATUS[stage_state(i)]]
            for i, (stage, tpl, must, owner) in enumerate(DOC_STAGES, 1)
        ])
        D += M.callout("link", "模板在哪", "以上 6 份模板都在 [`docs/模板/`](../../../docs/模板/README.md)，复制即可填写；配套方法论见 [`docs/08-项目实施方法论.md`](../../../docs/08-项目实施方法论.md)。")

        D += M.section("1. 🎯 本系统专属的必写章节")
        D += M.sub("1.1 业务范围与边界")
        D += M.callout("note", "一句话边界", s['description'])
        D += M.sub("1.2 核心功能验收清单")
        D += M.checks([f"「{f}」已上线，且对应到「谁在什么场景下用、用完产出什么单据/数据」" for f in s['functions']])
        D += M.sub("1.3 痛点基线与目标（上线前先量一遍现状，否则无法证明项目成功）")
        D += M.checks([f"{x} —— 现状值：____ → 目标值：____（数据来源：____）" for x in s['pain_points']])
        D += M.sub("1.4 接口清单（初稿）")
        if pack['upstream'] or pack['downstream']:
            D += M.table(["方向", "系统", "层级", "交换内容（待在接口文档确认）"], (
                [[ "⬆️ 上游 → 本系统", f"[{u['id']} {u['name']}](../{u['id']}/README.md)", u['layer'], "____"] for u in pack['upstream']] +
                [[ "⬇️ 本系统 → 下游", f"[{dn['id']} {dn['name']}](../{dn['id']}/README.md)", dn['layer'], "____"] for dn in pack['downstream']]
            ))
        else:
            D += M.para("本系统无上下游边，按实际项目在接口清单中补充。")
        D += M.sub("1.5 合规与 KPI 验收口径")
        D += M.table(["要素", "内容"], [
            ["📜 合规要求", '、'.join(x['code'] for x in pack['standards_info']) if pack.get('standards_info') else "通用 ISO 9001 记录留痕"],
            ["📊 KPI 验收口径", '、'.join(s['kpis']) if s['kpis'] else "按项目立项约定"],
            ["⚠️ 本项目重点避坑", '；'.join(s['pitfalls'])],
        ])

        D += M.section("2. ✅ 文档质量检查（评审 checklist）")
        D += M.checks([
            "每个功能都能对应到「谁在什么场景下用、用完产出什么单据/数据」",
            "每个接口都写清：业务键、字段映射、触发频率、失败重试与对账方式、负责人",
            "每个指标都有唯一口径（公式、分子分母、数据来源、更新频率）并已会签",
            "每个角色都清楚「上线后我每天要在这个系统里做什么」（培训材料 + 考试）",
            "上线切换方案包含：初始数据准备/盘点、并行期、应急预案、回退方案",
        ])
        D += M.section("3. 🧭 相关文档")
        D += M.table(["文档", "用途"], [
            ["[单系统建设档案规范](../../../docs/单系统建设档案规范.md)", "四件套档案怎么写、怎么维护"],
            ["[全量建设文档矩阵](../../../docs/全量建设文档矩阵.md)", "180 系统 × 6 阶段文档全景"],
            ["[项目实施方法论](../../../docs/08-项目实施方法论.md)", "9 个阶段怎么落地、常见翻车点"],
            ["[本系统数据资产](../data/README.md)", "数据对象、指标口径、质量检查清单"],
        ])
        D += M.footer(f"由 `scripts/generate_system_archives.py` + `scripts/mdoc.py` 自动生成（{updated}）。状态为模拟数据。")
        (d / 'docs' / 'README.md').write_text(M.render(D), encoding='utf-8')

        # =========================================================
        # 3) data/README.md —— 数据资产与口径
        # =========================================================
        A = M.hero(
            f"🗂️ {sid} {s['name']}（{s['abbr']}）· 数据资产与指标口径",
            "本系统负责或强相关的数据对象、指标定义、集成数据流与数据质量检查清单。数据项目的成败 70% 在主数据与口径，这份文件就是给数据 Owner 用的「对账底稿」。",
            [s['layer_name'], f"对象 {len(pack.get('objects_info', []))} 个", f"指标 {len(pack.get('kpis_info', []))} 个", f"接口方向 {len(pack['upstream']) + len(pack['downstream'])} 条"],
        )
        A += M.toc("本文目录", [
            (2, "1. 🗂️ 核心数据对象（主责 / 涉及）"),
            (2, "2. 📊 指标与口径（本系统负责产出或强相关）"),
            (2, "3. 🔌 数据来源与集成点"),
            (2, "4. ✅ 数据质量检查清单（上线后每月抽查）"),
            (2, "5. 🧭 相关文档"),
        ])
        A += M.section("1. 🗂️ 核心数据对象（主责 / 涉及）")
        if pack['objects_info']:
            A += M.table(["数据对象", "类型", "定义", "关键字段", "常见坑"], [
                [f"**{o['name']}**", o['kind'], o['def'],
                 '、'.join(obj_by_name.get(o['name'], {}).get('fields', [])[:8]) or '—',
                 obj_by_name.get(o['name'], {}).get('pitfall', '—') or '—']
                for o in pack['objects_info']
            ])
        else:
            A += M.para("涉及对象：" + ('、'.join(s['data_objects']) or '无') + "。")

        A += M.section("2. 📊 指标与口径（本系统负责产出或强相关）")
        if pack['kpis_info']:
            A += M.table(["指标", "公式", "单位", "方向", "口径提示"], [
                [f"**{k['name']}**", k['formula'], k['unit'], M.DIR_BADGE.get(k['direction'], '—'),
                 kpi_by_name.get(k['name'], {}).get('caliber', '—') or '—']
                for k in pack['kpis_info']
            ])
            A += M.callout("warn", "口径会签", "上线前把每个指标的公式、分子分母、数据来源、刷新频率写在《指标定义》里并由业务与财务共同签字。")
        else:
            A += M.para("清单未绑定专门 KPI，按项目立项约定执行。")

        A += M.section("3. 🔌 数据来源与集成点")
        if pack['upstream'] or pack['downstream']:
            A += M.table(["方向", "系统", "层级", "交换内容（需在接口文档确认）"], (
                [[ "⬆️ 上游 → 本系统", f"[{u['id']} {u['name']}](../{u['id']}/README.md)", u['layer'], "主数据 / 单据 / 状态；以接口文档为准"] for u in pack['upstream']] +
                [[ "⬇️ 本系统 → 下游", f"[{dn['id']} {dn['name']}](../{dn['id']}/README.md)", dn['layer'], "业务结果 / 状态回传 / 追溯数据；以接口文档为准"] for dn in pack['downstream']]
            ))
        else:
            A += M.para("本系统无上下游边；若直接采设备或外部数据，请在 `docs/README.md` 的接口清单补充。")

        A += M.section("4. ✅ 数据质量检查清单（上线后每月抽查）")
        A += M.checks([
            "**编码一致性**：本系统的主数据编码与 MDM / ERP 是否一一对应（无游离码、无重复码）",
            "**及时性**：关键单据录入时间与业务发生时间的时间差是否在可接受范围",
            "**完整性**：关键字段空值率 < 1%；接口消息无积压 / 大量失败",
            "**勾稽一致**：跨系统可对平（数量、金额、批次号、序列号）",
            "**权限合规**：敏感字段访问有日志、离职人员账号已回收",
        ])
        A += M.section("5. 🧭 相关文档")
        A += M.table(["文档", "用途"], [
            ["[系统总览](../README.md)", "这个系统是什么、上下游、厂商、坑"],
            ["[建设文档清单](../docs/README.md)", "6 阶段文档与验收 checklist"],
            ["[指标字典全量](../../../docs/附录-B-指标字典全量.md)", "全部 KPI 公式与常见误区"],
            ["[数据对象字典](../../../docs/附录-C-数据对象字典.md)", "全部对象字段、主责与易错点"],
        ])
        A += M.footer(f"由 `scripts/generate_system_archives.py` + `scripts/mdoc.py` 自动生成（{updated}）。")
        (d / 'data' / 'README.md').write_text(M.render(A), encoding='utf-8')

        # =========================================================
        # 4) files/README.md —— 项目文件目录规范
        # =========================================================
        F = M.hero(
            f"📎 {sid} {s['name']}（{s['abbr']}）· 项目文件目录说明",
            "项目实施过程中产生的合同、蓝图、接口、数据、测试、培训、上线材料放哪里、怎么命名、哪些东西绝对不能放。",
            [s['layer_name'], f"参考周期 {s['weeks']}"],
        )
        F += M.toc("本文目录", [
            (2, "1. 🗂️ 建议的目录结构"),
            (2, "2. 🏷️ 命名规范"),
            (2, "3. 📦 本系统常见交付物（示例）"),
            (2, "4. 🚫 安全红线（文件目录禁止存放）"),
        ])
        F += M.section("1. 🗂️ 建议的目录结构")
        F += ["```text", f"systems/{sid}/files/",
              "├── 01-立项与预算/        # 立项报告、预算批复、ROI 测算",
              "├── 02-需求与蓝图/        # 调研记录、现状/未来流程图、需求规格",
              "├── 03-方案与设计/        # 实施方案、系统架构图、权限矩阵",
              "├── 04-接口与集成/        # 接口清单、字段映射表、联调记录",
              "├── 05-数据与主数据/      # 数据字典、主数据模板、清洗记录、上线数据核对",
              "├── 06-测试与培训/        # 测试用例、UAT 签字、培训 PPT 与签到",
              "├── 07-上线与运维/        # 切换方案、应急预案、值班表、运维手册",
              "└── 08-过程记录/          # 周报、会议纪要、问题清单、变更单",
              "```", ""]
        F += M.section("2. 🏷️ 命名规范")
        F += M.table(["规则", "要求"], [
            ["文件命名", f"`{sid}_文档类别_版本_日期.ext`，例如 `{sid}_需求规格_v1.0_20261226.docx`"],
            ["版本", "草稿 v0.x → 评审版 v1.0 → 变更后 v1.1（不覆盖旧版，保留变更记录）"],
            ["日期", "统一 `YYYYMMDD`"],
            ["归档", "原件（Word/Excel/PPT）与 PDF 发布版各存一份，PDF 只读归档"],
        ])
        F += M.section("3. 📦 本系统常见交付物（示例）")
        chain_roles = '、'.join(sorted({x['role'] for x in pack['chains']})) if pack.get('chains') else '操作工/班组长/管理员'
        F += M.table(["交付物", "示例"], [
            ["实施蓝图", f"《{s['name']} 实施方案 v1.0》"],
            ["主数据模板", ('、'.join(s['data_objects'][:6]) if s['data_objects'] else '物料/供应商等主数据') + " 导入模板"],
            ["测试资产", f"UAT 用例集（覆盖 {len(s['functions'])} 项核心功能）与签字表"],
            ["培训资产", f"按角色的操作手册（{chain_roles}）"],
            ["运维交接", "账号权限清单、接口清单、备份策略、常见问题 FAQ"],
        ])
        F += M.section("4. 🚫 安全红线（文件目录禁止存放）")
        F += M.callout("warn", "以下内容一律禁止放进项目目录", [
            "生产环境账号密码、数据库连接串、内网 IP / 端口（一律进密码管理工具）",
            "客户 / 供应商真实合同价格原件（如需，脱敏后存放）",
            "员工身份证号、手机号等个人敏感信息（用脱敏数据做测试）",
            "未授权的第三方软件安装包、破解工具",
        ])
        F += M.callout("note", "当前状态", "本目录当前仅包含该说明文件；实际项目文档请按上表分类存放，并在 `data/systems.yaml` 的 docs 中登记路径。")
        F += M.footer(f"由 `scripts/generate_system_archives.py` + `scripts/mdoc.py` 自动生成（{updated}）。")
        (d / 'files' / 'README.md').write_text(M.render(F), encoding='utf-8')

    # =========================================================
    # systems/README.md —— 总索引
    # =========================================================
    R = M.hero(
        "📚 制造业软件集群 · 系统建设档案总索引",
        f"共 {len(systems)} 个系统，每套档案 4 个文件：`README.md`（系统总览身份证）+ `docs/README.md`（6 阶段建设文档清单）+ `data/README.md`（数据资产与口径）+ `files/README.md`（文件目录规范），合计 721 篇 Markdown。",
        [f"系统 {len(systems)} 个", "单系统档案 4 件套", "按 M1–M12 十二大类分组", f"更新 {updated}"],
    )
    R += M.callout("tip", "怎么读一套档案", [
        "先看 `README.md` 的「⚡ 30 秒读懂」表，快速抓定位、痛点、指标、上下游；",
        "再看第 3 节上下游关系与第 8 节常见坑，这两个地方最容易在项目里被追问；",
        "准备立项 / 评审时，打开 `docs/README.md` 按 6 阶段 checklist 逐项过。",
    ])
    R += M.toc("本文目录", [(2, f"{c['code']} {c['name']}") for c in wiki['categories']])
    R += M.section("📊 十二大类总览")
    R += M.table(["大类", "系统数", "🔴 P0", "🟠 P1", "⚪ P2"], [
        [f"**{c['code']}** {c['name']}", len([x for x in systems if x['category'] == c['code']]),
         sum(1 for x in systems if x['category'] == c['code'] and x['priority'] == 'P0'),
         sum(1 for x in systems if x['category'] == c['code'] and x['priority'] == 'P1'),
         sum(1 for x in systems if x['category'] == c['code'] and x['priority'] == 'P2')]
        for c in wiki['categories']
    ])
    for c in wiki['categories']:
        ss = [x for x in systems if x['category'] == c['code']]
        R += M.section(f"{c['code']} {c['name']}（{len(ss)} 个）")
        if c.get('desc'):
            R += M.callout("note", "这个大类管什么", c['desc'])
        R += M.table(["编号", "系统", "缩写", "层级", "优先级", "状态（模拟）", "档案"], [
            [f"`{x['id']}`", f"**{x['name']}**", x['abbr'], x['layer'], M.PRIORITY_BADGE.get(x['priority'], x['priority']),
             f"{M.STATUS_ICON.get(x['project']['status'], '⚪')} {x['project']['status']} {x['project']['progress']}%",
             f"[打开]({x['id']}/README.md)"]
            for x in ss
        ])
    R += M.footer(f"本索引由 `scripts/generate_system_archives.py` + `scripts/mdoc.py` 自动生成（{updated}）。项目状态 / 进度 / 归口部门 / 模拟厂商为学习模拟数据。")
    (base / 'README.md').write_text(M.render(R), encoding='utf-8')
    return written


if __name__ == '__main__':
    n = build()
    total = sum(1 for _ in (ROOT / 'systems').rglob('*.md'))
    print(f'generate_system_archives: {n} 套档案，systems/ 下合计 {total} 个 md 文件（含总索引）')