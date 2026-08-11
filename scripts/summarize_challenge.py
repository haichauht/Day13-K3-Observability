from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.challenge import load_challenge
from app.cli import configure_utf8_stdio


def percentile(values: list[float], value: int) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    position = (len(ordered) - 1) * value / 100
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def load_records(path: Path) -> list[dict]:
    records: list[dict] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        record["_line_number"] = line_number
        records.append(record)
    return records


def summarize(log_path: Path, challenge_path: Path) -> str:
    challenge = load_challenge(challenge_path)
    records = load_records(log_path)
    sessions = [str(query["session_id"]) for query in challenge.queries]
    latest_requests: dict[str, dict] = {}
    for record in records:
        session_id = str(record.get("session_id") or "")
        if session_id in sessions and record.get("event") == "request_received":
            latest_requests[session_id] = record

    rows: list[dict] = []
    for session_id in sessions:
        request = latest_requests.get(session_id)
        if request is None:
            continue
        correlation_id = request.get("correlation_id")
        linked = [r for r in records if r.get("correlation_id") == correlation_id]
        response = next((r for r in linked if r.get("event") == "response_sent"), None)
        rag = next((r for r in linked if r.get("event") == "rag_retrieval_completed"), None)
        failure = next((r for r in linked if r.get("event") == "request_failed"), None)
        rows.append(
            {
                "session_id": session_id,
                "correlation_id": correlation_id,
                "response": response,
                "rag": rag,
                "failure": failure,
            }
        )

    response_latencies = [
        float(row["response"].get("latency_ms", 0))
        for row in rows
        if row["response"] is not None
    ]
    lines = [
        "Day 13 official challenge evidence",
        f"Challenge ID: {challenge.challenge_id}",
        f"Incident: {challenge.incident}",
        f"Affected feature: {challenge.affected_feature}",
        f"Latency threshold: {challenge.latency_threshold_ms} ms",
        f"Completed requests: {len(response_latencies)}/{len(sessions)}",
        (
            "Response latency P50/P95/P99: "
            f"{percentile(response_latencies, 50):.0f}/"
            f"{percentile(response_latencies, 95):.0f}/"
            f"{percentile(response_latencies, 99):.0f} ms"
        ),
        "",
        "Session | Correlation ID | RAG latency | Response latency | Log evidence",
    ]
    for row in rows:
        response = row["response"]
        rag = row["rag"]
        failure = row["failure"]
        rag_latency = f"{rag.get('latency_ms')} ms" if rag else "missing"
        response_latency = f"{response.get('latency_ms')} ms" if response else "failed"
        evidence = (
            f"data/logs.jsonl:{rag['_line_number']}"
            if rag
            else f"error={failure.get('error_type')}" if failure else "missing"
        )
        lines.append(
            f"{row['session_id']} | {row['correlation_id']} | {rag_latency} | "
            f"{response_latency} | {evidence}"
        )

    slow_rag_rows = [
        row
        for row in rows
        if row["rag"] is not None
        and float(row["rag"].get("latency_ms", 0)) > challenge.latency_threshold_ms
    ]
    lines.extend(
        [
            "",
            (
                "Metric symptom: response latency P95 exceeded the official threshold."
                if percentile(response_latencies, 95) > challenge.latency_threshold_ms
                else "Metric symptom: response latency P95 did not exceed the official threshold."
            ),
            (
                f"Log proof: {len(slow_rag_rows)}/{len(rows)} linked requests recorded "
                f"rag_retrieval_completed above {challenge.latency_threshold_ms} ms."
            ),
            "Trace lookup: filter Langfuse by the session ID or correlation ID in the table above.",
            "Root cause: the retrieval span is slow; LLM generation is downstream of the delayed RAG call.",
            "Fix action: restore/replace the slow retrieval dependency and enforce a retrieval timeout with fallback.",
            "Preventive measure: alert on retrieval latency, cache stable documents, and test dependency latency budgets.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Summarize the latest official challenge run")
    parser.add_argument("--logs", type=Path, default=REPO_ROOT / "data" / "logs.jsonl")
    parser.add_argument(
        "--challenge",
        type=Path,
        default=REPO_ROOT / "config" / "challenge.json",
    )
    args = parser.parse_args()
    print(summarize(args.logs, args.challenge), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
