"""Unit tests for the bronze validation Lambda (run by CI: pytest)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src", "lambda"))
from validate_bronze import handler, validate_object  # noqa: E402


def test_valid_parquet():
    assert validate_object("bronze/yellow_tripdata/year=2024/month=01/f.parquet", 1234) == []


def test_wrong_prefix():
    assert "not under bronze/ prefix" in validate_object("silver/f.parquet", 10)


def test_empty_object():
    assert "empty object (0 bytes)" in validate_object("bronze/f.parquet", 0)


def test_bad_extension():
    assert "unexpected file type (want .parquet/.csv)" in validate_object("bronze/f.txt", 10)


def test_handler_counts_ok_and_bad():
    event = {
        "Records": [
            {"s3": {"bucket": {"name": "lake"}, "object": {"key": "bronze/a.parquet", "size": 100}}},
            {"s3": {"bucket": {"name": "lake"}, "object": {"key": "bronze/bad.txt", "size": 0}}},
        ]
    }
    out = handler(event)
    assert out["checked"] == 2
    assert out["results"][0]["ok"] is True
    assert out["results"][1]["ok"] is False
