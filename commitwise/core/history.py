"""Private, local-only history of generated commit suggestions."""
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
from platformdirs import user_data_path

def get_history_path() -> Path:
    return Path(user_data_path("CommitWise", appauthor=False)) / "history.jsonl"

class HistoryStore:
    """Append suggestion metadata without persisting staged diffs."""
    def __init__(self, path: Path = None) -> None:
        self.path = Path(path) if path else get_history_path()

    def append(self, provider: str, model: str, suggestions: List[str], selected: int = None) -> None:
        if len(suggestions) != 3 or any(not isinstance(item, str) for item in suggestions):
            raise ValueError("History requires exactly three suggestion strings.")
        record = {"timestamp": datetime.now(timezone.utc).isoformat(), "provider": provider,
                  "model": model, "suggestions": list(suggestions), "selected": selected}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(prefix=".history-", dir=str(self.path.parent))
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                stream.write(json.dumps(record, ensure_ascii=False) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            with self.path.open("a", encoding="utf-8") as target, open(temporary, "r", encoding="utf-8") as source:
                target.write(source.read())
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        if os.name != "nt":
            os.chmod(self.path, 0o600)

    def read(self, limit: int = 20) -> List[Dict[str, Any]]:
        if limit < 1 or limit > 1000:
            raise ValueError("History limit must be between 1 and 1000.")
        if not self.path.exists():
            return []
        records = []
        try:
            with self.path.open("r", encoding="utf-8") as stream:
                for line in stream:
                    if line.strip():
                        item = json.loads(line)
                        if isinstance(item, dict) and "suggestions" in item:
                            records.append(item)
        except (OSError, ValueError) as exc:
            raise ValueError("Unable to read CommitWise history: {}".format(exc)) from exc
        return records[-limit:][::-1]

    def clear(self) -> None:
        try:
            self.path.unlink(missing_ok=True)
        except OSError as exc:
            raise ValueError("Unable to clear CommitWise history: {}".format(exc)) from exc
