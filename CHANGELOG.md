# Changelog

All notable changes to AgentFare are written here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the version numbers follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html). While the major version is 0, a minor release may change behaviour, and this file says so when it does.

## [Unreleased]

### Added

- CI runs by itself once a week on `main` (Mondays at 06:17 UTC), and not only on pushes and pull requests, so a release of a dependency that breaks the suite shows within a week. `CONTRIBUTING.md` lists the limits GitHub sets on a scheduled run: only the default branch, turned off after 60 days without activity in a public repository, and delayed or dropped when GitHub's load is high.

### Changed

- The README is short, at most 150 lines in each language. Its long sections moved to pages of `docs/` with their text unchanged, and each page has a Brazilian Portuguese twin (`docs/NAME.pt-BR.md`): `GETTING-STARTED.md`, `SCREENSHOTS.md`, `HOW-IT-WORKS.md`, `COMMANDS.md`, `CONFIGURATION.md`, `PRICES.md`, `LIMITATIONS.md` and `FAQ.md`. A link to a section of the README that moved needs the page now: `README.md#privacy`, for example, is `docs/HOW-IT-WORKS.md#privacy`. The README keeps a short form of `#quick-start`, `#limitations` and `#faq-and-troubleshooting`.
- CI builds the wheel and the sdist and checks what is in them in every job. The 11 tests that do it are skipped where setuptools 77 or newer cannot be imported, and they were skipped in eight of the ten jobs: only the two on Ubuntu with Python 3.11 ran them. Every job installs `setuptools>=77` now, and `CONTRIBUTING.md` says how to run those tests on your machine.
- Dependabot no longer proposes updates to `constraints-min.txt`. The file pins the oldest supported versions, so a newer version there is a higher floor, which is decided by hand together with `pyproject.toml`.
- The price table knows `claude-fable-5-2` and `claude-haiku-5-5`, read on the Anthropic pricing page on 2026-12-07 with their Bedrock spellings as aliases. Their spend was left out before and named in a warning. `claude-haiku-5-5` is priced by prompt length: the row holds the price for prompts up to 100,000 tokens, and a longer prompt, which costs five times as much, is under-counted (`docs/PRICING-SOURCES.md`).
- The price table knows `gpt-6.2-astra`, `gpt-6.2-sol` and `gpt-6.1-terra`, read on the OpenAI pricing page on 2026-12-08. The first and the last were in real Codex logs, where their spend was left out and named in a warning; `gpt-6.2-sol` is the model the Codex docs name for everyday coding. The row of `gpt-6-luna` keeps its price and now cites the Markdown view of the page, the one that still shows it, so `agentfare prices --refresh` confirms it again. `gpt-5.6-sol` still holds its promotional price: the promotion has ended, and the list price would also reprice the sessions from the promotion (`docs/PRICING-SOURCES.md`).

### Fixed

- The signal tests can no longer hang on a signal that arrives just before their stand-in agent falls asleep. The stand-in said it was ready and then called `time.sleep(30)` once, and the test signals it at that moment. Python only records a signal that lands after the interpreter last looked for signals and before the sleep starts in the kernel, and runs the handler when the sleep returns: thirty seconds later, while the test gives up after ten. The stand-in now sleeps a tenth of a second at a time, so the handler runs within one step. This is the likely cause of a failure seen once in CI, on macOS with Python 3.12, which was not reproduced on macOS. If one of these tests gives up again, its message now shows what the agent had written, which tells a handler that never ran from a wrapper that did not end. AgentFare itself is unchanged.
- The test suite passes inside a git worktree. There `.git` is a file and not a folder, and the test that asks the sdist for every file at the root of the tree took it for one of them. It now leaves out what belongs to git itself (`.git` and `.gitignore`) and asks for every other file as before.
- The test suite passes again with the dependencies pip resolves today (typer 0.29.3 and rich 15.0.0 on 2026-12-07). One test depended on where typer wraps the description of an option in `--help`, which moved when typer 0.29.0 added a type column. Another depended on click's sentence for an option that does not exist, which click 8.4.0 reworded and which typer 0.24 and 0.25 show as click writes it. AgentFare itself is unchanged, and so are the dependency floors.

## [0.1.0] - 2026-09-30

The first public release. It is alpha: the commands, the `--json` keys and the database schema are tested and in use, and rough edges are likely. The README lists the known limitations under [Limitations](README.md#limitations): the savings are estimates, some calls an agent never logs are not counted, and AgentFare has been used on Linux only.

### Added

- Parsers for the session logs of Claude Code (checked against 2.1.284), Codex CLI (0.159.0) and Gemini CLI (0.60.0). Each one maps its agent's counters onto the same five token buckets, removes responses the agent logged twice and keeps no prompt, reply, tool input or output, or file content. The Gemini CLI parser was written from the CLI's own source, because no real conversation was available.
- A local SQLite database (schema version 3) with incremental ingest. A database from an older release is upgraded in place, and one from a newer release is refused and left alone. Everything AgentFare creates is private to the user: directories are `0700`, files are `0600`, and nothing is written through a planted symbolic link.
- Money as integer micro-cents, attributed to the 15-minute slot in which it was spent, so a session that runs across midnight or a week boundary is split between the days and weeks it ran in and every command shows the same total for the same period.
- A price table in YAML with the source page and the date of every price, the word `unverified` for a price the provider's page did not confirm, a user override file, and `agentfare prices --refresh`, which compares the table with the official pages and edits nothing. A model without a verified price stays out of every dollar total and is named in a warning.
- The commands `init`, `doctor`, `demo`, `ingest`, `config`, `summary`, `sessions`, `models`, `advise`, `run`, `report` and `prices`.
- `agentfare init`, a one-minute setup that finds the log folders of the three agents, reads them once and prints the total, the biggest saving and what to run next. `agentfare doctor`, a read-only checklist of the install, the config, the log folders, the database, the price table and the environment, with a fix for every line that is not ok. `agentfare demo`, which runs the real commands on 45 invented sessions packaged with AgentFare, with no log of the user's own and no network.
- `agentfare advise`, which scores each past session on five signals and re-prices it on a cheaper model when the session looks small enough, and `agentfare run`, which picks a model for a task from its prompt, the size of the repository and three families of keywords, shows the estimate against the usual model and starts the agent only after a confirmation. Every threshold, keyword and model is in the config.
- A weekly report as GitHub markdown or as one self-contained HTML page with no script and no network reference, in a dark and a light theme and with a phone layout. Project names appear as `Project A`, `Project B` unless `--show-projects` is given.
- `--json` on every reporting command with stable keys. Output that is not a terminal has no colour codes. Tab completion is available on request with `--install-completion`.
- Installation from GitHub with uv, pipx or pip, and from a clone.
- Documentation in English and Brazilian Portuguese (`README.md` and `README.pt-BR.md`), with screenshots, a GIF and a diagram drawn from the demo data, and `docs/` with the architecture, the log formats, the routing rules, the price sources and the demo.
- A test suite of more than 4,000 tests. It covers the parsers on synthetic logs in each agent's real format, the figures of the sample sessions worked out by hand, hostile files and YAML, the rule that no module but `pricefetch.py` can reach the network, and every figure, command and link in the README.
- Continuous integration on Ubuntu and macOS for Python 3.11 to 3.14, a job that installs the oldest supported dependencies, and a job that builds the sdist and the wheel and runs the suite from the unpacked sdist.
- Community files: a security policy, a code of conduct, issue forms for bugs and feature requests, a pull request template and Dependabot updates for GitHub Actions and pip.

[Unreleased]: https://github.com/FernandoSLuz/agentfare/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/FernandoSLuz/agentfare/releases/tag/v0.1.0
