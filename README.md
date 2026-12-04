# CommitWise

**Commit your code Wisely ...**

**Current version:** `0.2.0`

CommitWise analyzes your Git **staged diff** and suggests three concise, English
[Conventional Commits](https://www.conventionalcommits.org/) messages using an AI model.

It is a commit-message assistant, not a Git automation tool:
- You stage the files yourself.
- CommitWise reads staged changes only.
- You choose one of the three suggestions and copy it.
- You run `git commit` yourself.

CommitWise never stages files, creates commits, resets the index, or changes your
working tree or Git history.

## Features

- Local AI with Ollama, using streamed responses.
- Online AI with OpenRouter.
- Exactly three validated Conventional Commit suggestions.
- Global configuration shared across repositories.
- Staged-diff size limit to help keep commits focused.
- Windows and Linux support.

## Requirements

- Python 3.15 or newer.
- Git installed and available on `PATH`.
- For local mode: [Ollama](https://ollama.com/) installed and running with a model pulled.
- For online mode: an OpenRouter API key and a configured model.

## Installation

```bash
pip install commitwise
```

## Local AI (Ollama)

Start Ollama and download a model, for example:

```bash
ollama pull llama3.1
```

The default local endpoint is `http://localhost:11434`, and the default model is
`llama3.1`. Ollama responses are consumed incrementally. If a stream is interrupted,
CommitWise discards that incomplete attempt and retries the generation from the start
(up to three total attempts); the standard Ollama API does not resume a generation
from an arbitrary token.

Run:

```bash
commitwise --ai-local
```

## Online AI (OpenRouter)

Set your OpenRouter model and API key in the global configuration:

```bash
commitwise config set online.model "your-provider/your-model"
commitwise config set online.api_key "YOUR_OPENROUTER_API_KEY"
```

Then run:

```bash
commitwise --ai-online
```

The API key is masked when configuration is displayed.

## Usage

First, stage the changes you want included:

```bash
git add <files>
```

Choose exactly one provider:

```bash
commitwise --ai-local
```

or:

```bash
commitwise --ai-online
```

CommitWise checks the staged diff against the configured size limit, requests three
suggestions, validates them, and asks you to select one. The selected message is copied
to the clipboard when a clipboard backend is available. You then run the Git commit
command yourself.

If no files are staged, no AI request is made. If the staged diff exceeds the configured
limit, split the changes into smaller commits; CommitWise does not truncate or split
diffs automatically.

## Global configuration

Configuration is stored per user:

- **Windows:** `%APPDATA%\\CommitWise\\config.toml`
- **Linux:** `~/.config/commitwise/config.toml`

Show the configuration (the API key is masked):

```bash
commitwise config show
```

Show the configuration file path:

```bash
commitwise config path
```

Change a setting:

```bash
commitwise config set local.model "qwen2.5-coder"
commitwise config set general.max_diff_size 50000
```

The initial diff-size limit is 50,000 bytes and can be changed.

## Safety and scope

- Only `git diff --cached` data is sent to the selected provider.
- The local and online provider flags are mutually exclusive.
- There is no automatic provider fallback.
- CommitWise does not execute `git add`, `git commit`, `git reset`,
  `git checkout`, `git switch`, or `git restore`.
- Exactly three suggestions are required; invalid model output is rejected.

## Development

Install development dependencies and run the test suite:

```bash
pip install -e ".[dev]"
pytest
```

## Links

- [GitHub repository](https://github.com/hasssan-hasssan/commitwise)
- [PyPI package](https://pypi.org/project/commitwise/)
- [Report an issue](https://github.com/hasssan-hasssan/commitwise/issues)
