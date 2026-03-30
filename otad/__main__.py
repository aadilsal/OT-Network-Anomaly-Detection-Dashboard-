from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def main() -> None:
    """
    Convenience entrypoint for local/internal usage:

        python -m otad

    This starts Streamlit using the repository's `app.py`.
    """
    repo_root = Path(__file__).resolve().parent.parent
    app_path = repo_root / "app.py"
    if not app_path.exists():
        raise FileNotFoundError(f"Expected Streamlit app at: {app_path}")

    cmd = [sys.executable, "-m", "streamlit", "run", str(app_path)]
    env = os.environ.copy()
    raise SystemExit(subprocess.call(cmd, cwd=str(repo_root), env=env))


if __name__ == "__main__":
    main()

