"""AI provider adapters for CommitWise."""

from commitwise.providers.factory import create_provider
from commitwise.providers.ollama import OllamaProvider
from commitwise.providers.openrouter import OpenRouterProvider

__all__ = ["create_provider", "OllamaProvider", "OpenRouterProvider"]
