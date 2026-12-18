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
from commitwise.core.secret_detection import SecretScanner
from commitwise.errors import CommitWiseError, DiffTooLargeError, NoStagedChangesError, SecretScanError, SecretsDetectedError
from commitwise.providers.factory import create_provider


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="commitwise", description="Commit your code Wisely ...")
    parser.add_argument("--version", "-V", action="version", version="commitwise {}".format(__version__))
    provider_group = parser.add_mutually_exclusive_group()
    provider_group.add_argument("--ai-local", action="store_true", help="Generate suggestions with the local Ollama model.")
    provider_group.add_argument("--ai-online", action="store_true", help="Generate suggestions with OpenRouter.")
    commands = parser.add_subparsers(dest="command")
    config_parser = commands.add_parser("config", help="Manage global configuration.")
    config_commands = config_parser.add_subparsers(dest="config_command")
    config_commands.add_parser("show", help="Show global configuration (secrets masked).")
    config_commands.add_parser("path", help="Show the global configuration file path.")
    set_parser = config_commands.add_parser("set", help="Set one global configuration value.")
    set_parser.add_argument("key", help="Dotted setting name, e.g. online.model.")
    set_parser.add_argument("value", help="New setting value.")
    commands.add_parser("doctor", help="Check the local environment and AI provider configuration.")
    return parser


def _show_no_staged_files(mode: str) -> None:
    command = "commitwise --ai-online" if mode == "online" else "commitwise --ai-local"
    print("No staged files found!\n\nNo files have been staged for commit.\n\nPlease stage your changes first:\n\ngit add <files>\n\nThen run:\n\n{}".format(command), file=sys.stderr)


def _run_config(args: argparse.Namespace, manager: ConfigManager) -> int:
    if args.config_command == "show":
        print(json.dumps(manager.get_masked_config(), indent=2, sort_keys=True))
        return 0
    if args.config_command == "path":
        print(str(manager.config_path))
        return 0
    if args.config_command == "set":
        manager.set_value(args.key, args.value)
        displayed = manager.get_masked_config()
        section, name = args.key.split(".", 1)
        print("{} = {}".format(args.key, json.dumps(displayed[section][name])))
        return 0
    print("Use 'commitwise config --help' to see configuration commands.")
    return 0


def _show_diff_preview(analysis) -> bool:
    print("\nStaged changes preview:")
    print("  Files: {}".format(len(analysis.files)))
    print("  Insertions: +{}".format(analysis.additions))
    print("  Deletions: -{}".format(analysis.deletions))
    print("  Diff size: {} bytes".format(analysis.size_bytes))
    if analysis.binary:
        print("  Binary content: detected (will be blocked by the safety scanner)")
    print("  Changed files:")
    for path in analysis.files:
        print("    - {}".format(repr(path)))
    try:
        answer = input("\nSend this staged diff to the selected AI provider? [y/N]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print("\nPreview cancelled.")
        return False
    if answer not in ("y", "yes"):
        print("Generation cancelled. No AI request was made.")
        return False
    return True


def _run_doctor(manager: ConfigManager) -> int:
    results = DiagnosticRunner(manager).run()
    for result in results:
        print("[{}] {}: {}".format(result.status, result.name, result.detail))
    failures = sum(result.status == "FAIL" for result in results)
    warnings = sum(result.status == "WARN" for result in results)
    print("\nDiagnostics: {} passed, {} warning(s), {} failure(s).".format(sum(result.status == "PASS" for result in results), warnings, failures))
    return 1 if failures else 0


def _run_generation(mode: str, manager: ConfigManager) -> int:
    config = manager.load()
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
    if mode == "local":
        print("Generating with Ollama; response is received incrementally.")
    else:
        print("Generating with OpenRouter.")
    provider = create_provider(mode, config)
    suggestions = CommitMessageGenerator(provider).generate(analysis.diff)
    print("\nCommit message suggestions:\n")
    for index, suggestion in enumerate(suggestions, start=1):
        print("{}. {}".format(index, suggestion))
    try:
        selected = input("\nSelect a suggestion to copy [1-3, q to quit]: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nSelection cancelled.")
        return 0
    if selected.lower() == "q":
        print("No suggestion selected.")
        return 0
    if selected not in ("1", "2", "3"):
        print("Invalid selection. No message was copied.", file=sys.stderr)
        return 2
    message = suggestions[int(selected) - 1]
    try:
        pyperclip.copy(message)
        print("\nCopied to clipboard. Run this yourself when ready:")
    except pyperclip.PyperclipException:
        print("\nClipboard is unavailable. Copy the message manually:")
        print(message)
        return 0
    print('git commit -m "{}"'.format(message.replace('"', '\\"')))
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    manager = ConfigManager()
    if args.command == "doctor":
        try:
            return _run_doctor(manager)
        except KeyboardInterrupt:
            print("\nDiagnostics cancelled.")
            return 130
    if args.command == "config":
        try:
            return _run_config(args, manager)
        except (ConfigError, ValueError) as exc:
            print("Error: {}".format(exc), file=sys.stderr)
            return 1
    mode = "local" if args.ai_local else "online" if args.ai_online else None
    if mode is None:
        parser.print_help()
        return 0
    try:
        return _run_generation(mode, manager)
    except NoStagedChangesError:
        _show_no_staged_files(mode)
        return 1
    except DiffTooLargeError as exc:
        print("Staged diff is too large ({} bytes; limit: {} bytes).\nSplit the changes into smaller commits and try again.".format(exc.actual_size, exc.maximum_size), file=sys.stderr)
        return 1
    except TRANSIENT_ERRORS as exc:
        print("The AI provider failed after three attempts.\n{}".format(exc), file=sys.stderr)
        return 1
    except (CommitWiseError, ConfigError) as exc:
        print("Error: {}".format(exc), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nCancelled.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
