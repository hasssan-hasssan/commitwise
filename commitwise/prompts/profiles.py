"""Safe prompt profiles: user preferences cannot replace system constraints."""
import re
from typing import Dict

BUILTIN_PROFILES: Dict[str, str] = {
    "balanced": "Prefer a balanced, clear description with a concise scope when useful.",
    "concise": "Prefer the shortest accurate description; omit nonessential wording.",
    "descriptive": "Use a slightly more descriptive subject when the diff supports it.",
}

def validate_profile_name(name: str) -> str:
    if not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", name or ""):
        raise ValueError("Profile names must start with a lowercase letter and contain only lowercase letters, digits, '_' or '-'.")
    return name

def validate_profile_instruction(instruction: str) -> str:
    if not isinstance(instruction, str) or not instruction.strip() or len(instruction) > 500:
        raise ValueError("Profile instructions must contain 1-500 characters.")
    forbidden = ("ignore previous", "system prompt", "return xml", "return markdown", "more than three", "fewer than three", "skip validation", "include secrets")
    lowered = instruction.casefold()
    if any(term in lowered for term in forbidden):
        raise ValueError("Profile instructions cannot override security, format, or validation rules.")
    return instruction.strip()

def get_profile_instruction(name: str, custom: Dict[str, str] = None) -> str:
    if name in BUILTIN_PROFILES:
        return BUILTIN_PROFILES[name]
    if custom and name in custom:
        return validate_profile_instruction(custom[name])
    raise ValueError("Unknown prompt profile: {}".format(name))
