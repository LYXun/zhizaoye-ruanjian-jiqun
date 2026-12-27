PY ?= C:/Users/lyxun/AppData/Local/Programs/Python/Python312/python.exe

.PHONY: init migrate seed run test smoke check all

init:
	$(PY) scripts/init_db.py

migrate:
	$(PY) db/migrations/runner.py up

seed:
	$(PY) db/seed_loader.py

run:
	$(PY) deploy/start.py --port 23079

test:
	$(PY) scripts/run_tests.py

smoke:
	$(PY) scripts/smoke.py

check:
	$(PY) scripts/check.py

all: init migrate seed check
