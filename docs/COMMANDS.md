**English** | [Português (Brasil)](COMMANDS.pt-BR.md)

# Commands

## Command reference

The outputs below come from the three synthetic sessions in [`tests/fixtures/`](../tests/fixtures/) (one per agent), printed with `COLUMNS=100`. They are small enough to check by hand and are not the invented sessions of the screenshots. [Reproduce these outputs](#reproduce-these-outputs) shows how to get them on your machine, and a test fails when they drift from the real output. Every dollar amount is worked out by hand, token by token, in [`tests/fixtures/EXPECTED.md`](../tests/fixtures/EXPECTED.md).

### Every command

```sh
agentfare init                          # find your logs, read them, show the total
agentfare doctor                        # check the setup, get a fix for each problem
agentfare demo                          # try it on 45 invented sessions
agentfare ingest                        # scan the logs now (--json: as data)
agentfare summary                       # spend by model, project and day
agentfare summary --week                # only the current ISO week
agentfare summary --since 2026-09-01    # from that day on (--until ends a range)
agentfare summary --project acme-shop   # one project, matched in any case
agentfare summary --top 5               # the 5 biggest projects and 5 latest days
agentfare sessions --sort cost -n 10    # the ten dearest sessions
agentfare models                        # ranking with effective and list price
agentfare advise                        # where a cheaper model would have done it
agentfare advise --all                  # every session, also those in the totals
agentfare report --format md            # the weekly report as markdown on stdout
agentfare report --format html -o week.html
agentfare run --dry-run -- claude -p "fix the typo in the README"
agentfare config --init                 # write ~/.agentfare/config.yaml
```

<details>
<summary>Periods, filters and narrow terminals</summary>

The header of every report names its period: `all time`, `week 2026-09-28 .. 2026-10-04`, `from 2026-09-01`, `up to 2026-09-30` or `2026-09-01 .. 2026-09-30`. Days are written `YYYY-MM-DD` and follow your `timezone`, and a period view holds the money spent inside it, which `summary` and `models` say under the header. `--agent claude` (or `codex`, `gemini`) keeps one agent. When `--project` matches no project at all, the empty result lists the names that start with it or contain it, then those spelt about like it (or your biggest projects) instead of only saying that nothing was found. The match ignores case and the tables list names as they are written, so `work` and `Work` are two rows that `--project work` finds together.

`summary --top N` (10 by default) shows the N biggest projects and the N latest days and folds the rest into one row such as `2 more (total $0.98)`. It folds only when that hides at least two rows, the table title then says `(top 5 by spend)` or `(latest 5 days)`, `--top 0` lists every row, and `--json` always does. Tables are made for 80 columns. On a narrower terminal a model or project name is cut at its end with an ellipsis, never to the same text as another row, then the least useful columns are left out with a line that says which (`--json` has everything), and no number is ever cut.

</details>

### Local-model work ledger

```sh
agentfare local --since 2026-12-01
```

Separates local providers (configured in `local.providers`) from paid API spend, shows API-equivalent value when `local.reference_model` (or `--reference-model`) is set, and reports declared energy/hardware cost or `local cost not configured`.

### Reading the logs

Every command that reads data scans the logs first when something changed, so you rarely need to start a scan yourself.

<details>
<summary>How the scan works, <code>agentfare ingest</code> and <code>--no-ingest</code></summary>

The first command that needs data scans `~/.claude/projects`, `~/.codex/sessions`, `~/.codex/archived_sessions` and `~/.gemini/tmp` and fills the database. If you moved an agent's data directory, the agent's own environment variable is followed: `CLAUDE_CONFIG_DIR` (its `projects` folder), `CODEX_HOME` (`sessions` and `archived_sessions`) and `GEMINI_CLI_HOME` (`.gemini/tmp` below it). A `sources:` entry in the config overrides them. On a large history that first scan takes about a minute, and it says so on stderr: `first run: reading your agent logs into a local database; this can take a minute`. An agent whose own scan runs past two seconds adds `still reading <agent> logs...` once. Later runs parse only the files that changed, and every file again when you change `idle_gap_minutes` or install a version that reads logs differently, so the numbers never describe old settings. When a scan stored anything, the report command prints `ingested 3 new/updated sessions` on stderr before its tables.

`agentfare ingest` runs the scan on its own (`--full` re-reads everything, `--agent claude` scans one agent, `--json` prints the result as data) and says what it did, for example `read 12 session records from 14 files (14 parsed, 0 unchanged); the database holds 11 distinct sessions`. A session that is found in more than one file, say an archived log and its live copy, is stored once, from the copy with the most tokens, and a warning counts such sessions: `1 session appears in more than one log file; the copy with the most tokens was kept`. A log that cannot be read is named on stderr with the OS error (`PermissionError: Permission denied`), the scan goes on with the other files, and the last line of `ingest` says how many files failed. A compressed Codex log (`.jsonl.zst`) is read with the standard library's `compression.zstd` on Python 3.14 or newer and with `backports.zstd` on Python 3.11 to 3.13; when neither is installed it is counted and left out, and one warning says how many: `2 compressed logs were not read: decompressing them needs Python 3.14 or newer, or backports.zstd, and this is Python 3.12. Their sessions are missing from every total`. The `--json` object has the keys `files_seen`, `files_parsed`, `files_unchanged`, `sessions_read` (records), `sessions_stored` (distinct sessions stored by this run), `by_agent`, `database` (`path` and `sessions`, every distinct session it holds), `missing_roots`, `errors`, `files_failed`, `duplicate_sessions` and `files_unsupported` (the compressed logs left out).

The global `--no-ingest` skips the scan, and opens an existing database of the current version read-only, so a file you may not write to still answers. On a database that was just upgraded and not yet re-read, it says once on stderr `database upgraded: day and week splits are approximate until agentfare ingest has re-read your logs`. If the database has no sessions at all, an empty result points to `agentfare ingest` and to `agentfare config`, which lists the log directories it looks in and marks the missing ones. Otherwise it says which dates do have data, for example `data exists from 2026-08-01 to 2026-09-30`.

</details>

### Example output

<details>
<summary><code>agentfare summary</code> prices the sessions and adds them up by model, project and day</summary>

<!-- run: agentfare summary -->
```
AgentFare summary: all time
3 sessions, 3 projects, 4 models, total spend $3.63

Spend by model
                                       Cache  Cache
Agent   Model             Sess  Input   read  write  Output     Cost  Share
───────────────────────────────────────────────────────────────────────────
claude  claude-opus-5-5      1  39.2k   3.1M   155k   42.9k    $2.59  71.4%
codex   gpt-6-astra          1  40.0k  60.0k      0    6.0k    $0.76  20.9%
gemini  gemini-2.5-pro       1  92.0k  80.0k      0    9.5k    $0.22   6.1%
claude  claude-haiku-4-5     1   4.7k   120k  18.0k    2.2k  $0.0592   1.6%
───────────────────────────────────────────────────────────────────────────
Total                        3   176k   3.3M   173k   60.6k    $3.63   100%
a session that used several models counts once per model; the Total row counts it once

Spend by project
                             Cache  Cache
Project         Sess  Input   read  write  Output   Cost  Share
───────────────────────────────────────────────────────────────
acme-shop          1  43.9k   3.2M   173k   45.1k  $2.65  73.0%
fake-repo          1  40.0k  60.0k      0    6.0k  $0.76  20.9%
demo-notes-app     1  92.0k  80.0k      0    9.5k  $0.22   6.1%
───────────────────────────────────────────────────────────────
Total              3   176k   3.3M   173k   60.6k  $3.63   100%

Spend by day
                         Cache  Cache
Day         Sess  Input   read  write  Output   Cost  Share
───────────────────────────────────────────────────────────────────────
2026-09-28     1  43.9k   3.2M   173k   45.1k  $2.65  73.0%  ██████████
2026-09-29     1  40.0k  60.0k      0    6.0k  $0.76  20.9%  ███
2026-09-30     1  92.0k  80.0k      0    9.5k  $0.22   6.1%  █
───────────────────────────────────────────────────────────────────────
Total          3   176k   3.3M   173k   60.6k  $3.63   100%
```

</details>

<details>
<summary><code>agentfare advise</code> compares each session with a cheaper model</summary>

<!-- run: agentfare advise -->
```
AgentFare advise: all time
3 sessions, 1 with a switch advised

1. session 7c8d9e0f: you spent $0.76 on gpt-6-astra → gpt-6.1-sol would likely have handled this for
   ~$0.1460 (5.2x cheaper)
   codex, fake-repo, 2026-09-29: score 2/10 (light): files_touched 2 +1, active_minutes 10 +1
2 more sessions where no switch is advised (heavy, already cheaper, no verified price): $2.87 spent;
--all lists them.

Router savings (per ISO week)
Week      Sess  Switched   Actual   Router    Saved  Saved %
────────────────────────────────────────────────────────────
2026-W40     3         1  $3.6310  $3.0170  $0.6140    16.9%
────────────────────────────────────────────────────────────
Total        3         1  $3.6310  $3.0170  $0.6140    16.9%
Of the saving, $0.6140 (100%) comes from sessions with prompts and $0.00 (0.0%) from sub-agent or
background threads with 0 prompts.
Sess fully priced sessions, Switched sessions with an advised switch, Router the same spend with
every advised switch applied

Note: Each estimate re-prices the same token counts on the recommended model. Tokenizers and caching
differ and answer quality is not measured, so read it as a hint, not a promise.
```

The Codex session cost $0.76 on `gpt-6-astra`. The same tokens on `gpt-6.1-sol` cost $0.146, which is 5.2x less, so `advise` suggests the switch. The Claude Code session scored 7 of 10 (heavy) and is kept as it is, and the Gemini CLI session already costs less than `gpt-6.1-sol`. The weekly table adds it up: $0.614 of $3.63, or 16.9%, and the line under it says how much of that came from sessions you prompted and how much from sub-agent or background threads. Each figure re-prices the same tokens on another model. Whether that model would have done the job is not measured (see [Limitations](LIMITATIONS.md)).

</details>

<details>
<summary><code>agentfare sessions</code> lists one line per session, newest first</summary>

The counters are prompts, tool calls, files touched and tool errors, and a `+1` after the model means the session used one more model. In a period view (`--week`, `--since`, ...) a session that runs across the edge of the period shows only what it spent inside it, and a `*` after its cost says so:

<!-- run: agentfare sessions -->
```
AgentFare sessions: all time

Date  Agent  ID       Project        Model              Active Prm Tool File Err Tokens  Cost
─────────────────────────────────────────────────────────────────────────────────────────────
09-30 gemini 4a6e8f10 demo-notes-app gemini-2.5-pro      9m55s   3    7    2   1   182k $0.22
09-29 codex  7c8d9e0f fake-repo      gpt-6-astra        10m00s   1    5    2   1   106k $0.76
09-28 claude a1c7e402 acme-shop      claude-opus-5-5 +1  1h38m   5   46   10   5   3.5M $2.65
Prm prompts, Tool tool calls, File files touched, Err tool errors
showing 3 of 3 sessions, total $3.63
```

</details>

<details>
<summary><code>agentfare models</code> ranks the models by spend</summary>

It sets the price you effectively paid per million tokens next to the list price:

<!-- run: agentfare models -->
```
AgentFare models: all time
4 models, 3 sessions, total spend $3.63

                                                              Blended  List in  List out
#  Model             Provider   Sess  Tokens    Spend  Share     $/1M     $/1M      $/1M
────────────────────────────────────────────────────────────────────────────────────────
1  claude-opus-5-5   anthropic     1    3.3M    $2.59  71.4%  $0.7813    $4.00    $20.00
2  gpt-6-astra       openai        1    106k    $0.76  20.9%    $7.17   $10.00    $50.00
3  gemini-2.5-pro    google        1    182k    $0.22   6.1%    $1.21    $1.50     $7.50
4  claude-haiku-4-5  anthropic     1    145k  $0.0592   1.6%  $0.4086    $1.00     $5.00
```

</details>

<details>
<summary><code>agentfare run --dry-run</code> shows the router's decision without starting anything</summary>

Without `--dry-run` the same panel goes to stderr, you confirm, and the agent starts with the chosen model:

<!-- run: agentfare run --dry-run -- claude -p "fix the typo in the README" -->
```
╭─ agentfare run (dry run) ────────────────────────────────────────────────────────────────────────╮
│ agent     claude                                                                                 │
│ prompt    26 chars, from the command line                                                        │
│ tier      light (score 0)                                                                        │
│           - light keywords typo, readme: -3                                                      │
│           - medium keyword fix: +1                                                               │
│ model     claude-sonnet-5-5 (router pick)                                                        │
│ estimate  ~$0.3125 on claude-sonnet-5-5, typical light task (no history yet)                     │
│ baseline  ~$0.5050 on claude-opus-5-5 (your most used claude model in the last 30 days, since    │
│           2026-08-31)                                                                            │
│ saving    ~$0.1925 (38.1% less than the baseline)                                                │
│ command   claude --model claude-sonnet-5-5 -p '<prompt: 26 chars>'                               │
╰──────────────────────────────────────────────────────────────────────────────────────────────────╯
```

</details>

### The weekly report

The weekly report is GitHub markdown or one self-contained HTML page.

<details>
<summary>Options, privacy of project names and how the headline is worded</summary>

`--format md` prints GitHub markdown and `--format html` writes one self-contained page with no script and no network reference (`-o -` prints either to stdout instead of writing a file). `--week-of 2026-W39` picks the week (the default is the latest week with spend), and project names appear as `Project A`, `Project B` unless you pass `--show-projects`, because reports get posted. The headline leads with the saving in the sessions you prompted yourself: `In sessions you prompted yourself, a cost router would have saved 16.9% ($0.61) of the $3.63 they cost`. That is the figure to quote, because you chose the model of those sessions. The all-sessions figure comes second and is labelled as including sub-agent and background threads, whose model nobody chose. When some sessions are only partly priced (a model without a verified price), each percentage states its base, for example `of the $48.00 that could be compared`, and when none of the sessions you prompted could be compared the report says so and gives the all-sessions figure alone. A week that has not ended says `Week in progress` instead of a percentage change against the last one.

</details>

### Reproduce these outputs

The outputs above need a throwaway data directory, a frozen clock and the fixture config. Run this from the clone:

```sh
export AGENTFARE_HOME=$(mktemp -d)
export AGENTFARE_NOW=2026-09-30T12:00:00Z
export AGENTFARE_CONFIG=$PWD/tests/fixtures/config.yaml
export COLUMNS=100
agentfare summary
```

The `run` example counts the files under the current directory, so start it from a small one. The clone itself has more than 200 files, which is where the repo size rule starts to add points, and the panel would gain a `repo has ... files` line. `cd "$(mktemp -d)"` before `agentfare run` fixes that, because `AGENTFARE_CONFIG` is an absolute path. `run` only reads the database and never creates it, so run `agentfare summary` (or `ingest`) first, as above, to give it the history the panel shown on this page draws on. `bash scripts/demo.sh` runs the whole tour with the same settings.

## Using it with any agent

`agentfare run` wraps any agent command. Everything after `--` is the command, passed through untouched except for one added model flag:

```sh
agentfare run -- claude -p "refactor the billing module"
agentfare run -- codex exec "rename the helper in notes.py"
agentfare run -- gemini -p "add a docstring to parse()"
agentfare run --prompt-file task.md -- claude       # a prompt the command line lacks
agentfare run --force-model claude-opus-5-5 -- claude
agentfare run --yes -- claude -p "fix the typo"     # no question, for no terminal
```

<details>
<summary>What run prints, how it asks, how it hides arguments, and its exit codes</summary>

The decision panel goes to stderr, so the agent's own output stays clean, and `--dry-run` prints it on stdout and stops (`--dry-run --json` prints it as data). `run` never reads your logs and never creates the database, so it is instant: it only reads the history that an earlier `ingest`, `summary` or other report command stored, which means its estimate and its baseline use the last scan. `run` never starts an agent before showing the decision. On a terminal it asks `Run this?`, and without a terminal it needs `--yes`: otherwise it prints an error, starts nothing and exits with code 3. The prompt is shown as its length and never as text, and so is every other argument, because a flag can hold a secret (`--api-key sk-...`): only the program, the subcommand words it knows (`exec`, `resume`, `mcp`, ...), the model flag with its value and the names of the flags are shown, and the rest reads `<arg: N chars>`. The agent still gets every argument untouched. The agent starts with its own stdin, stdout and stderr, and gets `AGENTFARE_TIER` and `AGENTFARE_MODEL` in its environment.

If the command already selects a model (`claude --model ...`), that choice wins and the router pick is only advisory. Naming a different model with `--force-model` is a usage error. When the command line carries no prompt, as in an interactive session, the prompt rules are skipped with a note, and `--prompt` or `--prompt-file` adds them.

| Exit code | Meaning |
|---|---|
| the agent's own | The agent ran. A kill by signal N gives 128 + N |
| 1 | You answered no at `Run this?` |
| 2 | Usage or configuration error |
| 3 | Stdin is not a terminal and there is no `--yes`, so nothing was started |
| 126 | The command cannot be run |
| 127 | The command is not found |

</details>

### Custom agents

Any command can be routed. Add it under `agents:` and give it models under `router.run.models`. Its commands are matched by basename, and `model_flag` is the option that takes a model:

```yaml
agents:
  aider: {commands: [aider], model_flag: "--model"}
router:
  run:
    models:
      aider: {light: claude-sonnet-5-5, medium: claude-sonnet-5-5, heavy: claude-opus-5-5}
```

```sh
agentfare run --prompt "rename the helper" -- aider
```

`--model-flag FLAG` names the option that takes a model for one run, in place of `model_flag` from the config. Only the prompt syntax of Claude Code, Codex CLI and Gemini CLI is understood, so a custom agent needs `--prompt` or `--prompt-file` for the prompt rules to apply. Without models for its name it runs unchanged with a warning. Logs of custom agents are not ingested, because ingestion needs a parser: [docs/LOG-FORMATS.md](LOG-FORMATS.md#adding-an-agent) shows how to add one.

### Scripts and CI

`ingest`, `summary`, `sessions`, `models`, `advise`, `report`, `prices` and `run --dry-run` accept `--json` (`report --json` cannot be combined with `--format html`). Every amount is `{"cents": ..., "ucents": ...}`, shares are integer basis points, and the keys are stable. Output that is not a terminal has no colour codes, and progress notes go to stderr. The examples use `jq`, a separate tool that you may need to install.

```sh
agentfare summary --week --json | jq '.total.cents'
agentfare advise --json | jq '.total.saved.cents'
agentfare --no-ingest sessions --all --json > sessions.json   # database as it is

spent=$(agentfare summary --week --json | jq .total.cents)
[ "$spent" -le 5000 ] || { echo "agent spend this week is over \$50" >&2; exit 1; }
```

<details>
<summary>Errors, exit codes and options for scripts</summary>

Setup problems (an unreadable config, price table or database, a bad setting such as a non-numeric `idle_gap_minutes`, a bad date or filter value) print one `error: ...` line and exit with code 2, with or without `--no-ingest`. A database written by a newer release is refused the same way. An unknown option, or a value that the option parser checks itself such as `--format pdf`, also exits with 2 and prints the parser's usage message; a global option typed after the command, as in `agentfare summary --no-ingest`, is answered with where it goes (`agentfare --no-ingest summary`). `-h` is short for `--help`. `agentfare prices --refresh` exits 1 when no model could be checked at all.

</details>

| Setting | Effect |
|---|---|
| `--config FILE` or `AGENTFARE_CONFIG` | Use this config file instead of `~/.agentfare/config.yaml` |
| `--home DIR` or `AGENTFARE_HOME` | Use this data directory instead of `~/.agentfare` |
| `AGENTFARE_NOW` | Freeze today's date (ISO 8601), for demos and tests |
| `--no-ingest` | Skip the log scan and use the database as it is |
