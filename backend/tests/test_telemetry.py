import json
import logging
import sys

import pytest
from fastapi import FastAPI
from opentelemetry import trace

from app.core import telemetry
from app.core.telemetry import JSONLogFormatter, TraceIDFilter


def _make_record(msg="hello", level=logging.INFO, exc_info=None) -> logging.LogRecord:
    record = logging.LogRecord(
        name="maricho-api",
        level=level,
        pathname=__file__,
        lineno=1,
        msg=msg,
        args=(),
        exc_info=exc_info,
    )
    TraceIDFilter().filter(record)
    return record


def test_formatter_emits_valid_json_with_expected_keys():
    record = _make_record("job booked")

    formatted = JSONLogFormatter().format(record)
    payload = json.loads(formatted)

    assert payload["message"] == "job booked"
    assert payload["level"] == "INFO"
    assert payload["logger"] == "maricho-api"
    assert "timestamp" in payload
    assert payload["trace_id"] == "0" * 32
    assert payload["span_id"] == "0" * 16
    assert "exception" not in payload


def test_formatter_includes_exception_when_present():
    try:
        raise ValueError("boom")
    except ValueError:
        record = _make_record("something failed", level=logging.ERROR, exc_info=sys.exc_info())

    payload = json.loads(JSONLogFormatter().format(record))

    assert payload["level"] == "ERROR"
    assert "ValueError: boom" in payload["exception"]


@pytest.mark.parametrize(
    ("endpoint", "expected"),
    [(None, []), ("", []), ("http://collector:4317", ["http://collector:4317"])],
)
def test_traces_are_sent_only_to_a_named_collector(monkeypatch, endpoint, expected):
    used: list[str] = []

    class Exporter:
        def __init__(self, endpoint: str, insecure: bool) -> None:
            used.append(endpoint)

        def shutdown(self) -> None: ...

    monkeypatch.setattr(telemetry, "OTLPSpanExporter", Exporter)
    monkeypatch.setattr(trace, "set_tracer_provider", lambda provider: None)
    if endpoint is None:
        monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    else:
        monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", endpoint)

    telemetry.setup_telemetry(FastAPI(), "test")

    assert used == expected
