from __future__ import annotations

import subprocess

from iceberg_lab.config import Settings
from iceberg_lab.iceberg import ensure_table


def main() -> None:
    settings = Settings.from_env()
    ensure_table(settings)
    print(f"Iceberg table ready: {settings.iceberg_identifier}")

    sql = f"""
SET allow_experimental_database_iceberg = 1;
DROP DATABASE IF EXISTS lake;
CREATE DATABASE IF NOT EXISTS lake
ENGINE = DataLakeCatalog(
    '{settings.clickhouse_iceberg_rest_uri}',
    '{settings.s3_access_key_id}',
    '{settings.s3_secret_access_key}'
)
SETTINGS
    catalog_type = 'rest',
    warehouse = 'default',
    storage_endpoint = '{settings.clickhouse_iceberg_storage_endpoint}',
    aws_access_key_id = '{settings.s3_access_key_id}',
    aws_secret_access_key = '{settings.s3_secret_access_key}',
    region = '{settings.s3_region}';
"""
    subprocess.run(
        [
            "docker",
            "exec",
            "-i",
            "clickhouse-iceberg-clickhouse",
            "clickhouse-client",
            "--multiquery",
        ],
        input=sql,
        text=True,
        check=True,
    )
    print("ClickHouse catalog database ready: lake")


if __name__ == "__main__":
    main()
