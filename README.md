<p align="center">
  <img src="https://raw.githubusercontent.com/hasssan-hasssan/commitwise/master/docs/assets/commitwise-banner.png" alt="CommitWise Banner" width="100%"  style="border-radius: 5px">
</p>

# CommitWise

**Commit your code Wisely ...**

[![PyPI version](https://img.shields.io/pypi/v/commitwise)](https://pypi.org/project/commitwise/)
[![Python](https://img.shields.io/badge/python-3.15%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

CommitWise is an AI-powered command-line assistant that turns your **Git staged changes** into three clear, English [Conventional Commit](https://www.conventionalcommits.org/) message suggestions.

Choose the AI provider that fits your workflow:
- **Local:** run a model on your machine with [Ollama](https://ollama.com/).
- **Online:** generate suggestions with a model available through [OpenRouter](https://openrouter.ai/).

> **You stay in control.** CommitWise suggests commit messages; it never creates commits or changes your Git repository.

## Why CommitWise?

Writing a good commit message takes attention away from the code you're working on. CommitWise reads the changes you've already staged, asks your selected AI provider for three alternatives, validates their format, and lets you choose the one you want.

- **Three suggestions, one staged diff:** every suggestion describes the complete staged change set, not an individual file.
- **Your choice of AI:** use Ollama locally or OpenRouter online.
- **Conventional Commits:** suggestions follow the Conventional Commits header format.
- **Safe by design:** Git access is read-only; you decide what gets committed.
- **Local secret detection:** scans newly added staged-diff lines for likely credentials before any AI provider is created or contacted.
- **Global settings:** configure providers once and reuse the settings across repositories.
- **Staged-change preview:** review changed files, insertions, deletions, and diff size before any AI request.
- **Environment diagnostics:** run `commitwise doctor` to check Python, Git, repository, configuration, and provider readiness.
- **Focused changes:** a configurable diff-size limit helps keep commits manageable.
- **Flexible prompt styles:** choose a built-in or custom style-only profile without weakening CommitWise's output and safety rules.
- **Local history:** review previous suggestions in a readable timeline or export them as JSON; staged diffs are never stored.
- **Shell completion:** command and subcommand completion for Bash, Zsh, and PowerShell.

## Quick start

### 1. Requirements

- Python **3.15 or newer**
- Git installed and available on your `PATH`
- One configured AI provider:
  - Ollama running locally with a model downloaded, or
  - an OpenRouter API key and model name

### 2. Install

```bash
pip install commitwise
```

### 3. Stage your changes and generate suggestions

Stage the files you want to describe:

```bash
git add <files>
```

Then choose **one** provider:

```bash
commitwise --ai-local
```

or:

```bash
commitwise --ai-online
```

Before contacting an AI provider, CommitWise displays a staged-change preview with the file list, insertion/deletion counts, and diff size. Confirm with `y` to continue; the default is to cancel. The selected message is copied to your clipboard when a clipboard backend is available. Review it, then run the Git commit command yourself.

### Preview and diagnostics

Every generation starts with a summary of the staged snapshot. Unstaged changes are excluded. If you decline the preview, no secret scan or AI request is started. Binary changes are identified in the preview and then blocked by the safety scanner. The configured diff-size limit remains a hard stop; CommitWise never truncates or splits a diff.

Run the read-only environment checker at any time:

```bash
commitwise doctor
```

The doctor reports **PASS**, **WARN**, and **FAIL** for Python, Git, repository detection, global configuration, Ollama connectivity/model availability, and OpenRouter configuration/credentials. It does not create or modify the global configuration. Provider connectivity checks use short timeouts; an unavailable optional provider is reported as a warning, while invalid OpenRouter credentials are a failure.

## Choose a provider

### Local AI with Ollama

Start Ollama and download a model. For example:

```bash
ollama pull llama3.1
```

The default local endpoint is `http://localhost:11434`, and the default model is `llama3.1`.

Run CommitWise:

```bash
commitwise --ai-local
```

Ollama responses are streamed while they are generated. If a stream is interrupted, CommitWise discards the incomplete response and retries the generation from the beginning. It makes up to three total attempts; it does not attempt token-level resume.

### Online AI with OpenRouter

Configure your OpenRouter model and API key:

```bash
commitwise config set online.model "your-provider/your-model"
commitwise config set online.api_key "YOUR_OPENROUTER_API_KEY"
```

Then run:

```bash
commitwise --ai-online
```

The API key is stored in your per-user configuration file and masked when configuration is displayed. Treat that file as sensitive and do not share it.

## Terminal colors

CommitWise uses restrained semantic colors for interactive terminal output:
blue for section headings, green for success, yellow for warnings/prompts, and red for errors. Colors are automatically disabled when output is redirected or piped.

Disable colors explicitly with:

```bash
commitwise --no-color --ai-local
```

You can also set the standard `NO_COLOR` environment variable to disable colors for all CommitWise commands:

**Bash / Zsh**
```bash
export NO_COLOR=1
```

**PowerShell**
```powershell
$env:NO_COLOR = "1"
```

Machine-readable JSON and shell-completion output are never decorated with terminal color codes.

## Configuration

Settings are stored globally for your user account, so you do not need to configure every repository separately.

| Platform | Configuration path |
| --- | --- |
| Windows | `%APPDATA%\\CommitWise\\config.toml` |
| Linux | `~/.config/commitwise/config.toml` |

Show the current configuration (with secrets masked):

```bash
commitwise config show
```

Show the configuration file location:

```bash
commitwise config path
```

Validate the current configuration or reset it to defaults:

```bash
commitwise config validate
commitwise config reset
```

Change a setting:

```bash
commitwise config set local.model "qwen2.5-coder"
commitwise config set general.max_diff_size 50000
```

The default staged-diff limit is **50,000 bytes**. If the staged diff exceeds the configured limit, CommitWise stops before contacting the AI provider and asks you to split the work into smaller commits.

## Commit message history

Every generation is recorded locally with its timestamp, provider, model, three suggestions, and selected suggestion. Staged diffs are never stored.

Show history in the default compact timeline view:

```bash
commitwise history show
```

Export the same records as machine-readable JSON:

```bash
commitwise history show --json
```

Limit the number of displayed/exported records with `--limit`:

```bash
commitwise history show --limit 10
```

Clear the local history:

```bash
commitwise history clear
```

## Prompt profiles

CommitWise includes three built-in prompt profiles:

- `balanced` — clear descriptions with a concise scope when useful.
- `concise` — the shortest accurate subject.
- `descriptive` — a slightly more descriptive subject when supported by the diff.

List profiles and see which one is active:

```bash
commitwise profile list
commitwise profile show
```

Select a built-in profile:

```bash
commitwise profile use concise
```

Create and select a custom style-only profile:

```bash
commitwise profile create my-style "Prefer concise, direct wording."
commitwise profile use my-style
```

Delete a custom profile:

```bash
commitwise profile delete my-style
```

Custom profiles can influence wording style only. They cannot override security instructions, the required output format, the three-suggestion contract, or application-side validation.

## Shell completion

CommitWise can print completion scripts for Bash, Zsh, and PowerShell:

```bash
commitwise completion bash
commitwise completion zsh
commitwise completion powershell
```

Append the generated script to the corresponding shell startup file, then restart the shell:

**Bash**
```bash
commitwise completion bash >> ~/.bashrc
```

**Zsh**
```zsh
commitwise completion zsh >> ~/.zshrc
```

**PowerShell**
```powershell
commitwise completion powershell | Out-String | Add-Content $PROFILE
```

## Commit message history

Every successful generation is recorded locally with its timestamp, provider, model, three suggestions, and selected suggestion. Staged diffs and source contents are never stored.

Show the newest records in a readable timeline:

```bash
commitwise history show
```

Export records as JSON or limit the number shown:

```bash
commitwise history show --json
commitwise history show --limit 10
```

Clear the local history:

```bash
commitwise history clear
```

## Safety and behavior

CommitWise is intentionally limited to suggesting messages:

- It reads **staged changes only**; unstaged working-tree changes are not included.
- It does not run `git add`, `git commit`, `git reset`, `git checkout`, `git switch`, or `git restore`.
- It does not stage, commit, reset, or otherwise modify your working tree, index, refs, or Git history.
- If nothing is staged or the staged diff is empty, it stops without making an AI request.
- The local and online flags are mutually exclusive. There is no automatic provider fallback.
- It requests exactly three single-line Conventional Commit suggestions and rejects structurally invalid output.
- It does not truncate or automatically split large diffs.
- Before contacting an AI provider, it scans added staged-diff lines for likely API keys, tokens, private keys, and credential assignments. If a likely secret is found, generation is blocked; the report includes the file, line, and category but never the matched value.
- Binary staged diffs are blocked because their contents cannot be inspected safely by this scanner.

Secret detection is heuristic: it reduces the risk of accidentally sending common credentials, but it cannot guarantee detection of every secret. Review staged changes before generating suggestions.

Always review the generated message before using it. AI suggestions can be imperfect, especially when the change itself is ambiguous.

## Development

Clone the repository, install the development dependencies, and run the test suite:

```bash
git clone https://github.com/hasssan-hasssan/commitwise.git
cd commitwise
python -m pip install -e ".[dev]"
python -m pytest -q
```

The CI workflow runs the unit tests on Windows and Linux with Python 3.15 and builds the package to smoke-test the installed CLI, including the doctor command.

## Project links

- [Source code](https://github.com/hasssan-hasssan/commitwise)
- [Changelog](CHANGELOG.md)
- [Architecture overview](docs/architecture.md)
- [Report a bug or request a feature](https://github.com/hasssan-hasssan/commitwise/issues)

---

**Commit your code Wisely ...**
