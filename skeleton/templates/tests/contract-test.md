# 契约测试用例模板（对应 `16` 节 L2）

## 用例元数据

| 项 | 内容 |
|---|---|
| 契约编号 | `IF-NNNN` |
| 契约版本 | `1.0.0` |
| 接口方向 | `<FROM> → <TO>` |
| 模式 | REST / EVENT / FILE / MQTT / BATCH |
| 用例级别 | Must / Should / Could |
| 关联系统文档 | `systems/<ID>/docs/03-接口集成说明书` |

## 必测场景

| # | 场景 | 输入（占位） | 期望结果 | 级别 |
|---|---|---|---|---|
| 1 | 正向主流程 | 合法业务键与必填字段 | 200/201/202；响应符合 `openapi.yaml`；写入审计 | Must |
| 2 | 必填缺失 | 删除一个必填字段 | 400 `VALIDATION_ERROR`，不写业务表 | Must |
| 3 | 类型与枚举越界 | 非法枚举/超长字符串 | 400，错误明细不含堆栈或敏感值 | Must |
| 4 | 幂等重放 | 同 `Idempotency-Key` 重复提交 | 返回首次结果，数据不重复 | Must |
| 5 | 幂等冲突 | 同键不同载荷 | 409 `IDEMPOTENCY_CONFLICT` | Must |
| 6 | 越权访问 | 无对应 `IF-NNNN` scope 或跨数据域 | 403 `FORBIDDEN`，写拒绝审计 | Must |
| 7 | 版本不兼容 | `X-Contract-Version` 不支持 | 422 `CONTRACT_VERSION_UNSUPPORTED` | Must |
| 8 | 下游不可用 | 模拟依赖超时/熔断 | 503 `DEPENDENCY_UNAVAILABLE`，进入重试/死信 | Should |
| 9 | 限流 | 超过契约 RPS | 429 + `Retry-After` | Should |
| 10 | 对账 | 窗口结束触发对账 | `if_reconciliation_log` 生成差异归因 | Should |

## 执行证据

- 自动化命令：`pytest -q tests/contract -m contract`
- Schemathesis 报告路径：`_scratch/contract-report/`
- 执行结果 / 签字：待填写
