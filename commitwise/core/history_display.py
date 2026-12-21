"""Human-readable timeline rendering for local suggestion history."""
from datetime import datetime
from typing import Any, Dict, List


def _local_timestamp(value: str) -> str:
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        local = timestamp.astimezone()
        now = datetime.now().astimezone()
        if local.date() == now.date():
            day = "Today"
        elif (now.date() - local.date()).days == 1:
            day = "Yesterday"
        else:
            day = local.strftime("%b %d, %Y")
        return "{} · {}".format(day, local.strftime("%I:%M %p").lstrip("0"))
    except (TypeError, ValueError):
        return str(value)


def format_history_timeline(records: List[Dict[str, Any]]) -> str:
    """Format newest-first history records as a compact terminal timeline."""
    if not records:
        return "No commit message history yet.\\nGenerate suggestions with 'commitwise --ai-local' or '--ai-online'."

    lines = ["CommitWise History", "{} record(s) · newest first".format(len(records)), ""]
    for index, record in enumerate(records):
        marker = "●" if index == 0 else "│"
        timestamp = _local_timestamp(record.get("timestamp", "Unknown time"))
        provider = str(record.get("provider", "unknown")).capitalize()
        model = str(record.get("model", "unknown"))
        suggestions = record.get("suggestions", [])
        selected = record.get("selected")
        lines.append("{}  {}".format(marker, timestamp))
        lines.append("   {} · {}".format(provider, model))
        if isinstance(suggestions, list) and suggestions:
            preview_index = selected - 1 if isinstance(selected, int) and 1 <= selected <= len(suggestions) else 0
            preview = str(suggestions[preview_index])
            lines.append("   {}".format(preview))
            lines.append("   {} suggestion(s) · {}".format(
                len(suggestions), "★ suggestion {} selected".format(selected) if selected else "no selection"
            ))
            for suggestion_index, suggestion in enumerate(suggestions, 1):
                selected_mark = "★" if selected == suggestion_index else " "
                lines.append("      {} {}. {}".format(selected_mark, suggestion_index, suggestion))
        else:
            lines.append("   No suggestions recorded")
        if index < len(records) - 1:
            lines.append("   " + "-" * 48)
        lines.append("")
    return "\\n".join(lines).rstrip()
