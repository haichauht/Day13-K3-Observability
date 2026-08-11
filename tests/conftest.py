from __future__ import annotations

import os


# Public tests must stay deterministic and must never export telemetry with a
# developer's real Langfuse credentials inherited from the machine environment.
os.environ.pop("LANGFUSE_PUBLIC_KEY", None)
os.environ.pop("LANGFUSE_SECRET_KEY", None)
os.environ["LANGFUSE_TRACING_ENABLED"] = "False"
