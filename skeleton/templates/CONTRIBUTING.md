# 协作与提交规范（工程骨架种子模板）

## 1. 改源不改生成物

- 数据源：`scripts/catalog_mfg/`、`scripts/wiki_mfg/`、`scripts/chains_mfg.py`、`_scratch/candidates.py`、手写 `docs/`。
- 生成物：`data/*.yaml`、`app/*-data.js`、`docs/附录-*.md`、`systems/`、`skeleton/data/*.yaml` 及标注「自动生成」的 `skeleton/*.md`。
- 任何内容变更先改源，再执行 `python scripts/build_all.py`，最后确认 `audit_ledger.py` 零 ERROR。

## 2. 分支与提交

- 分支：`main` / `release/<wave>` / `feature/<系统ID>-<主题>` / `hotfix/<系统ID>-<主题>`。
- 提交信息：`<类型>(<范围>): <一句话说明>`；类型限 `feat / fix / docs / data / refactor / test / chore / ci`。
- 示例：`data(M3-01): 补充批次追溯上下游与 KPI 口径`。
- 一个合并请求只解决一个问题，附带对应文档或契约变更。

## 3. 评审要求

- 涉及接口或数据对象：必须附契约条款与主责确认（`skeleton/03`、`04`）；
- 涉及架构或选型：必须附 ADR（`skeleton/templates/decisions/ADR-0001.md` 格式）；
- 涉及需求：用 EARS 描述并补边界/异常/权限/埋点；
- 所有合并需通过 `skeleton/templates/ci/checks.yaml` 的阻塞门禁。

## 4. 安全红线

禁止提交真实口令/密钥、内网 IP 与连接串、未脱敏客户/合同/价格、员工个人敏感信息、第三方破解工具；命名与归档遵循 `systems/<ID>/files/README.md`。违规提交须撤回并追溯。
