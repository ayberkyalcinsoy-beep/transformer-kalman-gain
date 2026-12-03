"""Where a result came from: the git commit of the code that produced it."""

import subprocess
from pathlib import Path
from typing import Any


def git_state(repo_root: str | Path) -> dict[str, Any]:
    """The current commit and whether the code has uncommitted changes.

    Two kinds of files do not count, so that the outputs of a run do not mark the next
    runs as dirty: untracked files, as in `git describe --dirty`, and the tracked files
    under results/ (every run adds a line to results/LOG.md). Both values are None when
    git is not available.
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
    status = git(
        "status", "--porcelain", "--untracked-files=no", "--", ":(top)", ":(top,exclude)results"
    )
    return {"commit": commit, "dirty": None if status is None else bool(status)}
