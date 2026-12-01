# CommitWise MVP Architecture

**Product:** CommitWise  
**Slogan:** Commit your code Wisely ...  
**Purpose:** Generate exactly three English Conventional Commit suggestions from the Git staged diff.

## Product boundaries

CommitWise is a commit-message assistant, not a Git automation tool.

- The user stages files.
- CommitWise reads repository metadata and staged diff only.
- The user explicitly selects local Ollama or online OpenRouter.
- CommitWise validates and displays exactly three suggestions.
- The user selects and copies one suggestion, then runs `git commit` themselves.

CommitWise must never run commands that modify the working tree, index, refs, or commit history. In particular, it must not run `git add`, `git commit`, `git reset`, `git checkout`, `git switch`, `git restore`, or equivalent mutating operations.

## CLI contract

- `commitwise --ai-local`: use Ollama.
- `commitwise --ai-online`: use OpenRouter.
- The flags are mutually exclusive. There is no generic `--ai` flag and no implicit provider fallback.
- `commitwise config show`: display global configuration with secrets masked.
- `commitwise config path`: display the global configuration path.
- `commitwise config set KEY VALUE`: update one allowlisted setting.

## Package layout

```text
commitwise/
├── __init__.py
├── __main__.py
├── cli.py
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
│   ├── factory.py
│   ├── ollama.py
│   └── openrouter.py
├── prompts/
│   ├── __init__.py
│   └── commit_message.py
└── errors.py

tests/
└── unit/
```

### Responsibilities

- **cli.py**: parse arguments, dispatch explicit provider/config commands, render results, and copy the selected suggestion.
- **config/**: resolve per-user paths, load/save TOML, apply defaults, and validate settings.
- **core/git.py**: execute an allowlisted set of read-only Git commands.
- **core/diff.py**: collect staged files and diff; enforce the configured byte limit before any provider request.
- **core/generator.py**: orchestrate a selected provider and retry eligible transient failures.
- **core/validation.py**: validate exactly three distinct single-line Conventional Commit headers.
- **providers/base.py**: shared provider interface, HTTP status mapping, and JSON response parsing.
- **providers/factory.py**: instantiate only the explicitly selected provider.
- **providers/ollama.py**: stream local Ollama chat responses.
- **providers/openrouter.py**: call OpenRouter's OpenAI-compatible chat completions endpoint.
- **prompts/**: hold the single authoritative model prompt.
- **errors.py**: typed application, Git, configuration, and provider exceptions.

## Data flow

```text
CLI arguments
    |
    v
Load global configuration
    |
    v
Read-only Git inspection
    |
    v
Staged diff + file summary
    |
    v
Diff size check ---- over limit ---> stop; ask user to split changes
    |
    v
Explicit provider (Ollama or OpenRouter)
    |
    v
Receive complete response
    |
    v
Parse JSON and validate exactly three suggestions
    |
    v
Display -> user selects -> copy to clipboard
    |
    v
User runs git commit manually
```

No provider request is made when no files are staged, the staged diff is empty, or the diff exceeds the configured limit.

## Git safety

Git access is read-only. The Git layer uses argument arrays with `subprocess.run`, never shell command strings. Its allowlist is limited to repository root discovery, staged file listing, and staged diff retrieval.

The legacy file-based commit flow and automatic commit implementation are removed from the MVP CLI. Tests may create temporary Git repositories and commits as fixtures; the CommitWise runtime itself must never mutate a user's repository.

## AI provider contract

Both providers receive the staged diff and return exactly three validated suggestions. The model is instructed to:
- analyze only the supplied staged diff;
- return three distinct English suggestions;
- use Conventional Commits syntax;
- return only a JSON object with a `suggestions` array;
- produce no explanation, preamble, markdown fences, or unrelated text.

Example transport payload:

```json
{
  "suggestions": [
    "feat(auth): add email verification",
    "fix(auth): reject expired verification tokens",
    "test(auth): cover email verification flow"
  ]
}
```

The application validates JSON shape, suggestion count, non-empty single-line values, distinctness, and Conventional Commit header syntax. Invalid output is rejected and never shown as a suggestion. English is requested in the prompt rather than inferred through language detection.

There is no provider fallback. A configuration or provider error is reported to the user.

### Ollama streaming and timeout recovery

- Send `/api/chat` requests with `stream: true` and consume newline-delimited JSON events incrementally.
- Append content fragments to an in-memory buffer. A fragment is not a complete suggestion, and partial suggestions are never displayed.
- Use a 10-second connect timeout and the configured local timeout as the read timeout between chunks.
- On normal stream completion, parse and validate the accumulated response once.
- If the connection/read times out or the stream ends prematurely, discard that attempt's buffer and retry the entire generation.
- Never combine fragments from separate attempts. The standard Ollama API does not resume a generation from an arbitrary token.
- Retry up to three total attempts. Do not start a parallel generation while an earlier attempt is still active.

This is a safe restart, not token-level resume.

### OpenRouter

Use the OpenRouter `/chat/completions` endpoint with a bearer API key and a normal non-streaming response for the MVP. No OpenAI SDK is required.

## Retry policy

Retry up to three total attempts for transient failures: connection errors, timeouts, HTTP 429, and HTTP 5xx. Do not retry permanent failures such as invalid credentials, invalid configuration, unsupported models, or invalid model output. Use short bounded backoff delays of one and two seconds. After the final transient failure, report that all three attempts failed.

## Global configuration

Configuration is shared across repositories:

- Windows: `%APPDATA%\\CommitWise\\config.toml`
- Linux: `~/.config/commitwise/config.toml`

The OpenRouter API key is stored in this file for the MVP and must be masked in configuration output. The initial staged-diff limit is **50,000 bytes** and is configurable. The initial local model is `llama3.1`; OpenRouter model and API key must be configured before online use.

## CLI output and user control

Show the selected provider, staged file/size summary, a waiting notice, and exactly three suggestions. The user selects one to copy. If clipboard access is unavailable, show the selected message for manual copying. CommitWise never executes the final commit.

Changes above the hard limit are rejected before contacting the AI provider. The user is asked to split them into smaller commits. No truncation or automatic chunking is performed.

## Platforms and dependencies

- Supported platforms: Windows and Linux.
- Python: 3.15 or newer.
- Runtime dependencies: `requests`, `platformdirs`, `tomlkit`, and `pyperclip`.
- CLI parsing uses standard-library `argparse`.

## Explicitly deferred

- configurable suggestion count;
- macOS support;
- OS credential vault integration;
- automatic diff chunking;
- automatic Git commits or staging;
- additional AI providers;
- configurable commit-message styles;
- advanced interactive configuration wizards.

## Implementation status

1. Global configuration and read-only Git/diff analysis: implemented.
2. Ollama/OpenRouter providers, prompt, validation, and retry orchestration: implemented.
3. Explicit CLI provider selection, config commands, selection/copy workflow: implemented.
4. README and architecture documentation: updated.
5. Cross-platform automated test execution and CI verification: pending.

The MVP should remain intentionally small: build the smallest reliable implementation that fulfills the product contract.
