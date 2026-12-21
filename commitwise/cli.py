"""Command-line interface for CommitWise's safe, staged-diff workflow."""
import argparse
import json
import sys
from typing import List, Optional

import pyperclip

from commitwise import __version__
from commitwise.config.manager import ConfigError, ConfigManager
from commitwise.core.diagnostics import DiagnosticRunner
from commitwise.core.diff import DiffAnalyzer
from commitwise.core.generator import CommitMessageGenerator, TRANSIENT_ERRORS
from commitwise.core.git import GitClient
from commitwise.core.history import HistoryStore
from commitwise.core.history_display import format_history_timeline
from commitwise.core.secret_detection import SecretScanner
from commitwise.errors import CommitWiseError, DiffTooLargeError, NoStagedChangesError, SecretScanError, SecretsDetectedError
from commitwise.providers.factory import create_provider
from commitwise.completion import SCRIPTS
from commitwise.profile_store import ProfileStore
from commitwise.prompts.profiles import BUILTIN_PROFILES, get_profile_instruction
from commitwise.terminal import configure as configure_terminal, paint, paint_history


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="commitwise", description="Commit your code Wisely ...")
    parser.add_argument("--version", "-V", action="version", version="commitwise {}".format(__version__))
    parser.add_argument("--no-color", action="store_true", help="Disable colored terminal output.")
    provider_group = parser.add_mutually_exclusive_group()
    provider_group.add_argument("--ai-local", action="store_true", help="Generate suggestions with the local Ollama model.")
    provider_group.add_argument("--ai-online", action="store_true", help="Generate suggestions with OpenRouter.")
    commands = parser.add_subparsers(dest="command")
    config_parser = commands.add_parser("config", help="Manage global configuration.")
    config_commands = config_parser.add_subparsers(dest="config_command")
    config_commands.add_parser("show", help="Show global configuration (secrets masked).")
    config_commands.add_parser("path", help="Show the global configuration file path.")
    config_commands.add_parser("validate", help="Validate the global configuration without changing it.")
    config_commands.add_parser("reset", help="Reset global configuration to defaults.")
    set_parser = config_commands.add_parser("set", help="Set one global configuration value.")
    set_parser.add_argument("key", help="Dotted setting name, e.g. online.model.")
    set_parser.add_argument("value", help="New setting value.")
    commands.add_parser("doctor", help="Check the local environment and AI provider configuration.")
    completion_parser = commands.add_parser("completion", help="Print shell completion code.")
    completion_parser.add_argument("shell", choices=("bash", "zsh", "powershell"))
    profile_parser = commands.add_parser("profile", help="Manage commit-message prompt profiles.")
    profile_commands = profile_parser.add_subparsers(dest="profile_command")
    profile_commands.add_parser("list", help="List built-in and custom profiles.")
    profile_commands.add_parser("show", help="Show the active profile.")
    profile_create = profile_commands.add_parser("create", help="Create a custom style-only profile.")
    profile_create.add_argument("name")
    profile_create.add_argument("instruction")
    profile_use = profile_commands.add_parser("use", help="Select a prompt profile.")
    profile_use.add_argument("name")
    profile_delete = profile_commands.add_parser("delete", help="Delete a custom profile.")
    profile_delete.add_argument("name")
    history_parser = commands.add_parser("history", help="View or clear local suggestion history.")
    history_commands = history_parser.add_subparsers(dest="history_command")
    history_show = history_commands.add_parser("show", help="Show recent generated suggestions.")
    history_show.add_argument("--limit", type=int, default=20)
    history_show.add_argument("--json", action="store_true", dest="json_output",
                              help="Export history as machine-readable JSON.")
    history_commands.add_parser("clear", help="Delete local suggestion history.")
    return parser


def _show_no_staged_files(mode: str) -> None:
    command = "commitwise --ai-online" if mode == "online" else "commitwise --ai-local"
    message = (
        "No staged files found!\n\n"
        "No files have been staged for commit.\n\n"
        "Please stage your changes first:\n\n"
        "git add <files>\n\n"
        "Then run:\n\n{}".format(command)
    )
    print(paint(message, "red", sys.stderr), file=sys.stderr)


def _run_config(args, manager):
    if args.config_command == "show":
        print(json.dumps(manager.get_masked_config(), indent=2, sort_keys=True))
    elif args.config_command == "path":
        print(str(manager.config_path))
    elif args.config_command == "validate":
        manager.load(create=False)
        print(paint("Configuration is valid.", "green") + " Path: {}".format(manager.config_path))
    elif args.config_command == "reset":
        manager.reset()
        print(paint("Configuration reset to defaults.", "green"))
    elif args.config_command == "set":
        manager.set_value(args.key, args.value)
        displayed = manager.get_masked_config()
        section, name = args.key.split(".", 1)
        print("{} = {}".format(args.key, json.dumps(displayed[section][name])))
    else:
        print("Use 'commitwise config --help' to see configuration commands.")
    return 0


def _run_profiles(args, store):
    data = store.load()
    if args.profile_command == "list":
        for name in sorted(BUILTIN_PROFILES):
            marker = " (active)" if data["active"] == name else ""
            suffix = paint(marker, "green") if marker else marker
            print("{} [built-in]{}".format(name, suffix))
        for name in sorted(data["custom"]):
            marker = " (active)" if data["active"] == name else ""
            suffix = paint(marker, "green") if marker else marker
            print("{} [custom]{}".format(name, suffix))
    elif args.profile_command == "show":
        print("Active profile: {}".format(paint(data["active"], "cyan")))
        print(get_profile_instruction(data["active"], data["custom"]))
    elif args.profile_command == "create":
        store.create(args.name, args.instruction)
        print(paint("Created prompt profile '{}'. ".format(args.name).rstrip(), "green"))
    elif args.profile_command == "use":
        store.use(args.name)
        print(paint("Active prompt profile: {}".format(args.name), "green"))
    elif args.profile_command == "delete":
        store.delete(args.name)
        print(paint("Deleted custom prompt profile '{}'. ".format(args.name).rstrip(), "green"))
    else:
        print("Use 'commitwise profile --help' to see profile commands.")
    return 0


def _run_history(args, store):
    if args.history_command == "clear":
        store.clear()
        print(paint("Suggestion history cleared.", "green"))
    elif args.history_command == "show":
        records = store.read(args.limit)
        if args.json_output:
            # JSON is a machine-readable interface: never decorate it with ANSI codes.
            print(json.dumps(records, indent=2, ensure_ascii=False))
        else:
            print(paint_history(format_history_timeline(records)))
    else:
        print("Use 'commitwise history --help' to see configuration commands.")
    return 0


def _show_diff_preview(analysis) -> bool:
    print()
    print(paint("Staged changes preview:", "blue"))
    print("  Files: {}".format(analysis.files and paint(len(analysis.files), "cyan") or "0"))
    print("  Insertions: {}".format(paint("+{}".format(analysis.additions), "green")))
    print("  Deletions: {}".format(paint("-{}".format(analysis.deletions), "red")))
    print("  Diff size: {} bytes".format(analysis.size_bytes))
    if analysis.binary:
        print("  Binary content: {}".format(paint("detected (will be blocked by the safety scanner)", "yellow")))
    print("  Changed files:")
    for path in analysis.files:
        print("    - {}".format(repr(path)))
    try:
        answer = input(paint("\nSend this staged diff to the selected AI provider? [y/N]: ", "yellow")).strip().lower()
    except (EOFError, KeyboardInterrupt):
        print(paint("\nPreview cancelled.", "yellow"))
        return False
    if answer not in ("y", "yes"):
        print(paint("Generation cancelled. No AI request was made.", "yellow"))
        return False
    return True


def _run_doctor(manager):
    results = DiagnosticRunner(manager).run()
    for result in results:
        color = {"PASS": "green", "WARN": "yellow", "FAIL": "red"}.get(result.status, "cyan")
        status = paint("[{}]".format(result.status), color)
        print("{} {}: {}".format(status, result.name, result.detail))
    failures = sum(result.status == "FAIL" for result in results)
    warnings = sum(result.status == "WARN" for result in results)
    passed = sum(result.status == "PASS" for result in results)
    summary = "\nDiagnostics: {} passed, {} warning(s), {} failure(s).".format(passed, warnings, failures)
    print(paint(summary, "red" if failures else "yellow" if warnings else "green"))
    return 1 if failures else 0


def _run_generation(mode, manager, profiles=None, history=None):
    config = manager.load()
    profile_data = profiles.load() if profiles else {"active": "balanced", "custom": {}}
    profile_instruction = get_profile_instruction(profile_data["active"], profile_data["custom"])
    analysis = DiffAnalyzer(GitClient(), max_diff_size=config["general"]["max_diff_size"]).analyze()
    if not _show_diff_preview(analysis):
        return 0
    try:
        findings = SecretScanner().scan(analysis.diff)
    except SecretScanError:
        raise
    except Exception as exc:
        raise SecretScanError("Secret scanning failed; generation was blocked for safety.") from exc
    if findings:
        raise SecretsDetectedError(findings)
    provider_name = "Ollama" if mode == "local" else "OpenRouter"
    print(paint("Generating with {}".format(provider_name), "cyan") + " using '{}' prompt profile.".format(profile_data["active"]))
    provider = create_provider(mode, config)
    generator = CommitMessageGenerator(provider)
    try:
        suggestions = generator.generate(analysis.diff, profile_instruction=profile_instruction)
    except TypeError as exc:
        if "profile_instruction" not in str(exc):
            raise
        suggestions = generator.generate(analysis.diff)
    print()
    print(paint("Commit message suggestions:", "blue"))
    print()
    for index, suggestion in enumerate(suggestions, start=1):
        print("{}. {}".format(paint(index, "green"), suggestion))
    selected_index = None
    try:
        selected = input(paint("\nSelect a suggestion to copy [1-3, q to quit]: ", "yellow")).strip()
    except (EOFError, KeyboardInterrupt):
        selected = "q"
        print(paint("\nSelection cancelled.", "yellow"))
    if selected in ("1", "2", "3"):
        selected_index = int(selected)
        message = suggestions[selected_index - 1]
        try:
            pyperclip.copy(message)
            print(paint("\nCopied to clipboard.", "green") + " Run this yourself when ready:")
            print('git commit -m "{}"'.format(message.replace('"', '\\"')))
        except pyperclip.PyperclipException:
            print(paint("\nClipboard is unavailable. Copy the message manually:", "yellow"))
            print(message)
    elif selected.lower() == "q":
        print("No suggestion selected.")
    else:
        print(paint("Invalid selection. No message was copied.", "red"), file=sys.stderr)
        return 2
    if history:
        try:
            model = config["local"]["model"] if mode == "local" else config["online"]["model"]
            history.append(mode, model, suggestions, selected_index)
        except (OSError, ValueError) as exc:
            print(paint("Warning: unable to save local suggestion history: {}".format(exc), "yellow"), file=sys.stderr)
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    configure_terminal(getattr(args, "no_color", False))
    manager = ConfigManager()
    profiles, history = ProfileStore(), HistoryStore()
    mode = "local" if args.ai_local else "online" if args.ai_online else None
    try:
        if args.command == "doctor":
            return _run_doctor(manager)
        if args.command == "config":
            return _run_config(args, manager)
        if args.command == "completion":
            # Shell completion output must remain byte-for-byte shell code.
            print(SCRIPTS[args.shell], end="")
            return 0
        if args.command == "profile":
            return _run_profiles(args, profiles)
        if args.command == "history":
            return _run_history(args, history)
        if mode is None:
            parser.print_help()
            return 0
        return _run_generation(mode, manager, profiles, history)
    except NoStagedChangesError:
        _show_no_staged_files(mode)
        return 1
    except DiffTooLargeError as exc:
        message = "Staged diff is too large ({} bytes; limit: {} bytes).\nSplit the changes into smaller commits and try again.".format(exc.actual_size, exc.maximum_size)
        print(paint(message, "red", sys.stderr), file=sys.stderr)
        return 1
    except TRANSIENT_ERRORS as exc:
        message = "The AI provider failed after three attempts.\n{}".format(exc)
        print(paint(message, "red", sys.stderr), file=sys.stderr)
        return 1
    except (CommitWiseError, ConfigError, ValueError) as exc:
        print(paint("Error: {}".format(exc), "red", sys.stderr), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print(paint("\nCancelled.", "yellow"))
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
