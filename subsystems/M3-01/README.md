# M3-01 示范版本 · 标准制造执行系统（MES 4.0）

> 全集群 180 子系统首个实建示范 · 五位数端口 **22079** · 示范状态：**MES 4.0 标准重构完成 · 待用户验收同意**（验收同意后才启动其余 179 个子系统）

## 1. 系统定位

| 项 | 值 | 单一事实源 |
|---|---|---|
| 系统编号 / 名称 | `M3-01` · 制造执行系统（MES） | `config/port-registry.yaml` |
| 优先级 / Wave / 层级 | P0 / Wave 1 / ISA-95 L3 制造运营层（MOM） | `data/systems.yaml` |
| 独立端口 / 同源挂载 | `22079` / `/api/m3-01` | `skeleton/config/base.yaml` → `config/port-registry.yaml` |
| 独立示范应用 | `http://127.0.0.1:22079/` | `template.yaml → demo.url` |
| 项目管理文件夹 | `pm/projects/M3-01-制造执行系统/` | `pm/index.yaml` |
| 业务知识档案 | `systems/M3-01/README.md` | `data/systems.yaml` |
| 契约 / 业务链路 | `IF-0001` · CH-06 / CH-08 | `contracts/` |
| 示范定义 | `template.yaml`（v4.0.0） | 人工维护，脚本派生 |
| 标准依据 | ISA-95/IEC 62264、MESA-11、ISA-88、ISO 22400、ISA-101、ISA-18.2、GS1/EPCIS、IATF 16949、ALCOA+ | `app/mes_model.py` |

## 2. 一键启动与验证

```bash
# 独立示范实例（22079，SQLite 演示库 + ISA-101 工业工作台）
python subsystems/M3-01/deploy/start.py --env dev --port 22079
python subsystems/M3-01/deploy/start.py --show        # 仅查看示范元数据

# 测试与 HTTP 冒烟（隔离端口 29079 + 临时库，不污染演示数据）
python scripts/run_tests.py                           # 42 项（含 7 项示范版本验收测试）
python scripts/smoke_template.py                      # 16 项 HTTP 验收 → 模板验收结果.json / .md
python scripts/smoke_site.py                          # 98 项站点冒烟
```

- 独立示范应用：`http://127.0.0.1:22079/`（8 大视图：生产总览 / 工单与派工 / 工位作业 / 在制品与物料 / 质量与不合格处置 / 追溯与召回 / 设备与安灯 / 报表与合规）
- OpenAPI：`http://127.0.0.1:22079/docs`
- 前台验收中心：`http://127.0.0.1:20010/app/template.html`（需先启动 `python scripts/serve_site.py`）
- 项目管理验收清单：`pm/projects/M3-01-制造执行系统/模板验收清单.md`（第 ④ 区人工签字受重建保护）

## 3. 标准 MES 能力矩阵

保留旧版 22 个接口与 8 工单 / 5 批次业务键完全兼容；标准 MES 新能力统一放在 `/v1/mes/*` 命名空间。

| 标准 | 覆盖内容 | 关键 API / 数据 |
|---|---|---|
| ISA-95 / IEC 62264 | L4 ERP → L3 MOM → L2 SCADA 语义与 CloudEvents 集成事件 | `/v1/mes/master-data`、`/v1/mes/integration` |
| MESA-11 | 11 大功能全覆盖（资源、派工、采集、质量、维护、物料、绩效、人员、过程、电子批记录、谱系） | `/v1/mes/compliance` 中 `mesa11` 11/11 |
| ISA-88 / IEC 61512 | 批次与电子批记录 EBR、SHA-256 电子签名 | `/v1/mes/ebr/{batch_no}`、`POST /v1/mes/ebr/sign` |
| ISO 22400 | OEE 三因子（可用率/性能率/质量率）与 8 项 KPI 口径 | `/v1/mes/oee`、`/v1/mes/kpi` |
| ISA-101 | 高情境感知工业 HMI：异常置顶、状态色编码、KPI 条 | `web/index.html` + `web/style.css` |
| ISA-18.2 / IEC 62682 | INFO / WARNING / CRITICAL 三级安灯与响应时限 | `/v1/mes/andon`、`POST /v1/mes/andon/{no}/action` |
| GS1 / EPCIS | `urn:epc:id:lot` 事件流（Commissioning / Transformation / Aggregation / Shipping） | `/v1/mes/epcis`、`/v1/mes/recall/{batch_no}` |
| IATF 16949 | BOM 齐套、FAI、特性级 USL/LSL 检验、NCR/MRB 8D、质量锁定与电子签名放行 | `/v1/mes/kit/{wo_no}`、`/v1/mes/fai`、`/v1/mes/inspections`、`/v1/mes/ncr` |
| ALCOA+ | 9 要素自检 + append-only SHA-256 审计哈希链 | `/v1/mes/compliance` 中 `alcoa_plus`、`audit_chain` |

**标准工位防错链**：BOM 齐套检查 → FAI 首件 PASS → 工艺参数越限阻断 → 严格工序顺序 → 质量锁定阻断；正向报工联动 WIP 移动、EPCIS 事件与 EBR 记录。

## 4. 示范场景与数据

`db/demo_seed.yaml`（`4.0.0-demo-1`）为合成场景单一事实源，由 `app/m3_01_storage.py` 装配到 `data/mes_demo.sqlite3`（WAL，重启数据不丢；schema/seed 版本变化自动重建）：

- 完整主数据：3 产线 / 3 工作中心 / 7 台设备（OPC UA 台账）/ 3 班次 / 11 名人员 / 6 种物料 / BOM / 3 条工艺路线 / 9 道工序 / eSOP 步骤 / 缺陷码 / 停机原因码 / 检验计划与特性
- 事务数据：8 张工单（保留旧版业务键）、5 个成品批次、派工单、领发料、WIP 移动、单件序列号、参数采集、停机事件、三级安灯、检验单与特性结果、NCR 与质量锁定、EBR 与电子签名、EPCIS 事件、交接班、召回演练、ISA-95 集成事件
- 保留旧版质量剧本：`FG-2612-C041` 质检 `FAIL（DIM-OUT）` 联动 `EX-2612-001` HIGH 质量异常与召回风险分析；`MAT-2612-A01/A02 → FG-2612-A031 → WO-2612-006 → FG-2612-A061` 跨工单物料谱系
- ISO 22400 实测：OEE **68.5%**（可用率 93.1% / 性能率 74.0% / 质量率 99.4%）、达成率 63.7%、FPY 98.8%、WIP 470 件
- ALCOA+：57 条种子事务进入 SHA-256 审计哈希链，9 要素全 PASS，`intact=True`
- 运行态用标准库 sqlite3 保证零外部依赖；生产目标仍为 PostgreSQL 16 + TimescaleDB（见 `db/ddl.sql` 与 ADR-0002）

## 5. 工程分层（复制边界）

- **骨架层（复制时保留）**：`app/main.py` —— 默认 DENY、IF-NNNN 契约头、Idempotency-Key 与指纹冲突检测、乐观锁、统一 envelope/错误目录、append-only 哈希链审计、healthz/readyz/template-meta、本机演示令牌白名单。
- **标准模型层**：`app/mes_model.py` —— ISA-95 层级、MESA-11 功能、ISO 22400 KPI 口径、安灯 SLA、ALCOA+ 与标准矩阵常量。
- **业务域层（复制时替换）**：`app/domain.py` + `app/m3_01_storage.py` —— 标准 MES 领域服务、状态机与防错链、批次谱系与召回、约 40 张演示表仓储。
- **工业工作台（复制时按业务替换）**：`web/index.html` + `app.js` + `style.css` + `mes.css` + `mes-charts.js` —— ISA-101 工业控制台，8 视图全部调用真实 API。
- **数据与部署**：`db/demo_seed.yaml`、`db/ddl.sql`、`db/seed.sql`、`config/base.yaml` + 四环境、`deploy/start.py`、`deploy/rollback.md`。
- **验收与规范**：`tests/test_template.py`、`docs/模板验收标准与复制规范.md`、`docs/示范版本验收报告.md`、`template.yaml`。

## 6. 验收结果（MES 4.0）

| 门禁 | 结果 |
|---|---|
| `tests/test_template.py` | 7 / 7 PASS |
| `scripts/smoke_template.py` | 16 / 16 PASS（含 13 项旧版兼容 + 3 项标准 MES） |
| `scripts/run_tests.py` | 42 / 42 PASS |
| `scripts/smoke_site.py` | 98 / 98 PASS |
| 标准 MES 只读 API | 18 / 18 HTTP 200 |
| Edge headless 8 视图渲染 | 8 / 8 无加载失败 |
| `node --check web/app.js` | JS_SYNTAX_OK |

## 7. 批量建设闸门

`template.yaml` 中 `approved_for_batch: false`。示范验收同意后置为 `true`，运行 `python scripts/build_template_subsystem.py`，再按 `pm/00-建设总纲与执行规范.md` 的 G0→G1→G2→G3→G6→G7→G8 门禁启动其余 179 个子系统（每个使用端口总表分配的唯一五位数端口，不复用 22079）。
