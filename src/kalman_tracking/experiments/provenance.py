"""Where a result came from: the git commit of the code that produced it."""

import subprocess
from pathlib import Path
from typing import Any


def git_state(repo_root: str | Path) -> dict[str, Any]:
    """The current commit and whether tracked files have uncommitted changes.

    Untracked files are ignored, as in `git describe --dirty`, so the outputs a script
    writes next to tracked files do not mark its own later runs as dirty. Both values are
    None when git is not available.
    """

    def git(*args: str) -> str | None:
        try:
            result = subprocess.run(
                ["git", *args], cwd=repo_root, capture_output=True, text=True, check=True
            )
        except (OSError, subprocess.CalledProcessError):
            return None
        return result.stdout.strip()

    commit = git("rev-parse", "HEAD")
    status = git("status", "--porcelain", "--untracked-files=no")
    return {"commit": commit, "dirty": None if status is None else bool(status)}
