"""
Centralized error definitions for CommitWise.

All domain-level errors should live here.
CLI layer is responsible for translating these errors
into user-friendly message
"""


class CommitWiseError(Exception):
    """Base exception for all CommitWise erros."""

    pass


class NoStagedChangesError(CommitWiseError):
    """Raised when no changes are staged for commit."""

    pass


class InvalidUsageError(CommitWiseError):
    """Raised when CLI arguments or usage is invalid"""

    pass


class UserAbortError(CommitWiseError):
    """Raised when user aborts an action (e.g. commit confirmation)"""

    pass


class AIError(CommitWiseError):
    """Base exception for all AI-related error"""

    pass


class AIProviderNotConfigured(AIError):
    """
    No AI provider is configured.

    Example:
    - No OPENAI_API_KEY
    - Ollama not installed
    """

    pass


class AIProviderUnavailable(AIError):
    """
    Provider exists but not reachable.

    Example:
    - Ollama installed but service not running
    - OpenAI endpoint unreachable
    """

    pass


class AIProviderTimeout(AIError):
    """
    Provider did not respond in time.

    Common causes:
    - Large diff
    - Slow local inference
    - Network latency
    """

    pass


class AIProviderConnectionError(AIError):
    """
    Connection failed during request.

    Example:
    - Connection reset
    - DNS failure
    """

    pass


class AIProviderResponseInvalid(AIError):
    """
    AI responded but output is invalid or empty.
    """

    pass


class AIProviderAuthError(AIError):
    """Invalid or missing AIProvider API key"""

    pass


class AIProviderRateLimitError(AIError):
    """AIProvider rate limit exceeded"""

    pass


class GitError(CommitWiseError):
    """Base exception for read-only Git operations."""


class NotGitRepositoryError(GitError):
    """Raised when the current directory is not inside a Git repository."""


class GitCommandError(GitError):
    """Raised when an allowed read-only Git command fails."""


class EmptyStagedDiffError(GitError):
    """Raised when the index contains no diff to analyze."""


class DiffTooLargeError(CommitWiseError):
    """Raised when the staged diff exceeds the configured byte limit."""

    def __init__(self, actual_size: int, maximum_size: int) -> None:
        self.actual_size = actual_size
        self.maximum_size = maximum_size
        super().__init__(
            "Staged diff is {} bytes; the configured limit is {} bytes.".format(
                actual_size, maximum_size
            )
        )


class SecretScanError(CommitWiseError):
    """Raised when staged-diff secret scanning cannot complete safely."""


class SecretsDetectedError(CommitWiseError):
    """Raised when likely credentials are found in added staged lines."""

    def __init__(self, findings) -> None:
        self.findings = tuple(findings)
        details = "\\n".join(
            "  - {}:{} ({})".format(item.file_path, item.line_number, item.category)
            for item in self.findings
        )
        super().__init__(
            "Potential secret(s) detected in staged changes. "
            "Nothing was sent to the AI provider:\\n{}".format(details)
        )
