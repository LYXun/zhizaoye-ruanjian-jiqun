// 自动生成 · 由 scripts/build_template_subsystem.py 派生，请勿手改
window.MFG_TEMPLATE = {
  "version": "4.0.0",
  "status": "MES 4.0 标准重构已完成 · 13/13 冒烟 + 42/42 测试 + 8 视图渲染通过 · 待用户验收同意",
  "approved_for_batch": false,
  "system": {
    "id": "M3-01",
    "name": "制造执行系统",
    "abbr": "MES",
    "category": "M3",
    "category_name": "生产运营与制造执行",
    "priority": "P0",
    "wave": "Wave 1",
    "isa95": "L3 制造运营层（MOM）",
    "port": 22079,
    "domain": "domain_m3",
    "site_mount": "/api/m3-01",
    "pm_folder": "pm/projects/M3-01-制造执行系统",
    "archive": "systems/M3-01/README.md",
    "contract_id": "IF-0001",
    "upstream": [
      "M2-03",
      "M2-01",
      "M1-07",
      "M7-10"
    ],
    "downstream": [
      "M7-01",
      "M7-05",
      "M4-01",
      "M5-02",
      "M5-01",
      "M6-04",
      "M7-06",
      "M3-09"
    ],
    "chains": [
      "CH-06 工单执行到成本结算闭环",
      "CH-08 批次追溯与召回"
    ]
  },
  "selection_reasons": [
    "P0 / Wave 1 / L3 制造运营核心，是 12 大类 180 系统中业务密度最高的系统之一",
    "已有可运行工单状态机、报工幂等、批次正反向追溯与 append-only 审计，能完整验证 ADR-0001~0009",
    "上游 4 个 / 下游 8 个 / 接口 44 条，覆盖契约头、乐观锁、默认 DENY 与对账等全部集成场景",
    "端口 22079 已由五位数端口总表一对一绑定，项目管理文件夹 11 阶段齐套，适合作为复制基线"
  ],
  "architecture": {
    "reference_stack": "ADR-0002~0008（Python 3.12 / FastAPI / Pydantic v2 / PostgreSQL 16 + TimescaleDB / OIDC-JWT / RBAC+ABAC / CloudEvents / OTel）",
    "granularity": "ADR-0009（12 业务域模块化服务组内的独立子系统实例，禁止 180 微服务）",
    "auth_default": "DENY",
    "idempotency": "强制 Idempotency-Key + 请求指纹冲突检测",
    "concurrency": "乐观锁 version 字段，冲突返回 409 VERSION_CONFLICT",
    "audit": "append-only 审计台账，记录 actor / action / target / contract / trace",
    "observability": "healthz / readyz / version / template-meta + trace_id & request_id envelope"
  },
  "api_endpoints": [
    {
      "method": "GET",
      "path": "/healthz",
      "desc": "存活探针",
      "auth": false
    },
    {
      "method": "GET",
      "path": "/readyz",
      "desc": "就绪探针与状态机规模",
      "auth": false
    },
    {
      "method": "GET",
      "path": "/v1/template/meta",
      "desc": "模板元数据与复制规则",
      "auth": false
    },
    {
      "method": "GET",
      "path": "/v1/work-orders",
      "desc": "工单列表与合法状态跃迁表",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/work-orders",
      "desc": "创建工单（幂等）",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/work-orders/{no}",
      "desc": "查询工单详情",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/work-orders/{no}/transition",
      "desc": "状态机流转（乐观锁 + 幂等）",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/work-orders/{no}/report",
      "desc": "工序报工（幂等 + 超量校验）",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/trace/{batch_no}",
      "desc": "批次正反向追溯（all/forward/backward）",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/audit",
      "desc": "append-only 审计查询",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/metrics",
      "desc": "示范看板指标与产线汇总",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/operations",
      "desc": "工单工序进度查询",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/batches",
      "desc": "批次台账查询",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/inspections",
      "desc": "质检登记（FAIL 自动触发质量异常）",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/exceptions",
      "desc": "异常台账查询",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/exceptions",
      "desc": "异常上报（幂等）",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/exceptions/{no}/resolve",
      "desc": "异常闭环（幂等）",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/",
      "desc": "独立示范 Web 应用（ISA-101 工业 MES 工作台）",
      "auth": false
    },
    {
      "method": "GET",
      "path": "/web/{asset}",
      "desc": "示范静态资源白名单",
      "auth": false
    },
    {
      "method": "GET",
      "path": "/v1/demo/token",
      "desc": "本机 dev/test 演示令牌签发",
      "auth": false
    },
    {
      "method": "GET",
      "path": "/v1/demo/scenario",
      "desc": "演示剧本与种子快照",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/demo/reset",
      "desc": "演示数据复位（仅本机 dev/test）",
      "auth": false
    },
    {
      "method": "GET",
      "path": "/v1/mes/master-data",
      "desc": "主数据：产线/工作中心/设备/班次/人员/物料/BOM/工艺/eSOP/缺陷与原因码/检验特性",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/mes/dashboard",
      "desc": "车间实时态势与 OEE / 达成率 / FPY / WIP / 安灯汇总",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/mes/dispatch",
      "desc": "工序派工单台账",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/mes/dispatch",
      "desc": "下发工序派工单（幂等）",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/mes/dispatch/{no}/action",
      "desc": "派工 START / PAUSE / RESUME / COMPLETE",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/mes/station/{no}",
      "desc": "工位视图：派工/工艺/eSOP/参数/首件/历史报工",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/mes/station/report",
      "desc": "工位报工（FAI/参数/跳序/质量锁定防错 + WIP/EPCIS/EBR 联动）",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/mes/parameters",
      "desc": "设备工艺参数采集（越限阻断并触发 CRITICAL 安灯）",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/mes/fai",
      "desc": "首件检验 FAI（PASS 放行 / FAIL 锁定并告警）",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/mes/kit/{wo_no}",
      "desc": "BOM 齐套检查",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/mes/materials",
      "desc": "领发料 / WIP 移动 / 单件序列号",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/mes/materials/issue",
      "desc": "领发料事务并绑定工单批次",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/mes/handovers",
      "desc": "交接班台账",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/mes/handovers",
      "desc": "登记交接班",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/mes/inspections",
      "desc": "检验单 / 特性级测量结果 / 检验计划",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/mes/inspections",
      "desc": "特性级检验登记（USL/LSL 判定，FAIL 自动 NCR + 质量锁定）",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/mes/ncr",
      "desc": "NCR / MRB 8D / 质量锁定台账",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/mes/ncr/{no}/disposition",
      "desc": "MRB 处置结论",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/mes/holds/{no}/release",
      "desc": "电子签名放行质量锁定",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/mes/oee",
      "desc": "ISO 22400 OEE 三因子与产线/停机分解",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/mes/kpi",
      "desc": "ISO 22400 标准 KPI 口径与取值",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/mes/andon",
      "desc": "ISA-18.2 三级安灯台账",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/mes/andon",
      "desc": "发起安灯呼叫",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/mes/andon/{no}/action",
      "desc": "安灯确认 / 闭环与响应时限",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/mes/downtime",
      "desc": "设备停机事件与 Pareto 分类",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/mes/downtime",
      "desc": "登记停机事件并纳入 OEE",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/mes/ebr/{batch_no}",
      "desc": "ISA-88 电子批记录 EBR 与电子签名",
      "auth": true
    },
    {
      "method": "POST",
      "path": "/v1/mes/ebr/sign",
      "desc": "EBR 电子签名（SHA-256 摘要）",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/mes/epcis",
      "desc": "GS1/EPCIS 事件流",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/mes/recall/{batch_no}",
      "desc": "召回影响分析报告与 SLA",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/mes/compliance",
      "desc": "MESA-11 / ALCOA+ / 审计 SHA-256 哈希链自检",
      "auth": true
    },
    {
      "method": "GET",
      "path": "/v1/mes/integration",
      "desc": "ISA-95 / CloudEvents 集成事件流",
      "auth": true
    }
  ],
  "stages": [
    {
      "code": "S00",
      "name": "立项与范围基线",
      "gate": "G0",
      "primary": "PMO",
      "built": "范围、上下游、KPI、档案与 Wave 归属已由 180 系统台账派生",
      "manual": "预算量级与业务负责人签字"
    },
    {
      "code": "S01",
      "name": "项目框架搭建",
      "gate": "G1",
      "primary": "ARCH",
      "built": "独立工程、四环境配置、22079 端口、ADR 登记与 CI 门禁",
      "manual": "架构负责人对参考栈裁决签字"
    },
    {
      "code": "S02",
      "name": "数据库选型",
      "gate": "G2",
      "primary": "DATA_OWNER",
      "built": "PG16+TimescaleDB 选型矩阵、7 主数据对象、DDL 与种子",
      "manual": "数据 Owner 对唯一主责与敏感字段分级签字"
    },
    {
      "code": "S03",
      "name": "服务器选型",
      "gate": "G3",
      "primary": "SRE",
      "built": "OT/DMZ/IT 分区、容量/SLO 基线、部署规格模板",
      "manual": "真实资源规格、RTO/RPO 与安全合规签字"
    },
    {
      "code": "S04",
      "name": "插件选型",
      "gate": "G2/G5",
      "primary": "ARCH",
      "built": "依赖清单、许可证、零明文凭据扫描与 sqlite3 零外部依赖演示仓储",
      "manual": "SBOM 与高危漏洞放行签字"
    },
    {
      "code": "S05",
      "name": "项目工作人员责任分工",
      "gate": "G0",
      "primary": "PMO",
      "built": "RACI 与 11 阶段唯一 A 角色矩阵",
      "manual": "实名责任人登记与签字"
    },
    {
      "code": "S06",
      "name": "任务分配",
      "gate": "G1",
      "primary": "PMO",
      "built": "WBS T-102、里程碑、SQLite 持久化业务服务与可操作示范 Web",
      "manual": "研发任务认领与排期确认"
    },
    {
      "code": "S07",
      "name": "成果验收周期",
      "gate": "G6",
      "primary": "QA",
      "built": "API/单元/契约/安全/冒烟自动化验收集 + 四步演示剧本",
      "manual": "UAT 业务验收人与测试负责人签字"
    },
    {
      "code": "S08",
      "name": "部署、实施与验收",
      "gate": "G7",
      "primary": "SRE",
      "built": "独立 22079 启动器、同源挂载、示范数据复位、灰度与回退方案",
      "manual": "上线四角色放行与回退演练记录"
    },
    {
      "code": "S09",
      "name": "运维交接与复盘",
      "gate": "G8",
      "primary": "PMO",
      "built": "交接清单、告警与值班模板",
      "manual": "运维接班人、复盘结论入池"
    },
    {
      "code": "S10",
      "name": "贯穿治理与资料归档",
      "gate": "G0~G8",
      "primary": "PMO",
      "built": "风险变更问题台账、人工签字区保护机制",
      "manual": "企业真实变更、风险与决策记录"
    }
  ],
  "copy_rules": {
    "replace": [
      "template.yaml: system.id / name / abbr / port / domain / pm_folder / archive",
      "config/*.yaml: service.id / service.port / service.name",
      "db/ddl.sql、db/seed.sql 与 db/demo_seed.yaml: 目标子系统业务表与合成演示场景",
      "app/domain.py 与 app/m3_01_storage.py: 目标子系统业务状态机、幂等规则、追溯逻辑与演示仓储",
      "web/index.html + app.js + style.css + mes.css + mes-charts.js: 目标子系统工业工作台与业务表单",
      "app/mes_model.py: 目标子系统标准条款、指标口径与合规矩阵常量",
      "tests/test_template.py: 目标子系统核心业务验收用例"
    ],
    "keep": [
      "app/main.py 骨架约束：默认 DENY、幂等、契约头、乐观锁、envelope、审计、探针",
      "deploy/start.py 五位数端口启动模式与文档/数据白名单边界",
      "web/ ISA-101 工业控制台布局、异常置顶、状态色编码、契约治理可视化与本机演示令牌边界",
      "11 阶段项目文件夹结构与人工签字区保护策略"
    ],
    "adapt": [
      "按 config/port-registry.yaml 取目标子系统唯一五位数端口（22001-22180）",
      "按 systems/<ID>/README.md 注入业务对象、KPI 与上下游契约",
      "按 db/data_model.yaml + db/schema_domains.sql 选用域表子集"
    ],
    "forbid": [
      "禁止复用 22079 端口或复制 M3-01 工单业务数据到其他子系统",
      "禁止写入真实账号、口令、内网 IP、客户与合同数据",
      "禁止跳过 G0→G1→G2→G3→G6→G7→G8 顺序门禁"
    ]
  },
  "acceptance_checks": {
    "automated": [
      "独立 22079 端口启动并通过 healthz / readyz / template-meta",
      "默认 DENY：无令牌写请求返回 401/403",
      "契约头与幂等键：缺 Idempotency-Key 或 X-Contract-Id 被拒；同键重放不重复写入",
      "状态机：CREATED→RELEASED→IN_PROGRESS→COMPLETED→CLOSED，非法跃迁 400、过期版本 409",
      "报工：超计划数量拒绝；累计达计划自动 COMPLETED",
      "批次追溯：正反向追溯与 aspect 过滤正确，未知批次 404",
      "append-only 审计：创建/流转/报工均落账且可按目标查询",
      "同源站点挂载 /api/m3-01 与模板验收页 200；全量测试与站点冒烟由 build_all.py 门禁保证",
      "示范种子与 SQLite 持久化：8 张工单 / 3 产线 / 3 道工序 / 批次谱系 / 质检与异常齐套，重启后数据不丢",
      "示范指标与工序/质检/异常闭环：metrics、operations、inspections、exceptions 与 resolve 全部可用",
      "批次谱系图与召回影响：跨工单上下游节点/边、FAIL 质检风险等级与召回名单正确",
      "独立示范 Web 应用：22079 首页与白名单静态资源 200，本机演示令牌可签发且非本机拒绝",
      "演示剧本端到端：新建工单→下发→工序报工→质检→追溯→异常闭环全链路通过，复位恢复种子",
      "标准 MES 只读 API 18 项全 200；ISO 22400 OEE 三因子计算正确（OEE 68.5% / A 93.1% / P 74.0% / Q 99.4%）",
      "标准工位防错链：FAI 未 PASS 阻断报工、前道未完工禁止跳序、参数越限阻断、质量锁定阻断，正向报工成功并联动 WIP/EPCIS/EBR",
      "MESA-11 11/11 覆盖、ALCOA+ 9/9 PASS、57 条审计 SHA-256 哈希链完整（intact=True）"
    ],
    "manual_signoff": [
      "架构负责人确认：工程骨架 / ADR 技术基线可作为 179 个子系统复制基线",
      "数据 Owner 确认：主数据唯一主责与 DDL 口径已签",
      "QA 确认：自动化验收与 UAT 测试口径已签",
      "业务/产品负责人确认：同意批量建设其余 179 个子系统；真实组织、预算、排期与资源规格保持 <待填>"
    ]
  },
  "verification": {
    "status": "pass",
    "passed": 16,
    "failed": 0,
    "checked_at": "2026-12-27 23:42:10",
    "port": 22079,
    "smoke_port": 29079,
    "items": [
      {
        "name": "独立 22079 端口启动并通过 healthz / readyz / template-meta",
        "status": "pass",
        "detail": "22079 登记端口 healthz=200 readyz=200 meta=200（隔离验收 29079）"
      },
      {
        "name": "默认 DENY：无令牌写请求返回 401/403",
        "status": "pass",
        "detail": "GET=401 POST=401"
      },
      {
        "name": "契约头与幂等键：缺 Idempotency-Key 或 X-Contract-Id 被拒；同键重放不重复写入",
        "status": "pass",
        "detail": "无头=400 无契约=400 重放=201(data一致=True) 冲突=409"
      },
      {
        "name": "状态机：CREATED→RELEASED→IN_PROGRESS→COMPLETED→CLOSED，非法跃迁 400、过期版本 409",
        "status": "pass",
        "detail": "非法=400 过期版本=409 全链路=CREATED→CLOSED(200)"
      },
      {
        "name": "报工：超计划数量拒绝；累计达计划自动 COMPLETED",
        "status": "pass",
        "detail": "重放一致=True 超量=400 完工=200"
      },
      {
        "name": "批次追溯：正反向追溯与 aspect 过滤正确，未知批次 404",
        "status": "pass",
        "detail": "all=200 backward=200 404=404"
      },
      {
        "name": "append-only 审计：创建/流转/报工均落账且可按目标查询",
        "status": "pass",
        "detail": "审计动作=['CREATE_WORK_ORDER', 'TRANSITION_WORK_ORDER', 'REPORT_PROGRESS', 'REPORT_PROGRESS']"
      },
      {
        "name": "同源站点挂载 /api/m3-01 与模板验收页 200；全量测试与站点冒烟由 build_all.py 门禁保证",
        "status": "pass",
        "detail": "同源 API=200 示范版本验收页=200（全量测试门禁见 build_all.py）"
      },
      {
        "name": "示范种子与 SQLite 持久化：8 张工单 / 3 产线 / 3 道工序 / 批次谱系 / 质检与异常齐套，重启后数据不丢",
        "status": "pass",
        "detail": "复位=200 种子 工单=8 批次=5 · 重启后新建工单=200"
      },
      {
        "name": "示范指标与工序/质检/异常闭环：metrics、operations、inspections、exceptions 与 resolve 全部可用",
        "status": "pass",
        "detail": "工序=200 质检=201 异常上报=201 闭环=200"
      },
      {
        "name": "批次谱系图与召回影响：跨工单上下游节点/边、FAIL 质检风险等级与召回名单正确",
        "status": "pass",
        "detail": "FAIL风险=HIGH 下游工单=['WO-2612-006']"
      },
      {
        "name": "独立示范 Web 应用：22079 首页与白名单静态资源 200，本机演示令牌可签发且非本机拒绝",
        "status": "pass",
        "detail": "首页=200 资源=200/200 越权=404 令牌=200 令牌调用=200"
      },
      {
        "name": "演示剧本端到端：新建工单→下发→工序报工→质检→追溯→异常闭环全链路通过，复位恢复种子",
        "status": "pass",
        "detail": "剧本=201/200/200/201/200/200 复位工单=8 异常恢复=True"
      },
      {
        "name": "标准 MES 只读 API 18 项全 200；ISO 22400 OEE 三因子计算正确（OEE 68.5% / A 93.1% / P 74.0% / Q 99.4%）",
        "status": "pass",
        "detail": "只读=18/18 OEE=68.5 A/P/Q=93.1/74.0/99.4"
      },
      {
        "name": "标准工位防错链：FAI 未 PASS 阻断报工、前道未完工禁止跳序、参数越限阻断、质量锁定阻断，正向报工成功并联动 WIP/EPCIS/EBR",
        "status": "pass",
        "detail": "FAI阻断=400 FAI=200 跳序阻断=400 锁定阻断=400 正向报工=200 WIP=WIP-6DB8E640 防错=['FAI 校验', '工序顺序校验', '参数越限防错', '质量锁定校验']"
      },
      {
        "name": "MESA-11 11/11 覆盖、ALCOA+ 9/9 PASS、57 条审计 SHA-256 哈希链完整（intact=True）",
        "status": "pass",
        "detail": "MESA-11=11 ALCOA+=9 哈希链=59 intact=True"
      }
    ]
  },
  "demo": {
    "version": "4.0.0-demo-1",
    "url": "http://127.0.0.1:22079/",
    "web_dir": "subsystems/M3-01/web",
    "storage": "subsystems/M3-01/data/mes_demo.sqlite3",
    "seed_source": "subsystems/M3-01/db/demo_seed.yaml",
    "plant": "示范工厂 DEMO-01",
    "runtime": "标准库 sqlite3（WAL）+ 约 40 张标准 MES 表 + 合成种子；生产目标 PostgreSQL 16 + TimescaleDB（db/ddl.sql）",
    "standards": [
      "ISA-95/IEC 62264",
      "MESA-11",
      "ISA-88/IEC 61512",
      "ISO 22400",
      "ISA-101",
      "ISA-18.2/IEC 62682",
      "GS1/EPCIS",
      "IATF 16949",
      "ALCOA+"
    ],
    "highlights": [
      "ISA-95 L3 完整主数据：3 产线 / 3 工作中心 / 7 设备 / 3 班次 / 11 人员 / 6 物料 / BOM / 3 工艺路线 / 9 工序 / eSOP / 缺陷与原因码 / 检验计划与特性",
      "ISA-101 工业 8 视图工作台：异常置顶、KPI 条、OEE 三因子分解、工位 eSOP、谱系图、合规矩阵、CSV 导出",
      "标准工位防错链：BOM 齐套 → FAI 首件 PASS → 参数越限阻断 → 严格工序顺序 → 质量锁定阻断，联动 WIP / EPCIS / EBR",
      "ISO 22400 实测 OEE 68.5%（A 93.1% / P 74.0% / Q 99.4%），8 项 KPI 口径 + 停机 Pareto",
      "IATF 16949 质量闭环：特性级 USL/LSL 检验、NCR/MRB 8D、电子签名放行、24h 召回影响报告",
      "GS1/EPCIS 事件流 + ISA-88 电子批记录 + 57 条种子事务 SHA-256 审计哈希链（ALCOA+ 9 要素全 PASS）",
      "保留旧版 22 接口与 8 工单 / 5 成品批次种子，13/13 HTTP 冒烟与 7 项单元测试全兼容"
    ],
    "scenario": [
      {
        "step": 1,
        "title": "车间态势与异常置顶",
        "desc": "查看 OEE 三因子、产线状态与 CRITICAL 安灯 AND-2612-001",
        "api": "GET /v1/mes/dashboard"
      },
      {
        "step": 2,
        "title": "工位防错链",
        "desc": "检查 FAI / 参数越限 / 工序顺序 / 质量锁定对报工的阻断与放行",
        "api": "GET /v1/mes/station/{no} → POST /v1/mes/fai → /station/report"
      },
      {
        "step": 3,
        "title": "质量与 MRB 处置",
        "desc": "查看 FG-2612-C041 特性级 FAIL、NCR、质量锁定与电子签名放行",
        "api": "GET /v1/mes/ncr → POST /v1/mes/ncr/{no}/disposition → /holds/{no}/release"
      },
      {
        "step": 4,
        "title": "谱系、召回与 EBR",
        "desc": "核对 FG-2612-A031 → WO-2612-006 → FG-2612-A061 跨工单谱系与 EPCIS/EBR",
        "api": "GET /v1/mes/recall/{batch_no} → /v1/mes/ebr/{batch_no}"
      },
      {
        "step": 5,
        "title": "合规自检与复位",
        "desc": "核对 MESA-11 覆盖、ALCOA+ 与审计哈希链，复位恢复 57 条种子审计",
        "api": "GET /v1/mes/compliance → POST /v1/demo/reset"
      }
    ]
  },
  "stats": {
    "port": 22079,
    "stages": 11,
    "endpoints": 54,
    "automated_checks": 16,
    "manual_signoffs": 4
  }
};
