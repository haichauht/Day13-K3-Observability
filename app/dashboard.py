from __future__ import annotations

import html
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable


def _parse_timestamp(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _percentile(values: Iterable[float], percentile: int) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    position = (len(ordered) - 1) * percentile / 100
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def _load_records(path: Path, *, now: datetime, minutes: int) -> list[dict]:
    if not path.exists():
        return []
    start = now - timedelta(minutes=minutes)
    records: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        timestamp = _parse_timestamp(record.get("ts"))
        if timestamp is not None and start <= timestamp <= now:
            record["_timestamp"] = timestamp
            records.append(record)
    return records


def _per_minute(records: list[dict], event: str, field: str | None = None) -> list[tuple[str, float]]:
    buckets: dict[str, float] = defaultdict(float)
    for record in records:
        if record.get("event") != event:
            continue
        minute = record["_timestamp"].strftime("%H:%M")
        buckets[minute] += float(record.get(field, 0) or 0) if field else 1
    return sorted(buckets.items())


def _sparkline(points: list[tuple[str, float]], *, color: str = "#6ea8fe") -> str:
    if not points:
        return '<div class="empty">No data in this window</div>'
    width, height = 420, 82
    peak = max(value for _, value in points) or 1
    bar_width = max(5, width / max(len(points), 1) - 4)
    bars = []
    for index, (label, value) in enumerate(points):
        bar_height = max(2, value / peak * 62)
        x = index * (width / len(points)) + 2
        y = 66 - bar_height
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width:.1f}" '
            f'height="{bar_height:.1f}" rx="2"><title>{html.escape(label)}: {value:.4g}</title></rect>'
        )
    return f'<svg class="spark" viewBox="0 0 {width} {height}" style="color:{color}">{"".join(bars)}</svg>'


def _status(ok: bool) -> str:
    return '<span class="status ok">Within SLO</span>' if ok else '<span class="status bad">SLO breached</span>'


def _card(title: str, unit: str, metric: str, threshold: str, chart: str, status: str) -> str:
    return f"""
    <section class="card">
      <div class="card-head"><h2>{html.escape(title)}</h2><span class="unit">{html.escape(unit)}</span></div>
      <div class="metric">{metric}</div>
      <div class="threshold">Threshold: {html.escape(threshold)} {status}</div>
      {chart}
    </section>
    """


def render_dashboard(
    log_path: Path,
    *,
    now: datetime | None = None,
    minutes: int = 60,
) -> str:
    now = now or datetime.now(timezone.utc)
    records = _load_records(log_path, now=now, minutes=minutes)
    requests = [r for r in records if r.get("event") == "request_received"]
    responses = [r for r in records if r.get("event") == "response_sent"]
    failures = [r for r in records if r.get("event") == "request_failed"]

    latencies = [float(r.get("latency_ms", 0) or 0) for r in responses]
    p50, p95, p99 = (_percentile(latencies, p) for p in (50, 95, 99))
    traffic = _per_minute(records, "request_received")
    peak_rpm = max((value for _, value in traffic), default=0)
    error_rate = len(failures) / len(requests) * 100 if requests else 0.0
    error_types = Counter(str(r.get("error_type") or "unknown") for r in failures)
    error_breakdown = ", ".join(f"{name}: {count}" for name, count in error_types.items()) or "none"
    total_cost = sum(float(r.get("cost_usd", 0) or 0) for r in responses)
    tokens_in = sum(int(r.get("tokens_in", 0) or 0) for r in responses)
    tokens_out = sum(int(r.get("tokens_out", 0) or 0) for r in responses)
    quality_values = [float(r.get("quality_score", 0) or 0) for r in responses]
    quality_avg = sum(quality_values) / len(quality_values) if quality_values else 0.0

    cards = [
        _card(
            "Latency P50 / P95 / P99",
            "ms",
            f"{p50:,.0f} / {p95:,.0f} / {p99:,.0f}",
            "P95 ≤ 3000 ms",
            _sparkline(_per_minute(records, "response_sent", "latency_ms")),
            _status(bool(latencies) and p95 <= 3000),
        ),
        _card(
            "Request traffic",
            "requests/min",
            f"{len(requests)} requests · peak {peak_rpm:.0f}/min",
            "≥ 1 request/min",
            _sparkline(traffic, color="#7ee787"),
            _status(peak_rpm >= 1),
        ),
        _card(
            "Error rate and breakdown",
            "%",
            f"{error_rate:.2f}% · {html.escape(error_breakdown)}",
            "≤ 2%",
            _sparkline(_per_minute(records, "request_failed"), color="#ff7b72"),
            _status(bool(requests) and error_rate <= 2),
        ),
        _card(
            "Cost over time",
            "USD",
            f"${total_cost:.6f}",
            "≤ $2.50 / window",
            _sparkline(_per_minute(records, "response_sent", "cost_usd"), color="#d2a8ff"),
            _status(bool(responses) and total_cost <= 2.5),
        ),
        _card(
            "Input and output tokens",
            "tokens",
            f"{tokens_in:,} in · {tokens_out:,} out",
            "≤ 50,000 total tokens",
            _sparkline(
                [("input", float(tokens_in)), ("output", float(tokens_out))],
                color="#ffa657",
            ),
            _status(bool(responses) and tokens_in + tokens_out <= 50_000),
        ),
        _card(
            "Quality proxy",
            "score 0–1",
            f"{quality_avg:.3f}",
            "average ≥ 0.75",
            _sparkline(_per_minute(records, "response_sent", "quality_score"), color="#79c0ff"),
            _status(bool(quality_values) and quality_avg >= 0.75),
        ),
    ]

    start = now - timedelta(minutes=minutes)
    generated = now.strftime("%Y-%m-%d %H:%M:%S UTC")
    window = f"{start.strftime('%H:%M')}–{now.strftime('%H:%M')} UTC"
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta http-equiv="refresh" content="30">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Day 13 AI Observability</title>
  <style>
    :root {{ color-scheme: dark; font-family: Inter, ui-sans-serif, system-ui, sans-serif; }}
    body {{ margin: 0; background: #0d1117; color: #e6edf3; }}
    main {{ max-width: 1480px; margin: auto; padding: 26px; }}
    header {{ display:flex; justify-content:space-between; gap:24px; align-items:end; margin-bottom:22px; }}
    h1 {{ margin:0 0 6px; font-size:28px; }} h2 {{ margin:0; font-size:17px; }}
    .meta,.threshold,.unit,.empty {{ color:#8b949e; font-size:13px; }}
    .grid {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:16px; }}
    .card {{ background:#161b22; border:1px solid #30363d; border-radius:12px; padding:18px; min-height:220px; }}
    .card-head {{ display:flex; justify-content:space-between; gap:12px; }}
    .unit {{ border:1px solid #30363d; border-radius:20px; padding:3px 9px; }}
    .metric {{ font-size:25px; font-weight:700; margin:20px 0 8px; min-height:34px; }}
    .threshold {{ display:flex; align-items:center; gap:8px; min-height:24px; }}
    .status {{ border-radius:20px; padding:3px 8px; font-size:11px; font-weight:700; }}
    .ok {{ color:#3fb950; background:#17351f; }} .bad {{ color:#ff7b72; background:#421e20; }}
    .spark {{ width:100%; height:82px; margin-top:12px; }} .spark rect {{ fill:currentColor; opacity:.85; }}
    footer {{ color:#8b949e; font-size:12px; margin-top:18px; }}
    @media (max-width:1000px) {{ .grid {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} }}
  </style>
</head>
<body><main>
  <header><div><h1>Day 13 AI Observability</h1><div class="meta">Last {minutes} minutes · {window} · refresh 30 seconds</div></div><div class="meta">Generated {generated}<br>Source: {html.escape(str(log_path))}</div></header>
  <div class="grid">{"".join(cards)}</div>
  <footer>{len(records)} log records in window · Dashboard contract: latency, traffic, errors, cost, tokens, quality.</footer>
</main></body></html>"""
