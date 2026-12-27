# -*- coding: utf-8 -*-
"""制造业软件清单数据模型：每条记录用一个紧凑的 S(...) 描述，后续由 build 脚本展开。"""

CATEGORIES = [
    ("M1", "研发设计与产品工程"),
    ("M2", "计划与供应链"),
    ("M3", "生产运营与制造执行"),
    ("M4", "仓储物流与场内配送"),
    ("M5", "质量与实验室"),
    ("M6", "设备资产与能源"),
    ("M7", "工业数据与集成底座"),
    ("M8", "智能应用与工业AI"),
    ("M9", "工厂基础设施与OT安全"),
    ("M10", "运营管理与财经人力"),
    ("M11", "营销客户与售后服务"),
    ("M12", "行业专用与转型治理"),
]

LAYERS = {
    "L0/L1": "L0/L1 设备与控制层",
    "L2": "L2 监控与数据采集层",
    "L3": "L3 制造运营层（MOM）",
    "L4": "L4 经营管理层（ERP）",
    "L5": "L5 生态协同层",
    "X-研发": "横向 · 产品研发工程",
    "X-底座": "横向 · 数据与集成底座",
    "X-安全": "横向 · 基础设施与安全",
}


def _sp(val, comma=False):
    if not val:
        return []
    if isinstance(val, (list, tuple)):
        return [str(x).strip() for x in val if str(x).strip()]
    parts = val.replace(',', '|').split('|') if comma else val.split('|')
    return [x.strip() for x in parts if x.strip()]


def S(id, name, abbr, cat, layer, priority, desc, F='', P='', O='', U='', D='', STD='',
      K='', I='', C='', T='', W='', DEP='', WK='', BG='', TG=''):
    """构造一条系统清单记录。

    字段：编号/名称/缩写/类别/层级/优先级/定位
          F 核心功能 P 业务痛点 O 核心数据对象 U 上游 D 下游
          STD 标准 K KPI I 国际代表产品 C 国产代表产品
          T 选型要点 W 常见坑 DEP 部署形态 WK 周期 BG 预算量级 TG 适用行业
    """
    return {
        'id': id, 'name': name, 'abbr': abbr, 'category': cat, 'layer': layer,
        'priority': priority, 'description': desc,
        'functions': _sp(F), 'pain_points': _sp(P), 'data_objects': _sp(O),
        'upstream': _sp(U, comma=True), 'downstream': _sp(D, comma=True), 'standards': _sp(STD),
        'kpis': _sp(K), 'vendors_intl': _sp(I), 'vendors_cn': _sp(C),
        'selection_tips': _sp(T), 'pitfalls': _sp(W),
        'deploy': DEP or '本地/混合', 'weeks': WK or '8-16 周', 'budget': BG or '20-80 万（参考）',
        'industries': _sp(TG) or ['通用'],
    }