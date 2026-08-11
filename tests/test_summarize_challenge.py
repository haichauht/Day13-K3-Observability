from __future__ import annotations

import json
from pathlib import Path

from scripts.summarize_challenge import summarize


def test_summary_uses_latest_run_and_links_rag_log_line(tmp_path: Path) -> None:
    challenge_path = tmp_path / "challenge.json"
    challenge_path.write_text(
        json.dumps(
            {
                "cohort": "K3",
                "challenge_id": "day13-k3-test",
                "incident": "rag_slow",
                "seed": 1303,
                "affected_feature": "refund",
                "latency_threshold_ms": 2000,
                "queries": [
                    {
                        "user_id": "u1",
                        "session_id": "challenge-s1",
                        "feature": "refund",
                        "message": "Refund?",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    records = [
        {"event": "request_received", "session_id": "challenge-s1", "correlation_id": "req-old"},
        {"event": "response_sent", "session_id": "challenge-s1", "correlation_id": "req-old", "latency_ms": 100},
        {"event": "request_received", "session_id": "challenge-s1", "correlation_id": "req-new"},
        {"event": "rag_retrieval_completed", "session_id": "challenge-s1", "correlation_id": "req-new", "latency_ms": 2500},
        {"event": "response_sent", "session_id": "challenge-s1", "correlation_id": "req-new", "latency_ms": 2700},
    ]
    log_path = tmp_path / "logs.jsonl"
    log_path.write_text("\n".join(json.dumps(record) for record in records), encoding="utf-8")

    result = summarize(log_path, challenge_path)

    assert "req-new | 2500 ms | 2700 ms | data/logs.jsonl:4" in result
    assert "Completed requests: 1/1" in result
    assert "1/1 linked requests" in result
    assert "req-old" not in result
