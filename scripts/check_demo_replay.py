"""Verify the bundled walkthrough in two fresh source-only directories."""
import hashlib
import json
import platform
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
FILES = ("scripts/demo_review.py", "src/serving/api.py", "src/serving/review.py")
EXPECTED = [
    "SYNTHETIC DEMO | 80 ['AMOUNT', 'ACTIVITY'] ['SCORE_LIMIT']",
    "Waiting: 1",
    "Seconds remaining: 1500.0",
    "Disposition: closed",
    "Retry unchanged: True",
    "Replay matches: True",
]


def run_once(sources):
    with TemporaryDirectory() as folder:
        for name, content in sources.items():
            target = Path(folder) / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        result = subprocess.run(
            [sys.executable, "-E", "-B", "-m", "scripts.demo_review"],
            cwd=folder, check=True, stdout=subprocess.PIPE, text=True, timeout=60,
        )
        return result.stdout.splitlines()


def main():
    pins = dict(line.split("==") for line in
                (ROOT / "requirements.txt").read_text(encoding="utf-8-sig").splitlines()
                if "==" in line)
    packages = {name: version(name) for name in ("starlette", "pydantic", "httpx2")}
    for name, installed in packages.items():
        if installed != pins[name]:
            raise RuntimeError(f"{name} requires {pins[name]}, found {installed}")
    sources = {name: (ROOT / name).read_bytes() for name in FILES}
    first, second = run_once(sources), run_once(sources)
    if first != second or first != EXPECTED:
        raise RuntimeError("Replay differed between runs or from the approved fixture")
    print(json.dumps({
        "scope": "synthetic payment walkthrough", "runs": 2,
        "python": platform.python_version(), "packages": packages,
        "sha256": {name: hashlib.sha256(data).hexdigest()
                   for name, data in sources.items()},
        "observations": first,
    }, indent=2))


if __name__ == "__main__":
    main()
