**English** | [Português (Brasil)](CONFIGURATION.pt-BR.md)

# Configuration

## Configuration in 60 seconds

AgentFare works with no config file. To change something, write the file with every default and its comments, then edit it:

```sh
agentfare config --init   # write ~/.agentfare/config.yaml with every default
agentfare config          # show the files and log folders in use
```

`agentfare init --write-config` writes the same file. These six settings are the ones people change first. Each snippet shows a key as it should read in the file. The file already holds every one of those keys, so change the lines that are there and do not paste a second copy: a key that appears twice is an error that names the key and the line (`duplicate key sources at line 86`). A key you delete gets its default, so a file with only the keys you change is complete. A key that does not exist (a typo) is a warning that names the key and says what you probably meant.

1. Where your logs are, when an agent keeps them outside its default folder. The value is a list of folders for that agent, and the other agents keep their defaults:

   ```yaml
   sources:
     claude: [~/work-logs/claude/projects]
   ```

2. The time zone that decides which day and ISO week a session belongs to. The default is `local`:

   ```yaml
   timezone: America/Toronto
   ```

3. The idle gap. A pause longer than this does not count as active session time. Changing it makes the next run read every log again:

   ```yaml
   idle_gap_minutes: 15
   ```

4. What `advise` compares against, and how sure it must be. This example compares light and medium sessions with `claude-sonnet-5-5`, keeps heavy ones, advises a switch only when it is at least twice as cheap, and lists a session on its own line only above 25 cents:

   ```yaml
   router:
     recommend: {light: claude-sonnet-5-5, medium: claude-sonnet-5-5, heavy: null}
     min_saving_ratio: 2
     advise: {min_cost_cents: 25}
   ```

   The recommended model must be in the price table with a verified price. The signal thresholds and the tier cuts live under `router` too (see [How the router decides](#how-the-router-decides)).

5. Prices. A file at `~/.agentfare/pricing.yaml` replaces the built-in table, and `pricing_file` points at another path:

   ```yaml
   pricing_file: ~/prices/my-prices.yaml
   ```

   [Overriding prices](PRICES.md#overriding-prices) shows how to start from a copy of the built-in table.

6. The agents `agentfare run` knows. Add a command under `agents:` and give it a model for each tier:

   ```yaml
   agents:
     aider: {commands: [aider], model_flag: "--model"}
   router:
     run:
       models:
         aider: {light: claude-sonnet-5-5, medium: claude-sonnet-5-5, heavy: claude-opus-5-5}
   ```

[Every config key](#every-config-key) lists the rest, with its default and what it does.

## How the router decides

The router has no model and no learning. It is a few thresholds under `router:` in `config.yaml`, integer arithmetic and one line of explanation per decision, and it reads counters and lengths, never text. This section holds every rule and every default. [docs/ROUTING.md](ROUTING.md) has the exhaustive tables and the story of how the defaults were calibrated.

### `advise`: looking back

Each session is scored from 0 to 10 on five signals the parsers already extract: input tokens, tool calls, files touched, error retries and active minutes. The score picks a tier (light, medium or heavy), and a light or medium session is re-priced on a cheaper model. A switch is advised only when it is at least 1.2 times cheaper.

<details>
<summary>Signals, thresholds and tiers</summary>

Each session is measured on five signals that the parsers already extract. A signal is worth 0 points below its `medium` threshold, 1 point from `medium` and 2 points from `heavy` (the comparison is `>=`), so a session scores from 0 to 10:

<!-- generated: signals -->

| Signal | What it counts | 1 point from | 2 points from |
|---|---|---|---|
| `router.signals.input_tokens` | Every input token of the session, all models added up: uncached, cache reads and cache writes. Output tokens are left out. | 2,000,000 | 25,000,000 |
| `router.signals.tool_calls` | Tool invocations: reading, searching, editing and running commands. | 25 | 180 |
| `router.signals.files_touched` | Distinct files written or edited. A count, never names. | 1 | 6 |
| `router.signals.error_retries` | Tool calls that came back as an error. | 2 | 8 |
| `router.signals.active_minutes` | Active seconds divided by 60. Pauses longer than `idle_gap_minutes` do not count. | 10 | 80 |

<!-- /generated -->

The score picks a tier:

<!-- generated: tiers -->

| Score | Tier |
|---|---|
| 0 to 2 | light |
| 3 to 6 | medium |
| 7 to 10 | heavy |

The cuts are `router.tiers`: `light_max: 2` and `medium_max: 6`.

<!-- /generated -->

Every signal counts the same. To make one matter less, raise its thresholds, and to switch it off set both above anything you will see. There are no weights to tune. The defaults are the rounded terciles of 470 real sessions with prompts from one machine (Claude Code and Codex CLI), so about a third of sessions land in each score band per signal.

</details>

<details>
<summary>The recommend rule, what advise lists and a worked example</summary>

`router.recommend` maps each tier to the model to compare against: `gpt-6.1-sol` for `light` and `medium`, and `null` for `heavy`, which keeps whatever you used. The whole usage of the session, every model added up, is re-priced on that model bucket by bucket at its own rates. A switch is advised only when the new cost is at least `router.min_saving_ratio` (1.2) times lower. The comparison uses exact integers, so a session that is precisely 1.2 times cheaper qualifies. A session that does not qualify gets a note that says why, such as `already cheaper than gpt-6.1-sol`, `heavy: keep` or `gpt-6.1-sol is only 1.1x cheaper (minimum 1.2x)`.

By default `advise` lists at most 15 sessions (`--limit`), best saving first, and only sessions with at least one prompt that cost at least 10 cents (`router.advise.min_cost_cents`). Everything else, mostly sub-agent and auto-review threads that nobody prompted, is included in the totals and folded into one summary line per group. `--all` lists them. The weekly table counts only fully priced sessions, and each of its rows uses one precision (four decimals on all three amounts as soon as one is not a whole cent), so the columns cross-foot on screen. Under the table, one line splits the saving between sessions you prompted and sub-agent or background threads, and `report` quotes the same split.

The tier and the decision to switch belong to the whole session, taken on its tokens over its whole life, but the money follows the clock (see [Money is attributed to when it was spent](HOW-IT-WORKS.md#money-is-attributed-to-when-it-was-spent)): with `--week`, a session that started the week before is scored and judged on its whole usage and shown with the part it spent inside the week. That is why the weekly rows add up to the rows of a longer period. A slice of a session that ran on a model cheaper than the advised one can show a saving below zero, and its line then says `not cheaper for the part inside this period`. A session that spans two weeks appears in both weekly rows and once in the Total row. Each slot is re-priced on its own, so a recommended model priced at a fraction of a micro-cent per token can differ from re-pricing the whole session at once by at most half a micro-cent per slot, which is never visible at cent precision.

`advise` compares prices, not what your agent can run. When the recommended model belongs to another provider than the session's, the detail line says so, and `--json` carries `"other_provider": true`.

#### Worked example

The Codex session from the sample logs, scored with the defaults:

<!-- generated: worked -->

| Signal | Value | medium | heavy | Points |
|---|---|---|---|---|
| `input_tokens` | 100,000 | 2,000,000 | 25,000,000 | 0 |
| `tool_calls` | 5 | 25 | 180 | 0 |
| `files_touched` | 2 | 1 | 6 | 1 |
| `error_retries` | 1 | 2 | 8 | 0 |
| `active_minutes` | 10.0 | 10 | 80 | 1 |
| Score |  |  |  | 2 of 10 (light) |

<!-- /generated -->

A score of 2 is `light`, so the session is re-priced on `gpt-6.1-sol`. Prices are per million tokens, so each product is divided by 1,000,000:

```
gpt-6-astra   40,000 x $10 + 60,000 x $1    + 6,000 x $50 = $0.40 + $0.06  + $0.30 = $0.76
gpt-6.1-sol   40,000 x $2  + 60,000 x $0.10 + 6,000 x $10 = $0.08 + $0.006 + $0.06 = $0.146
$0.76 / $0.146 = 5.2x, which is above the 1.2x minimum, so the switch is advised
```

The Gemini session stays as it is. It cost $0.22 on `gemini-2.5-pro` and would cost $0.287 on `gpt-6.1-sol`, so nothing is advised. The Claude Code session scores 7 (heavy) and is kept.

</details>

### `run`: looking ahead

`run` scores a task from what it can see before anything has happened: the length of the prompt, the file count of the repository and three families of keywords. Each rule that fires adds a line to the decision panel. It never reads your logs and never creates the database.

<details>
<summary>Run rules, keyword matching, the baseline and a heavy pick</summary>

`run` never scans your logs and never creates the database: it opens the existing one read-only for the history behind the estimate, so the decision appears at once even on a first run. With no database (or an empty one) it uses the default token budgets and adds the warning `no usage history yet (run agentfare ingest to personalize estimates)`.

<!-- generated: run-rules -->

| Rule | Points | Default | Config key |
|---|---|---|---|
| Prompt length in characters | +1 from `medium`, +2 from `heavy` | 400 / 1,500 | `router.run.prompt_chars` |
| Files in the repository | +1 from `medium`, +2 from `heavy` | 200 / 1,200 | `router.run.repo_files` |
| Heavy keywords | +2 for the first distinct keyword, +1 for each further one, at most 2 more | refactor, architect, migrat, redesign, rewrit, overhaul, security, concurrency, refator, arquitet, migr, reescrev, reescrit, seguranc, concorrenc | `router.run.heavy_keywords` |
| Light keywords | The same, subtracted | typo, renam, docstring, comment, format, lint, bump, readme, changelog, renomear, renome, comentar, comentario, formatar, erro de digitacao | `router.run.light_keywords` |
| Medium keywords | +1 once, however many of them match | implement, feature, debug, bug, fix, test, optimi, perform, investigat, design, integrat, endpoint, api, schema, upgrade, funcionalidade, depur, teste, otimiz, desempenho, investig, projeto, integr, corrig | `router.run.medium_keywords` |

| Score | Tier |
|---|---|
| 0 | light |
| 1 to 2 | medium |
| 3 and up | heavy |

The cuts are `router.run.tiers`: `light_max: 0` and `medium_max: 2`.

<!-- /generated -->

Keywords match the start of a word, in any case and with or without accents. `refactor` finds `refactoring` and `Refactored`, and `format` does not find `information`. A verb that changes its ending is listed as a stem, so `migrat` finds `migrate`, `migrating` and `migration`. The defaults hold English and Portuguese stems (`migr` finds `migrar`). A Portuguese stem is written without accents and long enough to leave other words alone: `seguranc` finds `segurança`, `projeto` finds `projetos` and `corrig` finds `corrigir`. Keywords that start the same word count once. The prefix is coarse on purpose: `comment` also matches `commentary`, so write a longer stem when that matters. A keyword counts once however many of its forms appear. The heavy and light families score their first keyword `router.run.keyword_points` and each further one 1 more, up to 2 more. The medium family (ordinary feature and bug work: `implement`, `fix`, `test`, `api`, ...) adds 1 once, however many of its keywords appear. If words of several families are present they add up, and the total never goes below 0. `router.run.keyword_points: 0` turns the keyword families off. Only the words from your config are ever printed, never text from the prompt.

The repository is the directory you start `agentfare run` in. Counting stops at the `heavy` threshold (shown as `1200+`), skips `.git`, `node_modules`, `.venv`, `build`, `dist`, `target`, `__pycache__` and the usual tool caches, does not follow symlinks and never opens a file.

With the default cuts, one reason is enough for `medium`, and heavy takes a third point, which means a second reason on top of a heavy keyword or a big size:

| What fired | Score | Tier |
|---|---|---|
| Nothing, or light keywords that cancel what fired | 0 | light |
| One medium keyword, one size rule at `medium` (+1), one heavy keyword, or one size rule at `heavy` (+2), or two +1 reasons | 1 or 2 | medium |
| Two heavy keywords (+2 +1), a heavy keyword with a medium keyword or any size rule, or a `heavy` size rule with a `medium` one | 3 or more | heavy |

The tier picks the model through `router.run.models`. By default Claude Code runs `claude-sonnet-5-5` for light and medium tasks and `claude-opus-5-5` for heavy ones, Codex CLI runs `gpt-6.1-sol` and `gpt-6-astra`, and Gemini CLI runs `gemini-3.1-flash-lite`, `gemini-3-flash-preview` and `gemini-3.1-pro-preview`. The panel prices a token budget on the picked model and next to it on the baseline, which is what you would have run without the router. The baseline is the model with the most spend for that agent over the last 30 days of your history, counted back from the newest spend in the database and not from the clock, so the same database always gives the same answer. With no priced spend in that window it is the model with the most spend overall, and with no priced history at all it is the agent's heavy-tier model. The panel names which one it used, and for the recent one the day the window starts (`your most used claude model in the last 30 days, since 2026-08-31`). When the pick is the baseline (an alias counts as the model it stands for) there is no saving line, because there is nothing to save, and when a different model costs as much or more the line says so instead of showing a saving. The budget is the median of your own past sessions of the same agent and tier once there are 5 of them that a person prompted, and `router.run.default_tokens` until then. The panel says which one it used.

Claude Code also takes short model names (`--model opus`) that are not in the price table. `router.run.model_aliases` says which model each one stands for so the estimate can price it (`opus` is `claude-opus-5-5` by default); the panel shows `opus (alias for claude-opus-5-5)` and the command keeps the alias you wrote. `agentfare run --dry-run --json` prints the decision as one JSON object for scripts: the tier, score, reasons, model, estimate and baseline as `{cents, ucents}`, `baseline_model`, `baseline_basis` (`recent`, `all_time` or `configured`), `baseline_since` (the first day of the 30-day window, for `recent`), and the command with the prompt replaced by its length.

A heavy pick, from the sample config after the sample sessions were read (`run` starts from the same small directory, so the repository rule does not fire):

<!-- run: agentfare run --dry-run -- claude -p "refactor the billing module and migrate it to the new API" -->
```
╭─ agentfare run (dry run) ────────────────────────────────────────────────────────────────────────╮
│ agent     claude                                                                                 │
│ prompt    57 chars, from the command line                                                        │
│ tier      heavy (score 4)                                                                        │
│           - heavy keywords refactor, migrat: +3                                                  │
│           - medium keyword api: +1                                                               │
│ model     claude-opus-5-5 (router pick)                                                          │
│ estimate  ~$43.78 on claude-opus-5-5, typical heavy task (no history yet)                        │
│ baseline  ~$43.78 on claude-opus-5-5 (your most used claude model in the last 30 days, since     │
│           2026-08-31)                                                                            │
│ command   claude --model claude-opus-5-5 -p '<prompt: 57 chars>'                                 │
╰──────────────────────────────────────────────────────────────────────────────────────────────────╯
```

</details>

### Every config key

<details>
<summary>All keys with their defaults and what they do</summary>

`agentfare config --init` writes `~/.agentfare/config.yaml` with these defaults and explanatory comments. It refuses to overwrite an existing file unless you add `--force`, which replaces even a file that is not valid YAML, and it writes to the file named with `--config` when you give one. `agentfare config --default` prints the built-in defaults, and plain `agentfare config` shows the files and log directories in use.

A key you delete gets its default. A bad value stops the command with an `error: ...` line that names the key or the value, and exit code 2, and so does a `pricing_file` that does not exist (leave it `null` to use the built-in table). A key that does not exist, usually a typo, is not an error. It is a warning on stderr that names the file and says what you probably meant, so a misspelled threshold is never silently ignored: `warning: /home/dev/.agentfare/config.yaml: unknown key router.min_saving_ratioo (did you mean min_saving_ratio?)`. The file is named as you gave it with `--config` or `AGENTFARE_CONFIG`, else by the path where it was found, else `built-in config`. A model you point `router.recommend` or `router.run.models` at that has no verified price in the price table is warned about in the same way.

`timezone: local` follows the machine's zone with its daylight-saving rules, from `TZ` (a name such as `America/Toronto` or a POSIX rule such as `EST5EDT,M3.2.0,M11.1.0`) or `/etc/localtime`. When it cannot be read as a named zone with DST rules, one warning on stderr says so and suggests an IANA name. Relative paths in the file resolve against the directory that holds it.

<!-- generated: config -->

| Key | Default | Meaning |
|---|---|---|
| `timezone` | `local` | Time zone that decides which day and ISO week a session belongs to: `local`, `UTC` or an IANA name such as `America/Toronto`. |
| `idle_gap_minutes` | `30` | A pause longer than this does not count as active session time. Changing it re-reads the logs automatically. |
| `database` | `~/.agentfare/agentfare.db` | The SQLite file. The default follows `AGENTFARE_HOME` and `--home`. |
| `pricing_file` | `null` | Price table override. `null` means `~/.agentfare/pricing.yaml` when it exists, otherwise the built-in table. A path that does not exist is an error. |
| `sources` | `{claude: [~/.claude/projects], codex: [~/.codex/sessions, ~/.codex/archived_sessions], gemini: [~/.gemini/tmp], pi: [~/.pi/agent/sessions]}` | Directories scanned recursively for each agent's session logs. The second Codex directory holds threads archived in the app. An agent left at its default follows `CLAUDE_CONFIG_DIR`, `CODEX_HOME`, `GEMINI_CLI_HOME` and `PI_CODING_AGENT_DIR`. |
| `router.signals.input_tokens` | `{medium: 2000000, heavy: 25000000}` | Points for the total input tokens of a session (see the signals table above). |
| `router.signals.tool_calls` | `{medium: 25, heavy: 180}` | Points for the number of tool calls. |
| `router.signals.files_touched` | `{medium: 1, heavy: 6}` | Points for the number of distinct files written or edited. |
| `router.signals.error_retries` | `{medium: 2, heavy: 8}` | Points for the number of tool calls that returned an error. |
| `router.signals.active_minutes` | `{medium: 10, heavy: 80}` | Points for the active minutes of a session. |
| `router.tiers` | `{light_max: 2, medium_max: 6}` | Total score (0 to 10) to tier: `light` up to `light_max`, `medium` up to `medium_max`, `heavy` above. |
| `router.recommend` | `{light: gpt-6.1-sol, medium: gpt-6.1-sol, heavy: null}` | Model `advise` compares each tier against. `null` keeps the model you used. |
| `router.min_saving_ratio` | `1.2` | A switch is advised only when it is at least this many times cheaper. At least 1. |
| `router.advise.min_cost_cents` | `10` | A session with prompts gets its own line in `advise` only when it cost at least this many cents. The rest are summed on one line each. |
| `router.run.tiers` | `{light_max: 0, medium_max: 2}` | Score of a `run` pick (0 to 9 with the defaults) to tier, like `router.tiers`. |
| `router.run.prompt_chars` | `{medium: 400, heavy: 1500}` | Prompt length that adds 1 point (`medium`) and 2 points (`heavy`). |
| `router.run.repo_files` | `{medium: 200, heavy: 1200}` | File count of the repository that adds 1 point (`medium`) and 2 points (`heavy`). |
| `router.run.heavy_keywords` | `[refactor, architect, migrat, redesign, rewrit, overhaul, security, concurrency, refator, arquitet, migr, reescrev, reescrit, seguranc, concorrenc]` | Word stems that add points. A stem matches every word that starts with it. |
| `router.run.light_keywords` | `[typo, renam, docstring, comment, format, lint, bump, readme, changelog, renomear, renome, comentar, comentario, formatar, erro de digitacao]` | Word stems that subtract points, matched the same way. |
| `router.run.medium_keywords` | `[implement, feature, debug, bug, fix, test, optimi, perform, investigat, design, integrat, endpoint, api, schema, upgrade, funcionalidade, depur, teste, otimiz, desempenho, investig, projeto, integr, corrig]` | Word stems of ordinary feature and bug work: they add 1 point, once, however many of them match. |
| `router.run.keyword_points` | `2` | Points for the first matching keyword of a heavy or light family. `0` turns the keyword families off. |
| `router.run.model_aliases` | `{opus: claude-opus-5-5, sonnet: claude-sonnet-5-5, haiku: claude-haiku-4-5, fable: claude-fable-5-1}` | Short model names an agent CLI accepts (`--model opus`) that are not in the price table: the estimate prices an alias as the model named here. Your entries are merged over these. |
| `router.run.models.claude` | `{light: claude-sonnet-5-5, medium: claude-sonnet-5-5, heavy: claude-opus-5-5}` | Model `run` picks for Claude Code, per tier. |
| `router.run.models.codex` | `{light: gpt-6.1-sol, medium: gpt-6.1-sol, heavy: gpt-6-astra}` | Model `run` picks for Codex CLI, per tier. |
| `router.run.models.gemini` | `{light: gemini-3.1-flash-lite, medium: gemini-3-flash-preview, heavy: gemini-3.1-pro-preview}` | Model `run` picks for Gemini CLI, per tier. |
| `router.run.default_tokens.light` | `{input: 30000, cache_read: 600000, cache_write: 25000, output: 7000}` | Token budget behind the cost estimate of a light task, until there are 5 past sessions of the same agent and tier. |
| `router.run.default_tokens.medium` | `{input: 135000, cache_read: 8800000, cache_write: 130000, output: 65000}` | The same for a medium task. |
| `router.run.default_tokens.heavy` | `{input: 770000, cache_read: 118000000, cache_write: 1500000, output: 480000}` | The same for a heavy task. |
| `local` | `{providers: [local, ollama, lmstudio, llama-swap, vllm], reference_model: null, power_watts: null, kwh_usd: null, amortization_usd_per_hour: null}` | Settings for `agentfare local`: provider names counted as local, optional reference paid model, power draw, electricity rate and hourly hardware amortization. |
| `agents.claude` | `{commands: [claude], model_flag: --model}` | Commands that count as Claude Code (matched by basename) and the flag that takes a model. |
| `agents.codex` | `{commands: [codex], model_flag: --model}` | Commands that count as Codex CLI, and its model flag. |
| `agents.gemini` | `{commands: [gemini], model_flag: --model}` | Commands that count as Gemini CLI, and its model flag. |

<!-- /generated -->

</details>

### What the router does not measure

The estimate re-prices the same token counts on another model. It does not know whether that model would have needed more turns, more retries or more thinking to do the same work, tokenizers differ between vendors, and a cheaper model may cache differently. Answer quality is not measured at all. `light` describes the size of a session, and a one-line change to a subtle bug scores light on every signal while still being hard. The unit is the session, so one session that handled five chores looks heavy and five short ones look light. `run` is a guess about a task nobody has run yet, and its rules are visible so that you can overrule them.

### Tuning

<details>
<summary>Look at your own distribution first, then change a threshold</summary>

Look at your own distribution before you change a threshold (this needs `jq`):

```sh
# how many sessions of each tier, among those you prompted
agentfare advise --all --json | jq '[.sessions[] | select(.prompts > 0) | .tier] | group_by(.) | map({(.[0]): length}) | add'

# your own terciles of one signal, here tool_calls
agentfare advise --all --json | jq '[.sessions[] | select(.prompts > 0) | .signals.tool_calls] | sort | [.[length/3|floor], .[length*2/3|floor]]'
```

Then edit `~/.agentfare/config.yaml`:

- Too many sessions come out heavy, or too few: move the `router.signals` thresholds to your own terciles, or move `router.tiers`. Raising `medium_max` by one point moves the sessions that score exactly that from heavy to medium.
- You want fewer and safer suggestions: raise `router.min_saving_ratio` (`2` advises only switches that halve the cost), or set `router.recommend.medium` to `null` so that only light sessions are compared.
- You use one vendor: point `router.recommend` at that vendor's cheaper model, for example `{light: claude-sonnet-5-5, medium: claude-sonnet-5-5, heavy: null}`. The model must be in the price table with a verified price.
- The list is still noisy: raise `router.advise.min_cost_cents`.
- One signal misleads you: set both of its thresholds far above anything you will see.
- `run` picks heavy too often: set `router.run.tiers.medium_max` to 3 and heavy needs 4 points. Too rarely: lower `router.run.prompt_chars` and `router.run.repo_files`, or add keywords in the words you write, for example `refator` covers `refatorar` and `refatoração`.

`agentfare advise --all` shows the score and the one-line explanation of every session after each change.

</details>
