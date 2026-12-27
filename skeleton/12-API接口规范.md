# 12 · API 接口规范（REST / OpenAPI 3.1）

> 机读契约：`skeleton/contracts/openapi.yaml`（OpenAPI 3.1.0，dev/test 可直接加载）。
> 本规范定义**机制层**；805 条依赖边的字段级映射仍按 `docs/模板/03-接口集成说明书模板.md` 逐条落定，契约编号沿用 `IF-0001` ~ `IF-0805`。

## 1. 通用约定

| 项 | 规范 |
|---|---|
| 协议 | HTTPS/TLS 1.2+（dev 本地可 HTTP）；JSON UTF-8；禁止明文传凭据 |
| 路径 | `/api/v1/<域资源>`，版本前缀强制；破坏性变更升 `/v2` 并保留 `/v1` 兼容期 |
| 方法 | GET 只读、POST 创建/动作、PUT 全量更新、PATCH 局部更新、DELETE 逻辑作废（物理删除禁止） |
| 鉴权 | 人用户 `Authorization: Bearer <JWT>`；服务间 mTLS + scope（ADR-0006） |
| 链路 | 请求必带 `X-Request-Id`，跨域透传 W3C `traceparent`；网关自动生成缺失值 |
| 幂等 | 所有 POST/PUT/PATCH 必须带 `Idempotency-Key`；服务端按 `(contract_id, key)` 去重，窗口参考 24h |
| 契约标识 | 跨域调用必带 `X-Contract-Id: IF-NNNN` 与 `X-Contract-Version`，网关校验登记状态 |
| 时间 | ISO 8601 / RFC 3339，UTC（`Z`）；工厂本地时区仅在展示层换算 |
| 数值 | 业务量用字符串化定点数或 JSON number + 显式 `uom`；禁止浮点误差累积 |

## 2. 统一响应包络

```json
{
  "code": "OK",
  "message": "success",
  "data": { "...": "..." },
  "meta": { "trace_id": "...", "request_id": "...", "contract_id": "IF-0001", "timestamp": "2026-12-26T00:00:00Z" }
}
```

分页响应 `data` 固定包含 `items`、`total`、`page`、`page_size`、`has_next`；默认 `page_size=20`，上限 `200`。

## 3. 查询、排序与过滤

- 过滤：`?field=op&field2[from]=...&field2[to]=...`，字段名必须属于该资源的契约字段白名单，未知字段返回 400。
- 排序：`?sort=-created_at,work_order_no`，默认 `-created_at`；只允许索引字段排序。
- 字段裁剪：`?fields=id,work_order_no,status`；敏感字段即使显式请求也按脱敏规则掩码。
- 并发控制：写请求支持 `If-Match: <version>`，版本冲突返回 409 并附当前版本。

## 4. 错误码目录

| HTTP | code | 场景 | 客户端处理 |
|---|---|---|---|
| 400 | `VALIDATION_ERROR` | 字段/契约校验失败 | 不重试，按 `details` 修正 |
| 401 | `UNAUTHENTICATED` | 令牌无效/过期 | 重新认证 |
| 403 | `FORBIDDEN` | scope 或数据域不足 | 申请权限，不重试 |
| 404 | `NOT_FOUND` | 资源不存在 | 核对业务键 |
| 409 | `IDEMPOTENCY_CONFLICT` / `VERSION_CONFLICT` | 同幂等键不同载荷 / 版本冲突 | 重新拉取后提交 |
| 409 | `DUPLICATE_BUSINESS_KEY` | 业务键重复 | 校验主数据唯一主责 |
| 422 | `CONTRACT_VERSION_UNSUPPORTED` | 契约版本不兼容 | 升级客户端或协商版本 |
| 429 | `RATE_LIMITED` | 触发限流 | 按 `Retry-After` 退避重试 |
| 500 | `INTERNAL_ERROR` | 未预期异常 | 携带 `trace_id` 报障 |
| 503 | `DEPENDENCY_UNAVAILABLE` | 下游不可用/熔断 | 退避重试或转异步补偿 |

> 错误响应绝不返回堆栈、连接串、内网地址或敏感载荷。

## 5. 幂等、限流与批量

1. **幂等键**：建议 `UUIDv4` 或业务键+事件序列的确定性哈希；重复请求返回首次处理结果的 `200/201` 与同一 `trace_id`，不重复写入。
2. **限流**：按服务身份 + 契约维度计数（Redis），参考默认单契约 60 req/s、突发 120；超限返回 429 与 `Retry-After`。
3. **批量接口**：`POST /api/v1/<resource>/batch`，单次上限 500 条，返回逐条结果数组（部分成功需明确 `partial_success` 与失败明细），不做整批静默回滚。
4. **长耗时操作**：返回 `202 Accepted` + `operation_id`，通过 `GET /api/v1/operations/{operation_id}` 查询状态，禁止同步阻塞超过网关超时（参考 30s）。

## 6. 版本兼容策略

- 新增可选字段、新增枚举值（客户端需容忍未知值）：兼容，同版本发布；
- 删除/重命名字段、改变语义与单位、收紧必填：不兼容，升主版本并保留旧版本至少一个发布周期；
- 所有契约变更须在 `contracts/openapi.yaml` 与 `if_contract_registry` 中登记版本号、生效日与废弃日，并提前通知下游。

## 7. 核心资源清单（详见 `contracts/openapi.yaml`）

| 资源 | 方法 | 对应契约域 |
|---|---|---|
| `/v1/systems`、`/v1/systems/{systemId}` | GET | 180 系统目录（M7） |
| `/v1/contracts`、`/v1/contracts/{contractId}` | GET/PUT | 805 接口契约登记（M7） |
| `/v1/master-data/{objectName}` | GET/POST/PUT | 125 主数据对象版本（各对象主责） |
| `/v1/work-orders`、`/v1/work-orders/{workOrderNo}` | GET/POST/PATCH | 工单状态机（M3） |
| `/v1/batches/{batchNo}/trace` | GET | 批次全链追溯（M3） |
| `/v1/quality-inspections` | GET/POST | 检验结论（M5） |
| `/v1/kpis/{kpiCode}` | GET | 79 KPI 口径与事实（M7） |
| `/v1/events` | POST | 事件入口（转 Inbox，按 CloudEvents） |
| `/v1/reconciliations` | GET | 对账结果与差异明细（M7） |
| `/healthz`、`/readyz` | GET | 存活与就绪探针 |

## 8. 契约测试要求

- 服务端以 `contracts/openapi.yaml` 为源生成模型与路由校验；请求/响应不符合契约即 400/500，禁止绕过。
- CI 使用 Schemathesis 生成正向与负向用例（见 `16-测试策略与质量门禁.md`），覆盖必填、类型、边界、错误码与幂等重复提交。
