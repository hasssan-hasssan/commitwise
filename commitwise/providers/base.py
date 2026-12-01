"""Shared interface and response handling for AI providers."""

import json
from abc import ABC, abstractmethod
from typing import List

import requests

from commitwise.core.validation import validate_suggestions
from commitwise.errors import (
    AIError,
    AIProviderAuthError,
    AIProviderRateLimitError,
    AIProviderResponseInvalid,
    AIProviderUnavailable,
)


class AIProvider(ABC):
    """Common contract implemented by local and online providers."""

    def __init__(self, base_url: str, model: str, timeout: int) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    @abstractmethod
    def generate(self, diff: str) -> List[str]:
        """Generate exactly three validated suggestions from a staged diff."""

    @staticmethod
    def check_http_response(response: requests.Response) -> None:
        """Translate HTTP status codes into actionable provider errors."""
        status = response.status_code
        if status in (401, 403):
            raise AIProviderAuthError("The AI provider rejected the configured credentials.")
        if status == 429:
            raise AIProviderRateLimitError("The AI provider rate limit was reached.")
        if status >= 500:
            raise AIProviderUnavailable(
                "The AI provider returned a server error (HTTP {}).".format(status)
            )
        if status >= 400:
            detail = ""
            try:
                payload = response.json()
                detail = payload.get("error", "") if isinstance(payload, dict) else ""
            except (ValueError, AttributeError):
                pass
            message = "AI provider request failed (HTTP {}).".format(status)
            if detail:
                message += " {}".format(str(detail)[:300])
            raise AIError(message)

    @staticmethod
    def parse_suggestions(content: str) -> List[str]:
        """Parse and validate the provider's strict JSON response."""
        try:
            payload = json.loads(content)
        except (TypeError, ValueError) as exc:
            raise AIProviderResponseInvalid(
                "The AI response was not valid JSON."
            ) from exc

        if not isinstance(payload, dict) or set(payload) != {"suggestions"}:
            raise AIProviderResponseInvalid(
                'The AI response must contain only the "suggestions" field.'
            )

        try:
            return validate_suggestions(payload["suggestions"])
        except ValueError as exc:
            raise AIProviderResponseInvalid(str(exc)) from exc
