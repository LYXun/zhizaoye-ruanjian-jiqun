# -*- coding: utf-8 -*-
"""按相关度为每个系统填充公开链接（links），只使用 data/public_resources.yaml 中已验证的资源。

打分规则：
  - 标准匹配（系统 standards 与资源 standards 归一后互相包含）：+6/项
  - 领域映射（资源的 categories 含系统大类）：+4（领域越通用分数略低：映射 >3 个大类时 +2）
  - 系统缩写/名称出现在资源名称、描述或标准中：+4
  - 大类关键词命中：+2/项（最多 +4）
  - 资源类型权重：标准规范/政策文档 3，官方门户/数据集/开源项目 2
每个系统最多 6 条、同类型最多 3 条；不足 4 条时从同大类的领域资源兜底，仍不足用通用标准/官方门户补足。
"""
import pathlib
import re
import sys

import yaml

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import build_systems_yaml as builder  # noqa: E402

CATEGORY_KEYWORDS = {
    'M1': ['CAD', 'PLM', 'STEP', '研发', '设计', '仿真', 'EDA', '工艺', '三维', 'CAE', 'CAM'],
    'M2': ['ERP', 'MRP', '计划', '供应链', '采购', '供应商', '库存', '预测'],
    'M3': ['MES', '制造执行', '工单', '生产', '车间', '排产', '追溯'],
    'M4': ['仓储', 'WMS', '物流', 'AGV', '仓库', '拣选', '运输', '条码'],
    'M5': ['质量', 'SPC', '检验', '实验室', 'QMS', 'FMEA', 'AIAG', '缺陷', '数据集'],
    'M6': ['设备', '能源', '维护', 'EAM', 'CMMS', 'PHM', '预测', '轴承', '振动'],
    'M7': ['OPC', 'MQTT', '数据', '集成', '主数据', '网关', '时序', 'Kafka', '数字孪生', '协议'],
    'M8': ['AI', '视觉', '机器学习', '大模型', '机器人', '推理', 'MLflow', '数据集', '缺陷'],
    'M9': ['安全', 'OT', '等保', '防火墙', '监控', '工控', 'IEC 62443', '入侵', '身份'],
    'M10': ['财务', '人力', '预算', '流程', '审批', 'BPM', '工作流', '数据治理', '元数据'],
    'M11': ['CRM', '客户', '售后', '备件', '报价', '保修', '服务'],
    'M12': ['半导体', '制药', '食品', '冶金', '化工', '成熟度', '评估', 'DCMM', '电池', '政策', '工业'],
}
GENERIC_FALLBACK = ['工业和信息化部', '国家标准全文公开系统', 'ISA 国际自动化学会', 'ISO 9001']


def _norm(s):
    return re.sub(r'[^a-z0-9]+', '', str(s).lower())


def _std_match(sys_std, res_std):
    if not res_std:
        return False
    a, b = _norm(sys_std), _norm(res_std)
    return bool(a) and bool(b) and (a in b or b in a)


def score_system(s, resources):
    scored = []
    tokens = [t.lower() for t in re.findall(r'[A-Za-z][A-Za-z0-9\.\-]{1,}', s['abbr'])]
    for r in resources:
        sc, why = 0, []
        for st in s['standards']:
            if _std_match(st, r.get('standards', '')):
                sc += 6
                why.append(f"标准匹配（{st}）")
        cats = r.get('categories') or []
        if s['category'] in cats:
            sc += 4 if len(cats) <= 3 else 2
            why.append(f"领域相关（{r['domain']}）")
        hay = (r['name'] + ' ' + r['desc'] + ' ' + str(r.get('standards', ''))).lower()
        if (tokens and any(tok in hay for tok in tokens)) or s['name'].lower() in hay:
            sc += 4
            why.append('关键词命中')
        khits = [k for k in CATEGORY_KEYWORDS.get(s['category'], []) if k.lower() in hay]
        if khits:
            sc += min(4, 2 * len(khits))
            why.append('相关词（' + '、'.join(khits[:3]) + '）')
        sc += int(r.get('weight', 1))
        if why:
            scored.append((sc, r, '；'.join(dict.fromkeys(why))))
    scored.sort(key=lambda x: (-x[0], x[1]['id']))
    return scored


def pick(scored, resources, s, limit=6, minimum=4):
    picked, type_count, have = [], {}, set()

    def add(r, why, sc):
        picked.append({'id': r['id'], 'name': r['name'], 'url': r['url'], 'type': r['type'],
                       'domain': r['domain'], 'why': why, 'score': sc})
        type_count[r['type']] = type_count.get(r['type'], 0) + 1
        have.add(r['id'])

    for sc, r, why in scored:
        if len(picked) >= limit:
            break
        if type_count.get(r['type'], 0) >= 3:
            continue
        add(r, why, sc)
    if len(picked) < minimum:
        fb = [r for r in resources if s['category'] in (r.get('categories') or []) and r['id'] not in have]
        fb.sort(key=lambda r: (-r.get('weight', 1), r['id']))
        for r in fb:
            if len(picked) >= minimum:
                break
            add(r, f"同大类兜底（{r['domain']}）", int(r.get('weight', 1)))
    if len(picked) < minimum:
        for name in GENERIC_FALLBACK:
            if len(picked) >= minimum:
                break
            r = next((x for x in resources if x['name'] == name and x['id'] not in have), None)
            if r:
                add(r, '通用基础资源', 1)
    return picked


def main():
    res_doc = yaml.safe_load((ROOT / 'data' / 'public_resources.yaml').read_text(encoding='utf-8'))
    resources = res_doc['resources']
    sys_path = ROOT / 'data' / 'systems.yaml'
    doc = yaml.safe_load(sys_path.read_text(encoding='utf-8'))
    zero = []
    for s in doc['systems']:
        scored = score_system(s, resources)
        links = pick(scored, resources, s)
        s['links'] = links
        s['completeness']['links'] = bool(links)
        if not links:
            zero.append(s['id'])
    doc['meta']['links_note'] = (f"各系统 links 由 scripts/fill_public_links.py 按相关度从 {len(resources)} 条经 HTTP 验证的公开资源中挑选"
                                 f"（每条 links 的 why 字段说明推荐理由）；全部 URL 均验证可访问（2026-12-26）。")
    sys_path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=1000), encoding='utf-8')
    builder.export(doc)
    counts = [len(s['links']) for s in doc['systems']]
    used = {l['id'] for s in doc['systems'] for l in s['links']}
    print(f"fill_public_links: {len(doc['systems'])} 个系统全部填充 links；每系统链接数 min={min(counts)} max={max(counts)} avg={sum(counts)/len(counts):.1f}；引用唯一资源 {len(used)}/{len(resources)}；无链接系统 {len(zero)}")
    unused = [r['id'] + ' ' + r['name'] for r in resources if r['id'] not in used]
    if unused:
        print('  未被引用的资源:', '; '.join(unused[:25]), '...' if len(unused) > 25 else '')


if __name__ == '__main__':
    main()