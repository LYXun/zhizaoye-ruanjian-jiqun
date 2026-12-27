"""M3-01 MES 4.0 · 标准参考模型与口径常量（业务规则与界面共用）。

标准来源（均为公开工业标准，落地以发布机构原文与企业客户要求为准）：
  - ISA-95 / IEC 62264：企业-制造运营-控制分层与对象语义（B2MML 来源）
  - MESA-11：MES 11 大功能模型
  - ISA-88 / IEC 61512：批次、配方、单元与电子批记录
  - ISO 22400：制造运营管理 KPI 定义（OEE / 可用率 / 性能率 / 质量率 / WIP / 生产周期）
  - ISA-101：HMI 高情境感知与异常呈现
  - ISA-18.2 / IEC 62682：报警管理与分级闭环
  - GS1 / EPCIS：物料与产品追溯事件（Commissioning / Transformation / Aggregation / Shipping）
  - IEC 62443 / 等保 2.0 / ALCOA+：访问控制、不可篡改审计与数据完整性
  - IATF 16949：汽车行业追溯、不合格品隔离、8D 纠正措施
"""
from __future__ import annotations

ISA95_LEVELS = [
    {"level": "L4", "name": "企业计划层 ERP", "cycle": "天/周/月", "objects": "生产订单、物料需求、成本、销售订单"},
    {"level": "L3", "name": "制造运营层 MOM/MES", "cycle": "秒/分/班", "objects": "工单、派工、报工、WIP、批次谱系、质量、OEE"},
    {"level": "L2", "name": "监控与数据采集 SCADA", "cycle": "毫秒/秒", "objects": "设备状态、工艺参数、PLC/DCS、报警"},
    {"level": "L1", "name": "控制层 PLC/仪表", "cycle": "毫秒", "objects": "执行机构、传感器、闭环控制"},
    {"level": "L0", "name": "现场设备层", "cycle": "实时", "objects": "机床、装配线、检测仪器、工装"},
]

MESA11_FUNCTIONS = [
    {"id": "F01", "name": "资源分配与状态", "objects": "设备 / 人员 / 物料 / 工装", "implemented": "equipment / personnel / shifts / dispatch_orders"},
    {"id": "F02", "name": "调度与派工", "objects": "工单 / 工序 / 派工单", "implemented": "work_orders / dispatch_orders / route_operations"},
    {"id": "F03", "name": "数据采集与获取", "objects": "报工 / 参数 / 停机 / 工时", "implemented": "reports / parameter_readings / downtime_events"},
    {"id": "F04", "name": "质量管理", "objects": "检验单 / 特性 / NCR / 8D", "implemented": "inspections / inspection_results / nonconformances"},
    {"id": "F05", "name": "维护管理", "objects": "设备状态 / 计划保养 / 停机归因", "implemented": "equipment / downtime_events / andon_events"},
    {"id": "F06", "name": "物料追踪与谱系", "objects": "领发料 / WIP / 批次 / 序列号", "implemented": "material_issues / wip_movements / batches / serials"},
    {"id": "F07", "name": "性能分析", "objects": "OEE / 达成率 / FPY / 周期", "implemented": "ISO 22400 标准 KPI 计算"},
    {"id": "F08", "name": "作业与人员管理", "objects": "班组 / 资质 / 交接班", "implemented": "personnel / shifts / handovers"},
    {"id": "F09", "name": "过程管理", "objects": "eSOP / 防错 / 首件 / 参数越限", "implemented": "sop_steps / dispatch_orders.fai_status / parameter_readings"},
    {"id": "F10", "name": "电子批记录", "objects": "EBR / 电子签名 / 审计追踪", "implemented": "ebr_records / e_signatures / audit_log 哈希链"},
    {"id": "F11", "name": "产品跟踪与谱系", "objects": "正反向追溯 / EPCIS / 召回演练", "implemented": "batches / epcis_events / recall_drills"},
]

# 兼容旧版验收的工单状态机（旧接口保持原有跃迁路径）
TRANSITIONS: dict[str, set[str]] = {
    "CREATED": {"RELEASED", "CANCELLED"},
    "RELEASED": {"IN_PROGRESS", "CANCELLED"},
    "IN_PROGRESS": {"COMPLETED", "CANCELLED"},
    "COMPLETED": {"CLOSED"},
    "CLOSED": set(),
    "CANCELLED": set(),
}

# 标准 MES 派工单状态机（工位作业层）
DISPATCH_TRANSITIONS: dict[str, set[str]] = {
    "RELEASED": {"DISPATCHED", "CANCELLED"},
    "DISPATCHED": {"IN_PROGRESS", "ON_HOLD", "CANCELLED"},
    "IN_PROGRESS": {"COMPLETED", "ON_HOLD"},
    "ON_HOLD": {"DISPATCHED", "IN_PROGRESS", "CANCELLED"},
    "COMPLETED": set(),
    "CANCELLED": set(),
}

ANDON_LEVELS = ["INFO", "WARNING", "CRITICAL"]
ANDON_RESPONSE_SLA_MIN = {"INFO": 30, "WARNING": 15, "CRITICAL": 5}

ISO22400_KPI = [
    {"code": "OEE", "name": "设备综合效率", "formula": "可用率 A × 性能率 P × 质量率 Q", "unit": "%",
     "standard": "ISO 22400-2 / SEMI E10", "source": "planned_minutes, downtime_events, route_operations, reports"},
    {"code": "AVAILABILITY", "name": "可用率", "formula": "(计划生产时间 - 非计划停机) / 计划生产时间", "unit": "%",
     "standard": "ISO 22400-2", "source": "shifts.planned_minutes, downtime_events(planned=0)"},
    {"code": "PERFORMANCE", "name": "性能率", "formula": "(理想节拍 × 总产出数量) / 实际运行时间", "unit": "%",
     "standard": "ISO 22400-2", "source": "route_operations.ideal_cycle_sec, reports.qty+scrap_qty"},
    {"code": "QUALITY", "name": "质量率", "formula": "合格品数 / 总产出数", "unit": "%",
     "standard": "ISO 22400-2", "source": "reports.qty / (reports.qty + reports.scrap_qty)"},
    {"code": "ATTAINMENT", "name": "计划达成率", "formula": "实际产出 / 计划产出 × 100%", "unit": "%",
     "standard": "ISO 22400-2", "source": "work_orders.produced_qty / planned_qty"},
    {"code": "FPY", "name": "一次交检合格率", "formula": "一次送检合格批次 / 送检总批次 × 100%", "unit": "%",
     "standard": "ISO 22400-2 / IATF 16949", "source": "inspections.result"},
    {"code": "LEAD_TIME", "name": "生产周期", "formula": "完工时间 - 首道工序开工时间", "unit": "小时",
     "standard": "ISO 22400-2", "source": "reports.reported_at"},
    {"code": "WIP", "name": "在制品", "formula": "已投料未完工数量，按工序位置汇总", "unit": "件",
     "standard": "ISO 22400-2", "source": "wip_movements, work_orders"},
]

ALCOA_PLUS = [
    {"code": "A", "name": "可归属 Attributable", "check": "每条写操作记录 actor_id / 角色 / 电子签名", "evidence": "audit_log.actor_id, e_signatures"},
    {"code": "L", "name": "清晰 Legible", "check": "时间戳统一 UTC ISO-8601，字段语义明确", "evidence": "occurred_at / reported_at"},
    {"code": "C", "name": "同步 Contemporaneous", "check": "业务事务与审计同事务写入，无事后补录入口", "evidence": "单事务 idem + audit"},
    {"code": "O", "name": "原始 Original", "check": "报工与检验原始值固化，不覆写历史", "evidence": "reports / inspection_results append-only"},
    {"code": "A", "name": "准确 Accurate", "check": "契约头、幂等指纹、乐观锁、量纲与公差校验", "evidence": "X-Contract-Id / Idempotency-Key / version"},
    {"code": "C", "name": "完整 Complete", "check": "批次谱系、EBR 步骤、停机与异常全链路留痕", "evidence": "epcis_events / ebr_records"},
    {"code": "C", "name": "一致 Consistent", "check": "审计 SHA-256 哈希链连续，时间顺序单调", "evidence": "audit_log.prev_hash / entry_hash"},
    {"code": "E", "name": "持久 Enduring", "check": "WAL 持久化，重启不丢，不可删除审计", "evidence": "SQLite WAL + 无 DELETE audit 接口"},
    {"code": "A", "name": "可获取 Available", "check": "审计、批记录、召回报告可查询可导出", "evidence": "/v1/audit, /v1/mes/*"},
]

STANDARDS_MATRIX = [
    {"code": "ISA-95/IEC 62264", "scope": "层级模型与 ERP↔MES 对象语义", "implementation": "L4 工单/订单 → L3 工单/派工/报工/批次 → L2 设备参数；B2MML/CloudEvents 风格集成事件", "level": "标准符合"},
    {"code": "MESA-11", "scope": "MES 11 大功能", "implementation": "F01~F11 全部在对象模型与工作台有对应视图", "level": "标准符合"},
    {"code": "ISA-88/IEC 61512", "scope": "批控制与电子批记录", "implementation": "批次主数据、配方/BOM、EBR 步骤与电子签名", "level": "参考实现"},
    {"code": "ISO 22400", "scope": "MOM KPI 口径", "implementation": "OEE 三因子、达成率、FPY、生产周期、WIP 按标准公式计算并公开输入量", "level": "标准符合"},
    {"code": "ISA-101", "scope": "HMI 设计与异常呈现", "implementation": "高情境感知工业浅色控制台、状态色编码、异常置顶与分级过滤", "level": "设计原则"},
    {"code": "ISA-18.2/IEC 62682", "scope": "报警管理", "implementation": "Andon 三级（INFO/WARNING/CRITICAL）+ 确认/响应时限/闭环", "level": "参考实现"},
    {"code": "GS1/EPCIS", "scope": "编码与追溯事件", "implementation": "GTIN/批次 URN，Commissioning/Transformation/Aggregation/Shipping 事件流", "level": "标准符合"},
    {"code": "IATF 16949", "scope": "汽车行业质量与追溯", "implementation": "齐套防错、首件检验、不合格品隔离、NCR/MRB、8D 阶段、正反向追溯与召回演练", "level": "场景对齐"},
    {"code": "IEC 62443 / 等保 2.0", "scope": "OT/IT 安全", "implementation": "默认 DENY、RBAC 权限、契约头、幂等、不可篡改审计哈希链、仅绑定 127.0.0.1", "level": "基线对齐"},
    {"code": "ALCOA+ / 21 CFR Part 11 思路", "scope": "数据完整性与电子签名", "implementation": "同事务审计、哈希链、电子签名（签名人/含义/理由/摘要），演示级实现", "level": "参考实现"},
    {"code": "OPC UA/IEC 62541", "scope": "设备数据采集", "implementation": "设备登记协议字段 + 参数采集接口（演示为合成值，生产接真实 OPC UA/Modbus）", "level": "接口预留"},
]
