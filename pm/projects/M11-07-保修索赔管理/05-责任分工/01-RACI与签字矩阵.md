<!-- AUTO_GENERATED: build_project_deliverables.py -->
# PM-M11-07-S05 · RACI 与签字矩阵

> 阶段：S05 责任分工 · 门禁：G0 · 基线：`pm/03-角色责任与权限分工.md`

## 1. 实名 RACI（每阶段唯一 A）
| 阶段 | 角色A（最终负责，实名） | R（执行） | C（咨询） | 审批/签字人 |
|---|---|---|---|---|
| S00 立项与范围 | <PMO姓名> | <...> | <...> | <BUSINESS姓名> |
| S01 框架搭建 | <ARCH姓名> | <DEV姓名> | <...> | <ARCH姓名> |
| S02 数据库选型 | <DATA_OWNER姓名> | <DBA姓名> | <...> | <DATA_OWNER/DBA/ARCH> |
| S03 服务器选型 | <SRE姓名> | <...> | <...> | <SRE/SECURITY> |
| S04 插件选型 | <ARCH姓名> | <DEV姓名> | <...> | <ARCH/SECURITY> |
| S05 责任分工 | <PMO姓名> | <...> | <全角色> | <PMO/各角色> |
| S06 任务分配 | <PMO姓名> | <...> | <...> | <PMO/技术负责人> |
| S07 成果验收周期 | <QA姓名> | <...> | <...> | <QA/PMO> |
| S08 部署实施验收 | <SRE姓名> | <QA姓名> | <...> | <SRE/QA/BUSINESS/PMO> |
| S09 运维交接复盘 | <PMO姓名> | <SRE姓名> | <...> | <PMO/SRE/BUSINESS> |
| S10 贯穿治理归档 | <PMO姓名> | <...> | <...> | <PMO> |

## 2. 权限与冲突核对
- RBAC 角色与职责一一对应，默认 DENY：<已确认/待整改>
- 主数据 Owner 与对象映射：<见 contracts/schemas/>
- 职责分离：范围签字人 ≠ QA 验收签字人：<已确认>
- 代理人与分歧升级：代理 <姓名>；升级 PMO + ARCH

## 3. 签字
- PMO：<姓名>/<日期> · 各角色负责人：<姓名>/<日期>

<!-- AUTO_BASELINE_START -->
### 参考基线建议（自动派生，待责任角色签字）
- 阶段规范：`pm/stages/S05-项目工作人员责任分工.md`；门禁 `G0`（PMO + 各角色负责人）；主责 A = `PMO`（RACI 唯一 A，见 `pm/03-角色责任与权限分工.md`）
- 建议事项编号：`PM-M11-07-S05`；周期基线：P0 3~5 天；P1 2~3 天；P2 1~2 天
- RACI 基线：`pm/03-角色责任与权限分工.md` 定义每阶段唯一 A；S00 PMO、S01 ARCH、S02 DATA_OWNER、S03 SRE、S04 ARCH、S07 QA、S08 SRE、S09 PMO、S10 PMO
- 权限基线：OIDC/JWT + mTLS + RBAC/ABAC 默认 DENY（ADR-0006）；范围签字人 ≠ QA 验收签字人
- 代理与升级：A 缺席书面指定代理并在 S10 登记；分歧升级 PMO + ARCH 形成 ADR
- 企业待确认：各角色实名、事项关注人、主数据 Owner 映射、PMO 签字 `<待填>`
<!-- AUTO_BASELINE_END -->
