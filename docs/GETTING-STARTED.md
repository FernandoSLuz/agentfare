**English** | [Português (Brasil)](GETTING-STARTED.pt-BR.md)

# Getting started

## Quick start

Three steps: install it, run `agentfare init` once, then look at your bill and your savings. You need Python 3.11 or newer, Linux or macOS, and at least one of Claude Code, Codex CLI or Gemini CLI with some history.

### 1. Install

AgentFare is not on PyPI yet, so every command below installs it from GitHub, which needs git on your machine. uv is the quickest way: it keeps AgentFare in its own environment, puts `agentfare` on your PATH and can fetch a Python 3.11 or newer when yours is older ([how to install uv](https://docs.astral.sh/uv/getting-started/installation/)).

```sh
uv tool install git+https://github.com/FernandoSLuz/agentfare
```

pipx does the same job:

```sh
pipx install git+https://github.com/FernandoSLuz/agentfare
```

With plain pip, use a virtual environment (many systems refuse a system-wide pip install) and activate it whenever you want to run AgentFare:

```sh
python3 -m venv ~/.venvs/agentfare
. ~/.venvs/agentfare/bin/activate
pip install git+https://github.com/FernandoSLuz/agentfare
```

Check that it runs:

```sh
agentfare --version
```

If the shell answers `command not found`, the folder the installer uses is not on your PATH. `uv tool update-shell` or `pipx ensurepath` fixes it, then open a new terminal. Until then run `~/.local/bin/agentfare`, where uv and pipx put the command by default. With the pip install, activate its environment or run `~/.venvs/agentfare/bin/agentfare`.

Contributors install from a clone instead. [CONTRIBUTING.md](../CONTRIBUTING.md) has the full dev setup.

```sh
git clone https://github.com/FernandoSLuz/agentfare
cd agentfare
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
```

To update, run the line that matches how you installed it. A database written by an older release is upgraded in place the next time a command opens it.

```sh
uv tool upgrade agentfare
pipx upgrade agentfare
pip install --upgrade git+https://github.com/FernandoSLuz/agentfare
```

To uninstall:

```sh
uv tool uninstall agentfare
pipx uninstall agentfare
pip uninstall agentfare
```

Uninstalling leaves `~/.agentfare` (your database and config) where it is. The [FAQ](FAQ.md) says how to delete it.

Tab completion is off until you ask for it. `agentfare --install-completion` installs it for your current shell by editing that shell's startup files, and `agentfare --show-completion` prints the script instead so you can place it yourself. No other command touches a shell file.

### 2. Set up with agentfare init

Run this once. It finds the log folders of the three agents, says what it found, reads the logs into a local database and prints your total and the biggest saving it sees. On a large history the read takes about a minute.

```sh
agentfare init
```

![Terminal screenshot of agentfare init on invented logs: the Claude Code, Codex CLI and Gemini CLI folders it found, 45 log files read, $193.96 spent, a possible saving of $41.55 and the next steps](images/init.png)

The screenshot is `init` on the invented sessions of the demo. Yours shows your own folders and numbers. Before it reads anything, `init` prints the folders it will look at and says that it stores only metadata and token counts, never prompts, replies or file contents, and that it changes nothing in those folders. It is safe to run again: only new or changed logs are read, and an existing config file is never overwritten.

```sh
agentfare init --dry-run        # only look, change nothing
agentfare init --write-config   # also write ~/.agentfare/config.yaml
agentfare doctor                # check the setup, get a fix for what is off
```

AgentFare works without a config file, so `--write-config` is optional. If `init` finds no sessions it says so and points to `agentfare doctor` (what is wrong and how to fix it), to `sources` in the config (where to look when your agent keeps its logs elsewhere) and to `agentfare demo`.

### 3. See your bill and your savings

```sh
# spend by model, project and day
agentfare summary
# where a cheaper model would have done the job
agentfare advise
# the weekly report as one self-contained page
agentfare report --format html -o week.html
# the model the router picks for a task, without starting anything
agentfare run --dry-run -- claude -p "fix the typo in the README"
```

`summary` adds up what you spent. `advise` lists the sessions where a cheaper model would probably have done the job, with a one-line reason each. `report` writes the page you can post or keep. `run --dry-run` shows what the router would choose for a task before you start it; without `--dry-run` it asks for confirmation and then starts your agent with that model. The [screenshots](SCREENSHOTS.md) show what each one prints, and [Configuration in 60 seconds](CONFIGURATION.md#configuration-in-60-seconds) covers the settings people change first.

## Requirements and where AgentFare reads

* Python 3.11 or newer. The test suite has been run on 3.11, 3.12 and 3.14, and CI covers 3.11 to 3.15.
* Linux or macOS. CI runs on Ubuntu and macOS, and the author has only used it on Linux (see [Limitations](LIMITATIONS.md)).
* One or more of Claude Code, Codex CLI or Gemini CLI, with session history on the same machine. `agentfare run` also needs the agent's command on your PATH.
* Four runtime dependencies: Typer, Rich, PyYAML and Jinja2. The database is the SQLite in Python's standard library.

AgentFare scans these folders, recursively:

| Agent | Default folders | Moved with |
|---|---|---|
| Claude Code | `~/.claude/projects` | `CLAUDE_CONFIG_DIR` (its `projects` folder) |
| Codex CLI | `~/.codex/sessions` and `~/.codex/archived_sessions` | `CODEX_HOME` (`sessions` and `archived_sessions`) |
| Gemini CLI | `~/.gemini/tmp` | `GEMINI_CLI_HOME` (`.gemini/tmp` below it) |

A `sources:` entry in the config replaces these for an agent ([Configuration in 60 seconds](CONFIGURATION.md#configuration-in-60-seconds)). It reads files only, and never changes anything in those folders. Its own data lives in `~/.agentfare` (`AGENTFARE_HOME` or `--home` moves it).

## Supported agents

These are the versions the parsers were written against. [docs/LOG-FORMATS.md](LOG-FORMATS.md) has the record types, the token mapping, the de-duplication rules and the quirks of each format.

| Agent | Version | Where the logs are | One file is |
|---|---|---|---|
| Claude Code | 2.1.284 | `~/.claude/projects/<encoded-cwd>/<session-uuid>.jsonl` | One session, with its sub-agent transcripts merged in |
| Codex CLI | 0.159.0 | `~/.codex/sessions/YYYY/MM/DD/rollout-<timestamp>-<thread-uuid>.jsonl` and `~/.codex/archived_sessions/` | One thread, including sub-agent and auto-review threads |
| Gemini CLI | 0.60.0 | `~/.gemini/tmp/<project>/chats/session-<UTC minute>-<first 8 characters of the session id>.jsonl` | One session, with its sub-agent transcripts merged in |

The Claude Code and Codex CLI parsers were built and checked against real logs of these versions (204 Claude Code sessions and 2,170 Codex threads on one machine). The Gemini CLI parser follows the CLI's own source and session recorder, because the only real Gemini logs available held no conversations. Its token handling is therefore checked against that source and the synthetic fixtures only.

A custom agent can be routed with `agentfare run`, but its logs cannot be read without a parser: [docs/LOG-FORMATS.md](LOG-FORMATS.md#adding-an-agent) shows how to add one.
