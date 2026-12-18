"""Diff size enforcement and staged-change preview analysis."""

from dataclasses import dataclass
from typing import Tuple

from commitwise.core.git import GitClient
from commitwise.errors import DiffTooLargeError


@dataclass(frozen=True)
class DiffAnalysis:
    """Validated snapshot and safe summary of staged changes."""

    files: Tuple[str, ...]
    diff: str
    size_bytes: int
    additions: int
    deletions: int
    binary: bool


class DiffAnalyzer:
    """Collect staged changes, summarize them, and enforce the byte limit."""

    def __init__(self, git_client: GitClient, max_diff_size: int) -> None:
        if isinstance(max_diff_size, bool) or not isinstance(max_diff_size, int) or max_diff_size <= 0:
            raise ValueError("max_diff_size must be a positive integer.")
        self.git_client = git_client
        self.max_diff_size = max_diff_size

    @staticmethod
    def _summarize(diff: str):
        additions = 0
        deletions = 0
        binary = False
        for line in diff.splitlines():
            if line.startswith("Binary files ") or line == "GIT binary patch":
                binary = True
            elif line.startswith("+++ ") or line.startswith("--- "):
                continue
            elif line.startswith("+"):
                additions += 1
            elif line.startswith("-"):
                deletions += 1
        return additions, deletions, binary

    def analyze(self) -> DiffAnalysis:
        staged = self.git_client.get_staged_changes()
        size_bytes = len(staged.diff.encode("utf-8", errors="surrogateescape"))
        additions, deletions, binary = self._summarize(staged.diff)
        if size_bytes > self.max_diff_size:
            raise DiffTooLargeError(size_bytes, self.max_diff_size)
        return DiffAnalysis(
            files=staged.files, diff=staged.diff, size_bytes=size_bytes,
            additions=additions, deletions=deletions, binary=binary,
        )
