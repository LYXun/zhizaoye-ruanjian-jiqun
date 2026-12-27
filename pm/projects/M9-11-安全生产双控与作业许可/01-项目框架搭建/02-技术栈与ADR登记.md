<!-- AUTO_GENERATED: build_project_deliverables.py -->
# PM-M9-11-S01 · 技术栈与 ADR 登记

> 阶段：S01 · 门禁：G1 · 状态：**参考建议草案（自动生成，沿用 ADR-0001~0009，偏离须新立 ADR）**。

## 1. 参考技术栈裁决
| 层 | 参考选型 | ADR |
|---|---|---|
| 后端 | Python 3.12 + FastAPI + Pydantic v2 + SQLAlchemy 2 + Alembic | ADR-0002 |
| 前端 | 原生 ES Modules 零构建 | ADR-0002 / 0005 |
| 存储与消息 | PostgreSQL 16 + TimescaleDB + Redis 7 + RabbitMQ 3.13 + MQTT + S3 | ADR-0003 |
| 部署 | Compose（dev/test）+ K8s（staging/prod） | ADR-0004 |
| 身份权限审计 | OIDC/JWT + mTLS + RBAC/ABAC 默认 DENY + append-only 审计 | ADR-0006 |
| API 与集成 | OpenAPI 3.1 + CloudEvents 1.0 + Outbox/Inbox + 幂等/死信/对账 | ADR-0007 |
| 可观测性与 SLO | OTel + Prometheus/Loki/Tempo/Grafana | ADR-0008 |
| 服务粒度 | 12 业务域模块化服务组 | ADR-0009 |
| 规范中立 | 总纲技术中立，参考栈仅作裁决基线 | ADR-0001 |

## 2. 安全生产双控与作业许可（M9-11）专属决策
- Wave 归属：Wave 2（P1 扩展） · 优先级 `P1` · 归口 `EHS 部 / 信息安全部` · 部署形态 `SaaS/本地`
- 接口机制：`contracts/interfaces/IF-NNNN.yaml`（本系统 4 条）；本期启用清单 `<待填>`
- 主数据对象（4 个）：风险分级管控清单、隐患整改单、作业许可票、培训记录；唯一主责以 `contracts/schemas/O-NN.yaml` 为准
- 商业/既有平台适配（如有）：`<待填>`（按 ADR-0001 登记适配层与契约边界）

## 3. 偏离 ADR 登记
| 编号 | 偏离内容 | 理由 | 审批 |
|---|---|---|---|
| `<待填>` | `<待填>` | `<待填>` | ARCH `<待填>` |

## 4. 签字
- ARCH：`<待填>` / `<待填>` · DEV：`<待填>` / `<待填>`

<!-- AUTO_BASELINE_START -->
### 参考基线建议（自动派生，待责任角色签字）
- 阶段规范：`pm/stages/S01-项目框架搭建.md`；门禁 `G1`（架构负责人）；主责 A = `ARCH`（RACI 唯一 A，见 `pm/03-角色责任与权限分工.md`）
- 建议事项编号：`PM-M9-11-S01`；周期基线：P0 1~2 周；P1 1 周；P2 3 天
- 工程基线：沿用 `shared/mfg_common` + `services/{gateway,identity,integration}` 目录与 CI G0~G8（`ci/checks.yaml`）
- 参考栈裁决：ADR-0001~0009（Python 3.12/FastAPI、零构建前端、Compose+K8s、OIDC/JWT、CloudEvents）；偏离须新立 ADR 由 ARCH 签字
- 配置与端口（全五位数）：`config/{base,dev,test,staging,prod}.yaml` 零明文凭据；本地网站 20010、核心 20000-20002、MES 20012、12 业务域 21001-21012；本系统 M9-11 登记端口 `22176`（180 子系统 22001-22180 一对一，见 `config/port-registry.yaml`）
- 企业待确认：代码仓库与分支策略、CI 平台、生产/OT 侧端口放行与 ARCH 签字 `<待填>`
<!-- AUTO_BASELINE_END -->
