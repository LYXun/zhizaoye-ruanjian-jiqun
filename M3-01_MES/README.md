# M3-01 MES · 商业交付级后端与数据库

独立项目根目录：`D:\Agent_Projects\制造业软件集群\M3-01_MES`

这是一个面向真实制造企业的制造执行系统（MES）后端与数据库交付基线，不是演示原型。采用 **PostgreSQL 17 + FastAPI + 分层领域服务**，以 ISA-95 / MESA-11 / ISO 22400 / ISA-88 / GS1-EPCIS / IATF 16949 / ALCOA+ 为设计依据，内置事务化迁移、RBAC、默认 DENY、契约治理、幂等、乐观锁、防错链与 SHA-256 审计哈希链。

## 快速开始

```bash
cd D:/Agent_Projects/制造业软件集群/M3-01_MES
PY=C:/Users/lyxun/AppData/Local/Programs/Python/Python312/python.exe

$PY scripts/pg_supervisor.py        # 常驻托管项目内 PostgreSQL（.runtime/pgdata，端口 55432）
$PY scripts/init_db.py              # 初始化/确认数据库 m3_01_mes
$PY db/migrations/runner.py up      # 执行 8 个事务化迁移
$PY db/seed_loader.py               # 装载 253 条商业演示主数据/事务数据 + 审计链
$PY deploy/start.py --port 23079    # 启动 API 服务
```

- 服务入口：`http://127.0.0.1:23079/`
- OpenAPI：`http://127.0.0.1:23079/docs` · `/openapi.json`
- 存活/就绪：`/healthz`、`/readyz`
- 演示账号（口令统一 `Mes@2026!`，入库为 PBKDF2-HMAC-SHA256 哈希）：`admin` / `planner` / `operator` / `quality` / `supervisor` / `viewer`

## 核心能力

| 维度 | 实现 |
|---|---|
| 主数据 | 工厂/区域/产线/工作中心/设备(OPC UA)/班次/人员/物料/批次库存/BOM/工艺路线/eSOP/缺陷与原因码/质量计划/特性规范/参数规范 |
| 生产执行 | 工单状态机、派工（工序顺序校验）、eSOP、FAI、参数采集、工位报工、停机、ISA-18.2 三级安灯、交接班 |
| 防错链 | BOM 齐套 → FAI 首件 PASS → 参数合规 → 前道完工 → 无质量锁定；任一不满足即阻断报工并给出标准错误码 |
| 质量 | 特性级 USL/LSL 检验、FAIL 自动建 NCR/MRB 8D + 质量锁定 + CRITICAL 安灯、电子签名放行 |
| 物料/WIP | 批次绑定领发料、库存事务、WIP 移动、单件序列号、移动平均口径齐套 |
| 追溯 | ISA-88 电子批记录 EBR、GS1 `urn:epc:id:lot` EPCIS 事件流、正反向谱系、24h 召回影响 |
| 分析 | ISO 22400 OEE 三因子（A×P×Q）、8 项 KPI、MESA-11 11/11、ALCOA+ 9/9 |
| 治理 | 默认 DENY + RBAC、`X-Contract-Id`、`Idempotency-Key` 指纹与重放、`version` 乐观锁、统一 envelope 与错误码目录、append-only 审计 + SHA-256 哈希链（数据库触发器禁止 UPDATE/DELETE） |

## 验收结果（实测）

| 项目 | 结果 |
|---|---|
| 数据库迁移 | 8/8 事务化迁移，51 张业务表 + 5 个分析视图 |
| 种子与审计链 | 253 条业务种子，70 条种子事务哈希链 `intact=True` |
| OpenAPI | 40 路径 / 45 操作 |
| 单元/集成测试 | `python scripts/run_tests.py` → **24/24 PASS**（独立测试库 `m3_01_mes_test`） |
| HTTP 端到端验收 | `python scripts/smoke.py` → **35/35 PASS**（自动复位） |
| 交付门禁 | `python scripts/check.py` → **ERROR 0** |
| 只读 API | 23/23 HTTP 200 |

## 目录结构

```
M3-01_MES/
├── app/                  # config / errors / envelope / security / db / audit / idempotency
│   ├── api/              # deps + routers（health/auth/master/production/materials/quality/traceability/analytics/admin）
│   └── services/         # common / auth / production / materials / quality / traceability / analytics
├── db/
│   ├── ddl/              # 0001_core ~ 0008_views_indexes.sql
│   ├── migrations/       # 事务化迁移执行器（SHA-256 防篡改）
│   └── seeds/            # 商业演示种子 + 装载器
├── config/               # settings.yaml + errors.yaml
├── deploy/               # start.py / Dockerfile / compose.yaml
├── scripts/              # init_db / pg_supervisor / migrate / seed / run_tests / smoke / check
├── tests/                # 24 项单元与集成测试
└── docs/                 # 架构/数据库/API/部署/验收 + 验收结果.json
```

## 生产部署边界

- 生产环境必须通过 `M3MES_JWT_SECRET`、`M3MES_DB_PASSWORD` 覆盖默认配置；`/v1/admin/reset` 仅在 `env=dev` 可用。
- 生产使用外部 PostgreSQL 17（或兼容托管实例），容器编排见 `deploy/compose.yaml`。
- 企业真实组织、主数据签批、排程与设备 OPC UA 点位须由对应责任人确认后接入；本交付库为合成演示工厂数据。
