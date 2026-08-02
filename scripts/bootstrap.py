from __future__ import annotations

import subprocess
from urllib.parse import urlparse

import clickhouse_connect

from iceberg_lab.config import Settings
from iceberg_lab.iceberg import ensure_table
from iceberg_lab.sql import (
    clickhouse_client_command,
    quote_identifier,
    quote_sql_string,
    validate_native_schema,
)


def main() -> None:
    settings = Settings.from_env()
    if settings.clickhouse_database == settings.clickhouse_catalog_database:
        raise ValueError("CLICKHOUSE_DATABASE and CLICKHOUSE_CATALOG_DATABASE must differ")
    ensure_table(settings)
    print(f"Iceberg table ready: {settings.iceberg_identifier}")

    native_database = quote_identifier(settings.clickhouse_database)
    native_table = quote_identifier(settings.clickhouse_native_table)
    catalog_database = quote_identifier(settings.clickhouse_catalog_database)
    sql = f"""
SET allow_experimental_database_iceberg = 1;
DROP DATABASE IF EXISTS {catalog_database};
CREATE DATABASE IF NOT EXISTS {catalog_database}
ENGINE = DataLakeCatalog(
    {quote_sql_string(settings.clickhouse_iceberg_rest_uri)},
    {quote_sql_string(settings.s3_access_key_id)},
    {quote_sql_string(settings.s3_secret_access_key)}
)
SETTINGS
    catalog_type = 'rest',
    warehouse = 'default',
    storage_endpoint = {quote_sql_string(settings.clickhouse_iceberg_storage_endpoint)},
    aws_access_key_id = {quote_sql_string(settings.s3_access_key_id)},
    aws_secret_access_key = {quote_sql_string(settings.s3_secret_access_key)},
    region = {quote_sql_string(settings.s3_region)};
CREATE DATABASE IF NOT EXISTS {native_database};
CREATE TABLE IF NOT EXISTS {native_database}.{native_table}
(
    batch_id String,
    event_id String,
    event_time DateTime64(6, 'UTC'),
    ingest_time DateTime64(6, 'UTC'),
    symbol LowCardinality(String),
    venue LowCardinality(String),
    side LowCardinality(String),
    price Float64,
    quantity UInt32,
    source_node LowCardinality(String),
    sequence UInt64,
    schema_version UInt8
)
ENGINE = MergeTree
PARTITION BY toDate(event_time)
ORDER BY (event_time, symbol, event_id);
"""
    subprocess.run(
        clickhouse_client_command(settings, "--multiquery"),
        input=sql,
        text=True,
        check=True,
    )
    clickhouse_url = urlparse(settings.clickhouse_http_url)
    client = clickhouse_connect.get_client(
        host=clickhouse_url.hostname or "localhost",
        port=clickhouse_url.port or 8123,
        username=settings.clickhouse_user,
        password=settings.clickhouse_password,
        database=settings.clickhouse_database,
    )
    validate_native_schema(client, settings)
    print(f"ClickHouse databases ready: {settings.clickhouse_database}, {settings.clickhouse_catalog_database}")


if __name__ == "__main__":
    main()
