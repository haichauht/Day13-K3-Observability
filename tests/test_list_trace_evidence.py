from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

from scripts.list_trace_evidence import format_trace


def test_format_trace_includes_ids_and_prompt_metadata() -> None:
    trace = SimpleNamespace(
        timestamp=datetime(2026, 8, 11, 5, 0, tzinfo=timezone.utc),
        id="trace-123",
        session_id="challenge-s01",
        metadata={
            "correlation_id": "req-a1b2c3d4",
            "prompt_name": "day13-chat",
            "prompt_label": "production",
            "prompt_version": 2,
            "prompt_source": "langfuse",
        },
    )

    rendered = format_trace(trace)

    assert "trace-123 | challenge-s01 | req-a1b2c3d4" in rendered
    assert "day13-chat | production | 2 | langfuse" in rendered
