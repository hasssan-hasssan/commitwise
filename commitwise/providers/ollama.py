"""Streaming integration for the local Ollama chat API."""

import json
from typing import List

import requests

from commitwise.errors import (
    AIError,
    AIProviderConnectionError,
    AIProviderTimeout,
)
from commitwise.prompts.commit_message import SYSTEM_PROMPT, build_user_prompt
from commitwise.providers.base import AIProvider


class OllamaProvider(AIProvider):
    """Generate suggestions from Ollama while consuming its stream incrementally."""

    def generate(self, diff: str) -> List[str]:
        url = "{}/api/chat".format(self.base_url)
        payload = {
            "model": self.model,
            "stream": True,
            "format": "json",
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(diff)},
            ],
            "options": {"temperature": 0.2},
        }

        response = None
        try:
            response = requests.post(
                url,
                json=payload,
                stream=True,
                timeout=(self.timeout, self.timeout),
            )
            self.check_http_response(response)
            content = []
            completed = False

            for raw_line in response.iter_lines():
                if not raw_line:
                    continue
                try:
                    event = json.loads(
                        raw_line.decode("utf-8") if isinstance(raw_line, bytes) else raw_line
                    )
                except (UnicodeDecodeError, TypeError, ValueError) as exc:
                    raise AIError("Ollama returned an invalid streaming event.") from exc

                if not isinstance(event, dict):
                    raise AIError("Ollama returned an invalid streaming event.")
                if event.get("error"):
                    raise AIError("Ollama error: {}".format(str(event["error"])[:300]))

                message = event.get("message") or {}
                fragment = message.get("content", "")
                if fragment:
                    content.append(fragment)

                if event.get("done") is True:
                    completed = True
                    break

            if not completed:
                raise AIProviderConnectionError(
                    "Ollama's stream ended before generation completed."
                )

            return self.parse_suggestions("".join(content))

        except requests.exceptions.Timeout as exc:
            raise AIProviderTimeout(
                "Timed out while waiting for Ollama to produce the next stream chunk."
            ) from exc
        except requests.exceptions.ConnectionError as exc:
            raise AIProviderConnectionError(
                "The connection to Ollama was interrupted."
            ) from exc
        except requests.exceptions.RequestException as exc:
            raise AIProviderConnectionError(
                "Unable to communicate with Ollama: {}".format(exc)
            ) from exc
        finally:
            if response is not None:
                response.close()
