"""Diff size enforcement and staged-change analysis."""

from dataclasses import dataclass
from typing import Tuple

from commitwise.core.git import GitClient
from commitwise.errors import DiffTooLargeError


@dataclass(frozen=True)
class DiffAnalysis:
    """Validated staged diff ready to be sent to an AI provider."""

    files: Tuple[str, ...]
    diff: str
    size_bytes: int


class DiffAnalyzer:
    """Collect staged changes and enforce the configured hard size limit."""

    def __init__(self, git_client: GitClient, max_diff_size: int) -> None:
        if isinstance(max_diff_size, bool) or not isinstance(max_diff_size, int) or max_diff_size <= 0:
            raise ValueError("max_diff_size must be a positive integer.")
        self.git_client = git_client
        self.max_diff_size = max_diff_size

    def analyze(self) -> DiffAnalysis:
        staged = self.git_client.get_staged_changes()
        size_bytes = len(staged.diff.encode("utf-8", errors="surrogateescape"))

        if size_bytes > self.max_diff_size:
            raise DiffTooLargeError(size_bytes, self.max_diff_size)

        return DiffAnalysis(
            files=staged.files,
            diff=staged.diff,
            size_bytes=size_bytes,
        )
