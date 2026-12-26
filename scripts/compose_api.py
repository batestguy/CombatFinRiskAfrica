"""Use only role files explicitly mounted into this demo container."""
from pathlib import Path

from src.serving.api import create_app


def application():
    credentials = {}
    for role in ("ingress", "r1", "r2", "lead"):
        path = Path("/run/secrets") / ("demo_" + role)
        if path.exists():
            value = path.read_text(encoding="utf-8").strip()
            if not value or value in credentials.values():
                raise ValueError("Provide distinct, nonempty demo role credentials")
            credentials[role] = value
    return create_app(credentials=credentials)
