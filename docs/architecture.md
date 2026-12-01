# CommitWise MVP Architecture

**Product:** CommitWise  
**Slogan:** Commit your code Wisely ...  
**Purpose:** Generate three English Conventional Commit message suggestions from the Git staged diff.

## 1. Product boundaries

CommitWise is a commit-message generator, not a Git workflow automation tool.

- The user stages files.
- CommitWise reads repository metadata and the staged diff only.
- The user explicitly selects either the local or online AI provider.
- CommitWise validates and displays exactly three suggestions.
- The user selects and copies one suggestion, then runs `git commit` themselves.

CommitWise must never run Git commands that modify the working tree, index, refs, or commit history. In particular, it must not run `git add`, `git commit`, `git reset`, `git checkout`, `git switch`, `git restore`, or equivalent mutating operations.

## 2. CLI contract

Primary commands:

- `commitwise --ai-local`: use Ollama.
- `commitwise --ai-online`: use OpenRouter.

The flags are mutually exclusive. There is no generic `--ai` flag and no implicit provider fallback. A provider configuration or availability error is reported to the user rather than silently switching providers.

Configuration commands are exposed under `commitwise config`. The CLI is the supported interface for common changes; the same global TOML file can also be edited manually.

## 3. Proposed package layout

```text
commitwise/
├── __init__.py
├── __main__.py
├── cli/
│   ├── __init__.py
│   ├── commands.py
│   └── output.py
├── config/
│   ├── __init__.py
│   ├── manager.py
│   ├── paths.py
│   └── schema.py
├── core/
│   ├── __init__.py
│   ├── git.py
│   ├── diff.py
│   ├── generator.py
│   └── validation.py
├── providers/
│   ├── __init__.py
│   ├── base.py
│   ├── ollama.py
│   └── openrouter.py
├── prompts/
│   ├── __init__.py
│   └── commit_message.py
└── errors.py

tests/
├── unit/
└── integration/
```

### Module responsibilities

- **cli.py**: parse arguments, dispatch provider/config commands, render results, and copy the selected suggestion.
- **config/**: resolve the per-user configuration path, load/save TOML, apply defaults, and validate settings.
- **core/git.py**: execute an allowlisted set of read-only Git commands and detect the repository root.
- **core/diff.py**: obtain staged file metadata and staged diff; enforce the configured diff-size ceiling before any provider request.
- **core/generator.py**: orchestrate provider calls, retry eligible transient failures, and pass results through validation.
- **core/validation.py**: validate the structured provider response and each Conventional Commit message.
- **providers/base.py**: shared provider interface and response contract.
- **providers/ollama.py**: Ollama HTTP integration.
- **providers/openrouter.py**: OpenRouter-compatible chat completions integration.
- **prompts/**: the single authoritative prompt and output instructions.
- **errors.py**: typed application, Git, configuration, provider, and validation exceptions.

## 4. Data flow

```text
CLI arguments
    |
    v
Load and validate global config
    |
    v
Read-only Git inspection
    |
    v
Staged diff + staged file summary
    |
    v
Diff size check ---- over limit ---> stop; explain how to split the changes
    |
    v
Explicit provider (Ollama or OpenRouter)
    |
    v
Structured response parsing
    |
    v
Validate exactly three Conventional Commit messages
    |
    v
Display suggestions -> user selects -> copy to clipboard
```

No provider request is made when there are no staged changes, the staged diff is empty, or the diff exceeds the configured limit.

## 5. Git safety contract

Git access is read-only. The Git layer should use argument arrays with `subprocess.run`, never shell command strings. It should check command exit codes and surface actionable errors.

The initial allowlist is limited to read operations needed for:
- repository root discovery;
- staged file/status inspection;
- staged diff retrieval.

The implementation and tests must make it difficult to accidentally introduce mutating Git commands. The legacy file-based commit flow and automatic commit implementation are removed from the MVP CLI.

## 6. AI provider contract

Both providers implement the same interface: receive a staged diff and return a structured result containing exactly three candidate messages. The transport behavior may differ by provider: Ollama must use streaming, while OpenRouter may use a normal non-streaming response for the MVP.

The model must:
- analyze only the supplied staged diff;
- return exactly three English suggestions;
- use Conventional Commits syntax;
- produce no explanation, preamble, markdown fences, or unrelated text.

The transport format may be JSON internally, for example:

```json
{
  "suggestions": [
    "feat(auth): add email verification",
    "feat(auth): support email verification",
    "feat: add email verification to registration"
  ]
}
```

The application validates the JSON shape, suggestion count, non-empty single-line values, distinctness, and Conventional Commit header syntax before showing anything to the user. English output is explicitly requested in the prompt. Invalid output is not displayed as a suggestion.

There is no provider fallback. The selected provider either succeeds or returns a clear error.

### Local Ollama streaming

- Send Ollama chat requests with `stream: true` and consume newline-delimited JSON events incrementally.
- Append each event's content fragment to an in-memory response buffer as it arrives. Do not treat an individual fragment as a complete answer and do not display partial commit suggestions.
- Use separate connect and read timeouts. The read timeout applies to the wait between streamed chunks, so a long generation remains alive as long as Ollama continues sending chunks within that interval.
- If the stream ends normally, parse and validate the complete accumulated response exactly once.
- If the connection or read times out, the current Ollama streaming request cannot be resumed from its last token through the standard API. Retry the generation as a new request, discard the incomplete buffer, and accept only a complete validated response. Never concatenate fragments from separate generation attempts.
- Keep the retry limit at three total generation attempts, shared with the existing transient-failure policy. Do not start a parallel generation while an earlier attempt may still be running.
- This is a safe restart, not token-level resume. True continuation of the same generation would require server-side resumable-generation support, which is not part of the MVP.

## 7. Retry policy

Retry up to three total attempts for transient failures such as connection errors, timeouts, and retryable server responses. For Ollama, each timeout restarts the complete generation and discards that attempt's partial stream; it does not resume at the last received token. Do not retry permanent failures such as invalid credentials, invalid configuration, or unsupported model errors. After the final failed attempt, report that all three attempts failed.

## 8. Global configuration

Configuration is shared across repositories and stored in the user's configuration directory:

- Windows: `%APPDATA%\\CommitWise\\config.toml`
- Linux: `~/.config/commitwise/config.toml`

The CLI and manual editing operate on this same file. The OpenRouter API key is stored in this file for the MVP, but must be masked in configuration output. The CLI exposes `config show`, `config path`, and `config set`. The config file must not be committed to a project repository.

The exact default diff-size limit and final TOML schema remain implementation decisions to settle before the configuration module is finalized.

## 9. CLI output and user control

Show the selected provider, staged-change summary, progress, and exactly three suggestions. The user selects a suggestion to copy it. CommitWise does not execute the final commit.

Large changes should trigger a clear waiting-time notice while processing. Changes above the configured hard limit are rejected before contacting the AI provider; the user is asked to split them into smaller commits. CommitWise must not truncate or silently split the diff.

## 10. MVP platform and packaging

- Python package distributed as `commitwise` on PyPI.
- Windows and Linux support.
- Global installation with pip is the recommended user installation path.
- Keep the implementation cross-platform by using standard Python path/process APIs and a small set of explicit dependencies.
- Prefer the standard-library `argparse` for the CLI to keep the initial dependency footprint small.

## 11. Initial dependency direction

Proposed runtime dependencies, subject to confirmation during implementation:

- `requests`: HTTP communication with both Ollama and OpenRouter.
- `platformdirs`: reliable per-user configuration directory resolution.
- `tomlkit`: TOML parsing and writing while retaining Python 3.9 compatibility.
- `pyperclip`: clipboard integration, with clear platform-specific error handling.

Do not add the OpenAI SDK solely for OpenRouter; its HTTP API is OpenAI-compatible and can be called through the shared HTTP layer.

## 12. Explicitly deferred

The MVP does not include:
- configurable suggestion count (the MVP always requests three);
- macOS support;
- OS credential vault integration;
- automatic diff chunking;
- automatic Git commits or staging;
- additional AI providers;
- configurable commit-message styles;
- advanced interactive configuration wizards.

## 13. Implementation order

1. Package layout, exceptions, and project metadata.
2. Global configuration paths, schema, and manager.
3. Read-only Git inspection and staged-diff size enforcement.
4. Shared provider interface and Ollama/OpenRouter adapters.
5. Prompt, structured response parsing, and Conventional Commit validation.
6. Generator orchestration and retry policy.
7. CLI commands, output, and clipboard selection.
8. Unit/integration tests, Windows/Linux CI, README, and PyPI release workflow.

The architecture should stay intentionally small: build the smallest reliable implementation that fulfills the product contract.
