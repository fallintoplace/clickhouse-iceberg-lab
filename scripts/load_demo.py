from __future__ import annotations

import argparse
import os
from pathlib import Path
from urllib.parse import urlparse

import clickhouse_connect
from dotenv import load_dotenv

from iceberg_lab.config import Settings
from iceberg_lab.iceberg import load_table
from iceberg_lab.locking import exclusive_file_lock
from iceberg_lab.model import (
    EVENT_COLUMNS,
    events_payload_hash,
    events_to_arrow,
    generate_events,
    rows_payload_hash,
)
from iceberg_lab.sql import iceberg_relation, native_relation, quote_sql_string

PROJECTION = ", ".join(EVENT_COLUMNS)


def parse_args() -> argparse.Namespace:
    load_dotenv(Path.cwd() / ".env")
    parser = argparse.ArgumentParser(description="Load one retry-safe demo batch")
    parser.add_argument("--batch-id", default=os.getenv("BATCH_ID", "demo"))
    parser.add_argument("--rows", type=int, default=int(os.getenv("DEMO_ROWS", "10000")))
    parser.add_argument(
        "--fail-after-iceberg",
        action="store_true",
        help="test recovery by failing after the Iceberg commit",
    )
    return parser.parse_args()


def batch_count(client, relation: str, batch_id: str) -> int:
    result = client.query(
        f"SELECT count() FROM {relation} WHERE batch_id = {quote_sql_string(batch_id)}"
    )
    return int(result.result_rows[0][0])


def batch_rows(client, relation: str, batch_id: str) -> list[tuple[object, ...]]:
    result = client.query(
        f"SELECT {PROJECTION} FROM {relation} "
        f"WHERE batch_id = {quote_sql_string(batch_id)} ORDER BY event_id"
    )
    return result.result_rows


def validate_complete_batch(
    client,
    relation: str,
    system_name: str,
    batch_id: str,
    expected_count: int,
    expected_payload_hash: str,
) -> None:
    rows = batch_rows(client, relation, batch_id)
    actual_payload_hash = rows_payload_hash(rows)
    if len(rows) != expected_count or actual_payload_hash != expected_payload_hash:
        raise RuntimeError(
            f"{system_name} batch {batch_id!r} has a different payload; "
            f"expected {expected_count} rows with hash {expected_payload_hash}, "
            f"found {len(rows)} rows with hash {actual_payload_hash}"
        )


def main() -> None:
    args = parse_args()
    settings = Settings.from_env()
    events = generate_events(args.rows, batch_id=args.batch_id)
    arrow_table = events_to_arrow(events)
    expected_payload_hash = events_payload_hash(events)

    clickhouse_url = urlparse(settings.clickhouse_http_url)
    client = clickhouse_connect.get_client(
        host=clickhouse_url.hostname or "localhost",
        port=clickhouse_url.port or 8123,
        username=settings.clickhouse_user,
        password=settings.clickhouse_password,
        database=settings.clickhouse_database,
    )
    native = native_relation(settings)
    iceberg = iceberg_relation(settings)
    with exclusive_file_lock(settings.load_lock_file):
        native_count = batch_count(client, native, args.batch_id)
        iceberg_count = batch_count(client, iceberg, args.batch_id)

        if native_count not in (0, len(events)):
            raise RuntimeError(
                f"partial ClickHouse batch {args.batch_id!r}: {native_count}/{len(events)} rows"
            )
        if iceberg_count not in (0, len(events)):
            raise RuntimeError(
                f"partial Iceberg batch {args.batch_id!r}: {iceberg_count}/{len(events)} rows"
            )

        if native_count == len(events):
            validate_complete_batch(
                client,
                native,
                "ClickHouse",
                args.batch_id,
                len(events),
                expected_payload_hash,
            )
        if iceberg_count == len(events):
            validate_complete_batch(
                client,
                iceberg,
                "Iceberg",
                args.batch_id,
                len(events),
                expected_payload_hash,
            )

        if native_count == len(events) and iceberg_count == len(events):
            print(f"Batch {args.batch_id!r} already exists in both systems; nothing to do")
            return

        if iceberg_count == 0:
            load_table(settings).append(arrow_table)
        if args.fail_after_iceberg:
            raise RuntimeError("intentional failure after Iceberg commit")
        if native_count == 0:
            client.insert_arrow(settings.clickhouse_native_table, arrow_table)
        print(f"Loaded {len(events):,} events for batch {args.batch_id!r} into both systems")


if __name__ == "__main__":
    main()
