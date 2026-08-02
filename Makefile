.PHONY: help up wait down reset logs install bootstrap load demo verify integration test lint

help:
	@printf '%s\n' \
		'up        Start MinIO, Iceberg REST Catalog, and ClickHouse' \
		'wait      Wait until local services are ready' \
		'down      Stop the local stack' \
		'reset     Stop the stack and remove all project volumes' \
		'logs      Follow local stack logs' \
		'install   Install the Python package and development tools' \
		'bootstrap  Create the Iceberg table and ClickHouse catalog database' \
		'load      Write a deterministic demo batch to both systems' \
		'demo      Load two batches and prove historical time travel' \
		'verify    Run cross-system validation queries' \
		'integration Run the destructive Docker restart smoke test' \
		'test      Run unit tests' \
		'lint      Run Ruff checks'

up:
	docker compose up -d
	$(MAKE) wait

wait:
	python3 scripts/wait.py

down:
	docker compose down

reset:
	docker compose down -v

logs:
	docker compose logs -f

install:
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.lock
	.venv/bin/pip install --no-deps -e '.[dev]'

bootstrap:
	$(MAKE) wait
	.venv/bin/python scripts/bootstrap.py

load:
	$(MAKE) wait
	.venv/bin/python scripts/load_demo.py $(if $(BATCH_ID),--batch-id "$(BATCH_ID)",) $(if $(DEMO_ROWS),--rows "$(DEMO_ROWS)",)

demo:
	$(MAKE) bootstrap
	$(MAKE) load BATCH_ID=demo-a
	$(MAKE) load BATCH_ID=demo-b
	$(MAKE) verify REQUIRE_TIME_TRAVEL=1

verify:
	$(MAKE) wait
	.venv/bin/python scripts/verify.py $(if $(REQUIRE_TIME_TRAVEL),--require-time-travel,)

integration:
	RUN_INTEGRATION=1 $(MAKE) test

test:
	.venv/bin/pytest

lint:
	.venv/bin/ruff check .
