"""Local detection of likely secrets in newly added staged-diff lines."""
import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

from commitwise.errors import SecretScanError


@dataclass(frozen=True)
class SecretFinding:
    """Safe finding metadata; the matched secret value is never retained."""
    file_path: str
    line_number: int
    category: str


class SecretScanner:
    """Scan added lines in a unified staged diff for likely credentials."""
    _HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
    _PATTERNS: Tuple[Tuple[str, re.Pattern], ...] = (
        ("Private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
        ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b")),
        ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
        ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
        ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    )
    _ASSIGNMENT_RE = re.compile(
        r"""(?ix)\b(password|passwd|pwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret|private[_-]?key)\b\s*[:=]\s*(?:"([^"]{8,})"|'([^']{8,})'|([^\s,;#]{8,}))"""
    )
    _PLACEHOLDERS = {
        "changeme", "change-me", "your-secret", "your_api_key",
        "example", "placeholder", "not-a-secret", "xxxxxxxx",
        "replace-me", "dummy-value",
    }

    def scan(self, diff: str) -> Tuple[SecretFinding, ...]:
        """Inspect additions only; malformed input blocks generation."""
        if not isinstance(diff, str):
            raise SecretScanError("Secret scanning received invalid diff data.")
        findings: List[SecretFinding] = []
        current_file: Optional[str] = None
        new_line: Optional[int] = None
        in_hunk = False
        try:
            for line in diff.splitlines():
                if line.startswith("Binary files ") or line == "GIT binary patch":
                    raise SecretScanError(
                        "Binary staged changes cannot be scanned safely; generation was blocked."
                    )
                if line.startswith("diff --git "):
                    current_file, new_line = None, None
                    in_hunk = False
                    continue
                # File headers only occur before a hunk. Inside a hunk, an
                # added source line may itself begin with the text '+++'.
                if not in_hunk and line.startswith("+++ "):
                    path = line[4:].strip()
                    current_file = path[2:] if path.startswith("b/") else path
                    if current_file == "/dev/null":
                        current_file = None
                    continue
                if line.startswith("@@"):
                    match = self._HUNK_RE.match(line)
                    if not match:
                        raise SecretScanError("Secret scanning could not parse the staged diff.")
                    new_line = int(match.group(1))
                    in_hunk = True
                    continue
                if new_line is None or current_file is None:
                    continue
                if line.startswith("+"):
                    findings.extend(
                        SecretFinding(current_file, new_line, category)
                        for category in self._categories(line[1:])
                    )
                    new_line += 1
                elif line.startswith(" "):
                    new_line += 1
                elif line.startswith("-") or line.startswith("\\"):
                    continue
        except SecretScanError:
            raise
        except Exception as exc:
            raise SecretScanError(
                "Secret scanning failed; generation was blocked for safety."
            ) from exc
        unique = {(f.file_path, f.line_number, f.category): f for f in findings}
        return tuple(unique.values())

    @classmethod
    def _categories(cls, line: str) -> Tuple[str, ...]:
        found = [category for category, pattern in cls._PATTERNS if pattern.search(line)]
        match = cls._ASSIGNMENT_RE.search(line)
        if match:
            value = next(group for group in match.groups()[1:] if group is not None).strip().lower()
            if value not in cls._PLACEHOLDERS and not (
                value.startswith(("your_", "your-", "<", "$"))
                or value.endswith(("_here", "-here"))
            ):
                found.append("Credential assignment")
        return tuple(found)
