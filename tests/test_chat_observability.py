from __future__ import annotations

import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

from app import logging_config
from app.main import app
from app.pii import hash_user_id


def test_chat_response_log_exposes_quality_for_dashboard(
    monkeypatch, tmp_path: Path
) -> None:
    log_path = tmp_path / "logs.jsonl"
    monkeypatch.setattr(logging_config, "LOG_PATH", log_path)

    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={
                "user_id": "student-01",
                "session_id": "session-01",
                "feature": "qa",
                "message": "Explain observability",
            },
        )

    assert response.status_code == 200
    events = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines()]
    response_event = next(event for event in events if event["event"] == "response_sent")
    assert response_event["quality_score"] == response.json()["quality_score"]


def test_chat_propagates_request_id_and_enriches_redacted_logs(
    monkeypatch, tmp_path: Path
) -> None:
    log_path = tmp_path / "logs.jsonl"
    monkeypatch.setattr(logging_config, "LOG_PATH", log_path)
    request_id = "req-a1b2c3d4"

    with TestClient(app) as client:
        response = client.post(
            "/chat",
            headers={"x-request-id": request_id},
            json={
                "user_id": "student-02",
                "session_id": "session-02",
                "feature": "qa",
                "message": "Contact student@vinuni.edu.vn about observability",
            },
        )

    assert response.status_code == 200
    assert response.headers["x-request-id"] == request_id
    assert float(response.headers["x-response-time-ms"]) >= 0
    assert response.json()["correlation_id"] == request_id

    raw_logs = log_path.read_text(encoding="utf-8")
    assert "student@vinuni.edu.vn" not in raw_logs
    assert "REDACTED_EMAIL" in raw_logs

    events = [json.loads(line) for line in raw_logs.splitlines()]
    api_events = [event for event in events if event.get("service") == "api"]
    rag_event = next(event for event in events if event.get("event") == "rag_retrieval_completed")
    assert api_events
    for event in api_events:
        assert event["correlation_id"] == request_id
        assert event["user_id_hash"] == hash_user_id("student-02")
        assert event["session_id"] == "session-02"
        assert event["feature"] == "qa"
        assert event["model"] == "claude-sonnet-4-5"
        assert event["env"] == "dev"

    assert rag_event["correlation_id"] == request_id
    assert rag_event["tool_name"] == "mock_vector_store"
    assert rag_event["latency_ms"] >= 0
    assert rag_event["payload"]["doc_count"] >= 1


def test_middleware_replaces_invalid_request_ids_and_generates_unique_ids() -> None:
    with TestClient(app) as client:
        first = client.get("/health", headers={"x-request-id": "unsafe-value"})
        second = client.get("/health", headers={"x-request-id": "unsafe-value"})

    first_id = first.headers["x-request-id"]
    second_id = second.headers["x-request-id"]
    assert re.fullmatch(r"req-[0-9a-f]{8}", first_id)
    assert re.fullmatch(r"req-[0-9a-f]{8}", second_id)
    assert first_id != second_id
