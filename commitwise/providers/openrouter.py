"""Non-streaming integration for the OpenRouter chat completions API."""

from typing import List

import requests

from commitwise.errors import (
    AIProviderConnectionError,
    AIProviderNotConfigured,
    AIProviderTimeout,
    AIProviderUnavailable,
)
from commitwise.prompts.commit_message import SYSTEM_PROMPT, build_user_prompt
from commitwise.providers.base import AIProvider


class OpenRouterProvider(AIProvider):
    """Generate suggestions through OpenRouter's OpenAI-compatible endpoint."""

    def __init__(
        self, base_url: str, model: str, api_key: str, timeout: int
    ) -> None:
        super().__init__(base_url, model, timeout)
        self.api_key = api_key

    def generate(self, diff: str) -> List[str]:
        if not self.api_key:
            raise AIProviderNotConfigured(
                "OpenRouter API key is missing. Configure online.api_key first."
            )
        if not self.model:
            raise AIProviderNotConfigured(
                "OpenRouter model is missing. Configure online.model first."
            )

        url = "{}/chat/completions".format(self.base_url)
        payload = {
            "model": self.model,
            "temperature": 0.2,
            "stream": False,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(diff)},
            ],
        }

        try:
            response = requests.post(
                url,
                json=payload,
                headers={"Authorization": "Bearer {}".format(self.api_key)},
                timeout=(self.timeout, self.timeout),
            )
            try:
                self.check_http_response(response)
                body = response.json()
            finally:
                response.close()
        except requests.exceptions.Timeout as exc:
            raise AIProviderTimeout("OpenRouter request timed out.") from exc
        except requests.exceptions.ConnectionError as exc:
            raise AIProviderConnectionError(
                "The connection to OpenRouter failed."
            ) from exc
        except requests.exceptions.RequestException as exc:
            raise AIProviderUnavailable(
                "Unable to communicate with OpenRouter: {}".format(exc)
            ) from exc
        except ValueError as exc:
            from commitwise.errors import AIProviderResponseInvalid
            raise AIProviderResponseInvalid(
                "OpenRouter returned an invalid JSON response."
            ) from exc

        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            from commitwise.errors import AIProviderResponseInvalid
            raise AIProviderResponseInvalid(
                "OpenRouter response did not contain a message."
            ) from exc

        return self.parse_suggestions(content)
