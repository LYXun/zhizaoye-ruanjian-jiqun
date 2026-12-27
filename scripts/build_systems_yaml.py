# -*- coding: utf-8 -*-
"""清单 → 统一系统台账 data/systems.yaml（唯一事实源），并导出 data/systems.json + app/systems-data.js。

- 清单派生字段每次重建都覆盖（id/name/abbr/category/layer/priority/description/functions/...）
- 人工补录字段（links、notes、custom_* 等非派生键）增量保留
- 模拟项目字段（status/owner/progress/phase/vendor_sim）按 id 确定性派生，保证每次重建结果一致
- meta.data_mode = 'learning_simulation'
"""
import datetime
import hashlib
import json
import pathlib
import sys

import yaml

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import catalog_mfg as catalog
from wiki_mfg import STANDARD_ALIASES, OBJECT_ALIASES  # noqa: E402
from wiki_mfg import LAYER_NAMES, CATEGORY_NAMES  # noqa: E402

TODAY = '2026-12-26'

# 清单派生字段（每次重建覆盖）
DERIVED_KEYS = ['name', 'abbr', 'category', 'category_name', 'layer', 'layer_name', 'priority', 'description',
                'functions', 'pain_points', 'data_objects', 'upstream', 'downstream', 'standards', 'kpis',
                'vendors_intl', 'vendors_cn', 'selection_tips', 'pitfalls', 'deploy', 'weeks', 'budget', 'industries']

# 大类 → 业务归口部门（模拟）
DEPT_BY_CAT = {
    'M1': '研发中心 / 工艺部', 'M2': '计划物流部 / 采购部', 'M3': '制造部 / 数字化车间推进办',
    'M4': '仓储物流部', 'M5': '质量部', 'M6': '设备能源部', 'M7': '数字化部 / IT 部',
    'M8': '数字化部（AI 小组）', 'M9': 'EHS 部 / 信息安全部', 'M10': '财务部 / 人力资源部',
    'M11': '销售公司 / 客户服务部', 'M12': '战略企管部 / 数字化办',
}

CODE_BY_NAME = {name: code for code, name in catalog.CATEGORIES}

LAYER_SHORT = {
    'L0/L1': 'L0/L1 设备与控制层', 'L2': 'L2 监控与数据采集层', 'L3': 'L3 制造运营层（MOM）',
    'L4': 'L4 经营管理层（ERP）', 'L5': 'L5 生态协同层', 'X-研发': '横向 · 产品研发工程', 'X-安全': '横向 · 基础设施与安全',
}


def _h(sid):
    return int(hashlib.md5(sid.encode('utf-8')).hexdigest()[:8], 16)


def _sim_project(s):
    """按 id 确定性派生模拟项目字段（学习用途）。"""
    h = _h(s['id'])
    pr = s['priority']
    if pr == 'P0':
        status = '已上线' if h % 10 < 8 else '试运行'
        progress = 100 if status == '已上线' else 90
        phase = '一期（第 1 年）'
    elif pr == 'P1':
        r = h % 10
        status = '建设中' if r < 5 else ('试运行' if r < 8 else '已上线')
        progress = 100 if status == '已上线' else (85 if status == '试运行' else 35 + h % 45)
        phase = '二期（第 2 年）'
    else:
        r = h % 10
        status = '规划中' if r < 6 else ('立项中' if r < 9 else '试点中')
        progress = 0 if status == '规划中' else (10 if status == '立项中' else 20)
        phase = '三期（第 3 年）'
    vend_pool = (s.get('vendors_cn') or []) + (s.get('vendors_intl') or [])
    vendor = vend_pool[h % len(vend_pool)] if vend_pool else '待选型'
    milestones = {
        '已上线': '已验收；下一步：与周边系统接口对账、指标上线复盘',
        '试运行': '完成 UAT，正在试运行；待办：数据核对、用户培训、正式切换',
        '建设中': '需求已确认，开发/配置中；待办：接口联调、主数据清洗、UAT',
        '立项中': '已完成立项与预算评审；待办：选型 POC、实施商招标',
        '试点中': '选定 1 条产线/1 个车间试点；待办：评估试点效果、再决定推广',
        '规划中': '已列入 3 年蓝图；待办：业务痛点量化、ROI 测算、排优先级',
    }
    code = CODE_BY_NAME.get(s['category'], s['category'])
    return {
        'status': status, 'progress': progress, 'phase': phase, 'owner': DEPT_BY_CAT.get(code, '待定'),
        'vendor_sim': vendor, 'milestone': milestones[status],
    }


def _dedupe(seq):
    out = []
    for x in seq:
        if x not in out:
            out.append(x)
    return out


def _record(s):
    code = CODE_BY_NAME.get(s['category'], s['category'])
    rec = {
        'id': s['id'], 'name': s['name'], 'abbr': s['abbr'],
        'category': code, 'category_name': CATEGORY_NAMES.get(code, s['category']),
        'layer': s['layer'], 'layer_name': LAYER_SHORT.get(s['layer'], LAYER_NAMES.get(s['layer'], s['layer'])),
        'priority': s['priority'], 'description': s['description'],
        'functions': s['functions'], 'pain_points': s['pain_points'], 'data_objects': _dedupe([OBJECT_ALIASES.get(x, x) for x in s.get('data_objects') or []]),
        'upstream': s.get('upstream') or [], 'downstream': s.get('downstream') or [], 'standards': _dedupe([STANDARD_ALIASES.get(x, x) for x in s.get('standards') or []]), 'kpis': s['kpis'],
        'vendors_intl': s['vendors_intl'], 'vendors_cn': s['vendors_cn'],
        'selection_tips': s['selection_tips'], 'pitfalls': s['pitfalls'],
        'deploy': s['deploy'], 'weeks': s['weeks'], 'budget': s['budget'], 'industries': s['industries'],
        'project': _sim_project(s),
        'links': [],
        'docs': [{'title': f"{s['id']} 单系统建设档案（README）", 'path': f"systems/{s['id']}/README.md"},
                 {'title': '文档索引（建设文档清单）', 'path': f"systems/{s['id']}/docs/README.md"},
                 {'title': '数据资产与指标口径索引', 'path': f"systems/{s['id']}/data/README.md"},
                 {'title': '文件与附件目录说明', 'path': f"systems/{s['id']}/files/README.md"}],
        'data_assets': [{'name': o, 'type': '数据对象', 'system': s['id']} for o in s['data_objects']]
                       + [{'name': k, 'type': '指标', 'system': s['id']} for k in s['kpis']],
        'files_dir': f"systems/{s['id']}/files/",
    }
    return rec


def build():
    path = ROOT / 'data' / 'systems.yaml'
    old = {}
    old_meta = {}
    if path.exists():
        prev = yaml.safe_load(path.read_text(encoding='utf-8')) or {}
        old_meta = prev.get('meta', {})
        old = {r['id']: r for r in prev.get('systems', [])}
    records, merged_new = [], 0
    for s in catalog.ALL:
        rec = _record(s)
        if s['id'] in old:
            o = old[s['id']]
            # 保留人工补录的非派生字段
            for k, v in o.items():
                if k not in DERIVED_KEYS and k not in ('id', 'project', 'links', 'docs', 'data_assets', 'files_dir', 'completeness'):
                    rec[k] = v
            if o.get('links'):
                rec['links'] = o['links']
        else:
            merged_new += 1
        rec['completeness'] = {
            'docs': bool(rec['docs']), 'links': bool(rec['links']),
            'data_assets': bool(rec['data_assets']), 'files_dir': bool(rec['files_dir']),
        }
        records.append(rec)

    removed = [i for i in old if i not in catalog.BY_ID]
    layer_rank = {'L0/L1': 0, 'L2': 1, 'L3': 2, 'L4': 3, 'L5': 4, 'X-研发': 5, 'X-安全': 6}
    records.sort(key=lambda r: (r['category'], r['id']))
    meta = {
        'name': '制造业软件集群（参照场景：典型汽车零部件 Tier-1 离散制造集团）',
        'version': '1.0', 'updated_at': TODAY,
        'total_systems': len(records),
        'categories': [{'code': c, 'name': CATEGORY_NAMES[c]} for c, _ in catalog.CATEGORIES],
        'layers': [{'code': k, 'name': v} for k, v in LAYER_SHORT.items()],
        'data_mode': 'learning_simulation',
        'disclaimer': '180 个系统的项目状态/进度/归口部门/模拟厂商为学习模拟数据（按系统 ID 确定性派生，每次重建一致）；功能清单、上下游、标准、KPI、厂商与选型要点为行业通用知识整理，落地时请以企业实际与厂商最新资料为准。',
        'links_note': '各系统 links 由 scripts/fill_public_links.py 按"标准匹配 + 领域相关 + 关键词"从 122 条经 HTTP 验证的公开资源中自动挑选（每条均验证可访问）。',
        'budget_note': 'weeks / budget 为"参考量级"而非报价：随企业规模、工厂数量、定制化程度差异很大。',
        'removed_from_catalog': removed,
        'added_this_run': merged_new,
    }
    doc = {'meta': meta, 'systems': records}
    path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=1000), encoding='utf-8')
    return doc


def export(doc=None):
    """导出 data/systems.json 与 app/systems-data.js（前端离线使用）。"""
    if doc is None:
        doc = yaml.safe_load((ROOT / 'data' / 'systems.yaml').read_text(encoding='utf-8'))
    payload = {'meta': doc['meta'], 'systems': doc['systems']}
    (ROOT / 'data' / 'systems.json').write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding='utf-8')
    js = 'window.MFG_SYSTEMS = ' + json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + ';\n'
    (ROOT / 'app' / 'systems-data.js').write_text(js, encoding='utf-8')
    return payload


if __name__ == '__main__':
    d = build()
    p = export(d)
    n = len(d['systems'])
    with_links = sum(1 for s in d['systems'] if s['links'])
    print(f"systems.yaml: {n} 个系统；已填公开链接 {with_links} 个；移除自清单 {len(d['meta']['removed_from_catalog'])} 个")
    from collections import Counter
    print('  类别分布:', dict(Counter(s['category'] for s in d['systems'])))
    print('  优先级:', dict(Counter(s['priority'] for s in d['systems'])))
    print('  模拟状态:', dict(Counter(s['project']['status'] for s in d['systems'])))