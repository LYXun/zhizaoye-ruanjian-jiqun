# -*- coding: utf-8 -*-
"""从 _scratch/candidates.py + _scratch/url_check.json 生成 data/public_resources.yaml。

规则：只收 HTTP 2xx/3xx 验证通过的条目；URL 以最终地址（去尾斜杠）去重；ID 稳定为 R-001...
同时输出 domain → 12 大类（M1–M12）的映射，供 fill_public_links.py 计算相关度。
"""
import json
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRATCH = ROOT / '_scratch'
sys.path.insert(0, str(SCRATCH))
from candidates import RAW  # noqa: E402

# 领域 → 可服务的系统大类（人工映射，填链接时按大类相关度打分）
DOMAIN_CATEGORIES = {
    '数据集成': ['M7', 'M3', 'M8', 'M4', 'M2', 'M6'],
    '数据采集': ['M7', 'M6', 'M3'],
    '设备控制': ['M7', 'M6', 'M3'],
    '设备能源': ['M6', 'M3', 'M8'],
    '能源': ['M6', 'M7'],
    '工业AI': ['M8', 'M5', 'M7', 'M3'],
    '工业互联网': ['M7', 'M8', 'M3'],
    '研发设计': ['M1', 'M12'],
    '计划供应链': ['M2', 'M10', 'M4'],
    '供应链': ['M2', 'M4', 'M11'],
    '生产执行': ['M3', 'M4', 'M5', 'M6', 'M2'],
    '仓储物流': ['M4', 'M2', 'M3'],
    '质量': ['M5', 'M12', 'M3'],
    '运营管理': ['M10', 'M8', 'M7', 'M2'],
    '基础设施安全': ['M9', 'M7'],
    '行业专用': ['M12', 'M8', 'M3'],
    '电子': ['M12', 'M1', 'M3', 'M5'],
    '电子/半导体': ['M12'],
    '医药': ['M12', 'M5'],
    '流程': ['M12', 'M7', 'M6'],
    '新能源': ['M12'],
    '政策': ['M12', 'M9', 'M6', 'M10'],
    '标准规范': [],
}

TYPE_WEIGHT = {'标准规范': 3, '政策文档': 3, '官方门户': 2, '数据集': 2, '开源项目': 2}


def main():
    checks = {c['url']: c for c in json.loads((SCRATCH / 'url_check.json').read_text(encoding='utf-8'))}
    rows, seen, dropped = [], set(), []
    for name, url, typ, domain, desc, standards in RAW:
        c = checks.get(url)
        if not c or not c.get('ok'):
            dropped.append((name, url))
            continue
        final = c['final'].rstrip('/')
        if final in seen:
            continue
        seen.add(final)
        rows.append({
            'name': name, 'url': final, 'type': typ, 'domain': domain,
            'desc': desc, 'standards': standards, 'http_status': c['status'],
        })
    for i, r in enumerate(rows, 1):
        r['id'] = f'R-{i:03d}'
        r['categories'] = DOMAIN_CATEGORIES.get(r['domain'], [])
        r['weight'] = TYPE_WEIGHT.get(r['type'], 1)
    doc = {
        'meta': {
            'total': len(rows),
            'verified_at': '2026-12-26',
            'method': '逐条 HTTP GET/HEAD 验证（2xx/3xx 视为通过），仅收录通过项；失败项已剔除或替换为可验证的官方/镜像入口',
            'dropped_unverified': [{'name': n, 'url': u} for n, u in dropped],
            'domain_categories': DOMAIN_CATEGORIES,
            'type_weight': TYPE_WEIGHT,
        },
        'resources': [{k: r[k] for k in ('id', 'name', 'url', 'type', 'domain', 'desc', 'standards', 'http_status', 'categories', 'weight')} for r in rows],
    }
    out = ROOT / 'data' / 'public_resources.yaml'
    out.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=1000), encoding='utf-8')
    print(f'public_resources.yaml: {len(rows)} 条（剔除未验证 {len(dropped)} 条）')
    for n, u in dropped:
        print('  dropped:', n, u)


if __name__ == '__main__':
    main()