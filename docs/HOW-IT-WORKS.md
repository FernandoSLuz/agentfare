**English** | [Português (Brasil)](HOW-IT-WORKS.pt-BR.md)

# How it works

![Diagram: the session logs of Claude Code, Codex CLI and Gemini CLI are read by one parser per agent into a local SQLite database of token counts, priced with a YAML table, and shown by summary, advise, run and report. Everything stays on your machine.](images/how-it-works.png)

[The same diagram as SVG](images/how-it-works.svg). Each parser reads one log file line by line, skips lines it cannot read and record types it does not know, removes responses the agent logged twice, and returns one record per session, with the tokens of each response under the time of that response. [docs/ARCHITECTURE.md](ARCHITECTURE.md) has the module map and the invariants, and [docs/LOG-FORMATS.md](LOG-FORMATS.md) documents each log format.

## Privacy

* AgentFare stores ids, project names, times, counts of tool calls, files and prompts, and token counts per model and 15-minute slot.
* It never stores, prints or reports prompts, replies, tool inputs or outputs, or file contents. The parser tests plant a marker string in every content field of the sample logs and fail if it reaches a session record, and `tests/test_e2e_fixtures.py` searches the raw bytes of the data directory for it after an ingest.
* It opens no network connection, except in `agentfare prices --refresh`. `tests/test_no_network.py` enforces that with a scan of the source and a runtime guard that blocks sockets while every other command runs.
* Everything it creates is private to you: new directories are `0700` and new files `0600`.
* Reports hide project names unless you pass `--show-projects`, because reports get posted.

<details>
<summary>What is stored: the three tables, the file paths and the file modes</summary>

The database is a plain SQLite file with three tables:

| Table | Columns |
|---|---|
| `sessions`, one row per session | `key`, `agent`, `session_id`, `project`, `started_at`, `ended_at`, `wall_seconds`, `active_seconds`, `tool_calls`, `files_touched`, `error_retries`, `turns`, `prompts`, `primary_model`, `source_path`, `ingested_at` |
| `session_usage`, one row per session, model and 15-minute slot | `key`, `model`, `slot`, `input`, `cache_read`, `cache_write`, `cache_write_1h`, `output`, `provider`, `duration_ms` |
| `ingested_files`, so unchanged logs are not read again | `path`, `agent`, `signature`, `sessions` |

Prompts, replies, tool inputs and outputs, and file contents are never copied into a record. `tool_calls`, `files_touched`, `error_retries`, `turns` and `prompts` are counts, and `project` is the name of a repository or directory, never a full path. The parser tests plant a marker string in every content field of the sample logs and assert that it never reaches a session record, and `tests/test_e2e_fixtures.py` searches the raw bytes of the data directory for it after an ingest.

`source_path` and `ingested_files.path` are the paths of the log files. For Claude Code the folder name in that path is the encoded working directory of the project, so the database does contain the directory names of your projects. Reports hide project names unless you pass `--show-projects`.

The data directory is `~/.agentfare` (set `AGENTFARE_HOME` or `--home` to move it). The database schema is versioned with `PRAGMA user_version` (currently 4) and upgraded in place: a database from an older release is rebuilt when the next command opens it, its old rows go to the slot the session started in, and the logs are read again (`ingested_files` is cleared) so every response lands in its own slot. A database written by a newer release is refused with an error and left as it is, and one that cannot be read is an error message with a hint: delete the file and the next run rebuilds it from the logs that still exist.

What AgentFare creates is private to you, whatever your `umask` says: a new data directory is `0700` and a new database `0600` (so are its `-journal` and `-wal` files), `config --init` and a new `pricing.yaml` from `prices --refresh --write` are `0600`, and so is every file `report` writes. A directory or file that already exists keeps the mode it has. Files are replaced through a fresh temporary file, and the default report name (`agentfare-report-<week>.html`) is created without following a symbolic link planted there, so a link cannot redirect a write. A config or price file whose YAML aliases expand to more than 100,000 values is refused with an error instead of being loaded, and control characters or bidirectional overrides in a name taken from a log, a server reply or an error message are shown as `?`. A named pipe among the logs is skipped, so a scan never hangs on it. A project name, session id or model id from a log is stored at most 200 characters long (a longer one keeps its start and ends in `...` and eight hex digits). A config or price file is read only when it is a regular file of at most 10 MB, and a `--prompt-file` of at most 2 MB, so `/dev/zero` or a named pipe ends in one `error:` line instead of a hang. A key written twice in a mapping of a config or price file is an error that names the key and the line (`duplicate key input at line 5`).

</details>

<details>
<summary>No network except one command</summary>

Only `agentfare prices --refresh` opens a connection. `tests/test_no_network.py` enforces it twice. A static scan fails when any module other than `pricefetch.py` imports a network-capable module or hides an import, and a runtime guard blocks sockets and process creation while every other command runs against the fixtures. `--refresh` never edits a price: it reports what the official pages show and leaves the decision to you.

</details>

## Money is attributed to when it was spent

<details>
<summary>How a session that runs across midnight or a week boundary is split</summary>

A session can run for hours or days, across midnight or across a week boundary. AgentFare does not book all of it on the day the session started. Every response carries its own timestamp, and its tokens go to the UTC 15-minute slot that timestamp falls in (`2026-09-28T09:45:00Z` covers 09:45:00 to 09:59:59). A day or an ISO week is then the sum of the slots inside it, converted to your `timezone`. That is why `summary`, `sessions`, `models`, `advise` and `report` agree for the same period: a total is the money spent inside the period, whichever day the sessions started. Each slot is priced at what the model cost on its day (UTC), so a price that changed does not reprice the sessions from before it ([A price that changed](PRICES.md#a-price-that-changed)).

A session that spans the edge of a period is in the period with only its share. It counts as one session there (in the `Sess` column of `summary`, in the `sessions` list, in the weekly table), and as one session in a total that covers both sides. Its counters (prompts, tool calls, files touched, active time) and its complexity score stay whole-session, because they describe the session, not the period. `sessions` marks such a session with `*` and `"clipped": true` in `--json`; `advise` scores it on its whole usage and puts each week's share of the money in that week. A response whose record has no usable timestamp counts at the time the session started.

</details>

## Money is an integer

<details>
<summary>Micro-cents, the five token buckets and a worked sum</summary>

All amounts are integer micro-cents, where one cent is 1,000,000 micro-cents. A price is a decimal number of dollars per million tokens, a session's cost is the sum over five token buckets of tokens times price, computed with exact decimals and rounded half up once, and every total is a sum of integers, so floats never touch an amount. Display shows whole cents from $1 up (`$4.20`), and below $1 it shows two decimals when the amount is a whole cent and four when it is not (`$0.0592`). `--json` prints every amount as `{"cents": ..., "ucents": ...}`.

Each parser maps its agent's counters onto the same five buckets, so pricing never double counts:

| Bucket | What it holds | Priced at |
|---|---|---|
| `input` | Uncached input tokens | `input` |
| `cache_read` | Input served from the prompt cache | `cached_input` (the input price when the table has none) |
| `cache_write` | Cache writes with the default 5-minute lifetime | `cache_write` (the input price when the table has none) |
| `cache_write_1h` | Cache writes with the 1-hour lifetime, which only Claude Code logs | `cache_write_1h` (then `cache_write`, then `input`) |
| `output` | Output tokens including reasoning and thinking tokens | `output` |

For the Codex session in the sample logs (40,000 uncached input tokens, 60,000 cached and 6,000 output on `gpt-6-astra`, at $10, $1 and $50 per million):

```
40,000 x $10 + 60,000 x $1 + 6,000 x $50 = $0.40 + $0.06 + $0.30 = $0.76 = 76,000,000 micro-cents
```

</details>

## Unverified prices

A price the provider's page did not confirm is the word `unverified` in the price table. A model whose input or output price is unverified, or that is not in the table at all, is left out of every dollar total: the total gets a trailing `+` (for example `$3.41+`), the model's cost cell says `unverified` (`unknown` when the model is not in the table), and a `warning:` block names the model and how many tokens were not counted. A model with a verified input and output price but an unverified cached-input or cache-write price is still counted, with those tokens billed at a fallback rate (the input price), and the warning says so. `advise` goes one step further and gives no advice on a session that has any unpriced usage, because a percentage saved on half a session would mean nothing. `agentfare prices --unverified` lists the affected rows.
