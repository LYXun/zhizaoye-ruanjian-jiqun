# 03 API 规范

OpenAPI：`http://127.0.0.1:23079/docs` · `/openapi.json`（40 路径 / 45 操作）。

## 通用约定

- 请求头：`Authorization: Bearer <token>`（除 `/v1/auth/login` 与探针）；写操作与登录必须 `X-Contract-Id: IF-MES-0001`；所有写操作必须 `Idempotency-Key`（8~128 字符）；可选 `X-Trace-Id`。
- 成功信封：`{"status":"ok","data":...,"trace_id":"...","errors":[]}`
- 失败信封：`{"status":"error","data":null,"trace_id":"...","errors":[{"code":...,"category":...,"message":...,"detail":...,"trace_id":...}]}`
- 错误码目录：`config/errors.yaml`；写操作乐观锁参数 `version` 不匹配返回 `409 VERSION_CONFLICT`。

## 路由总览

| 分组 | 路径 | 权限 |
|---|---|---|
| 探针 | `GET /healthz` `/readyz` `GET /v1/meta` | 公开 |
| 认证 | `POST /v1/auth/login`、`POST /v1/auth/logout`、`GET /v1/auth/me`、`GET /v1/auth/users` | 登录公开 / 其余按权限 |
| 主数据 | `GET /v1/master`、`GET /v1/master/{resource}` | `master.read` |
| 工单 | `GET /v1/work-orders` `GET /v1/work-orders/{wo_no}` `POST /v1/work-orders` `POST /v1/work-orders/{wo_no}/transition` | `master.read` / `wo.create` / `wo.release` |
| 派工与工位 | `GET /v1/dispatch` `POST /v1/dispatch` `GET /v1/station/{dispatch_no}` `POST /v1/station/report` `POST /v1/fai` `POST /v1/parameters` | `dispatch.create` / `station.report` / `fai.record` / `parameter.write` |
| 安灯停机交接 | `GET/POST /v1/andon`、`POST /v1/andon/{no}/action`、`GET/POST /v1/downtime`、`GET/POST /v1/handovers` | `andon.raise` / `andon.respond` / `parameter.write` / `station.report` |
| 物料 | `GET /v1/materials/overview`、`GET /v1/materials/kit/{wo_no}`、`POST /v1/materials/issue` | `material.issue` |
| 质量 | `GET /v1/quality/overview`、`POST /v1/quality/inspections`、`POST /v1/quality/ncr/{no}/disposition`、`POST /v1/quality/holds/{no}/release` | `inspection.record` / `ncr.disposition` / `hold.release` |
| 追溯 | `GET /v1/trace/{batch_no}`、`GET /v1/trace/{batch_no}/recall`、`GET /v1/ebr/{ebr_no}`、`POST /v1/ebr/{no}/sign`、`GET /v1/epcis`、`GET /v1/integration` | `trace.read` / `ebr.sign` |
| 分析与审计 | `GET /v1/analytics/dashboard` `/oee` `/kpi` `/compliance`、`GET /v1/audit` | `analytics.read` / `audit.read` |
| 演示复位 | `POST /v1/admin/reset`（仅 `env=dev`） | `admin.write` |

## 写操作示例

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:23079/v1/auth/login \
  -H 'Content-Type: application/json' -H 'X-Contract-Id: IF-MES-0001' \
  -d '{"username":"admin","password":"Mes@2026!"}' | jq -r .data.access_token)

curl -X POST http://127.0.0.1:23079/v1/work-orders \
  -H "Authorization: Bearer $TOKEN" -H 'X-Contract-Id: IF-MES-0001' \
  -H 'Idempotency-Key: create-wo-20261228-0001' \
  -H 'Content-Type: application/json' \
  -d '{"material_code":"FG-VALVE-A","planned_qty":20,"erp_order_no":"ERP-TEST-01"}'
```

## 防错错误码

`FAI_REQUIRED`、`PARAMETER_OUT_OF_RANGE`、`OPERATION_SEQUENCE_VIOLATION`、`QUALITY_HOLD_ACTIVE`、`BOM_SHORTAGE`（均 409，category=`POKA_YOKE`/`MATERIAL`），`E_SIGN_REQUIRED`（403）。
