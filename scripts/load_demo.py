from __future__ import annotations

from urllib.parse import urlparse

import clickhouse_connect

from iceberg_lab.config import Settings
from iceberg_lab.iceberg import ensure_table
from iceberg_lab.model import events_to_arrow, generate_events


def main() -> None:
    settings = Settings.from_env()
    events = generate_events(10_000)
    arrow_table = events_to_arrow(events)

    iceberg_table = ensure_table(settings)
    iceberg_table.append(arrow_table)

    clickhouse_url = urlparse(settings.clickhouse_http_url)
    client = clickhouse_connect.get_client(
        host=clickhouse_url.hostname or "localhost",
        port=clickhouse_url.port or 8123,
        username=settings.clickhouse_user,
        password=settings.clickhouse_password,
        database=settings.clickhouse_database,
    )
    client.insert_arrow("trade_events", arrow_table)
    print(f"Loaded {len(events):,} events into ClickHouse and Iceberg")


if __name__ == "__main__":
    main()
