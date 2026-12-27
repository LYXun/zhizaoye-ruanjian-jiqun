# 制造业软件集群 · Manufacturing Software Atlas

> 面向「完全不懂制造业软件」的入门者与转型者：**180 个系统的全景知识库 + 9 个知识态页面 + 10 个运行态页面 + 125 个数据对象 / 79 个 KPI / 67 项标准 / 164 条术语 / 16 条业务链路 / 721 个单系统档案文档 / 58 张数据表 / 12 域模块化服务组 / 206 个五位数端口**（v1.1 新增选型对比器、知识包 Markdown 导出、词条全文检索倒排索引；v1.2 新增「子系统建设总纲」、180 套项目管理文件夹与本地网站运行底座；v2.0 全量落地项目框架、12 域数据模型、12 域可运行服务与 180 子系统全阶段交付物；**v2.1 全集群切换五位数端口、前台规整「建设方案与资料包中心」并采用 Apple 简约美学**；**v3.0 模板先行：M3-01 制造执行系统（端口 22079）独立实建完成；v3.1 升级为可操作示范版本（SQLite 持久化 + 工序报工 / 质检联动异常 / 跨工单批次谱系 + 独立示范 Web），待示范验收同意后再启动其余 179 个子系统建设**）。以「汽车零部件 Tier-1 离散制造集团」为参照场景，参照 `医疗软件集群` 模板的数据驱动与离线看板架构，在广度、深度、交互与工程化上做了全面升级。
>
> **数据为学习整理与模拟，不涉及任何真实企业数据。**

---

## 📌 一分钟上手

1. **本地网站（推荐）**：双击根目录 `start_local_site.bat`（或执行 `python scripts/serve_site.py`），浏览器打开 `http://127.0.0.1:20010/`；站点导航 `http://127.0.0.1:20010/site` 列出全部 20 个页面与 17 个同源 API；**建设方案与资料包中心**在 `http://127.0.0.1:20010/app/blueprint.html`（Apple 简约浅色前台），**M3-01 示范版本验收中心**在 `http://127.0.0.1:20010/app/template.html`、独立示范应用（可操作）在 `http://127.0.0.1:22079/`，**v2.0 建设控制台**在 `http://127.0.0.1:20010/app/ops/v2.html`。全集群统一五位数端口：`20000-20012` 核心与本地网站、`21001-21012` 12 域服务组、`22001-22180` 180 子系统一对一、`30000-30003` 观测、`40001-40005` 基础设施（单一事实源 `skeleton/config/base.yaml` → `config/port-registry.yaml`）。
2. **纯离线打开**：双击 `app/index.html`（纯静态，Apple 简约浅色前台，顶栏可切换工业深色）。
3. 顶栏切换 11 个页面：**系统全景 / 建设方案与资料包 / 示范版本 / 建设总纲 / ISA-95 分层 / 知识图谱 / 术语·指标·标准 / 厂商格局 / 30 天路线 / 交互实验室 / 文档中心**；运行态控制面 10 页（含 v2.0 控制台）从「建设总纲」或 `/site` 进入。
4. 完全不知道从哪看？打开 `docs/00-制造业软件全景知识地图.md`，或 `app/learn.html` 跟 30 天路线。

## 📌 亮点：这套东西能做什么

| 能力 | 入口 | 说明 |
|---|---|---|
| 180 系统全景看板 | `app/index.html` | 搜索/大类/层级/优先级/状态多维筛选；卡片按 ISA-95 层级着色；右侧详情抽屉 5 个页签（痛点功能 / 上下游与链路 / 指标·标准·数据 / 厂商选型 / 公开资源与档案）；`#sys=M3-01` 深链；可标记「已学」 |
| **选型对比器（v1.1）** | `app/index.html#cmp=M3-01,M3-02` | 卡片「＋对比」选 2~3 个系统，25 个维度并列比较、自动标注差异并可「只看差异」，支持下拉增减与本地保存 |
| **知识包双格式导出（v1.1）** | `app/index.html` / `app/knowledge.html` | 单系统知识包一键导出 JSON（给程序/AI）或 Markdown（直接放进文档/知识库），180 套全覆盖 |
| ISA-95 七层全景 | `app/map.html` | L0/L1 → L5 + X-研发、X-安全，每层列出系统（P0 红框）、12 大类入口、工单跨层数据流示意 |
| 知识图谱 | `app/knowledge.html` | 802 节点 / 4710 关系；单系统自我网络（Canvas）、16 条端到端业务链路（113 步，每步含产出与**卡点**）、实体探索、层间依赖热力矩阵、单系统知识包 JSON 一键导出 |
| 词典与标准 | `app/glossary.html` | 术语 164（带大白话比喻）/ KPI 79（公式+口径+算错的坑）/ 数据对象 125（字段+主责+易错点）/ 标准 67（为什么和你有关）/ 集成模式 14（接口怎么设计）；**全文检索（v1.1）** 449 条倒排索引跨类命中、高亮并一键跳转 |
| 厂商格局 | `app/vendors.html` | 50 家国际/国产厂商 × 12 大类赛道，按系统档案聚合出各类厂商密度 |
| 30 天学习路线 | `app/learn.html` | 5 周 30 天任务（可勾选、本地保存进度）+ 8 类岗位地图 |
| **交互实验室** | `app/lab.html` | OEE 计算器（自动诊断短板）、MES 工单状态机、批次正反向追溯与召回模拟、BOM 展开与 MRP、安全库存/ROP |
| 文档中心 | `app/docs.html` | 方法论、模板、附录、180 份系统档案全文可搜索、在线 Markdown 渲染 |
| 单系统建设档案 | `systems/M*/` | 每系统 4 件套：`README.md` 总览 + `docs/README.md` 六阶段文档清单 + `data/README.md` 数据资产口径 + `files/README.md` 文件规范与安全红线；共 721 个 md |
| **工程骨架建设资料包** | `skeleton/` | v1.1 齐套：技术中立总控规范（00~08）+ 参考技术基线（09~21、ADR-0002~0009、C4 三图、OpenAPI/CloudEvents 契约、PostgreSQL+Timescale DDL、配置基线、G0~G8 门禁、8 个运行态页面规范、WBS）+ 4 份机读清单 + 工程种子模板 |
| **Wave 0 运行态工程骨架（已落地）** | `config/` `contracts/` `db/` `shared/` `services/` `app/ops/` | 按 WBS T-001~T-010 施工完成：四环境配置层、805 IF 契约 + 125 schema + 11 事件 + 19 表 DDL + 迁移链与种子；`mfg_common` 共享包（配置/日志脱敏/追踪/错误目录/幂等/契约校验/鉴权/审计/仓储）；4 个可运行 FastAPI 服务（网关、身份审计、集成底座、MES 工单与追溯 T-102）；10 个运行态页面；CI G0~G8 与可观测性最小栈；42 项自动化测试（含 7 项示范版本验收） |
| **子系统建设总纲（v1.2）** | `app/index.html` 首页模块 · 抽屉「建设总纲·资料包」 · `app/ops/playbook.html` · `pm/` | 11 阶段（项目框架/数据库/服务器/插件/责任分工/任务分配/验收周期/部署实施验收 + 立项/复盘/治理）资料清单、44 项门禁检查、13 份模板；自动生成 180 套项目管理文件夹（1980 阶段目录 / 2160 资料文件 / 1980 份自动参考基线），**180 系统 × 11 阶段共 2880 份必需交付物 + 3055 份初稿全量齐套**，人工文件受保护、真实决策留签字区 |
| **v2.0 全量建设（项目框架 / 数据结构 / 子系统）** | `db/data_model.yaml`、`services/domains/`、`app/ops/v2.html` | 单一事实源派生 **58 张表 DDL**（核心 19 + 12 域 39）+ Alembic `0002_domain_tables.py` + 表结构清单；**12 域模块化服务组** 39 个业务资源，统一默认 DENY / IF 契约头 / 幂等键 / 状态机 / 乐观锁 / append-only 审计；v2.0 控制台直达域 API、表字段与 180 子系统建设状态 |
| **建设方案与资料包中心（v2.1 / Apple 简约前台）** | `app/blueprint.html` · `app/apple.css` · `app/js/blueprint.js` · `app/blueprint-data.js` | 四视图集中呈现建设方案总览（原则/演进/9 ADR/端口规划）、10 组资料包、206 个五位数端口总表与 180 子系统建设看板；首页同步 Apple 浅色主题并支持外观切换 |
| **M3-01 示范版本（v3.1 / 待验收签字）** | `subsystems/M3-01/` · `http://127.0.0.1:22079/` · `app/template.html` · `pm/projects/M3-01-制造执行系统/模板验收清单.md` | 独立五位数端口 **22079**：骨架层（默认 DENY / 幂等 / 契约头 / 乐观锁 / 审计 / 探针）+ MES 业务域（工单状态机 / 工序报工 / 质检联动异常 / 跨工单批次谱系 / 指标）+ SQLite 持久化（`db/demo_seed.yaml` 3 产线 8 工单 5 批次）+ Apple 简约示范 Web（22 API / 四步剧本 / 一键复位）+ 四环境配置 + DDL/种子 + 回退手册 + 7 项验收测试、13 项 HTTP 验收；验收同意后按复制规范建设其余 179 个子系统 |
| **本地网站运行底座（v1.2 → v2.1）** | `start_local_site.bat` / `scripts/serve_site.py` / `scripts/smoke_site.py` | 同源托管 20 个页面、全量 Markdown/项目文件夹与 **17 个 FastAPI 服务**（4 核心 + 12 业务域 + M3-01 示范版本，独立实例另占 22079）；五位数端口 20010，提供 `/site` 站点导航、`/site/health`、`/site/manifest.json` 与本机 DEV 占位令牌；一键 HTTP 冒烟验收 |
| 一键构建 + 质量门禁 | `scripts/build_all.py`、`audit_ledger.py` | 从结构化数据源重建全部数据/档案/页面数据，并自动巡检（引用完整性、ID 唯一、URL 合法、敏感信息扫描） |

## 📌 快速导览（按你的身份）

- **完全不懂制造业软件**：`docs/00-制造业软件全景知识地图.md` → `app/map.html` → `app/glossary.html` 查词 → `app/learn.html` 30 天路线。
- **要写方案 / 立项 / 汇报**：`docs/08-项目实施方法论.md` + `docs/模板/` 6 份模板 + `docs/09-新手30问.md`。
- **要做选型**：`app/vendors.html` + `docs/08-项目实施方法论.md` 第 3 节评分卡与 POC 五问 + 各系统详情「厂商与选型」页签；要横向比 2~3 个系统，直接在 `app/index.html` 卡片点「＋对比」打开选型对比器。
- **要理解某个系统**：`app/index.html#sys=M3-01` → `systems/M3-01/README.md`。
- **要搞集成 / 数据治理**：`docs/集成场景与接口模式.md`（14 个模式）+ `docs/核心数据对象与主数据.md` + `app/knowledge.html` 层级依赖矩阵。
- **关心行业差异 / 合规**：`docs/行业解决方案差异.md` + `docs/合规与标准清单.md`。
- **要维护 / 扩展这套库**：`docs/一键构建与运维手册.md` + `docs/集群建设方案蓝图-v1.0.md` + `docs/单系统建设档案规范.md`。
- **要启动某个子系统的建设**：`pm/README.md` → `app/ops/playbook.html#sys=M3-01`（或首页「子系统建设总纲」模块）→ `pm/projects/M3-01-制造执行系统/` 按 S00~S10 逐阶段填写；流程规范 `pm/00-建设总纲与执行规范.md`、RACI `pm/03-角色责任与权限分工.md`、周期基线 `pm/04-任务分配与验收周期基线.md`。
- **要搭建项目工程骨架与页面**：Wave 0 已按 `skeleton/21-实施路线图与WBS.md` T-001~T-010 落地，直接打开 `app/ops/overview.html`（运行总览）、`app/ops/contracts.html`（契约工作台）、`app/ops/master-data.html`（主数据字典）等 9 个运行态页面；规范见 `skeleton/README.md` → `09` → `10` → `15`；企业真实信息签字项见 `08-待补齐信息与决策清单.md`。
- **要看参考实现代码与跑测试**：`shared/mfg_common/`（横切能力）、`services/{gateway,identity,integration,mes}/app.py`、`subsystems/M3-01/app/main.py` 与 `services/domains/m1..m12/app.py`（17 个 FastAPI 服务；12 域由 `db/data_model.yaml` 派生）、`python scripts/run_tests.py`（42 项测试）、`make check`（派生→语法→测试→巡检全门禁）。
- **要在前台看建设方案与所有资料包**：打开 `app/blueprint.html`（或 `http://127.0.0.1:20010/app/blueprint.html`），四个视图「建设方案总览 / 资料包中心 / 五位数端口总表 / 180 子系统看板」集中呈现方案、ADR、10 组资料包、206 个唯一五位数端口与项目文件夹直达。
- **要在本地把网站跑起来**：双击 `start_local_site.bat`（或 `python scripts/serve_site.py`），访问 `http://127.0.0.1:20010/site` 查看 20 页导航与 17 个同源 API，`http://127.0.0.1:20010/app/blueprint.html` 查看建设方案与资料包中心；`python scripts/smoke_site.py` 做 HTTP 冒烟验收。
- **要试用 Wave 1 MES 工单与追溯（T-102）**：`/site/dev-token` 取本机 DEV 占位令牌，调用 `/api/mes/v1/work-orders`、`/v1/work-orders/{no}/transition`、`/v1/work-orders/{no}/report`、`/v1/trace/{batch_no}`；OpenAPI 文档在 `/api/mes/docs`，42 项测试见 `python scripts/run_tests.py`；**M3-01 示范应用直接打开 `http://127.0.0.1:22079/`，OpenAPI 在 `http://127.0.0.1:22079/docs`，HTTP 验收 `python scripts/smoke_template.py`（13 项）**。
- **要试用 v2.0 12 域业务 API**：`/api/domain_m1` … `/api/domain_m12` 共 39 个业务资源；例如带 `Authorization` / `Idempotency-Key` / `X-Contract-Id` 向 `/api/domain_m1/v1/eng_bom` POST 创建 BOM，再 `/{bom_no}/transition` 推进 `DRAFT→REVIEW→RELEASED`；`make model` / `make domains` 重新派生，`make run-domain DOMAIN=m1` 单域调试（端口 21001）。

## 📌 目录结构

```text
制造业软件集群/
├── README.md                     # 本文件
├── systems.example.yaml          # 手工维护系统台账的字段示例
├── app/                          # 离线看板（9 知识态页面，Apple 简约浅色前台，直接双击可用）
│   ├── index.html  map.html  knowledge.html  glossary.html
│   ├── vendors.html  learn.html  lab.html  docs.html
│   ├── common.css  common.js  js/*.js
│   ├── ops/                          # 运行态控制面 9 页面（overview/playbook/contracts/integration/master-data/…）
│   │   └── ops.css  ops-common.js  js/*.js
│   └── systems-data.js  wiki-data.js  knowledge-data.js  docs-data.js  search-index.js  ops-data.js  pm-data.js
├── config/                       # 四环境配置层（base/dev/test/staging/prod + env.example，零明文凭据）
├── contracts/                    # 805 IF 契约 + 125 对象 schema + 11 事件 + OpenAPI 3.1 + KPI/标准基线
├── db/                           # schema.sql + Alembic 迁移链 + seed.py + seeds/ 离线种子快照
├── shared/mfg_common/            # 横切共享包（配置/日志脱敏/追踪/错误/幂等/契约校验/鉴权/审计/仓储）
├── services/                     # 参考实现服务：gateway / identity / integration（FastAPI）
├── ci/  infra/  observability/  decisions/  tests/   # 门禁、分区/OT/备份、可观测性、ADR、自动化测试
├── data/                         # 生成的数据台账（YAML/JSON）
│   ├── systems.yaml / systems.json          # 180 个系统台账（28+ 字段，含模拟项目状态与资源链接）
│   ├── wiki.yaml                            # 词典：术语/KPI/对象/标准/行业/模式/厂商/路线/角色
│   ├── business_chains.yaml                 # 16 条业务链路（113 步）
│   ├── dependencies.yaml                    # 805 条系统依赖边
│   ├── knowledge_graph.yaml                 # 802 节点 / 4710 关系 / 180 个单系统知识包
│   └── public_resources.yaml                # 122 条经 HTTP 实测可达的公开资源
├── docs/                         # 方法论、附录、模板
│   ├── 00-制造业软件全景知识地图.md
│   ├── 08-项目实施方法论.md
│   ├── 09-新手30问.md
│   ├── 30天学习路线.md
│   ├── 行业解决方案差异.md
│   ├── 核心数据对象与主数据.md
│   ├── 集成场景与接口模式.md
│   ├── 合规与标准清单.md
│   ├── 集群建设方案蓝图-v1.0.md
│   ├── 公开资源与知识图谱建设说明.md
│   ├── 单系统建设档案规范.md
│   ├── 全量建设文档矩阵.md
│   ├── 一键构建与运维手册.md
│   ├── 附录-A-术语词典全量.md ~ 附录-E-厂商名录.md   # 由数据自动生成
│   └── 模板/ 01-立项可研 ~ 06-上线切换与运维交接     # 6 份可直接填的项目文档模板
├── systems/                      # 180 套单系统建设档案（721 个 md，系统生成）
├── skeleton/                     # 工程骨架建设资料总包（00~21 + data/ architecture/ contracts/ config/ db/ decisions/ templates/）
├── pm/                           # 子系统建设总纲（00~06 + stages/ + templates/ + projects/ 180 套项目文件夹）
├── scripts/                      # 数据源 + 构建/巡检/本地网站脚本
│   ├── catalog_mfg/              # 180 系统清单源
│   ├── wiki_mfg/                 # 词典源
│   ├── chains_mfg.py             # 业务链路源
│   ├── build_all.py  audit_ledger.py  build_*.py  fill_public_links.py  generate_system_archives.py
│   ├── port_plan.py  build_port_registry.py  build_blueprint_pack.py  # 五位数端口与前台资料包派生
│   └── serve_site.py  smoke_site.py  # 本地网站服务与 HTTP 冒烟验收
├── start_local_site.bat          # Windows 双击启动本地网站（等价 make run-site）
└── _scratch/                     # 资源候选、URL 实测记录、巡检与冒烟报告

```

## 📌 数据规模一览

| 项 | 数量 |
|---|---|
| 系统 | 180（12 大类 × 7 层级；P0 21 / P1 89 / P2 70） |
| 词典 | 术语 164 · KPI 79 · 数据对象 125 · 标准 67 · 集成模式 14 · 行业 8 · 厂商 50 |
| 业务链路 | 16 条 · 113 步 · 覆盖 86 个系统 |
| 系统依赖边 | 805 |
| 知识图谱 | 802 节点 · 4710 关系 · 180 个单系统知识包 |
| 公开资源 | 122（开源 74 / 标准 22 / 门户 14 / 数据集 10 / 政策 2），全部 HTTP 实测 |
| 学习路线 | 30 天（5 周）· 8 类岗位 |
| 系统档案 | 180 套 × 4 件套 = 721 个 Markdown 文件 |
| 页面 | 9 个知识态离线页面（含 Apple 简约前台与建设方案资料包中心）+ 10 个运行态控制面页面 + 首页建设总纲模块 + 交互实验室 5 个工具 |
| 本地网站 | 20 页面同源托管（含 M3-01 示范版本验收中心）+ 全量 Markdown/项目文件夹浏览 + 17 个参考 API + 五位数端口 20010 + HTTP 冒烟验收；独立示范应用 22079 |
| 子系统建设总纲 | 11 阶段流程 / 44 项门禁检查 / 11 份作业指导书 / 13 份填写模板 / 180 套项目管理文件夹（1980 阶段目录 / 2160 资料文件 / 2880 份必需交付物全齐套） |
| 前台资料包中心 | `app/blueprint.html` 四视图：建设方案总览 / 10 组资料包 / 206 个五位数端口总表 / 180 子系统建设看板；`app/apple.css` Apple 简约浅色美学 + 外观切换 |
| 五位数端口体系 | 全集群 206 个唯一五位数端口（10000–65535）：20000 核心 / 21001–21012 域 / 22001–22180 子系统一对一 / 30000 观测 / 40000 基础设施；机读全表 `config/port-registry.yaml` |
| 词条倒排索引 | 449 条文档 / 16583 词项 / 67477 条 posting（中英分词 + 字段加权） |
| 骨架资料包 | 22 份总控与技术文档 + 4 份机器可读清单（180 系统 / 805 接口 / 125 对象 / 79 KPI / 67 标准）+ 3 张 C4 图 + 9 份 ADR + 17 份种子模板 |
| v2.0 全量建设 | 58 张表 DDL（核心 19 + 12 域 39）/ Alembic 0001+0002 / 12 域模块化服务组 39 资源 / 五位数端口 21001-21012 / 12 域数据模型与表结构清单 |
| Wave 0/1 运行态骨架 + M3-01 示范版本 | 805 IF 契约 / 125 schema / 11 事件 / 17 个同源服务 + 独立示范服务 22079（T-102 MES 状态机、12 域服务组、SQLite 持久化与示范 Web）/ 42 项自动化测试 / 13 项示范 HTTP 验收 / 5 张 Grafana 仪表盘 |
| 文档 | 13 篇手写方法论文档 + 6 份模板 + 5 篇全量附录 |

## 📌 重新构建

```powershell
$py = "C:\Users\lyxun\AppData\Local\Programs\Python\Python312\python.exe"
& $py scripts\build_all.py          # 22 步全量构建 + 42 项测试 + 自动巡检（失败即中止）
& $py scripts\run_tests.py          # 仅跑工程骨架测试（共享包/API/安全/契约/MES/12 域/数据模型）
& $py scripts\serve_site.py         # 启动本地网站 http://127.0.0.1:20010/（五位数端口见 config/base.yaml）
& $py scripts\smoke_site.py         # HTTP 冒烟验收（需站点已启动）
make check                          # 派生 → 语法 → 测试 → 全量构建（Git Bash / MSYS Make）

```

改内容改哪里、报错排查、交付前检查清单：见 `docs/一键构建与运维手册.md`。

## 📌 声明

- **学习模拟数据**：各系统的建设状态/进度/归口部门/模拟厂商为演示用的确定性模拟值，不代表任何真实企业；`_scratch/` 为过程记录。
- **标准与指标**：公式与条款解释为行业常见口径，以发布机构原文及企业自身《指标定义》为准，不构成合规、投资或采购建议。
- **公开资源**：122 条链接在构建时经 HTTP 实测可达，链接有效性随时间变化，失效以复核为准。
- **范围**：以离散制造（汽车零部件）为主场景，同时覆盖电子/半导体、装备、流程化工、食品、医药、锂电、航空航天八大行业差异（`docs/行业解决方案差异.md`）。

<!-- bf:nav -->
---

**📚 延伸阅读**　🗺️ [全景知识地图](docs/00-制造业软件全景知识地图.md)　｜　🚀 [30 天学习路线](docs/30天学习路线.md)　｜　🛠️ [实施方法论](docs/08-项目实施方法论.md)　｜　❓ [新手 30 问](docs/09-新手30问.md)　｜　🖥️ [离线看板入口](app/index.html)
<!-- /bf:nav -->
