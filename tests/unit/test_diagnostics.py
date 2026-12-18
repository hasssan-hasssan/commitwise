import requests

from commitwise.config.manager import ConfigManager
from commitwise.config.schema import default_config
from commitwise.core.diagnostics import DiagnosticRunner


class FakeGit:
    def repository_root(self):
        return "/repo"


class Response:
    def __init__(self, status=200, payload=None):
        self.status_code = status
        self.payload = payload or {}
        self.closed = False
    def json(self):
        return self.payload
    def close(self):
        self.closed = True


def make_manager(tmp_path, config=None):
    path = tmp_path / "config.toml"
    manager = ConfigManager(config_path=path, config_dir=tmp_path)
    if config is not None:
        manager.save(config)
    return manager


def setup_system_checks(monkeypatch):
    monkeypatch.setattr("commitwise.core.diagnostics.shutil.which", lambda name: "/usr/bin/git")
    monkeypatch.setattr("commitwise.core.diagnostics.subprocess.run", lambda *a, **k: type("R", (), {"returncode": 0, "stdout": "git version test"})())
    monkeypatch.setattr("commitwise.core.diagnostics.sys.version_info", (3, 15, 0))


def test_doctor_is_read_only_when_config_does_not_exist(tmp_path, monkeypatch):
    manager = make_manager(tmp_path)
    setup_system_checks(monkeypatch)
    monkeypatch.setattr("commitwise.core.diagnostics.requests.get", lambda *a, **k: Response(200, {"models": [{"name": "llama3.1"}]}))
    results = DiagnosticRunner(manager, FakeGit()).run()
    assert not manager.config_path.exists()
    assert any(item.name == "Global config" and item.status == "WARN" for item in results)


def test_doctor_reports_ollama_model_missing_and_openrouter_unconfigured(tmp_path, monkeypatch):
    manager = make_manager(tmp_path, default_config())
    setup_system_checks(monkeypatch)
    monkeypatch.setattr("commitwise.core.diagnostics.requests.get", lambda *a, **k: Response(200, {"models": []}))
    results = DiagnosticRunner(manager, FakeGit()).run()
    assert any(item.name == "Ollama" and item.status == "WARN" for item in results)
    assert any(item.name == "OpenRouter" and item.status == "WARN" for item in results)


def test_doctor_detects_rejected_openrouter_credentials(tmp_path, monkeypatch):
    config = default_config()
    config["online"]["api_key"] = "configured-key"
    config["online"]["model"] = "vendor/model"
    manager = make_manager(tmp_path, config)
    setup_system_checks(monkeypatch)
    monkeypatch.setattr("commitwise.core.diagnostics.requests.get", lambda *a, **k: Response(401))
    results = DiagnosticRunner(manager, FakeGit()).run()
    online = next(item for item in results if item.name == "OpenRouter")
    assert online.status == "FAIL"
    assert "credentials" in online.detail


def test_doctor_reports_unreachable_ollama_as_warning(tmp_path, monkeypatch):
    manager = make_manager(tmp_path, default_config())
    setup_system_checks(monkeypatch)
    def fail(*args, **kwargs):
        raise requests.exceptions.ConnectionError()
    monkeypatch.setattr("commitwise.core.diagnostics.requests.get", fail)
    results = DiagnosticRunner(manager, FakeGit()).run()
    assert next(item for item in results if item.name == "Ollama").status == "WARN"
