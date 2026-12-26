# ClickHouse and Apache Iceberg — Local analytics lab

Analyze trading logs with ClickHouse and Apache Iceberg in a local Docker Compose lab. Write the same batch to both systems, then compare interactive queries with snapshot-based reads.

[Quick start](#run-locally) · [Prerequisites](#prerequisites) · [Commands](#what-the-commands-do) · [Integration test](#integration-test)

## How the lab stores data

- ClickHouse for low-latency interactive analytics.
- Apache Iceberg for durable Parquet tables and snapshot-based history.
- MinIO for local S3-compatible object storage.
- An Iceberg REST Catalog for table metadata.

The lab writes retry-safe deterministic batches to both ClickHouse and Iceberg. A local
inter-process lock serializes the check-and-write sequence for one checkout, while payload hashes and
duplicate checks verify the batch during recovery.

## Prerequisites

- Docker and Docker Compose
- Python 3.12+
- The `python3-venv` system package on Debian/Ubuntu

## Run locally

```bash
cp .env.example .env
make up
make install
make bootstrap
make load
make verify
```

For a complete two-snapshot demonstration:

```bash
make reset
make up
make install
make demo
```

Useful endpoints:

- ClickHouse HTTP: http://localhost:8123
- MinIO console: http://localhost:9001 (`admin` / `password`)
- Iceberg REST Catalog: http://localhost:8181/v1/config

The stack uses persistent Docker volumes for ClickHouse, MinIO, and the REST Catalog catalog database.
`make down` stops containers without removing data. `make reset` intentionally removes all project
volumes and starts from an empty environment.

## What the commands do

1. `make up` starts MinIO, the Iceberg REST fixture, and ClickHouse, then waits for both HTTP APIs.
2. `make bootstrap` creates the configured Iceberg table, ClickHouse catalog database, and native
   ClickHouse table from one configuration source.
3. `make load` writes a named batch to both systems. Repeating the same batch ID is a no-op after its
   payload hash is checked. A partially present or changed batch fails loudly instead of duplicating
   or silently accepting rows.
4. `make verify` compares summary invariants and every row, rejects duplicate IDs with examples, and
   optionally proves historical time travel when at least two snapshots exist.

Batch IDs can be selected explicitly:

```bash
make load BATCH_ID=market-open
make load BATCH_ID=market-close
make verify REQUIRE_TIME_TRAVEL=1
```

The identifiers in `.env` are all honored by bootstrap, load, and verify. For example:

```bash
CLICKHOUSE_DATABASE=analytics
CLICKHOUSE_NATIVE_TABLE=trades
CLICKHOUSE_CATALOG_DATABASE=lakehouse
ICEBERG_NAMESPACE=market
ICEBERG_TABLE=trades
```

The S3 and ClickHouse credentials in `.env` are also passed consistently to MinIO, the REST fixture,
ClickHouse health checks, and all client commands. If credentials or database identifiers change after
the stack has already been initialized, run `make reset` so persistent service state is recreated.

The exact row comparison is intentionally sized for this interview demo. For larger datasets, the
summary and duplicate checks should remain mandatory while the full comparison should become an
optional threshold-based mode.

## Integration test

`make integration` runs a destructive Docker smoke test. It clears this Compose project's volumes,
starts the stack with non-default identifiers, bootstraps batches including two concurrent loads,
verifies exact equality, restarts the stack, and verifies persistence again. The test always tears the
stack down when it finishes.

## Planned next milestone

Redpanda will become the single event entry point with two consumers:

```text
Redpanda -> ClickHouse consumer -> MergeTree
         -> Iceberg consumer   -> REST Catalog + MinIO
```

The design intentionally keeps the two storage systems separate so their latency, retention, and
query tradeoffs can be demonstrated clearly.
