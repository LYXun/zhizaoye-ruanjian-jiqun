# -*- coding: utf-8 -*-
"""构建制造业软件知识图谱：节点（系统/大类/层级/链路/标准/KPI/数据对象/术语/资源/模式/行业/角色）
与关系（归属/依赖/引用/度量/拥有/组成/相关），并生成 180 个"单系统知识包"。

输出：data/knowledge_graph.yaml、app/knowledge-data.js (window.MFG_KNOWLEDGE)
"""
import json
import pathlib
import sys
from collections import Counter, defaultdict

import yaml

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from wiki_mfg import STANDARD_ALIASES  # noqa: E402

TODAY = '2026-12-26'


def norm_std(x):
    return STANDARD_ALIASES.get(x, x)


def main():
    systems_doc = yaml.safe_load((ROOT / 'data' / 'systems.yaml').read_text(encoding='utf-8'))
    wiki = yaml.safe_load((ROOT / 'data' / 'wiki.yaml').read_text(encoding='utf-8'))
    res_doc = yaml.safe_load((ROOT / 'data' / 'public_resources.yaml').read_text(encoding='utf-8'))
    chains_doc = yaml.safe_load((ROOT / 'data' / 'business_chains.yaml').read_text(encoding='utf-8'))
    deps_doc = yaml.safe_load((ROOT / 'data' / 'dependencies.yaml').read_text(encoding='utf-8'))

    systems = systems_doc['systems']
    by_id = {s['id']: s for s in systems}
    resources = {r['id']: r for r in res_doc['resources']}
    kpi_info = {k['name']: k for k in wiki['kpis']}
    obj_info = {o['name']: o for o in wiki['objects']}
    std_info = {s['code']: s for s in wiki['standards']}

    nodes = {}

    def add_node(nid, ntype, name, **kw):
        if nid not in nodes:
            nodes[nid] = {'id': nid, 'type': ntype, 'name': name, **kw}
        return nid

    # ---- 节点 ----
    for c in wiki['categories']:
        add_node(f"CAT:{c['code']}", 'category', c['name'], code=c['code'], tagline=c.get('tagline', ''))
    for L in wiki['layers']:
        add_node(f"LAYER:{L['code']}", 'layer', L['name'], code=L['code'], short=L.get('short', ''))
    for s in systems:
        add_node(f"SYS:{s['id']}", 'system', s['name'], abbr=s['abbr'], category=s['category'],
                 layer=s['layer'], priority=s['priority'], sys_id=s['id'])
    for k in wiki['kpis']:
        add_node(f"KPI:{k['name']}", 'kpi', k['name'], unit=k['unit'], direction=k['direction'])
    for st in wiki['standards']:
        add_node(f"STD:{st['code']}", 'standard', st['code'], full=st['name'], level=st['level'])
    for o in wiki['objects']:
        add_node(f"OBJ:{o['name']}", 'object', o['name'], kind=o['kind'], owner=o['owner'])
    for g in wiki['glossary']:
        add_node(f"TERM:{g['id']}", 'term', g['term'], cat=g['cat'])
    for r in res_doc['resources']:
        add_node(f"RES:{r['id']}", 'resource', r['name'], url=r['url'], rtype=r['type'], domain=r['domain'])
    for ch in chains_doc['chains']:
        add_node(f"CHAIN:{ch['id']}", 'chain', ch['name'], alias=ch.get('alias', ''))
    for p in wiki['patterns']:
        add_node(f"PAT:{p['id']}", 'pattern', p['name'])
    for ind in wiki['industries']:
        add_node(f"IND:{ind['key']}", 'industry', ind['name'])
    for ro in wiki['roles']:
        add_node(f"ROLE:{ro['key']}", 'role', ro['name'])

    edges = []
    ecount = Counter()

    def add_edge(a, b, r):
        edges.append((a, b, r))
        ecount[r] += 1

    # 归属关系
    for s in systems:
        sid = f"SYS:{s['id']}"
        add_edge(sid, f"CAT:{s['category']}", 'in_category')
        add_edge(sid, f"LAYER:{s['layer']}", 'in_layer')
        for st in s['standards']:
            code = norm_std(st)
            if f"STD:{code}" in nodes:
                add_edge(sid, f"STD:{code}", 'uses_standard')
        for k in s['kpis']:
            if f"KPI:{k}" in nodes:
                add_edge(sid, f"KPI:{k}", 'measures_kpi')
        for o in s['data_objects']:
            if f"OBJ:{o}" in nodes:
                add_edge(sid, f"OBJ:{o}", 'owns_object')
        for l in s['links']:
            if f"RES:{l['id']}" in nodes:
                add_edge(sid, f"RES:{l['id']}", 'references_resource')

    # 依赖边（上游→下游）
    for e in deps_doc['edges']:
        if e['from'] in by_id and e['to'] in by_id:
            add_edge(f"SYS:{e['from']}", f"SYS:{e['to']}", 'upstream_of')

    # 业务链路
    for ch in chains_doc['chains']:
        cid = f"CHAIN:{ch['id']}"
        for sid in ch['systems']:
            add_edge(cid, f"SYS:{sid}", 'includes_system')

    # 集成模式
    for p in wiki['patterns']:
        for sid in p['systems']:
            if sid in by_id:
                add_edge(f"PAT:{p['id']}", f"SYS:{sid}", 'involves_system')

    # 行业必选系统
    for ind in wiki['industries']:
        for sid in ind['must']:
            if sid in by_id:
                add_edge(f"IND:{ind['key']}", f"SYS:{sid}", 'requires_system')

    # 角色必懂系统
    for ro in wiki['roles']:
        for sid in ro['must']:
            if sid in by_id:
                add_edge(f"ROLE:{ro['key']}", f"SYS:{sid}", 'should_know')

    # 术语 ↔ 系统
    term_by_sys = defaultdict(list)
    for g in wiki['glossary']:
        for sid in g['related']:
            if sid in by_id:
                add_edge(f"SYS:{sid}", f"TERM:{g['id']}", 'related_term')
                term_by_sys[sid].append(g['id'])

    # ---- 单系统知识包 ----
    chains_by_sys = defaultdict(list)
    for ch in chains_doc['chains']:
        for st in ch['steps']:
            chains_by_sys[st['system']].append({'chain_id': ch['id'], 'chain_name': ch['name'], 'step_no': st['n'],
                                                'title': st['title'], 'role': st['role'], 'action': st['action'],
                                                'output': st.get('output', ''), 'pain': st['pain']})
    pats_by_sys = defaultdict(list)
    for p in wiki['patterns']:
        for sid in p['systems']:
            pats_by_sys[sid].append({'id': p['id'], 'name': p['name'], 'scenario': p['scenario']})
    inds_by_sys = defaultdict(list)
    for ind in wiki['industries']:
        for sid in ind['must']:
            inds_by_sys[sid].append({'key': ind['key'], 'name': ind['name']})
    roles_by_sys = defaultdict(list)
    for ro in wiki['roles']:
        for sid in ro['must']:
            roles_by_sys[sid].append({'key': ro['key'], 'name': ro['name']})
    glossary_by_id = {g['id']: g for g in wiki['glossary']}

    by_system = {}
    for s in systems:
        sid = s['id']
        up = [{'id': u, 'name': by_id[u]['name'], 'abbr': by_id[u]['abbr'], 'layer': by_id[u]['layer']} for u in s['upstream'] if u in by_id]
        down = [{'id': d, 'name': by_id[d]['name'], 'abbr': by_id[d]['abbr'], 'layer': by_id[d]['layer']} for d in s['downstream'] if d in by_id]
        by_system[sid] = {
            'system': s,
            'upstream': up, 'downstream': down,
            'chains': chains_by_sys.get(sid, []),
            'patterns': pats_by_sys.get(sid, []),
            'industries': inds_by_sys.get(sid, []),
            'roles': roles_by_sys.get(sid, []),
            'standards_info': [{'code': norm_std(x), 'name': std_info.get(norm_std(x), {}).get('full', ''),
                                'level': std_info.get(norm_std(x), {}).get('level', ''),
                                'why': std_info.get(norm_std(x), {}).get('why', '')} for x in s['standards'] if norm_std(x) in std_info],
            'kpis_info': [{'name': k, 'formula': kpi_info[k]['formula'], 'unit': kpi_info[k]['unit'],
                           'direction': kpi_info[k]['direction']} for k in s['kpis'] if k in kpi_info],
            'objects_info': [{'name': o, 'kind': obj_info[o]['kind'], 'def': obj_info[o]['def']} for o in s['data_objects'] if o in obj_info],
            'terms': [{'id': gid, 'term': glossary_by_id[gid]['term'], 'def': glossary_by_id[gid]['def']} for gid in term_by_sys.get(sid, [])],
        }

    # ---- 输出 ----
    nt = Counter(n['type'] for n in nodes.values())
    meta = {
        'version': '1.0', 'generated_at': TODAY,
        'sources': ['data/systems.yaml', 'data/wiki.yaml', 'data/public_resources.yaml', 'data/business_chains.yaml', 'data/dependencies.yaml'],
        'data_mode': 'learning_simulation',
        'node_types': dict(nt), 'relation_types': dict(ecount),
        'total_nodes': len(nodes), 'total_relations': len(edges),
        'note': '知识图谱由构建脚本生成：系统清单是骨架，wiki（指标/标准/对象/术语/模式/行业/角色）与链路、资源是血肉。',
    }
    kg = {
        'meta': meta,
        'nodes': list(nodes.values()),
        'relations': [{'s': a, 't': b, 'r': r} for a, b, r in edges],
        'chains': chains_doc['chains'],
        'bySystem': by_system,
    }
    (ROOT / 'data' / 'knowledge_graph.yaml').write_text(
        yaml.safe_dump(kg, allow_unicode=True, sort_keys=False, width=1000), encoding='utf-8')
    js = 'window.MFG_KNOWLEDGE = ' + json.dumps(kg, ensure_ascii=False, separators=(',', ':')) + ';\n'
    (ROOT / 'app' / 'knowledge-data.js').write_text(js, encoding='utf-8')
    print('knowledge_graph: 节点', len(nodes), dict(nt))
    print('                  关系', len(edges), dict(ecount))
    print('                  bySystem 知识包', len(by_system), '个')


if __name__ == '__main__':
    main()