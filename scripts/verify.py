from __future__ import annotations

import argparse
import json
import subprocess
from urllib.parse import urlparse

import clickhouse_connect

from iceberg_lab.config import Settings
from iceberg_lab.iceberg import load_table
from iceberg_lab.sql import iceberg_relation, native_relation

PROJECTION = (
    "batch_id, event_id, event_time, ingest_time, symbol, venue, side, price, "
    "quantity, source_node, sequence, schema_version"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Verify ClickHouse and Iceberg equality")
    parser.add_argument(
        "--require-time-travel",
        action="store_true",
        help="fail unless at least two Iceberg snapshots exist",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = Settings.from_env()
    clickhouse_url = urlparse(settings.clickhouse_http_url)
    client = clickhouse_connect.get_client(
        host=clickhouse_url.hostname or "localhost",
        port=clickhouse_url.port or 8123,
        username=settings.clickhouse_user,
        password=settings.clickhouse_password,
    )

    native_relation_name = native_relation(settings)
    iceberg_relation_name = iceberg_relation(settings)
    summary = (
        "count(), uniqExact(event_id), uniqExact(batch_id), min(sequence), max(sequence), "
        "min(event_time), max(event_time), "
        "groupBitXor(cityHash64(batch_id, event_id, event_time, ingest_time, symbol, venue, "
        "side, price, quantity, source_node, sequence, schema_version))"
    )
    native = client.query(f"SELECT {summary} FROM {native_relation_name}").result_rows[0]
    iceberg = client.query(f"SELECT {summary} FROM {iceberg_relation_name}").result_rows[0]

    print(json.dumps({"clickhouse": native, "iceberg_via_clickhouse": iceberg}, indent=2, default=str))
    if tuple(native) != tuple(iceberg):
        raise SystemExit("reconciliation failed: ClickHouse and Iceberg summaries differ")

    native_rows = client.query(
        f"SELECT {PROJECTION} FROM {native_relation_name} ORDER BY batch_id, event_id"
    ).result_rows
    iceberg_rows = client.query(
        f"SELECT {PROJECTION} FROM {iceberg_relation_name} ORDER BY batch_id, event_id"
    ).result_rows
    if native_rows != iceberg_rows:
        raise SystemExit("reconciliation failed: exact row comparison differs")
    print(f"Exact row comparison passed for {len(native_rows):,} rows")

    snapshots = load_table(settings).history()
    if len(snapshots) < 2:
        message = "time travel skipped: at least two snapshots are required"
        if args.require_time_travel:
            raise SystemExit(message)
        print(message)
    else:
        oldest_snapshot_id = snapshots[0].snapshot_id
        historical_count = client.query(
            f"SELECT count() FROM {iceberg_relation_name} "
            f"SETTINGS iceberg_snapshot_id = {oldest_snapshot_id}"
        ).result_rows[0][0]
        current_count = iceberg[0]
        print(
            json.dumps(
                {
                    "oldest_snapshot_id": oldest_snapshot_id,
                    "historical_count": historical_count,
                    "current_count": current_count,
                }
            )
        )
        if historical_count >= current_count:
            raise SystemExit("time-travel query did not return an older snapshot")

    metadata = subprocess.run(
        [
            "docker",
            "exec",
            "clickhouse-iceberg-clickhouse",
            "clickhouse-client",
            "--query",
            f"SHOW TABLES FROM {settings.clickhouse_catalog_database}",
        ],
        text=True,
        capture_output=True,
        check=True,
    )
    print("Catalog tables:")
    print(metadata.stdout.strip())


if __name__ == "__main__":
    main()
