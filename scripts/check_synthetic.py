"""Run fictional policy and service checks with freshly installed dependencies."""
from pathlib import Path
import subprocess
import tempfile
import venv

ROOT = Path(__file__).resolve().parents[1]


def main():
    with tempfile.TemporaryDirectory() as folder:
        environment = venv.EnvBuilder(with_pip=True)
        environment.create(folder)
        python = Path(folder) / "Scripts/python.exe"
        if not python.exists():
            python = Path(folder) / "bin/python"

        def run(*args):
            subprocess.run([str(python), "-E", "-B", "-m", *args], cwd=ROOT, check=True)

        run("pip", "--disable-pip-version-check", "install", "--quiet",
            "--only-binary=:all:", "-r", "requirements.txt")
        run("pip", "check")
        run("pytest", "-q", "-p", "no:cacheprovider", "tests/test_xente_policy.py",
            "tests/test_review_service.py")
        run("scripts.check_demo_replay")


if __name__ == "__main__":
    main()
