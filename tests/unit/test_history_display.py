import json
from datetime import datetime, timezone

from commitwise.cli import build_parser, _run_history
from commitwise.core.history import HistoryStore
from commitwise.core.history_display import format_history_timeline


def _record(selected=2):
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "provider": "local",
        "model": "qwen2.5-coder:3b",
        "suggestions": ["feat: add config", "feat: validate config", "chore: update config"],
        "selected": selected,
    }


def test_history_timeline_shows_local_time_and_selected_suggestion():
    output = format_history_timeline([_record()])
    assert "CommitWise History" in output
    assert "Today" in output
    assert "Ollama" not in output
    assert "Local · qwen2.5-coder:3b" in output
    assert "★ suggestion 2 selected" in output
    assert "★ 2. feat: validate config" in output


def test_history_timeline_separates_entries_with_dashes():
    output = format_history_timeline([_record(), _record(selected=1)])
    assert "   " + "-" * 48 in output
    assert "\n" in output
    assert "\\n" not in output
    assert "\n●  " in output
    assert "\n│" not in output


def test_history_timeline_empty_state_is_helpful():
    output = format_history_timeline([])
    assert "No commit message history yet." in output
    assert "commitwise --ai-local" in output


def test_history_show_defaults_to_human_readable_and_json_is_valid(capsys, tmp_path):
    store = HistoryStore(tmp_path / "history.jsonl")
    store.append("local", "qwen", ["feat: add x", "fix: fix x", "chore: update x"], 1)

    parser = build_parser()
    default_args = parser.parse_args(["history", "show"])
    assert _run_history(default_args, store) == 0
    human_output = capsys.readouterr().out
    assert "CommitWise History" in human_output
    assert not human_output.lstrip().startswith("[")

    json_args = parser.parse_args(["history", "show", "--json"])
    assert _run_history(json_args, store) == 0
    json_output = capsys.readouterr().out
    assert json.loads(json_output)[0]["selected"] == 1


def test_history_timestamp_falls_back_when_invalid():
    output = format_history_timeline([{"timestamp": "not-a-date", "suggestions": []}])
    assert "not-a-date" in output
