# Changelog

All notable changes to CommitWise are documented in this file.

The project follows [Semantic Versioning](https://semver.org/). While the major
version is zero, the public interface may change; minor versions introduce
functionality and patch versions contain backward-compatible fixes.

## [Unreleased]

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
