from __future__ import annotations

from pyiceberg.catalog import Catalog, load_catalog
from pyiceberg.exceptions import NamespaceAlreadyExistsError, TableAlreadyExistsError
from pyiceberg.partitioning import PartitionField, PartitionSpec
from pyiceberg.schema import Schema
from pyiceberg.transforms import DayTransform
from pyiceberg.types import (
    DoubleType,
    IntegerType,
    LongType,
    NestedField,
    StringType,
    TimestamptzType,
)

from iceberg_lab.config import Settings

ICEBERG_SCHEMA = Schema(
    NestedField(1, "batch_id", StringType(), required=True),
    NestedField(2, "event_id", StringType(), required=True),
    NestedField(3, "event_time", TimestamptzType(), required=True),
    NestedField(4, "ingest_time", TimestamptzType(), required=True),
    NestedField(5, "symbol", StringType(), required=True),
    NestedField(6, "venue", StringType(), required=True),
    NestedField(7, "side", StringType(), required=True),
    NestedField(8, "price", DoubleType(), required=True),
    NestedField(9, "quantity", IntegerType(), required=True),
    NestedField(10, "source_node", StringType(), required=True),
    NestedField(11, "sequence", LongType(), required=True),
    NestedField(12, "schema_version", IntegerType(), required=True),
)

ICEBERG_PARTITION_SPEC = PartitionSpec(
    PartitionField(
        source_id=3,
        field_id=1000,
        transform=DayTransform(),
        name="event_day",
    )
)


def load_rest_catalog(settings: Settings) -> Catalog:
    return load_catalog(
        "default",
        type="rest",
        uri=settings.iceberg_rest_uri,
        warehouse=settings.iceberg_warehouse,
        **{
            "s3.endpoint": settings.s3_endpoint,
            "s3.access-key-id": settings.s3_access_key_id,
            "s3.secret-access-key": settings.s3_secret_access_key,
            "s3.region": settings.s3_region,
            "s3.path-style-access": "true",
        },
    )


def ensure_table(settings: Settings):
    catalog = load_rest_catalog(settings)
    try:
        catalog.create_namespace(settings.iceberg_namespace)
    except NamespaceAlreadyExistsError:
        pass

    try:
        catalog.create_table(
            identifier=settings.iceberg_identifier,
            schema=ICEBERG_SCHEMA,
            partition_spec=ICEBERG_PARTITION_SPEC,
            properties={"format-version": "2", "write.format.default": "parquet"},
        )
    except TableAlreadyExistsError:
        pass
    table = catalog.load_table(settings.iceberg_identifier)
    if table.schema() != ICEBERG_SCHEMA:
        raise RuntimeError(
            f"Iceberg table {settings.iceberg_identifier!r} has an incompatible schema; "
            "run `make reset` before bootstrapping"
        )
    if table.spec() != ICEBERG_PARTITION_SPEC:
        raise RuntimeError(
            f"Iceberg table {settings.iceberg_identifier!r} has an incompatible partition spec; "
            "run `make reset` before bootstrapping"
        )
    return table


def load_table(settings: Settings):
    return load_rest_catalog(settings).load_table(settings.iceberg_identifier)
