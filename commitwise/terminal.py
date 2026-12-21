"""Cross-platform terminal styling with explicit and automatic no-color support."""

import os
import sys

from colorama import Fore, Style, just_fix_windows_console


_COLORS = {
    "blue": Fore.BLUE,
    "cyan": Fore.CYAN,
    "green": Fore.GREEN,
    "yellow": Fore.YELLOW,
    "red": Fore.RED,
    "dim": Style.DIM,
}
_NO_COLOR = False


def configure(no_color: bool = False) -> None:
    """Configure Windows ANSI support and honor CLI/environment preferences."""
    global _NO_COLOR
    _NO_COLOR = bool(no_color)
    just_fix_windows_console()


def color_enabled(stream=None) -> bool:
    """Return whether colors should be emitted for the given terminal stream."""
    if _NO_COLOR or "NO_COLOR" in os.environ:
        return False
    target = stream if stream is not None else sys.stdout
    try:
        return bool(target.isatty())
    except (AttributeError, OSError, ValueError):
        return False


def paint(value, color: str, stream=None) -> str:
    """Wrap text in a semantic color only when the target is an interactive TTY."""
    prefix = _COLORS.get(color)
    text = str(value)
    if not prefix or not color_enabled(stream):
        return text
    return "{}{}{}".format(prefix, text, Style.RESET_ALL)


def paint_history(value: str) -> str:
    """Apply restrained semantic colors to the human-readable history timeline."""
    if not color_enabled():
        return value

    rendered = []
    for line in value.splitlines():
        if line == "CommitWise History":
            rendered.append(paint(line, "blue"))
        elif line.startswith("●  "):
            rendered.append(paint(line, "cyan"))
        elif "★" in line:
            rendered.append(paint(line, "green"))
        elif line.strip() and set(line.strip()) == {"-"}:
            rendered.append(paint(line, "dim"))
        else:
            rendered.append(line)
    return "\n".join(rendered)
