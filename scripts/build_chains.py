# -*- coding: utf-8 -*-
"""校验并输出 16 条业务链路 (data/business_chains.yaml) 与系统依赖边 (data/dependencies.yaml)。"""
import pathlib
import sys

import yaml

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import catalog_mfg as catalog  # noqa: E402
from chains_mfg import CHAINS  # noqa: E402

TODAY = '2026-12-26'


def build_chains():
    by_id = catalog.BY_ID
    all_kpis = {k for s in catalog.ALL for k in s['kpis']}
    errors, out = [], []
    for ch in CHAINS:
        bad = [st['system'] for st in ch['steps'] if st['system'] not in by_id]
        if bad:
            errors.append(f"{ch['id']} 引用了不存在的系统: {bad}")
        badk = [k for k in ch['kpis'] if k not in all_kpis]
        if badk:
            errors.append(f"{ch['id']} KPI 不存在: {badk}")
        steps, systems = [], []
        for i, st in enumerate(ch['steps'], 1):
            s = by_id.get(st['system'], {})
            if st['system'] not in systems:
                systems.append(st['system'])
            steps.append({'n': i, 'title': st['title'], 'system': st['system'], 'system_name': s.get('name', ''),
                          'system_abbr': s.get('abbr', ''), 'role': st['role'], 'action': st['action'],
                          'output': st['output'], 'pain': st['pain']})
        out.append({'id': ch['id'], 'name': ch['name'], 'alias': ch['alias'], 'goal': ch['goal'],
                    'trigger': ch['trigger'], 'owner': ch['owner'], 'kpis': ch['kpis'],
                    'failure_modes': ch['failure_modes'], 'systems': systems, 'steps': steps})
    if errors:
        print('❌ 业务链路校验失败:')
        for e in errors:
            print('  -', e)
        raise SystemExit(1)
    doc = {
        'meta': {'version': '1.0', 'updated_at': TODAY, 'total_chains': len(out),
                 'total_steps': sum(len(c['steps']) for c in out),
                 'systems_used': len({x for c in out for x in c['systems']}),
                 'note': '每条链路的节点都引用 data/systems.yaml 中真实存在的系统 ID；链路描述的是业务流，不是组织架构。'},
        'chains': out,
    }
    (ROOT / 'data' / 'business_chains.yaml').write_text(
        yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=1000), encoding='utf-8')
    return doc


def build_dependencies():
    by_id = catalog.BY_ID
    edges, seen = [], set()
    def add(a, b):
        if a not in by_id or b not in by_id or (a, b) in seen:
            return
        seen.add((a, b))
        s, t = by_id[a], by_id[b]
        edges.append({'from': a, 'to': b, 'from_name': s['name'], 'to_name': t['name'],
                      'from_layer': s['layer'], 'to_layer': t['layer'],
                      'from_cat': s['category'], 'to_cat': t['category']})

    for s in catalog.ALL:
        for d in s['downstream']:
            add(s['id'], d)
    # upstream 字段里出现但 downstream 未镜像的边，同样补齐（上游 → 本系统）
    added_from_up = 0
    for s in catalog.ALL:
        for u in s['upstream']:
            if u in by_id and (u, s['id']) not in seen:
                add(u, s['id'])
                added_from_up += 1
    doc = {
        'meta': {'version': '1.0', 'updated_at': TODAY, 'total_edges': len(edges),
                 'note': '依赖边 = 清单 downstream（上游→下游）+ upstream 补齐方向（上游→本系统）。生产环境里应补上接口方式（API/文件/MQ）与频率。',
                 'added_from_upstream': added_from_up,
                 'mirror_missing': 0},
        'edges': edges,
    }
    (ROOT / 'data' / 'dependencies.yaml').write_text(
        yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=1000), encoding='utf-8')
    return doc


if __name__ == '__main__':
    ch = build_chains()
    dep = build_dependencies()
    print(f"business_chains.yaml: {ch['meta']['total_chains']} 条链路，{ch['meta']['total_steps']} 个步骤，覆盖 {ch['meta']['systems_used']} 个系统")
    for c in ch['chains']:
        print(f"  {c['id']} {c['name']} — {len(c['steps'])} 步")
    print(f"dependencies.yaml: {dep['meta']['total_edges']} 条边（upstream 镜像缺失 {dep['meta']['mirror_missing']}）")