import pyperclip
import pytest

from commitwise import cli


def test_parser_accepts_only_one_provider():
    args = cli.build_parser().parse_args(["--ai-local"])
    assert args.ai_local is True
    assert args.ai_online is False


def test_parser_accepts_doctor_command():
    assert cli.build_parser().parse_args(["doctor"]).command == "doctor"


def test_no_staged_files_message_uses_selected_provider(capsys):
    cli._show_no_staged_files("online")
    output = capsys.readouterr().err
    assert "No staged files found!" in output
    assert "git add <files>" in output
    assert "commitwise --ai-online" in output


def test_config_show_masks_api_key(capsys):
    class Manager:
        def get_masked_config(self):
            return {"online": {"api_key": "********"}}
    args = type("Args", (), {"config_command": "show"})()
    assert cli._run_config(args, Manager()) == 0
    output = capsys.readouterr().out
    assert "********" in output
    assert "secret" not in output


def test_generation_displays_preview_and_copies_selection(monkeypatch, capsys):
    class Manager:
        def load(self):
            return {"general": {"max_diff_size": 50000}}
    class Analysis:
        files, size_bytes, additions, deletions, binary, diff = ("a.py",), 12, 2, 1, False, "diff"
    class FakeAnalyzer:
        def __init__(self, *args, **kwargs): pass
        def analyze(self): return Analysis()
    class FakeGenerator:
        def __init__(self, provider): pass
        def generate(self, diff):
            return ["feat(core): add feature", "fix(core): correct behavior", "test(core): cover feature"]
    copied = []
    answers = iter(["y", "2"])
    monkeypatch.setattr(cli, "DiffAnalyzer", FakeAnalyzer)
    monkeypatch.setattr(cli, "create_provider", lambda mode, config: object())
    monkeypatch.setattr(cli, "CommitMessageGenerator", FakeGenerator)
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    monkeypatch.setattr(pyperclip, "copy", copied.append)
    assert cli._run_generation("local", Manager()) == 0
    output = capsys.readouterr().out
    assert "Staged changes preview" in output
    assert "Insertions: +2" in output
    assert copied == ["fix(core): correct behavior"]


def test_preview_cancel_prevents_scanning_and_provider_creation(monkeypatch):
    class Manager:
        def load(self):
            return {"general": {"max_diff_size": 50000}}
    class Analysis:
        files, size_bytes, additions, deletions, binary, diff = ("a.py",), 5, 1, 0, False, "diff"
    class Analyzer:
        def __init__(self, *args, **kwargs): pass
        def analyze(self): return Analysis()
    calls = []
    monkeypatch.setattr(cli, "DiffAnalyzer", Analyzer)
    monkeypatch.setattr(cli, "SecretScanner", lambda: type("S", (), {"scan": lambda self, diff: calls.append("scan")})())
    monkeypatch.setattr(cli, "create_provider", lambda *args: calls.append("provider"))
    monkeypatch.setattr("builtins.input", lambda prompt: "n")
    assert cli._run_generation("local", Manager()) == 0
    assert calls == []


def test_secret_detection_blocks_provider_before_creation(monkeypatch):
    class Manager:
        def load(self): return {"general": {"max_diff_size": 50000}}
    class Analysis:
        files, size_bytes, additions, deletions, binary, diff = ("settings.py",), 20, 1, 0, False, "diff"
    class Analyzer:
        def __init__(self, *args, **kwargs): pass
        def analyze(self): return Analysis()
    class Finding:
        file_path, line_number, category = "settings.py", 4, "Credential assignment"
    calls = []
    monkeypatch.setattr(cli, "DiffAnalyzer", Analyzer)
    monkeypatch.setattr(cli.SecretScanner, "scan", lambda self, diff: (Finding(),))
    monkeypatch.setattr(cli, "create_provider", lambda *args: calls.append(args))
    monkeypatch.setattr("builtins.input", lambda prompt: "y")
    with pytest.raises(cli.SecretsDetectedError):
        cli._run_generation("local", Manager())
    assert calls == []


def test_scanner_failure_blocks_provider(monkeypatch):
    class Manager:
        def load(self): return {"general": {"max_diff_size": 50000}}
    class Analysis:
        files, size_bytes, additions, deletions, binary, diff = ("settings.py",), 20, 1, 0, False, "diff"
    class Analyzer:
        def __init__(self, *args, **kwargs): pass
        def analyze(self): return Analysis()
    def fail(self, diff):
        raise RuntimeError("internal scanner failure")
    calls = []
    monkeypatch.setattr(cli, "DiffAnalyzer", Analyzer)
    monkeypatch.setattr(cli.SecretScanner, "scan", fail)
    monkeypatch.setattr(cli, "create_provider", lambda *args: calls.append(args))
    monkeypatch.setattr("builtins.input", lambda prompt: "y")
    with pytest.raises(cli.SecretScanError):
        cli._run_generation("local", Manager())
    assert calls == []


def test_cli_has_no_automatic_commit_command():
    source = open(cli.__file__, encoding="utf-8").read()
    assert "git commit" in source
    assert "subprocess" not in source
    assert "git_commit_with_message" not in source
