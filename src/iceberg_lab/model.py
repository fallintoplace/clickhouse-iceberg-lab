from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pyarrow as pa

EVENT_COLUMNS = (
    "batch_id",
    "event_id",
    "event_time",
    "ingest_time",
    "symbol",
    "venue",
    "side",
    "price",
    "quantity",
    "source_node",
    "sequence",
    "schema_version",
)

EVENT_SCHEMA = pa.schema(
    [
        pa.field("batch_id", pa.string(), nullable=False),
        pa.field("event_id", pa.string(), nullable=False),
        pa.field("event_time", pa.timestamp("us", tz="UTC"), nullable=False),
        pa.field("ingest_time", pa.timestamp("us", tz="UTC"), nullable=False),
        pa.field("symbol", pa.string(), nullable=False),
        pa.field("venue", pa.string(), nullable=False),
        pa.field("side", pa.string(), nullable=False),
        pa.field("price", pa.float64(), nullable=False),
        pa.field("quantity", pa.uint32(), nullable=False),
        pa.field("source_node", pa.string(), nullable=False),
        pa.field("sequence", pa.uint64(), nullable=False),
        pa.field("schema_version", pa.uint8(), nullable=False),
    ]
)


@dataclass(frozen=True)
class TradeEvent:
    batch_id: str
    event_id: str
    event_time: datetime
    ingest_time: datetime
    symbol: str
    venue: str
    side: str
    price: float
    quantity: int
    source_node: str
    sequence: int
    schema_version: int = 1

    def as_dict(self) -> dict[str, object]:
        return {
            "batch_id": self.batch_id,
            "event_id": self.event_id,
            "event_time": self.event_time,
            "ingest_time": self.ingest_time,
            "symbol": self.symbol,
            "venue": self.venue,
            "side": self.side,
            "price": self.price,
            "quantity": self.quantity,
            "source_node": self.source_node,
            "sequence": self.sequence,
            "schema_version": self.schema_version,
        }


def generate_events(
    count: int,
    batch_id: str = "demo",
    start: datetime | None = None,
) -> list[TradeEvent]:
    if count < 1:
        raise ValueError("count must be positive")
    if not batch_id:
        raise ValueError("batch_id must not be empty")

    start_time = start or datetime(2026, 1, 1, tzinfo=UTC)
    symbols = ("AAPL", "MSFT", "NVDA", "AMZN", "META")
    venues = ("XNAS", "XNYS", "BATS")
    events: list[TradeEvent] = []
    for sequence in range(count):
        event_time = start_time + timedelta(milliseconds=sequence * 25)
        events.append(
            TradeEvent(
                batch_id=batch_id,
                event_id=f"{batch_id}-evt-{sequence + 1:08d}",
                event_time=event_time,
                ingest_time=event_time + timedelta(milliseconds=3),
                symbol=symbols[sequence % len(symbols)],
                venue=venues[sequence % len(venues)],
                side="buy" if sequence % 2 == 0 else "sell",
                price=100.0 + ((sequence * 17) % 5000) / 100,
                quantity=100 + ((sequence * 13) % 900),
                source_node=f"trader-{(sequence % 4) + 1}",
                sequence=sequence + 1,
            )
        )
    return events


def events_to_arrow(events: list[TradeEvent]) -> pa.Table:
    return pa.Table.from_pylist([event.as_dict() for event in events], schema=EVENT_SCHEMA)


def _canonical_value(value: object) -> str:
    if isinstance(value, datetime):
        normalized = value if value.tzinfo else value.replace(tzinfo=UTC)
        return normalized.astimezone(UTC).isoformat(timespec="microseconds")
    if isinstance(value, float):
        return format(value, ".17g")
    return str(value)


def rows_payload_hash(rows: list[tuple[object, ...]]) -> str:
    digest = hashlib.sha256()
    for row in rows:
        for value in row:
            encoded = _canonical_value(value).encode("utf-8")
            digest.update(len(encoded).to_bytes(8, "big"))
            digest.update(encoded)
        digest.update(b"\n")
    return digest.hexdigest()


def events_payload_hash(events: list[TradeEvent]) -> str:
    rows = [tuple(getattr(event, column) for column in EVENT_COLUMNS) for event in events]
    return rows_payload_hash(sorted(rows, key=lambda row: str(row[1])))
