"""Provider orchestration and bounded retry policy."""
import time
from typing import Callable, List, Optional
from commitwise.errors import AIProviderConnectionError, AIProviderRateLimitError, AIProviderTimeout, AIProviderUnavailable
from commitwise.providers.base import AIProvider

TRANSIENT_ERRORS = (AIProviderConnectionError, AIProviderRateLimitError, AIProviderTimeout, AIProviderUnavailable)

class CommitMessageGenerator:
    """Call one explicitly selected provider and retry transient failures."""
    def __init__(self, provider: AIProvider, max_attempts: int = 3, sleep: Optional[Callable[[float], None]] = None) -> None:
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least one.")
        self.provider = provider
        self.max_attempts = max_attempts
        self.sleep = sleep or time.sleep

    def generate(self, diff: str, profile_instruction: str = None) -> List[str]:
        """Return validated suggestions, retrying only transient provider errors."""
        for attempt in range(1, self.max_attempts + 1):
            try:
                return self.provider.generate(diff, profile_instruction=profile_instruction)
            except TypeError as exc:
                # Preserve compatibility with simple third-party/test provider implementations.
                if "profile_instruction" not in str(exc):
                    raise
                return self.provider.generate(diff)
            except TRANSIENT_ERRORS:
                if attempt >= self.max_attempts:
                    raise
                self.sleep(float(attempt))
        raise RuntimeError("Generation loop exited unexpectedly.")
