"""Construct the explicitly selected AI provider from global settings."""

from typing import Any, Dict

from commitwise.errors import AIProviderNotConfigured
from commitwise.providers.base import AIProvider
from commitwise.providers.ollama import OllamaProvider
from commitwise.providers.openrouter import OpenRouterProvider


def create_provider(mode: str, config: Dict[str, Any]) -> AIProvider:
    """Create only the requested provider; never fall back to another provider."""
    if mode == "local":
        settings = config["local"]
        return OllamaProvider(
            base_url=settings["base_url"],
            model=settings["model"],
            timeout=settings["timeout"],
        )

    if mode == "online":
        settings = config["online"]
        if not settings.get("api_key"):
            raise AIProviderNotConfigured(
                "OpenRouter API key is missing. Configure online.api_key first."
            )
        if not settings.get("model"):
            raise AIProviderNotConfigured(
                "OpenRouter model is missing. Configure online.model first."
            )
        return OpenRouterProvider(
            base_url=settings["base_url"],
            model=settings["model"],
            api_key=settings["api_key"],
            timeout=settings["timeout"],
        )

    raise ValueError("Provider mode must be either 'local' or 'online'.")
