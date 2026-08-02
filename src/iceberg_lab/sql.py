from __future__ import annotations

import re

from iceberg_lab.config import Settings

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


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
