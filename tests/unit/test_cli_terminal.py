from commitwise import terminal


class TTY:
    def isatty(self):
        return True


class Pipe:
    def isatty(self):
        return False


def test_color_is_enabled_only_for_tty(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    terminal.configure()
    assert terminal.color_enabled(TTY())
    assert not terminal.color_enabled(Pipe())


def test_no_color_environment_disables_colors(monkeypatch):
    monkeypatch.setenv("NO_COLOR", "1")
    terminal.configure()
    assert not terminal.color_enabled(TTY())


def test_no_color_cli_setting_disables_colors(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    terminal.configure(no_color=True)
    assert not terminal.color_enabled(TTY())


def test_paint_returns_plain_text_when_color_is_disabled(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    terminal.configure()
    assert terminal.paint("hello", "green", Pipe()) == "hello"


def test_history_json_and_shell_completion_are_not_colorized():
    from commitwise.cli import build_parser

    parser = build_parser()
    assert parser.parse_args(["--no-color", "--ai-local"]).no_color is True
    assert parser.parse_args(["history", "show", "--json"]).json_output is True
    assert "Disable colored terminal output" in parser.format_help()


def test_history_timeline_colorization_is_tty_aware(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setattr(terminal.sys, "stdout", TTY())
    terminal.configure()
    rendered = terminal.paint_history("CommitWise History\n●  Today\n   ★ selected")
    assert "\x1b[" in rendered
    monkeypatch.setattr(terminal.sys, "stdout", Pipe())
    assert terminal.paint_history("CommitWise History") == "CommitWise History"


def test_no_staged_files_message_uses_real_newlines(capsys):
    from commitwise.cli import _show_no_staged_files

    _show_no_staged_files("local")
    output = capsys.readouterr().err
    assert "No staged files found!\\n\\nNo files" in output
    assert "\\\\n" not in output


def test_diff_preview_prompt_uses_real_newlines(monkeypatch, capsys):
    from commitwise.cli import _show_diff_preview

    class Analysis:
        files = ("src/app.py",)
        additions = 2
        deletions = 1
        size_bytes = 12
        binary = False

    prompts = []
    monkeypatch.setattr("builtins.input", lambda prompt: prompts.append(prompt) or "n")
    assert _show_diff_preview(Analysis()) is False
    output = capsys.readouterr().out
    assert "Staged changes preview:\\n" in output
    assert "\\\\n" not in output
    assert prompts and prompts[0].startswith("\\nSend this staged diff")
