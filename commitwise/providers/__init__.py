"""AI provider adapters for CommitWise."""

from commitwise.providers.ollama import OllamaProvider
from commitwise.providers.openrouter import OpenRouterProvider

__all__ = ["OllamaProvider", "OpenRouterProvider"]
