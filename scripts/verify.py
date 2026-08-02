from __future__ import annotations

import json
import subprocess
from urllib.parse import urlparse

import clickhouse_connect

from iceberg_lab.config import Settings
from iceberg_lab.iceberg import ensure_table


def main() -> None:
    settings = Settings.from_env()
    clickhouse_url = urlparse(settings.clickhouse_http_url)
    client = clickhouse_connect.get_client(
        host=clickhouse_url.hostname or "localhost",
        port=clickhouse_url.port or 8123,
        username=settings.clickhouse_user,
        password=settings.clickhouse_password,
    )

    native = client.query(
        "SELECT count(), sum(quantity), round(sum(price * quantity), 2) "
        "FROM realtime.trade_events"
    ).result_rows[0]
    lake = client.query(
        "SELECT count(), sum(quantity), round(sum(price * quantity), 2) "
        "FROM lake.`trading.trade_events`"
    ).result_rows[0]

    print(json.dumps({"clickhouse": native, "iceberg_via_clickhouse": lake}, indent=2, default=str))
    if tuple(native) != tuple(lake):
        raise SystemExit("reconciliation failed: ClickHouse and Iceberg aggregates differ")

    snapshot = ensure_table(settings).current_snapshot()
    if snapshot is None:
        raise SystemExit("Iceberg table has no current snapshot")
    snapshot_id = snapshot.snapshot_id
    historical_count = client.query(
        "SELECT count() FROM lake.`trading.trade_events` "
        f"SETTINGS iceberg_snapshot_id = {snapshot_id}"
    ).result_rows[0][0]
    print(json.dumps({"current_snapshot_id": snapshot_id, "time_travel_count": historical_count}))
    if historical_count != lake[0]:
        raise SystemExit("time-travel query returned a different row count")

    metadata = subprocess.run(
        ["docker", "exec", "clickhouse-iceberg-clickhouse", "clickhouse-client", "--query", "SHOW TABLES FROM lake"],
        text=True,
        capture_output=True,
        check=True,
    )
    print("Catalog tables:")
    print(metadata.stdout.strip())


if __name__ == "__main__":
    main()
