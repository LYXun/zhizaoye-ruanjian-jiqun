# PM-M3-01-S01 · 技术栈与 ADR 登记

> 阶段：S01 项目框架搭建 · 门禁：G1 · 模板来源：`pm/templates/03-框架搭建检查表.md.template`
> 状态：**参考建议草案，沿用 ADR-0001~0009；偏离须新立 ADR 并由 ARCH 签字**。

## 1. 参考技术栈建议（ADR-0002~0009）
| 层 | 参考选型 | ADR |
|---|---|---|
| 后端 | Python 3.12 + FastAPI + Pydantic v2 + SQLAlchemy 2 + Alembic | ADR-0002 |
| 前端 | 原生 ES Modules 零构建；`app/common.js` + `app/ops/ops-common.js` | ADR-0002 / ADR-0005 |
| 存储与消息 | PostgreSQL 16 + TimescaleDB + Redis 7 + RabbitMQ 3.13 + MQTT + S3 | ADR-0003 |
| 部署 | Compose（dev/test）+ K8s（staging/prod） | ADR-0004 |
| 仓库与流水线 | 单一主仓 + 版本化标签 + CI G0~G8 | ADR-0005 |
| 身份权限审计 | OIDC/JWT + mTLS + RBAC/ABAC（默认 DENY）+ append-only 审计 | ADR-0006 |
| API 与集成 | OpenAPI 3.1 + CloudEvents 1.0 + Outbox/Inbox + 幂等/死信/对账 | ADR-0007 |
| 可观测性与 SLO | OTel + Prometheus/Loki/Tempo/Grafana；P0 可用性 0.999 / p95 300ms | ADR-0008 |
| 服务粒度 | 12 业务域模块化服务组，禁止 180 微服务 | ADR-0009 |
| 规范与技术中立 | 总纲规范技术中立，参考栈仅作裁决基线 | ADR-0001 |

## 2. M3-01 专属技术决策（待确认）
- 是否与 MES 既有平台/厂商产品集成或替换：`<待填>`（若采用商业 MES，须按 ADR-0001 技术中立原则登记适配层与契约边界）
- 工单/报工写入链路的幂等键与事务边界：`Idempotency-Key` + Outbox（参考 `services/integration/app.py`）
- 车间 OT 数据采集路径：L0-L2 → DMZ 边缘网关（M7-05）→ M3-01，禁止生产网直连扫描
- 44 条 IF 契约中本期启用的契约编号清单：`<待填>`（以 `contracts/interfaces/IF-NNNN.yaml` 为准）

## 3. ADR 偏离登记
| 编号 | 偏离内容 | 理由 | 审批 |
|---|---|---|---|
| `<待填>` | `<待填>` | `<待填>` | ARCH `<待填>` |

## 4. 签字
- ARCH：`<待填>` / `<待填>` · DEV：`<待填>` / `<待填>`
