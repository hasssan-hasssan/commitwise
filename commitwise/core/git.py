"""Read-only Git access for CommitWise."""

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

from commitwise.errors import (
    EmptyStagedDiffError,
    GitCommandError,
    NoStagedChangesError,
    NotGitRepositoryError,
)


@dataclass(frozen=True)
class StagedChanges:
    """Snapshot of the currently staged paths and patch."""

    files: Tuple[str, ...]
    diff: str


class GitClient:
    """Read staged Git data without modifying the repository or index."""

    def __init__(self, cwd: Optional[Path] = None) -> None:
        self.cwd = Path(cwd) if cwd is not None else None

    def _run_read_only(self, *args: str) -> str:
        """Run one explicitly allowed read-only Git command."""
        allowed_commands = {
            ("rev-parse", "--show-toplevel"),
            ("diff", "--cached", "--name-only", "-z"),
            ("diff", "--cached", "--no-ext-diff", "--no-textconv", "--no-color", "--unified=3"),
        }
        if tuple(args) not in allowed_commands:
            raise ValueError("Git command is not in the read-only allowlist.")

        try:
            result = subprocess.run(
                ["git", *args],
                cwd=str(self.cwd) if self.cwd else None,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                encoding="utf-8",
                errors="surrogateescape",
                check=False,
            )
        except FileNotFoundError as exc:
            raise GitCommandError(
                "Git executable was not found. Install Git and ensure it is on PATH."
            ) from exc
        except OSError as exc:
            raise GitCommandError("Unable to execute Git: {}".format(exc)) from exc

        if result.returncode != 0:
            message = result.stderr.strip() or "Git command failed."
            if args == ("rev-parse", "--show-toplevel"):
                raise NotGitRepositoryError(
                    "The current directory is not inside a Git repository."
                )
            raise GitCommandError(message)

        return result.stdout

    def repository_root(self) -> Path:
        """Return the root directory of the current Git repository."""
        root = self._run_read_only("rev-parse", "--show-toplevel").strip()
        return Path(root)

    def get_staged_changes(self) -> StagedChanges:
        """Return staged paths and patch; never include unstaged changes."""
        self.repository_root()
        raw_paths = self._run_read_only(
            "diff", "--cached", "--name-only", "-z"
        )
        files = tuple(path for path in raw_paths.split("\0") if path)
        if not files:
            raise NoStagedChangesError(
                "No staged files found. Run git add <files> first."
            )

        diff = self._run_read_only(
            "diff", "--cached", "--no-ext-diff", "--no-textconv", "--no-color", "--unified=3"
        )
        if not diff.strip():
            raise EmptyStagedDiffError(
                "Staged files were found, but the staged diff is empty."
            )

        return StagedChanges(files=files, diff=diff)
