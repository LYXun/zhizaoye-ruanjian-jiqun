# -*- coding: utf-8 -*-
"""制造业软件集群 · 百科知识源（人工编写的结构化数据，经 build_wiki_data.py 与系统清单交叉校验后输出）。"""
from ._base import LAYERS, CATEGORY_META, LAYER_NAMES, CATEGORY_NAMES
from .glossary import GLOSSARY
from .kpis import KPIS
from .objects import OBJECTS
from .objects_extra import OBJECTS_EXTRA
OBJECTS = OBJECTS + OBJECTS_EXTRA
from .standards import STANDARDS
from .industries import INDUSTRIES
from .patterns import PATTERNS
from .vendors import VENDORS
from .roadmap import ROADMAP, ROADMAP_WEEKS, ROLES

# 标准别名归一（清单中的写法 → 百科规范的 code）
STANDARD_ALIASES = {
    'GB/T 22239': '等保2.0',
    'ISO 14067': 'ISO 14064/14067',
}

# 数据对象别名归一（清单中的写法 → 百科规范名）
OBJECT_ALIASES = {
    '质检报告': '检验报告',
    '质量检验记录': '质量记录',
    '检验记录': '检验报告',
    '质检记录': '质量记录',
    '接口日志': '数据接口日志',
}

__all__ = [
    'LAYERS', 'CATEGORY_META', 'LAYER_NAMES', 'CATEGORY_NAMES', 'GLOSSARY', 'KPIS', 'OBJECTS',
    'STANDARDS', 'INDUSTRIES', 'PATTERNS', 'VENDORS', 'ROADMAP', 'ROADMAP_WEEKS', 'ROLES', 'STANDARD_ALIASES', 'OBJECT_ALIASES',
]