# Changelog

All notable changes to CommitWise are documented in this file.

The project follows [Semantic Versioning](https://semver.org/). While the major
version is zero, the public interface may change; minor versions introduce
functionality and patch versions contain backward-compatible fixes.

## [0.4.1] - 2026-12-22

### Added
- Cross-platform semantic terminal colors for headings, success messages, warnings, prompts, and errors.
- `--no-color` and standard `NO_COLOR` support, with automatic color detection for interactive terminals only.

### Fixed
- Replaced literal escaped newline sequences in CLI messages with real line breaks.
- Kept JSON history exports and shell-completion output free of ANSI color codes.

## [0.4.0] - 2026-12-21

### Added
- Expanded global configuration management with allowlisted setting validation, configuration validation, reset-to-defaults, atomic writes, and masked credentials.
- Shell completion scripts for Bash, Zsh, and PowerShell, exposed through `commitwise completion SHELL`.
- Built-in prompt profiles (`balanced`, `concise`, and `descriptive`) and custom style-only profiles with commands to list, show, create, select, and delete profiles.
- Local commit-message history recording the timestamp, provider, model, three suggestions, and selected suggestion without storing staged diffs.
- Human-readable timeline output for `commitwise history show`, JSON export through `--json`, configurable output limits, and a command to clear history.

### Changed
- Improved the history display with a compact newest-first timeline, local timestamps, selected-suggestion markers, and clear record separators.
- Updated the CLI help and documentation for the new configuration, completion, prompt-profile, and history workflows.

### Security
- Custom prompt profiles are restricted to style guidance and cannot override the system prompt's security boundaries, required output format, or application-side validation.
- Configuration and profile files are written atomically; sensitive configuration values remain masked in displayed output.
- History is stored locally and excludes staged diffs and source contents.

## [0.3.0] - 2026-12-19

### Added
- Staged-change preview with file list, insertion/deletion counts, diff size, and explicit opt-in before scanning or contacting an AI provider.
- Read-only `commitwise doctor` diagnostics for Python, Git, repository, global configuration, Ollama model availability, and OpenRouter credentials.
- Diagnostics can inspect built-in defaults without creating or modifying the user's config file.
- Local staged-diff secret detection before AI provider creation or requests. Likely credentials in added lines block generation; reports omit matched values, and binary diffs fail closed.

### Changed
- Improved the commit message generation prompt for more accurate, consistent, and evidence-based suggestions.

## [0.2.0] - 2026-12-04

### Added
- Explicit local AI generation with Ollama through `commitwise --ai-local`.
- Explicit online AI generation with OpenRouter through `commitwise --ai-online`.
- Shared global configuration commands: `config show`, `config path`, and `config set`.
- Staged-diff size protection with a configurable 50,000-byte default limit.
- Incremental Ollama response handling with safe full-generation retries.
- Validation requiring exactly three distinct, single-line Conventional Commit suggestions.
- Cross-platform automated tests and package build/smoke checks for Python 3.15 on Windows and Linux.

### Changed
- Reworked the CLI around an explicit provider-selection workflow.
- Restricted Git inspection to read-only repository and staged-diff commands.
- Standardized provider output as structured JSON.
- Updated the prompt to analyze the complete staged diff as one change set and treat diff content as untrusted input.
- Updated package requirements to Python 3.15 or newer.

### Fixed
- Prevented AI requests when no files are staged, the staged diff is empty, or the diff exceeds the configured limit.
- Ensured incomplete Ollama stream output is discarded before retrying.
- Prevented partial output from separate generation attempts from being combined.
- Masked the OpenRouter API key in displayed configuration.

### Deferred
- Further improvements to the semantic accuracy and consistency of AI-generated commit messages.
