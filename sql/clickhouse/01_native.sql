CREATE DATABASE IF NOT EXISTS realtime;

CREATE TABLE IF NOT EXISTS realtime.trade_events
(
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
