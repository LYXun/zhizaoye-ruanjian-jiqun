# -*- coding: utf-8 -*-
"""制造业软件清单包：汇总 M1–M12 四大模块，并清洗不确定条目（含 ? 的条目一律剔除）。"""
from ._base import CATEGORIES, LAYERS
from . import m1_m4, m5_m8, m9_m12

_LIST_FIELDS = ('functions', 'pain_points', 'data_objects', 'upstream', 'downstream',
                'standards', 'kpis', 'vendors_intl', 'vendors_cn', 'selection_tips',
                'pitfalls', 'industries')


def _clean(records):
    out = []
    for r in records:
        r = dict(r)
        for f in _LIST_FIELDS:
            seen, cleaned = set(), []
            for x in r.get(f) or []:
                x = str(x).strip()
                if not x or '?' in x or '？' in x or x in seen:
                    continue
                seen.add(x)
                cleaned.append(x)
            r[f] = cleaned
        out.append(r)
    return out


ALL = _clean(m1_m4.SYSTEMS + m5_m8.SYSTEMS + m9_m12.SYSTEMS)
BY_ID = {s['id']: s for s in ALL}