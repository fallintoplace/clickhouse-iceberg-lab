import os
import sys

import pytest

from scripts.load_demo import parse_args
from scripts.verify import reject_duplicate_ids


class QueryResult:
    def __init__(self, rows):
        self.result_rows = rows


class FakeClient:
    def __init__(self, rows):
        self.rows = rows

    def query(self, query):
        assert "HAVING count() > 1" in query
        return QueryResult(self.rows)


def test_should_load_batch_defaults_from_dotenv_before_parsing_arguments(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("BATCH_ID", raising=False)
    monkeypatch.delenv("DEMO_ROWS", raising=False)
    (tmp_path / ".env").write_text("BATCH_ID=from-dotenv\nDEMO_ROWS=17\n")
    monkeypatch.setattr(sys, "argv", ["load_demo.py"])

    try:
        args = parse_args()
    finally:
        os.environ.pop("BATCH_ID", None)
        os.environ.pop("DEMO_ROWS", None)

    assert args.batch_id == "from-dotenv"
    assert args.rows == 17


def test_should_prefer_explicit_cli_values_over_dotenv_values(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("BATCH_ID", raising=False)
    monkeypatch.delenv("DEMO_ROWS", raising=False)
    (tmp_path / ".env").write_text("BATCH_ID=from-dotenv\nDEMO_ROWS=17\n")
    monkeypatch.setattr(
        sys,
        "argv",
        ["load_demo.py", "--batch-id", "from-cli", "--rows", "23"],
    )

    try:
        args = parse_args()
    finally:
        os.environ.pop("BATCH_ID", None)
        os.environ.pop("DEMO_ROWS", None)

    assert args.batch_id == "from-cli"
    assert args.rows == 23


def test_should_report_duplicate_event_ids_with_examples_if_summary_counts_differ():
    client = FakeClient([("demo-evt-00000001", 2)])

    with pytest.raises(SystemExit, match="demo-evt-00000001"):
        reject_duplicate_ids(client, "events", "ClickHouse", (3, 2))
