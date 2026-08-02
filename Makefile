.PHONY: help up down logs install bootstrap load verify test lint

help:
	@printf '%s\n' \
		'up        Start MinIO, Iceberg REST Catalog, and ClickHouse' \
		'down      Stop the local stack' \
		'logs      Follow local stack logs' \
		'install   Install the Python package and development tools' \
		'bootstrap  Create the Iceberg table and ClickHouse catalog database' \
		'load      Write a deterministic demo batch to both systems' \
		'verify    Run cross-system validation queries' \
		'test      Run unit tests' \
		'lint      Run Ruff checks'

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f

install:
	python3 -m venv .venv
	.venv/bin/pip install -e '.[dev]'

bootstrap:
	.venv/bin/python scripts/bootstrap.py

load:
	.venv/bin/python scripts/load_demo.py

verify:
	.venv/bin/python scripts/verify.py

test:
	.venv/bin/pytest

lint:
	.venv/bin/ruff check .

