# 工程骨架验收清单（勾选后作为 DoD 证据）

## A. 资料齐套

- [ ] `skeleton/00-资料总清单.md` 索引与实际文件一致
- [ ] `skeleton/data/project-manifest.yaml` 覆盖 180 系统
- [ ] `skeleton/data/interface-contracts.yaml` 覆盖 805 条依赖边与 14 种集成模式
- [ ] `skeleton/data/master-data-registry.yaml` 覆盖 125 个数据对象
- [ ] `skeleton/data/kpi-standard-baseline.yaml` 覆盖 79 KPI 与 67 标准
- [ ] `skeleton/02`、`06`、`07`、`08` 规范与清单已评审签字

## B. 一致性与门禁

- [ ] `python scripts/build_all.py` 通过（ERROR 0 / WARN 0）
- [ ] `_scratch/台账巡检报告.md` 结论「通过」，含骨架资料包检查项
- [ ] `node --check app/common.js app/js/*.js` 与 `python -m compileall -q scripts` 通过
- [ ] 生成物与数据源无漂移（重跑 `build_skeleton_pack.py` 后无差异）

## C. 工程骨架 seed

- [ ] `.gitignore` 已由 `templates/gitignore.base` 初始化并按技术栈补充
- [ ] `config/env.example.yaml` 全为占位值，无任何真实凭据或内网地址
- [ ] `ci/checks.yaml` 的 G0~G6 已映射到选定 CI 平台实际命令
- [ ] `decisions/ADR-0001.md` 已归档，Q-01~Q-04 对应 ADR 已补齐

## D. 安全与流转

- [ ] 敏感信息扫描零命中（口令/密钥、内网 IP、手机号、邮箱）
- [ ] 180 套系统档案（721 个 md）与 6 份模板完整可用
- [ ] 成果上传项目资料库；评审与待确认事项已创建并添加关注人
