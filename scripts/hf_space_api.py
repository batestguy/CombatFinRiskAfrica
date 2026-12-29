"""Free-tier hosted entrypoint for the isolated per-visitor fictional sandbox."""

from pathlib import Path
from tempfile import mkdtemp

from src.serving.sandbox import create_sandbox_app

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "prototypes" / "editorial.html"


def _load_html() -> str:
    return PAGE.read_text(encoding="utf-8")


app = create_sandbox_app(
    html_provider=_load_html,
    root_dir=Path(mkdtemp(prefix="combatfinrisk-sandbox-")),
    max_sessions=64,
    ttl_seconds=1800,
)
