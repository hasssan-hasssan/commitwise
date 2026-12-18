"""Centralized error definitions for CommitWise."""


class CommitWiseError(Exception):
    """Base exception for all domain-level errors."""


class NoStagedChangesError(CommitWiseError):
    """No changes are staged for commit."""


class InvalidUsageError(CommitWiseError):
    """CLI arguments or usage are invalid."""


class UserAbortError(CommitWiseError):
    """The user cancelled an operation."""


class AIError(CommitWiseError):
    """Base exception for AI-related errors."""


class AIProviderNotConfigured(AIError):
    """The selected provider is not configured."""


class AIProviderUnavailable(AIError):
    """The provider cannot be reached or is unavailable."""


class AIProviderTimeout(AIError):
    """The provider did not respond in time."""


class AIProviderConnectionError(AIError):
    """The provider connection failed."""


class AIProviderResponseInvalid(AIError):
    """The provider returned an invalid response."""


class AIProviderAuthError(AIError):
    """The provider rejected credentials."""


class AIProviderRateLimitError(AIError):
    """The provider rate limit was reached."""


class GitError(CommitWiseError):
    """Base exception for read-only Git operations."""


class NotGitRepositoryError(GitError):
    """Current directory is not inside a Git repository."""


class GitCommandError(GitError):
    """An allowed read-only Git command failed."""


class EmptyStagedDiffError(GitError):
    """The index contains no diff to analyze."""


class DiffTooLargeError(CommitWiseError):
    """The staged diff exceeds the configured byte limit."""

    def __init__(self, actual_size: int, maximum_size: int) -> None:
        self.actual_size = actual_size
        self.maximum_size = maximum_size
        super().__init__("Staged diff is {} bytes; the configured limit is {} bytes.".format(actual_size, maximum_size))


class SecretScanError(CommitWiseError):
    """Staged-diff secret scanning could not complete safely."""


class SecretsDetectedError(CommitWiseError):
    """Likely credentials were found in added staged lines."""

    def __init__(self, findings) -> None:
        self.findings = tuple(findings)
        details = "\n".join("  - {}:{} ({})".format(item.file_path, item.line_number, item.category) for item in self.findings)
        super().__init__("Potential secret(s) detected in staged changes. Nothing was sent to the AI provider:\n{}".format(details))
