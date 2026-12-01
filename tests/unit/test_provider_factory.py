import pytest

from commitwise.errors import AIProviderNotConfigured
from commitwise.providers.factory import create_provider
from commitwise.providers.ollama import OllamaProvider
from commitwise.providers.openrouter import OpenRouterProvider


def sample_config():
    return {
        "local": {
            "base_url": "http://localhost:11434",
            "model": "qwen2.5",
            "timeout": 90,
        },
        "online": {
            "base_url": "https://openrouter.ai/api/v1",
            "model": "test/model",
            "api_key": "secret",
            "timeout": 30,
        },
    }


def test_factory_creates_only_selected_local_provider():
    provider = create_provider("local", sample_config())

    assert isinstance(provider, OllamaProvider)
    assert provider.model == "qwen2.5"


def test_factory_creates_only_selected_online_provider():
    provider = create_provider("online", sample_config())

    assert isinstance(provider, OpenRouterProvider)
    assert provider.model == "test/model"


def test_factory_rejects_missing_online_credentials():
    config = sample_config()
    config["online"]["api_key"] = ""

    with pytest.raises(AIProviderNotConfigured):
        create_provider("online", config)


def test_factory_does_not_accept_implicit_provider_fallback():
    with pytest.raises(ValueError):
        create_provider("auto", sample_config())
