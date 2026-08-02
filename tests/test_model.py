from dataclasses import replace
from datetime import UTC

import pytest

from iceberg_lab.model import (
    EVENT_COLUMNS,
    EVENT_SCHEMA,
    events_payload_hash,
    events_to_arrow,
    generate_events,
    rows_payload_hash,
)


def test_should_generate_deterministic_events_if_count_is_positive():
    first = generate_events(3)
    second = generate_events(3)

    assert first == second
    assert first[0].batch_id == "demo"
    assert first[0].event_id == "demo-evt-00000001"
    assert first[0].event_time.tzinfo == UTC


def test_should_reject_event_generation_if_count_is_not_positive():
    with pytest.raises(ValueError, match="count must be positive"):
        generate_events(0)


def test_should_include_the_batch_id_in_event_ids_if_a_batch_is_named():
    events = generate_events(1, batch_id="market-open")

    assert events[0].batch_id == "market-open"
    assert events[0].event_id == "market-open-evt-00000001"


def test_should_convert_events_to_the_expected_arrow_schema_if_events_exist():
    table = events_to_arrow(generate_events(2))

    assert table.schema == EVENT_SCHEMA
    assert table.num_rows == 2


def test_should_produce_the_same_payload_hash_for_generated_and_stored_rows():
    events = generate_events(2)
    rows = [tuple(getattr(event, column) for column in EVENT_COLUMNS) for event in events]

    assert events_payload_hash(events) == rows_payload_hash(rows)


def test_should_change_the_payload_hash_if_an_event_payload_changes():
    events = generate_events(2)

    changed_events = [replace(events[0], price=events[0].price + 1), events[1]]

    assert events_payload_hash(events) != events_payload_hash(changed_events)
