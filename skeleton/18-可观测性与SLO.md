# 18 · 可观测性与 SLO（参考实现）

> 依据 ADR-0008；与 `06` 节日志字段、`14` 节审计目录、`17` 节 Runbook 联动。
> 所有数值为工程参考基线，真实 SLA、告警渠道与留存期由运维和安全合规负责人签字确认。

## 1. 三大支柱与统一关联键

| 支柱 | 技术落点 | 关键字段 |
|---|---|---|
| 指标 Metrics | OpenTelemetry → Prometheus → Grafana | `service_id`、`env`、`contract_id`、`status_code`、`result` |
| 日志 Logs | 结构化 JSON → Loki | 时间戳、环境、系统 ID、实例、`trace_id`、`request_id`、调用方/被调方、`contract_id`、级别、事件码、耗时、结果 |
| 追踪 Traces | OTel SDK → Tempo | W3C `traceparent` 全链路透传，跨域消息从 `data.traceparent` 恢复上下文 |

**关联规则**：任一条告警必须能凭 `trace_id` 串起日志与追踪，并定位到 `IF-NNNN` 契约与业务主键；敏感字段在采集端前置脱敏，禁止原始报文全文入库。

## 2. SLO / SLI 基线

| 系统优先级 | 可用性 SLO（月） | 同步接口 P95 | 接口成功率 | 错误预算消耗告警 | RTO / RPO（参考） |
|---|---|---|---|---|---|
| P0（21 个） | 99.9% | ≤ 300ms | ≥ 99.9% | 50% / 75% / 90% | ≤ 2h / ≤ 15min |
| P1 | 99.5% | ≤ 500ms | ≥ 99.5% | 50% / 80% | ≤ 8h / ≤ 1h |
| P2 | 99.0% | ≤ 800ms | ≥ 99.0% | 80% | ≤ 24h / ≤ 24h |

- SLI 定义：可用性 = 成功请求数 / 有效请求数（剔除 4xx 业务拒绝与计划维护窗口）；时延按服务端 P95/P99 统计。
- 错误预算策略：消耗 > 50% 暂停非必要发布；> 90% 冻结功能发布，仅允许稳定性修复（由运维与产品共同确认）。

## 3. 指标目录

**RED（请求驱动服务）**：`request_rate`、`error_rate`、`duration_seconds`（按 `service_id`、`contract_id`、`method`、`status` 维度）。
**USE（资源）**：`cpu_utilization`、`memory_utilization`、`db_pool_in_use`、`queue_depth`、`consumer_lag`、`disk_usage`、`connection_count`。
**业务指标**：统一引用 `05-指标与标准合规基线.md`（79 KPI，如 OEE、一次合格率、订单准时交付率、库存周转天数），从 `kpi_fact` 读取，禁止各服务自造同名不同口径指标。
**集成健康**：`outbox_pending_count`、`inbox_duplicate_count`、`dead_letter_count`、`reconciliation_diff_count`、`contract_active_ratio`。
**安全与审计**：`authn_failure_rate`、`permission_denied_count`、`audit_write_failure_total`（为 0 时才是健康）、`secret_rotation_overdue`。

## 4. 告警分级与路由

| 级别 | 判定示例 | 响应时限（参考） | 通知与动作 |
|---|---|---|---|
| 致命 P1 | P0 服务不可用、审计写入失败、主数据冲突、越权成功、OT 断链超时 | 15min 响应 | 值班电话 + 群告警 + 自动执行 Runbook 预检，必要时触发回退 |
| 严重 P2 | 接口成功率低于 SLO、死信持续增长、队列积压超阈值、证书 30 天内过期 | 1h 响应 | 群告警 + 创建事项分派责任角色 |
| 警告 P3 | P95 接近阈值、对账差异上升、备份告警、离线快照过期 | 1 工作日 | 工单跟踪，纳入周报 |
| 提示 P4 | 容量趋势、非核心任务延迟、功能开关提醒 | 下个迭代 | 看板记录 |

**抑制与降噪**：同一 `trace_id` 引发的级联告警合并；计划维护窗口静默；重复告警按 10min 收敛；所有告警必须绑定 Runbook 编号（`17` 节 R-01~R-06）。

### 4.1 告警规则示例（阈值待运维复核）

```yaml
groups:
  - name: mfg-integration
    rules:
      - alert: MfgP0ErrorRateHigh
        expr: sum(rate(http_requests_total{priority="P0",status=~"5.."}[5m])) / sum(rate(http_requests_total{priority="P0"}[5m])) > 0.01
        for: 5m
        annotations:
          summary: "P0 接口 5xx 错误率超过 1%"
          runbook: "17-部署与运维Runbook.md#R-01"
      - alert: MfgDeadLetterGrowing
        expr: increase(mfg_dead_letter_count[10m]) > 20
        for: 10m
        annotations:
          summary: "死信 10 分钟内新增超过 20 条"
          runbook: "17-部署与运维Runbook.md#R-02"
      - alert: MfgAuditWriteFailure
        expr: increase(mfg_audit_write_failure_total[5m]) > 0
        for: 1m
        annotations:
          summary: "审计写入失败（不可关闭）"
          runbook: "19-安全合规与威胁建模.md#6"
```

## 5. 日志与追踪留存（参考）

| 类别 | 在线 | 归档 | 脱敏 |
|---|---|---|---|
| 应用与集成日志 | 30 天 | 180 天 | 采集端掩码：口令/令牌、手机号、客户价格、配方参数 |
| 审计事件 | ≥ 180 天 | 按合规要求（参考 3~5 年） | 保留主体与动作，敏感载荷摘要化，append-only |
| 链路追踪 | 14 天 | 关键链路抽样 90 天 | 不记录完整请求体，仅记业务键与事件码 |
| 指标 | 90 天（原始） | 1 年（降采样） | 不含个人与合同明细 |

## 6. 仪表盘清单

1. **集群总览**：180 系统健康、12 域状态、P0 SLO 与错误预算、Wave 进度；
2. **集成与契约**：805 契约激活率、吞吐、成功率、Outbox/Inbox、死信、对账差异；
3. **OT 与时序**：边缘在线率、断网补传量、采集时延、时序写入与压缩；
4. **业务指标**：79 KPI 看板（严格按 `05` 口径）、16 业务链路时效；
5. **安全与审计**：登录失败、权限拒绝、配置变更、证书到期、敏感扫描结果。
