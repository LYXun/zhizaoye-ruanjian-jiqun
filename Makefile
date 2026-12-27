# 集群统一命令入口（Wave 0 工程骨架 / ADR-0002）
PY ?= python3.12

.PHONY: help bootstrap derive lint test contract audit check clean run-site smoke-site template smoke-template run-gateway run-identity run-integration run-mes run-template run-domain model domains ports blueprint

help:
	@echo 'derive 生成契约与种子 | model 12 域数据模型 | domains 12 域服务 | ports 五位数端口总表 | blueprint 前台资料包数据'
	@echo 'template M3-01 示范资料派生 | lint 语法 | test 全量测试 | audit 全量构建与巡检 | check 全部门禁 | run-site 本地网站 | smoke-site 冒烟测试'
	@echo 'run-* 启动参考服务 | run-template 启动 M3-01 示范应用（22079，浏览器打开 /）| smoke-template 示范验收冒烟（13 项，隔离 29079）| run-domain DOMAIN=m1 启动单个业务域服务（五位数端口见 config/base.yaml）'

model:
	$(PY) scripts/build_data_model.py

domains:
	$(PY) scripts/build_domain_services.py

ports:
	$(PY) scripts/build_runtime_skeleton.py
	$(PY) scripts/build_port_registry.py
	$(PY) scripts/build_blueprint_pack.py

blueprint:
	$(PY) scripts/build_blueprint_pack.py

template:
	$(PY) scripts/build_template_subsystem.py

bootstrap:
	$(PY) -m pip install -e ".[dev]"
	pre-commit install

derive:
	$(PY) scripts/build_skeleton_pack.py
	$(PY) scripts/build_runtime_skeleton.py
	$(PY) db/seed.py --backend json

lint:
	$(PY) -m compileall -q scripts db shared services tests subsystems
	node --check app/common.js
	@for f in app/js/*.js app/ops/ops-common.js app/ops/js/*.js app/ops-data.js app/blueprint-data.js app/ports-data.js app/template-data.js; do node --check "$$f" || exit 1; done
	@echo 'LINT_OK'

test:
	$(PY) scripts/run_tests.py

contract:
	$(PY) -m unittest tests.contract.test_contracts -v

audit:
	$(PY) scripts/build_all.py

check: derive lint test contract audit

run-site:
	$(PY) scripts/serve_site.py

smoke-site:
	$(PY) scripts/smoke_site.py

smoke-template:
	$(PY) scripts/smoke_template.py

run-template:
	$(PY) subsystems/M3-01/deploy/start.py --env dev --port 22079

run-gateway:
	uvicorn app:app --app-dir services/gateway --reload --port 20000

run-identity:
	uvicorn app:app --app-dir services/identity --reload --port 20001

run-integration:
	uvicorn app:app --app-dir services/integration --reload --port 20002

run-mes:
	uvicorn app:app --app-dir services/mes --reload --port 20012

# 单域启动：make run-domain DOMAIN=m1 PORT=21001（本地网站 20010 已同源挂载全部 12 域）
run-domain:
	uvicorn app:app --app-dir services/domains/$(or $(DOMAIN),m1) --reload --port $(or $(PORT),21001)

clean:
	find . -type d -name __pycache__ -exec rm -r {} +
	rm -rf .pytest_cache .mypy_cache .ruff_cache
