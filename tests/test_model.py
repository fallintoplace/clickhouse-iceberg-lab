from datetime import UTC

import pytest

from iceberg_lab.model import EVENT_SCHEMA, events_to_arrow, generate_events


def test_should_generate_deterministic_events_if_count_is_positive():
    first = generate_events(3)
    second = generate_events(3)

    assert first == second
    assert first[0].event_id == "evt-00000001"
    assert first[0].event_time.tzinfo == UTC


def test_should_reject_event_generation_if_count_is_not_positive():
    with pytest.raises(ValueError, match="count must be positive"):
        generate_events(0)


def test_should_convert_events_to_the_expected_arrow_schema_if_events_exist():
    table = events_to_arrow(generate_events(2))

    assert table.schema == EVENT_SCHEMA
    assert table.num_rows == 2
