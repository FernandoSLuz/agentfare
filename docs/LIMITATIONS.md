**English** | [Português (Brasil)](LIMITATIONS.pt-BR.md)

# Limitations

AgentFare's numbers are estimates. Read this list before you act on one.

## What the numbers mean

* The savings are estimates. They re-price the same token counts on another model, so tokenizers, retries, thinking and caching can move the real cost either way. Answer quality is not measured at all. See [What the router does not measure](CONFIGURATION.md#what-the-router-does-not-measure).
* Dollar amounts are the provider's API list prices applied to the tokens in your logs. On a flat subscription they show what the same usage would cost through the API, which helps you compare sessions and models and is not your bill.
* `advise` compares prices and does not check what your agent can run. By default it compares the light and medium sessions of every agent with `gpt-6.1-sol`, which an agent from another vendor normally cannot run. Point `router.recommend` at a model your own agent supports (see [Tuning](CONFIGURATION.md#tuning)).
* The default thresholds are the rounded terciles of 470 sessions with prompts from one machine (Claude Code and Codex CLI). Check them against your own distribution before you trust the tiers.
* Sub-agent threads dominate Codex session counts. On the machine the defaults were calibrated on, 87% of 2,170 Codex sessions were sub-agent or auto-review threads that nobody prompted. They are in the totals, and you did not choose their model.
* Prices are a snapshot: every row carries the date it was read, the oldest 2026-09-30, and some of them expire on named dates (see [Pricing sources](PRICES.md#pricing-sources)).

## What is not counted

* Claude bills some calls it never writes to the session log, such as title generation, summaries and compaction, so short Claude sessions can read low. Web search requests ($0.01 each) are not priced either.
* Calls that Gemini CLI makes outside the chat (its router, compaction summaries, web tools) are not in its session files and so not in the totals.
* `codex-auto-review` has no published price, so its spend stays out of every dollar total until you price it yourself.
* Codex can compress the logs of threads it has not written to for a week (`.jsonl.zst`). AgentFare reads them with `compression.zstd` on Python 3.14 or newer and with `backports.zstd` on Python 3.11 to 3.13. When neither is installed it finds them, warns how many it left out, and their sessions are missing from every total (see [Codex CLI](LOG-FORMATS.md#codex-cli)).
* A line of a Codex log longer than 128 MiB is not read whole: only its time counts. The longest line found so far is the 75 MiB output of a tool call (see [Codex CLI](LOG-FORMATS.md#codex-cli)).
* Long-context surcharges, fast mode, batch and regional pricing and cache storage fees are not modelled. The table stores the base tier.

## Speed and freshness

* The first ingest of a large history takes about a minute. Later ones read only the files that changed.
* `run` never ingests, so its token budget and its baseline (the model with the most spend in the last 30 days of the database) are as current as your last `agentfare ingest`. The baseline is also not always what you would have run for this particular task.
* A long session is split by the timestamp of each response into 15-minute slots, and each slot belongs to the day and week it falls in, so a period view of a session that crosses midnight or a week boundary shows only its share.

## Platforms and project status

* The Gemini CLI parser is verified against the CLI's source and its session recorder, not against real conversations.
* The author has only used AgentFare on Linux. CI runs the test suite on Ubuntu and macOS, and macOS has not been tried by hand. Windows is not a target. Commit `5aa2e29` added cross-OS fallbacks for POSIX file flags (`O_NOFOLLOW`, `O_NONBLOCK`, `fchmod`), signals (`SIGQUIT`, `SIGHUP`), `/dev/tty`, read-only SQLite URIs and executable extensions, but Windows is not in the CI matrix, `tzdata` is not declared in `pyproject.toml` (named IANA time zones need `tzdata` installed on Windows), the test suite still relies on POSIX-only checks (`os.geteuid`, `termios`, `os.mkfifo`, `socket.sendmsg`, `0600`/`0700` modes), and real Windows agent logs have not been tested.
* AgentFare is not on PyPI yet. Install it from GitHub, a wheel or a clone.
* The version is 0.2.0 and the project is alpha. The database schema is versioned and upgraded in place, the price table is dated per row, and the `--json` keys are what scripts should read.

<details>
<summary>Finer points: time zones, rounding, duplicate files and the cross-check against Claude Code's own cost</summary>

* The counters of a session (tool calls, files, prompts, active time) and its score stay whole-session, so one week's share of a long session can look large next to a short count of tool calls. A response with no usable timestamp counts when the session started.
* Days and weeks follow the `timezone` of the config, so a weekly total can differ from the same week in another zone. If `timezone: local` cannot be read as a zone with daylight-saving rules, AgentFare warns and uses today's UTC offset all year, so a day near a clock change can land on the wrong date.
* Each (session, model, slot) is priced and rounded on its own. With a price that is a fraction of a micro-cent per token (for example $0.075 per million) the sum of the slots can differ from pricing the whole session at once by at most half a micro-cent per slot, far below a cent.
* When the same session sits in two log files that no parser merges, such as an archived log and its live copy, only the copy with the most tokens is stored. If the copies hold different parts of the session, it reads low. A warning counts these sessions.
* Gemini CLI's `prompts` count can run high, because the CLI replays history as plain user messages in some situations.
* The Claude parser was cross-checked against Claude Code's own numbers. Some session files hold `cost-state` records with Claude's token totals and its own cost, which AgentFare ignores. On the 44 (session, model) pairs of one machine that have both, 16 agree exactly, 27 within 1% and 38 within 10%. Of the 17 pairs whose four token buckets each agree within 1%, the price computed here equals `costUSD` to the micro-cent in 16 and within 0.1% in the other.

</details>
