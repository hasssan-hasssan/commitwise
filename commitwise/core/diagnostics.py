"""Read-only environment and provider diagnostics for the doctor command."""

import shutil
import subprocess
import sys
from dataclasses import dataclass
from typing import List

import requests

from commitwise.config.manager import ConfigError, ConfigManager
from commitwise.core.git import GitClient
from commitwise.errors import NotGitRepositoryError


@dataclass(frozen=True)
class DiagnosticResult:
    status: str
    name: str
    detail: str


class DiagnosticRunner:
    """Run bounded, read-only checks without creating or changing configuration."""

    def __init__(self, config_manager: ConfigManager, git_client=None) -> None:
        self.config_manager = config_manager
        self.git_client = git_client or GitClient()

    def run(self) -> List[DiagnosticResult]:
        results = [self._python_check(), self._git_check(), self._repository_check()]
        try:
            config = self.config_manager.load(create=False)
        except ConfigError as exc:
            results.append(DiagnosticResult("FAIL", "Global config", str(exc)))
            return results

        if self.config_manager.config_path.exists():
            results.append(DiagnosticResult("PASS", "Global config", "Configuration is readable and valid: {}".format(self.config_manager.config_path)))
        else:
            results.append(DiagnosticResult("WARN", "Global config", "No config file exists yet; built-in defaults are available. The doctor command did not create one."))
        results.extend(self._ollama_checks(config["local"]))
        results.extend(self._openrouter_checks(config["online"]))
        return results

    @staticmethod
    def _python_check() -> DiagnosticResult:
        version = "{}.{}.{}".format(*sys.version_info[:3])
        if sys.version_info >= (3, 15):
            return DiagnosticResult("PASS", "Python", "Python {} is supported.".format(version))
        return DiagnosticResult("FAIL", "Python", "Python {} found; Python 3.15 or newer is required.".format(version))

    @staticmethod
    def _git_check() -> DiagnosticResult:
        executable = shutil.which("git")
        if not executable:
            return DiagnosticResult("FAIL", "Git", "Git was not found on PATH.")
        try:
            result = subprocess.run([executable, "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return DiagnosticResult("FAIL", "Git", "Git could not be executed.")
        if result.returncode:
            return DiagnosticResult("FAIL", "Git", "Git version check failed.")
        return DiagnosticResult("PASS", "Git", result.stdout.strip())

    def _repository_check(self) -> DiagnosticResult:
        try:
            root = self.git_client.repository_root()
        except NotGitRepositoryError:
            return DiagnosticResult("WARN", "Git repository", "Current directory is not inside a Git repository.")
        except Exception as exc:
            return DiagnosticResult("FAIL", "Git repository", "Unable to inspect repository: {}".format(exc))
        return DiagnosticResult("PASS", "Git repository", "Repository detected: {}".format(root))

    @staticmethod
    def _ollama_checks(settings):
        base_url = settings["base_url"].rstrip("/")
        model = settings["model"]
        try:
            response = requests.get(base_url + "/api/tags", timeout=(3, 5))
            try:
                if response.status_code != 200:
                    return [DiagnosticResult("WARN", "Ollama", "Ollama returned HTTP {}.".format(response.status_code))]
                payload = response.json()
            finally:
                response.close()
        except requests.exceptions.RequestException:
            return [DiagnosticResult("WARN", "Ollama", "Ollama is unreachable at {}.".format(base_url))]
        except (ValueError, AttributeError):
            return [DiagnosticResult("WARN", "Ollama", "Ollama returned an unreadable model list.")]
        models = payload.get("models", []) if isinstance(payload, dict) else []
        names = [item.get("name") for item in models if isinstance(item, dict)]
        if model in names:
            return [DiagnosticResult("PASS", "Ollama", "Service is reachable and model '{}' is available.".format(model))]
        return [DiagnosticResult("WARN", "Ollama", "Service is reachable, but model '{}' was not found. Run: ollama pull {}".format(model, model))]

    @staticmethod
    def _openrouter_checks(settings):
        base_url = settings["base_url"].rstrip("/")
        if not settings.get("api_key") or not settings.get("model"):
            missing = []
            if not settings.get("api_key"):
                missing.append("online.api_key")
            if not settings.get("model"):
                missing.append("online.model")
            return [DiagnosticResult("WARN", "OpenRouter", "Not configured: {}.".format(", ".join(missing)))]
        try:
            response = requests.get(base_url + "/key", headers={"Authorization": "Bearer {}".format(settings["api_key"])}, timeout=(3, 5))
            try:
                if response.status_code in (401, 403):
                    return [DiagnosticResult("FAIL", "OpenRouter", "Configured API credentials were rejected.")]
                if response.status_code != 200:
                    return [DiagnosticResult("WARN", "OpenRouter", "Endpoint returned HTTP {}.".format(response.status_code))]
            finally:
                response.close()
        except requests.exceptions.RequestException:
            return [DiagnosticResult("WARN", "OpenRouter", "Unable to reach {}.".format(base_url))]
        return [DiagnosticResult("PASS", "OpenRouter", "Endpoint is reachable and credentials were accepted; configured model: {} (model availability is not checked).".format(settings["model"]))]
