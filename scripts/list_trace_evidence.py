from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.cli import configure_utf8_stdio


def format_trace(trace: Any) -> str:
    metadata = trace.metadata if isinstance(trace.metadata, dict) else {}
    values = [
        trace.timestamp.isoformat(),
        trace.id,
        str(trace.session_id or "-"),
        str(metadata.get("correlation_id") or "-"),
        str(metadata.get("prompt_name") or "-"),
        str(metadata.get("prompt_label") or "-"),
        str(metadata.get("prompt_version") or "-"),
        str(metadata.get("prompt_source") or "-"),
    ]
    return " | ".join(values)


def main() -> int:
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="List recent Langfuse traces as grading evidence")
    parser.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()

    from dotenv import load_dotenv
    from langfuse import get_client

    load_dotenv(REPO_ROOT / ".env")
    traces = get_client().api.trace.list(
        limit=args.limit,
        order_by="timestamp.desc",
        tags="lab",
        fields="core,io",
    )
    print(f"Langfuse traces returned: {len(traces.data)}")
    print("Timestamp | Trace ID | Session ID | Correlation ID | Prompt | Label | Version | Source")
    for trace in traces.data:
        print(format_trace(trace))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
