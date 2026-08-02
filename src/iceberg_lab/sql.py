from __future__ import annotations

import re

from iceberg_lab.config import Settings

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

NATIVE_COLUMNS = (
    ("batch_id", "String"),
    ("event_id", "String"),
    ("event_time", "DateTime64(6, 'UTC')"),
    ("ingest_time", "DateTime64(6, 'UTC')"),
    ("symbol", "LowCardinality(String)"),
    ("venue", "LowCardinality(String)"),
    ("side", "LowCardinality(String)"),
    ("price", "Float64"),
    ("quantity", "UInt32"),
    ("source_node", "LowCardinality(String)"),
    ("sequence", "UInt64"),
    ("schema_version", "UInt8"),
)


def quote_identifier(value: str) -> str:
    if not _IDENTIFIER.fullmatch(value):
        raise ValueError(f"invalid ClickHouse identifier: {value!r}")
    return f"`{value}`"


def quote_compound_identifier(value: str) -> str:
    parts = value.split(".")
    if not parts or any(not _IDENTIFIER.fullmatch(part) for part in parts):
        raise ValueError(f"invalid compound ClickHouse identifier: {value!r}")
    return f"`{value}`"


def quote_sql_string(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def native_relation(settings: Settings) -> str:
    return (
        f"{quote_identifier(settings.clickhouse_database)}."
        f"{quote_identifier(settings.clickhouse_native_table)}"
    )


def iceberg_relation(settings: Settings) -> str:
    return (
        f"{quote_identifier(settings.clickhouse_catalog_database)}."
        f"{quote_compound_identifier(settings.iceberg_identifier)}"
    )


def clickhouse_client_command(settings: Settings, *arguments: str) -> list[str]:
    return [
        "docker",
        "compose",
        "exec",
        "-T",
        "clickhouse",
        "clickhouse-client",
        "--user",
        settings.clickhouse_user,
        "--password",
        settings.clickhouse_password,
        *arguments,
    ]


def validate_native_schema(client, settings: Settings) -> None:
    actual = client.query(
        "SELECT name, type FROM system.columns "
        f"WHERE database = {quote_sql_string(settings.clickhouse_database)} "
        f"AND table = {quote_sql_string(settings.clickhouse_native_table)} "
        "ORDER BY position"
    ).result_rows
    expected = list(NATIVE_COLUMNS)
    if actual != expected:
        raise RuntimeError(
            f"ClickHouse table {settings.clickhouse_database}.{settings.clickhouse_native_table} "
            "has an incompatible schema; run `make reset` before bootstrapping\n"
            f"expected: {expected}\nactual: {actual}"
        )
