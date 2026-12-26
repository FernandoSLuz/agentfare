**English** | [Português (Brasil)](PRICES.pt-BR.md)

# Prices

## Pricing sources

Every price was read from the provider's own pricing or model page, in US dollars per million tokens, on the date in the Checked column: 2026-09-30, except for `claude-fable-5-2` and `claude-haiku-5-5`, read on 2026-12-07, and for `claude-sonnet-5-5`, `gpt-5.6-sol`, `gpt-6.2-astra`, `gpt-6.2-sol`, `gpt-6.1-terra`, `gpt-6-luna`, `gemini-2.5-pro` and the seven Gemini rows that Google's pricing page still lists (`gemini-3.8-flash`, `gemini-3.6-flash`, `gemini-3.5-flash-lite`, `gemini-3.1-pro-preview`, `gemini-3.1-flash-lite`, `gemini-3-flash-preview` and `gemini-2.5-flash-lite`), read on 2026-12-08. [docs/PRICING-SOURCES.md](PRICING-SOURCES.md) records what was read where and what is ambiguous. Three models have no verified price, five rows keep an earlier price across a dated change, and a few prices carry a date that will change them.

<details>
<summary>The price table, the unverified models and the dated prices</summary>

A `-` means the provider publishes no separate price, so the input price applies (1-hour cache writes fall back to the 5-minute write price first).

<!-- generated: prices -->

| Model | Input | Cached input | Output | Cache write (5 min) | Cache write (1 h) | Source | Checked |
|---|---|---|---|---|---|---|---|
| `claude-fable-5` | 10.00 | 1.00 | 50.00 | 12.50 | 20.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-09-30 |
| `claude-fable-5-1` | 10.00 | 0.25 | 50.00 | 12.50 | 20.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-09-30 |
| `claude-fable-5-2` | 8.00 | 0.20 | 40.00 | 10.00 | 16.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-12-07 |
| `claude-haiku-4-5` | 1.00 | 0.10 | 5.00 | 1.25 | 2.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-09-30 |
| `claude-haiku-5-5` | 0.10 | 0.01 | 0.50 | 0.125 | 0.20 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-12-07 |
| `claude-opus-4-8` | 5.00 | 0.50 | 25.00 | 6.25 | 10.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-09-30 |
| `claude-opus-5` | 5.00 | 0.50 | 25.00 | 6.25 | 10.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-09-30 |
| `claude-opus-5-5` | 4.00 | 0.20 | 20.00 | 5.00 | 8.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-09-30 |
| `claude-sonnet-5` | 2.00 | 0.20 | 10.00 | 2.50 | 4.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-09-30 |
| `claude-sonnet-5-5` | 2.00 | 0.10 | 10.00 | 2.50 | 4.00 | <https://platform.claude.com/docs/en/about-claude/pricing> | 2026-12-08 |
| `gemini-2.5-flash` | 0.30 | 0.03 | 2.50 | - | - | <https://ai.google.dev/gemini-api/docs/pricing> | 2026-09-30 |
| `gemini-2.5-flash-lite` | 0.10 | 0.01 | 0.40 | - | - | <https://aistudio.google.com/docs/pricing.md> | 2026-12-08 |
| `gemini-2.5-pro` | 1.50 | 0.15 | 7.50 | - | - | <https://aistudio.google.com/docs/deprecations.md> | 2026-12-08 |
| `gemini-3-flash` | unverified | unverified | unverified | - | - | <https://ai.google.dev/gemini-api/docs/pricing> | 2026-09-30 |
| `gemini-3-flash-preview` | 0.50 | 0.05 | 3.00 | - | - | <https://aistudio.google.com/docs/pricing.md> | 2026-12-08 |
| `gemini-3-pro-preview` | unverified | unverified | unverified | - | - | <https://ai.google.dev/gemini-api/docs/deprecations> | 2026-09-30 |
| `gemini-3.1-flash-lite` | 0.25 | 0.025 | 1.50 | - | - | <https://aistudio.google.com/docs/pricing.md> | 2026-12-08 |
| `gemini-3.1-pro-preview` | 2.00 | 0.20 | 12.00 | - | - | <https://aistudio.google.com/docs/pricing.md> | 2026-12-08 |
| `gemini-3.5-flash` | 1.50 | 0.15 | 9.00 | - | - | <https://ai.google.dev/gemini-api/docs/pricing> | 2026-09-30 |
| `gemini-3.5-flash-lite` | 0.30 | 0.03 | 2.50 | - | - | <https://aistudio.google.com/docs/pricing.md> | 2026-12-08 |
| `gemini-3.6-flash` | 1.50 | 0.15 | 7.50 | - | - | <https://aistudio.google.com/docs/pricing.md> | 2026-12-08 |
| `gemini-3.7-flash` | 0.75 | 0.075 | 3.75 | - | - | <https://ai.google.dev/gemini-api/docs/pricing> | 2026-09-30 |
| `gemini-3.8-flash` | 1.50 | 0.15 | 7.50 | - | - | <https://aistudio.google.com/docs/pricing.md> | 2026-12-08 |
| `codex-auto-review` | unverified | unverified | unverified | - | - | <https://learn.chatgpt.com/docs/sandboxing/auto-review> | 2026-09-30 |
| `gpt-5.6-luna` | 0.20 | 0.02 | 1.20 | 0.25 | - | <https://developers.openai.com/api/docs/pricing.md> | 2026-09-30 |
| `gpt-5.6-sol` | 5.00 | 0.50 | 30.00 | 6.25 | - | <https://developers.openai.com/api/docs/pricing.md> | 2026-12-08 |
| `gpt-5.6-terra` | 2.00 | 0.20 | 12.00 | 2.50 | - | <https://developers.openai.com/api/docs/pricing.md> | 2026-09-30 |
| `gpt-6-astra` | 10.00 | 1.00 | 50.00 | 12.50 | - | <https://developers.openai.com/api/docs/pricing> | 2026-09-30 |
| `gpt-6-luna` | 0.10 | 0.01 | 0.50 | 0.125 | - | <https://developers.openai.com/api/docs/pricing.md> | 2026-12-08 |
| `gpt-6-sol` | 2.00 | 0.20 | 10.00 | 2.50 | - | <https://developers.openai.com/api/docs/models/gpt-6-sol> | 2026-09-30 |
| `gpt-6.1-sol` | 2.00 | 0.10 | 10.00 | 2.50 | - | <https://developers.openai.com/api/docs/pricing> | 2026-09-30 |
| `gpt-6.1-terra` | 1.00 | 0.05 | 5.00 | 1.25 | - | <https://developers.openai.com/api/docs/pricing.md> | 2026-12-08 |
| `gpt-6.2-astra` | 8.00 | 0.40 | 40.00 | 10.00 | - | <https://developers.openai.com/api/docs/pricing.md> | 2026-12-08 |
| `gpt-6.2-sol` | 2.00 | 0.10 | 10.00 | 2.50 | - | <https://developers.openai.com/api/docs/pricing.md> | 2026-12-08 |
| `grok-4.7` | 2.00 | 0.50 | 6.00 | - | - | <https://docs.x.ai/developers/models/grok-4.7> | 2026-09-30 |

<!-- /generated -->

Dated and cloud-vendor spellings of these ids resolve to the same row through the `aliases:` list of the file. The table is generated from `src/agentfare/data/pricing.yaml`, and a test fails when the two differ.

Three models have no verified price, so their spend is left out of dollar totals and named in a warning:

- `codex-auto-review` is the internal Codex reviewer alias. OpenAI publishes no model page or price for it and does not name the model behind it.
- `gemini-3-flash` is an id Gemini CLI 0.60.0 uses, which Google's pricing page does not list (it lists `gemini-3-flash-preview`).
- `gemini-3-pro-preview` was shut down on 2026-03-09 and is no longer on the pricing page.

Five rows keep an earlier price across a dated change:

- `claude-sonnet-5-5`: cache reads cost $0.20 per 1M tokens from the release of the model on 2026-09-28 until 2026-10-06, and $0.10 since 2026-10-07: the release notes of the provider give the day. The row holds $0.10 and keeps $0.20 for the days before ([A price that changed](#a-price-that-changed)). A session from before that day is priced as it was billed, and the sessions of `agentfare demo`, which are from September 2026, are among them.
- `gemini-2.5-pro`: Google's deprecations page states that from 2026-12-01 API requests automatically route to Gemini 3.8 Flash at its rates. Usage through 2026-11-30 keeps $1.25 input, $0.125 cached input and $10.00 output (the sessions of `agentfare demo` are from September 2026 and do not change); from 2026-12-01 through 2026-12-31 it is priced at $0.75, $0.075 and $3.75; from 2027-01-01 at $1.50, $0.15 and $7.50 ([A price that changed](#a-price-that-changed)).
- `gemini-3.6-flash`: introductory pricing is $0.75 input, $0.075 cached input and $3.75 output through 2026-12-31, and Google's pricing page lists $1.50, $0.15 and $7.50 starting 2027-01-01. The row holds the 2027-01-01 prices and keeps the introductory ones through 2026-12-31 under `before` ([A price that changed](#a-price-that-changed)).
- `gemini-3.8-flash`: introductory pricing is $0.75 input, $0.075 cached input and $3.75 output through 2026-12-31, and Google's pricing page lists $1.50, $0.15 and $7.50 starting 2027-01-01. The row holds the 2027-01-01 prices and keeps the introductory ones through 2026-12-31 under `before` ([A price that changed](#a-price-that-changed)).
- `gpt-5.6-sol`: the promotional price ($4.00 input, $0.40 cached input, $5.00 cache write and $20.00 output) ran at least through 2026-11-21 and has ended; on 2026-12-08 the pricing page lists $5.00 input, $0.50 cached input, $6.25 cache write and $30.00 output. Since no page gives the exact end date, the row holds the list price and keeps the promotional price through 2026-11-21, with 2026-11-22 as the earliest possible day of the list price ([A price that changed](#a-price-that-changed)); usage between 2026-11-22 and the actual end of the promotion is over-counted.

Some other prices carry a date that will change them:

- `gemini-3.7-flash` had an introductory price through 2026-12-31 and is no longer listed on Google's pricing page (read on 2026-09-30).
- `gemini-3.1-flash-lite` is listed for shutdown on 2027-05-07 at the earliest.
- `claude-haiku-4-5` is active, and the deprecations page gives 2026-10-15 as the earliest retirement date.

The table stores the base tier: standard processing and prompts under the long-context threshold (for `claude-haiku-5-5`, prompts up to 100,000 tokens; a longer one costs five times as much). Long-context surcharges, fast mode, batch and regional pricing and cache storage fees are not modelled, and each model's note in the price file says which rules apply to it.

</details>

### Overriding prices

A file at `~/.agentfare/pricing.yaml` (or the path in `pricing_file:` of `config.yaml`) replaces the built-in table completely, so a model missing from your file counts as not in the price table. Start from a copy, then add a model or replace an `unverified` value with a number:

```sh
mkdir -p ~/.agentfare
table=$(agentfare prices --json | python3 -c 'import json, sys; print(json.load(sys.stdin)["pricing"]["path"])')
cp "$table" ~/.agentfare/pricing.yaml
agentfare prices    # names the file in use on its first line
```

A copy does not follow later releases, so compare it with the built-in table after an upgrade or delete it to go back to the packaged prices. Both `agentfare prices` and `agentfare doctor` report when the built-in table contains models missing from your override file. Give every model `input`, `cached_input` and `output`, each a number or the word `unverified`. A model without an `input` or `output` price is left out of the dollar totals, and a missing `cached_input`, `cache_write` or `cache_write_1h` is billed at the input price (1-hour writes at the 5-minute write price first). [docs/PRICING-SOURCES.md](PRICING-SOURCES.md#overriding-or-adding-prices) shows a full example.

### Local and self-hosted models

A model running on your own hardware has no per-token API bill, so people often put `0` in their override file. Local inference is not free: it uses electricity, ties up hardware you paid for, runs at the machine's own token speed and context limit, and may handle tool calls differently from the hosted model.

When `advise` compares a session against a model priced at `$0` in the table, it no longer labels the switch `(free)`: it prints `priced at $0 in table; excludes power, hardware and speed` (and `$0 in table, excludes local cost` in weekly reports). If you want `advise` and `summary` to reflect an estimated local cost instead of `$0`, enter your own per-1M-token estimate in `~/.agentfare/pricing.yaml` (for example from measured machine wattage, electricity tariff, hardware amortization and observed token throughput) and record the assumptions in the row's `note`.

### A price that changed

A row holds what the model costs now. When a provider changes a price, give the row the new numbers and keep what the model cost until then under `before`, with the first day of the new price:

```yaml
models:
  example-model:
    input: 2.0
    cached_input: 0.10
    output: 10.0
    before:
      - until: 2026-10-07
        input: 2.0
        cached_input: 0.20
        output: 10.0
```

Here cache reads cost $0.20 per 1M tokens until 2026-10-06 and $0.10 from 2026-10-07 on. Usage is priced at what the model cost in the 15-minute slot it was spent in ([Money is attributed to when it was spent](HOW-IT-WORKS.md#money-is-attributed-to-when-it-was-spent)), so a session from before that day keeps its price and one that runs across it is split at 00:00 UTC. A row without `before` prices all of its history at the numbers it holds. `agentfare prices` lists the earlier prices under the table, and `--json` gives them under `before`.

<details>
<summary>The rules of <code>before</code>, and the places that have no slot to go by</summary>

- `until` is the first day of the next price, written `YYYY-MM-DD`. Days are UTC, whatever your `timezone` is. Providers publish the day of a change and not the hour, so usage within hours of a change may be priced on the other side of it.
- An entry is a whole price. It states `input` and `output` as numbers, and a price it leaves out was not published then, so the input price applies, as in a row. Nothing is copied from the row, and `unverified` is not accepted.
- Several entries go oldest first, at most 20 for a model. A row whose `input` or `output` is `unverified` cannot have one.
- `advise` decides to switch or to keep on the tokens of the whole session, which have no slot, so the decision uses what the models cost on the day the session started. The money it shows, and `report` shows, is still priced slot by slot.
- `agentfare run` prices its estimate and its baseline at what the models cost today, also when the history behind the estimate is older than a change.
- `agentfare models` sets the list price of a model next to the price you effectively paid. The list price is the one the row holds, the newest, also for a period from before a change.
- `agentfare prices --refresh` compares a page with the price in force today, so a change written ahead of its day is compared with the earlier price until that day. `--write` keeps `before` as it is and dates a confirmed row as before. For a change written ahead of its day that date says the page showed the earlier price: the numbers of the row are on no page yet.

</details>

### Prompt-length tiers

Models whose provider charges higher rates for long prompts can declare ascending `prompt_tiers` entries with `above_tokens` (strictly greater than the threshold) and full verified prices (`input` and `output` required; optional fields are never copied from the base row):

```yaml
models:
  example-model:
    input: 1.0
    cached_input: 0.10
    output: 5.0
    prompt_tiers:
      - above_tokens: 100000
        input: 5.0
        cached_input: 0.50
        output: 25.0
```

`ModelPrice.for_prompt(prompt_tokens)` and `usage_cost_ucents(usage, price, prompt_tokens=...)` select the matching tier, and `agentfare prices --json` includes `prompt_tiers` on rows that declare them. Existing aggregate session reports do not have per-request prompt sizes, so they continue to price tokens at the base row.

### Checking the prices

```sh
agentfare prices --refresh
```

This is the only command that uses the network. It downloads each model's source page once, compares what it finds with the table and never edits a price.

<details>
<summary>How the check works and what it cannot verify</summary>

It downloads the source page of each model once (no cookies, at most 5 MB and 60 seconds per page), turns it into text, finds the first table that shows the model's name and ties each number to its label. Each model ends up as `confirmed`, `changed?` (a price differs or is missing, and both values are printed), `not-found` or `error`. Add `--unverified` to check only the unverified rows. A source whose host is loopback, private, link-local or unspecified, or resolves to one, is refused with an error (a redirect to one too) unless you pass `--allow-private-hosts`; the packaged table names public hosts only. Google's pricing page is read in its Markdown view, which is written in Markdoc: a table there is a list between `{% table %}` and `{% /table %}` and is read row by row, the title of a tab (`{% tab title="Batch" %}`) is the caption of the table under it, and a heading is read as the id it carries (`{% id="gemini-3.8-flash-tts" %}`).

It never edits a price. `--write` saves the table to the override file `~/.agentfare/pricing.yaml` and sets `checked` to today for confirmed models only. It cannot verify pages that draw their prices with JavaScript, a price the page states only as a multiplier such as "cache writes cost 1.25x input", or the tier and long-context rules kept in each note. Only the first table's standard numbers count, not Batch, Fast or long-context rates: a table whose caption opens with the name of another tier (Batch, Flex, Priority, Fast, Ultrafast) is passed over, and a model shown only there comes back `not-found`. A confirmed row means the numbers are on the page under their labels, not that the row is complete. The exit code is 1 when no model could be checked at all.

</details>
