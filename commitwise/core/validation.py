"""Validation for structured AI output and Conventional Commit headers."""

import re
from typing import List

CONVENTIONAL_COMMIT_PATTERN = re.compile(
    r"^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)"
    r"(\([a-zA-Z0-9._/-]+\))?!?: \S.*$"
)


def validate_suggestions(suggestions: object) -> List[str]:
    """Require exactly three distinct, single-line Conventional Commit messages."""
    if not isinstance(suggestions, list) or len(suggestions) != 3:
        raise ValueError("The AI must return exactly three suggestions.")

    validated = []
    for suggestion in suggestions:
        if not isinstance(suggestion, str):
            raise ValueError("Every suggestion must be a string.")
        message = suggestion.strip()
        if not message or "\n" in message or "\r" in message:
            raise ValueError("Suggestions must be non-empty single-line messages.")
        if not CONVENTIONAL_COMMIT_PATTERN.fullmatch(message):
            raise ValueError(
                "Invalid Conventional Commit message: {}".format(message)
            )
        validated.append(message)

    # Case-only differences are not useful alternatives. Semantic similarity
    # cannot be reliably determined with a deterministic syntax validator.
    if len({message.casefold() for message in validated}) != 3:
        raise ValueError("The AI must return three distinct suggestions.")

    return validated
