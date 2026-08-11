from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from app.dashboard import render_dashboard


def test_runtime_dashboard_renders_six_panels_and_contract_metadata(tmp_path: Path) -> None:
    now = datetime(2026, 8, 11, 5, 0, tzinfo=timezone.utc)
    records = [
        {
            "ts": "2026-08-11T04:59:00Z",
            "event": "request_received",
            "correlation_id": "req-a1b2c3d4",
        },
        {
            "ts": "2026-08-11T04:59:01Z",
            "event": "response_sent",
            "correlation_id": "req-a1b2c3d4",
            "latency_ms": 1250,
            "tokens_in": 40,
            "tokens_out": 100,
            "cost_usd": 0.0016,
            "quality_score": 0.9,
        },
    ]
    log_path = tmp_path / "logs.jsonl"
    log_path.write_text(
        "\n".join(json.dumps(record) for record in records),
        encoding="utf-8",
    )

    rendered = render_dashboard(log_path, now=now)

    for title in (
        "Latency P50 / P95 / P99",
        "Request traffic",
        "Error rate and breakdown",
        "Cost over time",
        "Input and output tokens",
        "Quality proxy",
    ):
        assert title in rendered
    assert "Last 60 minutes" in rendered
    assert "refresh 30 seconds" in rendered
    assert "P95 ≤ 3000 ms" in rendered
    assert "1,250 / 1,250 / 1,250" in rendered
