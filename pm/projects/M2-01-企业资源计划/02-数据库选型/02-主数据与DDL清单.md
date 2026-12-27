<!-- AUTO_GENERATED: build_project_deliverables.py -->
# PM-M2-01-S02 · 主数据与 DDL 清单

> 阶段：S02 数据库选型 · 门禁：G2 · 依据：`skeleton/11-数据库与数据字典设计.md`、`db/schema.sql`、`contracts/schemas/`
> 状态：**参考建议草案（自动生成，待 DATA_OWNER / DBA / ARCH 签字）**。

## 1. 主数据对象唯一主责核对
| 数据对象 | 唯一主责系统（owner_system） | 本系统权限 | 编码规则 |
|---|---|---|---|
| 物料主数据 | M7-09（主数据管理） | 只读/接口申请 | <编码规则待填> |
| BOM | M1-01（产品生命周期管理） | 只读/接口申请 | <编码规则待填> |
| 工艺路线 | M1-07（制造工艺规划与工艺BOM） | 只读/接口申请 | <编码规则待填> |
| 销售订单 | M2-08（订单管理） | 只读/接口申请 | <编码规则待填> |
| 采购订单 | M2-01（企业资源计划） | 读/写（主责） | <编码规则待填> |
| 库存 | M4-01（仓储管理系统） | 只读/接口申请 | <编码规则待填> |
| 凭证 | M10-01（财务共享与总账） | 只读/接口申请 | <编码规则待填> |

- 唯一主责判定：以 `contracts/schemas/O-NN.yaml` 与 `app/ops/master-data.html` 为准；非主责系统只读或通过接口申请，禁止直写（ADR-0006/0007）
- 字段级校验：`db/schema.sql` 19 张基线表 + Alembic 迁移链 `db/migrations/versions/0001_initial.py`

## 2. DDL 与迁移
- 增量迁移脚本 / 回退脚本：`<待填>`
- 敏感字段分级与加密方案：`<待填>`（对齐 `skeleton/19-安全合规与威胁建模.md`）
- 备份周期 / RPO / RTO：`<待填>`（对齐 `infra/backup-restore/policy.yaml`）

## 3. 签字
- DATA_OWNER：`<待填>` / `<待填>` · DBA：`<待填>` / `<待填>` · ARCH：`<待填>` / `<待填>`

<!-- AUTO_BASELINE_START -->
### 参考基线建议（自动派生，待责任角色签字）
- 阶段规范：`pm/stages/S02-数据库选型.md`；门禁 `G2`（数据 Owner + DBA + 架构）；主责 A = `DATA_OWNER`（RACI 唯一 A，见 `pm/03-角色责任与权限分工.md`）
- 建议事项编号：`PM-M2-01-S02`；周期基线：P0 1~2 周；P1 1 周；P2 3~5 天
- 存储组合建议（ADR-0003）：PostgreSQL 16 事务主数据 + TimescaleDB 时序 + Redis 7 幂等/缓存 + S3 归档；`db/schema.sql` 与 Alembic 迁移链
- 主数据对象（7 个）：物料主数据、BOM、工艺路线、销售订单；逐一核对 `contracts/schemas/O-NN.yaml` 的唯一 `owner_system`，非主责只读/走接口
- 门禁要点：选型矩阵含许可/HA/备份/成本；敏感字段分级加密；备份 RPO/RTO 对齐 `infra/backup-restore/policy.yaml`
- 企业待确认：容量与备份参数、DBA 与 DATA_OWNER 实名签字 `<待填>`
<!-- AUTO_BASELINE_END -->
