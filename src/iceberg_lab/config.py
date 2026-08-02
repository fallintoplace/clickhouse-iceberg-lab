from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    clickhouse_http_url: str
    clickhouse_database: str
    clickhouse_native_table: str
    clickhouse_catalog_database: str
    clickhouse_user: str
    clickhouse_password: str
    clickhouse_iceberg_rest_uri: str
    clickhouse_iceberg_storage_endpoint: str
    iceberg_rest_uri: str
    iceberg_namespace: str
    iceberg_table: str
    iceberg_warehouse: str
    s3_endpoint: str
    s3_access_key_id: str
    s3_secret_access_key: str
    s3_region: str
    load_lock_file: str

    @classmethod
    def from_env(cls) -> Settings:
        load_dotenv()
        return cls(
            clickhouse_http_url=os.getenv("CLICKHOUSE_HTTP_URL", "http://localhost:8123"),
            clickhouse_database=os.getenv("CLICKHOUSE_DATABASE", "realtime"),
            clickhouse_native_table=os.getenv("CLICKHOUSE_NATIVE_TABLE", "trade_events"),
            clickhouse_catalog_database=os.getenv("CLICKHOUSE_CATALOG_DATABASE", "lake"),
            clickhouse_user=os.getenv("CLICKHOUSE_USER", "default"),
            clickhouse_password=os.getenv("CLICKHOUSE_PASSWORD", ""),
            clickhouse_iceberg_rest_uri=os.getenv(
                "CLICKHOUSE_ICEBERG_REST_URI", "http://rest:8181/v1"
            ),
            clickhouse_iceberg_storage_endpoint=os.getenv(
                "CLICKHOUSE_ICEBERG_STORAGE_ENDPOINT", "http://minio:9000/warehouse"
            ),
            iceberg_rest_uri=os.getenv("ICEBERG_REST_URI", "http://localhost:8181"),
            iceberg_namespace=os.getenv("ICEBERG_NAMESPACE", "trading"),
            iceberg_table=os.getenv("ICEBERG_TABLE", "trade_events"),
            iceberg_warehouse=os.getenv("ICEBERG_WAREHOUSE", "s3://warehouse/"),
            s3_endpoint=os.getenv("S3_ENDPOINT", "http://localhost:9000"),
            s3_access_key_id=os.getenv("S3_ACCESS_KEY_ID", "admin"),
            s3_secret_access_key=os.getenv("S3_SECRET_ACCESS_KEY", "password"),
            s3_region=os.getenv("S3_REGION", "us-east-1"),
            load_lock_file=os.getenv("LOAD_LOCK_FILE", ".iceberg-lab.load.lock"),
        )

    @property
    def iceberg_identifier(self) -> str:
        return f"{self.iceberg_namespace}.{self.iceberg_table}"
