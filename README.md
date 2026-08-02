# ClickHouse + Apache Iceberg Lab

This project is a local, interview-ready analytics lab inspired by a real-time trading-log platform.
It demonstrates the separation between:

- ClickHouse for low-latency interactive analytics.
- Apache Iceberg for durable Parquet tables and snapshot-based history.
- MinIO for local S3-compatible object storage.
- An Iceberg REST Catalog for table metadata.

The first milestone writes one deterministic batch to both ClickHouse and Iceberg. Redpanda will be
added as the single streaming entry point after this foundation is verified.

## Prerequisites

- Docker and Docker Compose
- Python 3.12+

## Run locally

```bash
cp .env.example .env
make up
make install
make bootstrap
make load
make verify
```

Useful endpoints:

- ClickHouse HTTP: http://localhost:8123
- MinIO console: http://localhost:9001 (`admin` / `password`)
- Iceberg REST Catalog: http://localhost:8181/v1/config

The stack uses persistent Docker volumes. `make down` stops containers without removing data.

## What the commands do

1. `make up` starts MinIO, the Iceberg REST fixture, and ClickHouse.
2. `make bootstrap` creates `trading.trade_events` in the REST Catalog and registers a ClickHouse
   `DataLakeCatalog` database called `lake`.
3. `make load` appends the same 10,000 deterministic events to the native ClickHouse table and the
   Iceberg table.
4. `make verify` compares counts and aggregates, then prints Iceberg metadata and a time-travel query.

## Planned next milestone

Redpanda will become the single event entry point with two consumers:

```text
Redpanda -> ClickHouse consumer -> MergeTree
         -> Iceberg consumer   -> REST Catalog + MinIO
```

The design intentionally keeps the two storage systems separate so their latency, retention, and
query tradeoffs can be demonstrated clearly.

