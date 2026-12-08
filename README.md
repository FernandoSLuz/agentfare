**English** | [Português (Brasil)](README.pt-BR.md)

<p align="center">
  <img src="docs/images/hero.png" alt="AgentFare banner: know what your AI coding agents cost and route the routine work to cheaper models. A card compares $193.96 spent on invented sessions with $152.42 under the router, which is 21.4% less." width="100%">
</p>

# AgentFare

Know what your AI coding agents cost, and where a cheaper model would have done the job.

[![CI](https://github.com/FernandoSLuz/agentfare/actions/workflows/ci.yml/badge.svg)](https://github.com/FernandoSLuz/agentfare/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.11 or newer](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)
[![Platforms: Linux and macOS](https://img.shields.io/badge/platforms-Linux%20%7C%20macOS-lightgrey.svg)](docs/GETTING-STARTED.md#requirements-and-where-agentfare-reads)
[![Local-first, no telemetry](https://img.shields.io/badge/local--first-no%20telemetry-brightgreen.svg)](docs/HOW-IT-WORKS.md#privacy)
[![Buy me a coffee](https://img.shields.io/badge/buy%20me%20a%20coffee-fernandosluz-FFDD00.svg?logo=buymeacoffee&logoColor=black)](https://www.buymeacoffee.com/fernandosluz)

[Quick start](#quick-start) | [Screenshots](docs/SCREENSHOTS.md) | [Configuration](docs/CONFIGURATION.md#configuration-in-60-seconds) | [Limitations](#limitations) | [FAQ](#faq-and-troubleshooting) | [Documentation](#documentation)

AgentFare reads the session logs that Claude Code, Codex CLI and Gemini CLI already write on your machine and prices each session from its token counts. It shows where a cheaper model would probably have done the job, and it can pick a model for your next task before you start it. Sessions live in a local SQLite file, prices in a YAML table you can edit, and nothing leaves your machine except the optional `agentfare prices --refresh`.

Token prices differ a lot between models. In this repository's price table `gpt-6-astra` costs $10.00 per million input tokens and `gpt-6-luna` costs $0.10, a factor of 100. An agent that stays on its most expensive model for every task pays that rate for small jobs too, so renaming a variable costs the same per token as designing a migration. A spend report gives you the total. AgentFare also estimates how much of it a cheaper model would probably have saved. `advise` looks back over your sessions and re-prices each one on a cheaper model when it looks small enough. `run` looks ahead: it picks a model for a task from the prompt and the size of the repository, shows the pick and an estimated cost, and starts your agent only after you confirm. The savings are estimates and the project is alpha, so read the [Limitations](#limitations) before you act on a number.

![Terminal recording of agentfare init, summary, advise and a run dry run on invented sessions](docs/images/demo.gif)

## Try it in 10 seconds

`agentfare demo` runs the real `summary` and `advise` on 45 invented sessions that ship inside the package, so you need none of your own logs. It never reads your agent folders or `~/.agentfare`, writes only to a temporary directory and opens no network connection. The first line of its output says the data is synthetic.

```sh
uvx --from git+https://github.com/FernandoSLuz/agentfare agentfare demo
```

`uvx` comes with uv ([how to install uv](https://docs.astral.sh/uv/getting-started/installation/)). It runs AgentFare in a throwaway environment and installs nothing. With AgentFare installed (see the [quick start](#quick-start)) the command is `agentfare demo`:

```sh
agentfare demo                          # spend, top 3 pieces of advice, next steps
agentfare demo --keep ./agentfare-demo  # keep the invented data to explore it
agentfare demo --report week.html       # also write the report of the demo week
```

## Quick start

Three steps: install it, run `agentfare init` once, then look at your bill and your savings. You need Python 3.11 or newer, Linux or macOS, and at least one of Claude Code, Codex CLI or Gemini CLI with some history.

### 1. Install

AgentFare is not on PyPI yet, so every command below installs it from GitHub, which needs git on your machine. uv is the quickest way: it keeps AgentFare in its own environment, puts `agentfare` on your PATH and can fetch a Python 3.11 or newer when yours is older ([how to install uv](https://docs.astral.sh/uv/getting-started/installation/)).

```sh
uv tool install git+https://github.com/FernandoSLuz/agentfare
agentfare --version
```

[docs/GETTING-STARTED.md](docs/GETTING-STARTED.md#1-install) has the installs with pipx, with pip and from a clone, what to do when the shell answers `command not found`, and how to update and uninstall.

### 2. Set up with agentfare init

Run this once. It finds the log folders of the three agents, says what it found, reads the logs into a local database and prints your total and the biggest saving it sees. On a large history the read takes about a minute.

```sh
agentfare init
```

Before it reads anything, `init` prints the folders it will look at and says that it stores only metadata and token counts, never prompts, replies or file contents, and that it changes nothing in those folders. It is safe to run again: only new or changed logs are read, and an existing config file is never overwritten.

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

`summary` adds up what you spent. `advise` lists the sessions where a cheaper model would probably have done the job, with a one-line reason each. `report` writes the page you can post or keep. `run --dry-run` shows what the router would choose for a task before you start it; without `--dry-run` it asks for confirmation and then starts your agent with that model. The [screenshots](docs/SCREENSHOTS.md) show what each one prints, and [Configuration in 60 seconds](docs/CONFIGURATION.md#configuration-in-60-seconds) covers the settings people change first.

## What you get

* One command, `agentfare init`, finds your agents' log folders, reads them and prints your total. `agentfare doctor` checks the install, the config, the folders, the database and the prices, and gives a fix for every line that is not ok.
* It prices each session from its token counts, in integer micro-cents, from a YAML table that records the source page and the date of every price. You can override any price.
* Money belongs to the moment it was spent. A session that runs across midnight or a week boundary is split between the days and weeks it ran in, so `summary`, `sessions`, `models`, `advise` and `report` agree for the same period.
* `advise` re-prices each past session on a cheaper model when it looks small enough, with the signals behind the call in one line. `run` picks a model for the next task and starts your agent only after you confirm. Both use a few thresholds you can read and change in the config, and neither uses a model.
* A weekly report as GitHub markdown or one self-contained HTML page in a light and a dark theme.
* A model with no verified price is left out of every dollar total and named in a warning, so a total never hides a gap.
* `--json` on every reporting command, with stable keys and money as `{"cents": ..., "ucents": ...}`. Output that is not a terminal has no colour codes.
* Local only. Sessions go to a SQLite file, no telemetry exists, and `agentfare prices --refresh` is the only command that opens a connection.
* `run` works with any agent command, not just the three whose logs it can read. Add your own under `agents:` in the config.

## Limitations

AgentFare's numbers are estimates. Read this list before you act on one.

* The savings are estimates. They re-price the same token counts on another model, so tokenizers, retries, thinking and caching can move the real cost either way. Answer quality is not measured at all. See [What the router does not measure](docs/CONFIGURATION.md#what-the-router-does-not-measure).
* Dollar amounts are the provider's API list prices applied to the tokens in your logs. On a flat subscription they show what the same usage would cost through the API, which helps you compare sessions and models and is not your bill.
* `advise` compares prices and does not check what your agent can run. By default it compares the light and medium sessions of every agent with `gpt-6.1-sol`, which an agent from another vendor normally cannot run. Point `router.recommend` at a model your own agent supports (see [Tuning](docs/CONFIGURATION.md#tuning)).
* The default thresholds are the rounded terciles of 470 sessions with prompts from one machine (Claude Code and Codex CLI). Check them against your own distribution before you trust the tiers.
* Sub-agent threads dominate Codex session counts. On the machine the defaults were calibrated on, 87% of 2,170 Codex sessions were sub-agent or auto-review threads that nobody prompted. They are in the totals, and you did not choose their model.
* Prices are a snapshot: every row carries the date it was read, the oldest 2026-09-30, and some of them expire on named dates (see [Pricing sources](docs/PRICES.md#pricing-sources)).
* Claude bills some calls it never writes to the session log, such as title generation, summaries and compaction, so short Claude sessions can read low. Web search requests ($0.01 each) are not priced either.
* Calls that Gemini CLI makes outside the chat (its router, compaction summaries, web tools) are not in its session files and so not in the totals.
* `codex-auto-review` has no published price, so its spend stays out of every dollar total until you price it yourself.
* Long-context surcharges, fast mode, batch and regional pricing and cache storage fees are not modelled. The table stores the base tier.
* The author has only used AgentFare on Linux. CI runs the test suite on Ubuntu and macOS, and macOS has not been tried by hand. Windows is not a target.

[docs/LIMITATIONS.md](docs/LIMITATIONS.md) has the rest of the list: speed and freshness, platforms and project status, and the finer points.

## Documentation

| Page | What is in it |
|---|---|
| [docs/GETTING-STARTED.md](docs/GETTING-STARTED.md) | The quick start in full, the requirements and where AgentFare reads, and the supported agents |
| [docs/SCREENSHOTS.md](docs/SCREENSHOTS.md) | Where the money went, where a cheaper model would have done the job, picking a model before the task starts, and the weekly report |
| [docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md) | The diagram, privacy, money attributed to when it was spent, money as an integer, and unverified prices |
| [docs/COMMANDS.md](docs/COMMANDS.md) | The command reference with example output, and using it with any agent, in scripts and in CI |
| [docs/CONFIGURATION.md](docs/CONFIGURATION.md) | Configuration in 60 seconds, how the router decides, every config key, what the router does not measure, and tuning |
| [docs/PRICES.md](docs/PRICES.md) | The price table, overriding prices and checking the prices |
| [docs/LIMITATIONS.md](docs/LIMITATIONS.md) | Every known limitation |
| [docs/FAQ.md](docs/FAQ.md) | `agentfare doctor` and the answers to the common problems |
| [docs/ROUTING.md](docs/ROUTING.md) | The exhaustive tables of the router and the story of how the defaults were calibrated |
| [docs/PRICING-SOURCES.md](docs/PRICING-SOURCES.md) | What was read where for the price table, and what is ambiguous |
| [docs/LOG-FORMATS.md](docs/LOG-FORMATS.md) | The record types, the token mapping, the de-duplication rules and the quirks of each log format |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | The module map and the invariants |
| [docs/DEMO.md](docs/DEMO.md) | The demo data, the images and the GIF, and how to draw them again |

## FAQ and troubleshooting

Start with `agentfare doctor`. It checks the install, the config, the log folders, the database, the price table and your environment, prints `ok`, `warn` or `fail` for each, and gives a concrete fix for every line that is not `ok`. It only looks: it opens no log file, writes nothing and uses no network. [docs/FAQ.md](docs/FAQ.md) has the answers to the common problems.

If none of this helps, [open an issue](https://github.com/FernandoSLuz/agentfare/issues/new/choose) and paste `agentfare doctor --json` with your user name replaced. Never paste your logs.

## Contributing, security and changelog

* [CONTRIBUTING.md](CONTRIBUTING.md) covers the dev setup, the tests, the invariants, and how to add a model price, a parser or a command. A change to the output, the price table or the config defaults also needs `python tests/test_readme.py --write`, which rebuilds the generated tables and the output blocks of the pages in `docs/`.
* [docs/DEMO.md](docs/DEMO.md) describes the demo data, the images and the GIF, and how to draw them again.
* [SECURITY.md](SECURITY.md) says how to report a vulnerability privately. [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) sets the ground rules for the project's spaces.
* [CHANGELOG.md](CHANGELOG.md) lists what changed in each release.

## License

AgentFare is released under the MIT license, see [LICENSE](LICENSE).

<!-- public-repo-support:start -->
Support this project: [Buy me a coffee](https://www.buymeacoffee.com/fernandosluz).
<!-- public-repo-support:end -->
