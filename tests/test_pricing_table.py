"""The built-in price table: seeded prices, provenance, honesty about unverified values, round trip."""

from __future__ import annotations

import datetime
import re
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse

import pytest
import yaml

from agentfare.config import DEFAULT_CONFIG
from agentfare.cost import usage_cost_ucents
from agentfare.models import Usage
from agentfare.pricefetch import check_page, extract_text
from agentfare.pricing import UNVERIFIED, PRICE_FIELDS, PriceTable, builtin_path, dump_pricing, load_pricing, parse_pricing

OFFICIAL_HOSTS = {
    "developers.openai.com",
    "learn.chatgpt.com",  # permanent (308) redirect target of developers.openai.com/codex/...
    "openai.com",
    "platform.claude.com",
    "docs.claude.com",
    "claude.com",
    "ai.google.dev",
    "aistudio.google.com",  # permanent (301) redirect target of ai.google.dev/gemini-api/docs/...
    "docs.x.ai",
}
PROVIDERS = {"openai", "anthropic", "google", "xai"}

# Prices the product owner seeded (USD per 1M tokens, checked 2026-09-30): input, cached input, output.
SEEDED = {
    "gpt-6.1-sol": ("2.0", "0.10", "10.0"),
    "gpt-6-astra": ("10.0", "1.0", "50.0"),
    "gpt-6-sol": ("2.0", "0.20", "10.0"),
}

# Every model id the real Claude Code and Codex logs on the dev machine contained (dated Claude ids are
# covered by the alias test below), the Gemini CLI ids that are still served, grok-4.7, and gpt-6.2-sol, which
# is in none of those logs: it is the model the Codex docs name for everyday coding.
LOGGED_MODELS = [
    "claude-opus-5-5",
    "claude-sonnet-5-5",
    "claude-opus-5",
    "claude-sonnet-5",
    "claude-fable-5",
    "claude-fable-5-1",
    "claude-fable-5-2",
    "claude-opus-4-8",
    "claude-haiku-4-5",
    "claude-haiku-5-5",
    "gpt-6.1-sol",
    "gpt-6.1-terra",
    "gpt-6.2-astra",
    "gpt-6.2-sol",
    "gpt-6-astra",
    "gpt-6-sol",
    "gpt-6-luna",
    "gpt-5.6-luna",
    "gpt-5.6-sol",
    "gpt-5.6-terra",
    "codex-auto-review",
    "grok-4.7",
    "gemini-3.5-flash",
    "gemini-3.1-pro-preview",
    "gemini-3-flash-preview",
    "gemini-3.1-flash-lite",
    "gemini-2.5-pro",
    "gemini-2.5-flash",
]


@pytest.fixture(scope="module")
def raw() -> dict:
    return yaml.safe_load(builtin_path().read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def table():
    return load_pricing(path=builtin_path())


def test_builtin_table_loads(table):
    assert table.path == builtin_path()
    assert len(table.models) >= len(LOGGED_MODELS)


@pytest.mark.parametrize("model", sorted(SEEDED))
def test_seeded_prices_are_exact(table, model):
    inp, cached, out = SEEDED[model]
    p = table.models[model]
    assert (p.input, p.cached_input, p.output) == (Decimal(inp), Decimal(cached), Decimal(out))
    assert p.unverified_fields == ()
    assert p.provider == "openai"


# OpenAI models added after the seed, read on 2026-09-30 from developers.openai.com: input, cached input,
# output and cache writes (the 1.25x rule the model pages state).
OPENAI_5_6 = {
    "gpt-5.6-sol": ("4.0", "0.40", "20.0", "5.0"),  # promotional, at least through 2026-11-21
    "gpt-5.6-terra": ("2.0", "0.20", "12.0", "2.5"),
    "gpt-5.6-luna": ("0.20", "0.02", "1.20", "0.25"),
}


# Claude models added after the first table, read on 2026-12-07 from the "Model pricing" table of the Anthropic pricing page:
# input, cache read, output, 5-minute cache write, 1-hour cache write. Both were in real Claude Code logs before they were here.
ANTHROPIC_2026_12 = {
    "claude-fable-5-2": ("8.0", "0.20", "40.0", "10.0", "16.0"),
    "claude-haiku-5-5": ("0.10", "0.01", "0.50", "0.125", "0.20"),  # the row "for prompts up to 100,000 tokens"
}


@pytest.mark.parametrize("model", sorted(ANTHROPIC_2026_12))
def test_the_claude_models_added_in_december_2026_are_priced_as_published(table, model):
    p = table.models[model]
    assert (p.input, p.cached_input, p.output, p.cache_write, p.cache_write_1h) == tuple(Decimal(v) for v in ANTHROPIC_2026_12[model])
    assert p.provider == "anthropic" and p.unverified_fields == ()
    assert p.source == "https://platform.claude.com/docs/en/about-claude/pricing" and p.checked == "2026-12-07"
    assert table.priced(model) is p


def test_claude_haiku_5_5_says_that_a_long_prompt_costs_more(table):
    """The page prices Haiku 5.5 by prompt length: the row holds the price up to 100,000 tokens, and the schema has no column
    for the higher one, so the note carries it (a refresh must not drop it)."""
    note = table.models["claude-haiku-5-5"].note
    assert "up to 100,000 tokens" in note and "over 100,000 tokens" in note
    assert "0.50 in / 0.05 cached / 2.50 out" in note and "0.625 and 1.00" in note
    p = table.models["claude-haiku-5-5"]
    assert (p.input * 5, p.cached_input * 5, p.output * 5, p.cache_write * 5, p.cache_write_1h * 5) == tuple(Decimal(v) for v in ("0.50", "0.05", "2.50", "0.625", "1.00"))


# claude-sonnet-5-5 is the first row with a price that changed. The release notes of the Claude Developer Platform
# (platform.claude.com/docs/en/release-notes/overview, entry "October 7, 2026", read on 2026-12-08) say:
SONNET_5_5_RELEASE_NOTE = (
    "We’ve lowered the price of prompt cache reads on Claude Sonnet 5.5 from $0.20 USD to $0.10 USD per million tokens: "
    "0.05x the base input price instead of 0.1x. Cache writes and all other prices are unchanged."
)
# input, cache read, output, 5-minute cache write, 1-hour cache write
SONNET_5_5_SINCE_2026_10_07 = ("2.0", "0.10", "10.0", "2.5", "4.0")  # the pricing page on 2026-12-08
SONNET_5_5_UNTIL_2026_10_06 = ("2.0", "0.20", "10.0", "2.5", "4.0")  # the pricing page on 2026-09-30, two days after the model came out
# The "Model pricing" table of the Anthropic pricing page as its Markdown view listed it on 2026-12-08: the header, the row
# of the model with the rows above and below it, and the footnote of the cache price, verbatim.
ANTHROPIC_MODEL_PRICING_2026_12 = """\
| Model | Base input tokens | 5m cache writes | 1h cache writes | Cache hits and refreshes | Output tokens |
| :---- | :---- | :---- | :---- | :---- | :---- |
| Claude Opus 5.5 | $4 / MTok | $5 / MTok | $8 / MTok | $0.20 / MTok<sup>2</sup> | $20 / MTok |
| Claude Opus 5 | $5 / MTok | $6.25 / MTok | $10 / MTok | $0.50 / MTok | $25 / MTok |
| Claude Sonnet 5.5 | $2 / MTok | $2.50 / MTok | $4 / MTok | $0.10 / MTok<sup>2</sup> | $10 / MTok |
| Claude Sonnet 5 | $2 / MTok<sup>3</sup> | $2.50 / MTok | $4 / MTok | $0.20 / MTok | $10 / MTok<sup>3</sup> |
| Claude Sonnet 4.6 | $3 / MTok | $3.75 / MTok | $6 / MTok | $0.30 / MTok | $15 / MTok |

*<sup>2 Cache hits and refreshes on Claude Opus 5.5 and Claude Sonnet 5.5 are priced at 0.05x the base input price.</sup>*
"""


def five_prices(p):
    return p.input, p.cached_input, p.output, p.cache_write, p.cache_write_1h


def test_claude_sonnet_5_5_holds_what_it_costs_now_and_what_it_cost_until_2026_10_06(table):
    """The row is the price of today. What the model cost from its release to 2026-10-06 is kept with the first day of the new
    price, so a session from before the cut is priced as it was billed (the demo and the fixtures are from September 2026)."""
    p = table.models["claude-sonnet-5-5"]
    assert five_prices(p) == tuple(Decimal(v) for v in SONNET_5_5_SINCE_2026_10_07)
    assert [earlier.until for earlier in p.before] == ["2026-10-07"]
    assert five_prices(p.at("2026-10-06T23:45:00Z")) == tuple(Decimal(v) for v in SONNET_5_5_UNTIL_2026_10_06)
    assert p.at("2026-10-07T00:00:00Z") is p and p.at("2026-09-28T00:00:00Z") == p.at("2026-10-06T23:45:00Z")
    assert p.provider == "anthropic" and p.unverified_fields == () and table.priced("claude-sonnet-5-5") is p
    assert p.source == "https://platform.claude.com/docs/en/about-claude/pricing" and p.checked == "2026-12-08"
    assert "2026-10-07" in p.note and "0.20" in p.note  # the note says what changed and when, next to the numbers
    # the two prices are the two the release note names, and nothing else moved
    said = [Decimal(v) for v in re.findall(r"\$(\d+\.\d+) USD", SONNET_5_5_RELEASE_NOTE)]
    assert said == [p.at("2026-10-06T23:45:00Z").cached_input, p.cached_input]
    changed = {f for f in PRICE_FIELDS if getattr(p, f) != getattr(p.at("2026-10-06T23:45:00Z"), f)}
    assert changed == {"cached_input"} and "Cache writes and all other prices are unchanged." in SONNET_5_5_RELEASE_NOTE


def test_the_pricing_page_of_december_2026_confirms_claude_sonnet_5_5_and_not_its_earlier_price(table):
    """Read with the check `prices --refresh` runs, which compares the page with the price in force on the day it runs."""
    page = extract_text(ANTHROPIC_MODEL_PRICING_2026_12, "text/markdown")
    models = ["claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5", "claude-sonnet-5"]
    assert {m: c.status for m, c in check_page(page, table, models).items()} == dict.fromkeys(models, "confirmed")
    earlier = PriceTable(models={m: p.at("2026-10-06T23:45:00Z") for m, p in table.models.items()}, aliases=table.aliases)
    was = check_page(page, earlier, models)
    assert {m: c.status for m, c in was.items()} == {**dict.fromkeys(models, "confirmed"), "claude-sonnet-5-5": "changed"}
    assert {f.field: f.page for f in was["claude-sonnet-5-5"].fields if not f.found} == {"cached_input": Decimal("0.10")}


def test_the_sources_document_shows_the_anthropic_rows_and_the_change_of_claude_sonnet_5_5(table):
    """docs/PRICING-SOURCES.md is where a reader checks a row against what was read. Its Anthropic table gives the five prices
    each row holds, and for the row whose price changed it quotes the release note and says until when the earlier price
    applied."""
    text = (Path(__file__).resolve().parent.parent / "docs" / "PRICING-SOURCES.md").read_text(encoding="utf-8")
    start = text.index("| Model id | Input | Output | 5m write (`cache_write`) | 1h write (`cache_write_1h`) | Cache read | Status |")
    rows = {}
    for line in text[start:].splitlines()[2:]:
        if not line.startswith("|"):
            break
        model, *cells = (cell.strip() for cell in line.strip("|").split("|"))
        rows[model.strip("`")] = cells
    assert sorted(rows) == sorted(m for m, p in table.models.items() if p.provider == "anthropic")
    for model, (*prices, status) in rows.items():
        p = table.models[model]
        assert [Decimal(v) for v in prices] == [p.input, p.output, p.cache_write, p.cache_write_1h, p.cached_input], model
        assert status.startswith("verified"), model
    sonnet = table.models["claude-sonnet-5-5"]
    (earlier,) = sonnet.before
    last_day = (datetime.date.fromisoformat(earlier.until) - datetime.timedelta(days=1)).isoformat()
    status = rows["claude-sonnet-5-5"][-1]
    assert f"verified on {sonnet.checked}" in status and f"{dict(earlier.prices)['cached_input']} until {last_day}" in status
    assert f"Sonnet 5.5 went from 0.1x to 0.05x on {earlier.until}" in " ".join(text.split())
    assert SONNET_5_5_RELEASE_NOTE.replace("\u2019", "'") in " ".join(text.split())  # the page writes the apostrophe as U+2019


def test_the_sources_document_tables_match_every_provider_row(table):
    """docs/PRICING-SOURCES.md has one summary table per provider. Every model and price in the OpenAI, Google and xAI tables
    matches pricing.yaml, just as the Anthropic table above does."""
    text = (Path(__file__).resolve().parent.parent / "docs" / "PRICING-SOURCES.md").read_text(encoding="utf-8")

    def read_table(section_heading: str, header: str) -> dict[str, list[str]]:
        sub = text[text.index(section_heading) :]
        start = sub.index(header)
        rows = {}
        for line in sub[start:].splitlines()[2:]:
            if not line.startswith("|"):
                break
            model, *cells = (cell.strip() for cell in line.strip("|").split("|"))
            rows[model.strip("`")] = cells
        return rows

    specs = [
        ("openai", "## OpenAI", "| Model id | Input | Cached | Cache write | Output | Where | Status |", ("input", "cached_input", "cache_write", "output")),
        ("google", "## Google (Gemini)", "| Model id | Input | Cached | Output | Status |", ("input", "cached_input", "output")),
        ("xai", "## xAI (Grok)", "| Model id | Input | Cached | Output | Status |", ("input", "cached_input", "output")),
    ]
    for provider, section_heading, header, fields in specs:
        rows = read_table(section_heading, header)
        expected = sorted(m for m, p in table.models.items() if p.provider == provider)
        assert sorted(rows) == expected, provider
        for model in expected:
            p = table.models[model]
            for field, cell in zip(fields, rows[model], strict=False):
                if field in p.unverified_fields:
                    assert cell == "unverified", f"{model}.{field}"
                elif (val := getattr(p, field)) is None:
                    assert cell == "", f"{model}.{field}"
                else:
                    assert Decimal(cell) == val, f"{model}.{field}"


def test_every_pricing_yaml_header_comment_matches_its_row(table):
    """Each model block in pricing.yaml opens with `# <model> | source: <url> | checked: <YYYY-MM-DD>` matching its fields."""
    text = builtin_path().read_text(encoding="utf-8")
    headers = {}
    for m in re.finditer(
        r"^  # ([^|\n]+?)\s*\|\s*source:\s*([^|\n]+?)\s*\|\s*checked:\s*(\d{4}-\d{2}-\d{2})\s*\n  ([^:\s]+):",
        text,
        re.M,
    ):
        headers[m.group(4).strip()] = (m.group(1).strip(), m.group(2).strip(), m.group(3).strip())
    assert sorted(headers) == sorted(table.models)
    for model, p in table.models.items():
        assert headers[model] == (model, p.source, p.checked), model


def test_no_other_row_of_the_packaged_table_has_an_earlier_price(table):
    """A second row with ``before`` is a price change of its own: it comes with its source, its day and its tests."""
    assert sorted(m for m, p in table.models.items() if p.before) == ["claude-sonnet-5-5", "gemini-2.5-pro", "gemini-3.6-flash", "gemini-3.8-flash", "gpt-5.6-sol"]


@pytest.mark.parametrize("model", sorted(OPENAI_5_6))
def test_gpt_5_6_family_is_priced_as_published(table, model):
    p = table.models[model]
    on_sept = p.at("2026-09-30T00:00:00Z")
    assert (on_sept.input, on_sept.cached_input, on_sept.output, on_sept.cache_write) == tuple(Decimal(v) for v in OPENAI_5_6[model])
    assert on_sept.cache_write == on_sept.input * Decimal("1.25")
    assert p.provider == "openai" and p.unverified_fields == () and p.cache_write_1h is None
    assert urlparse(p.source).hostname == "developers.openai.com"
    assert p.checked == ("2026-12-08" if model == "gpt-5.6-sol" else "2026-09-30")
    assert table.priced(model) is p


def test_gpt_5_6_sol_holds_list_prices_and_keeps_promotional_rates_through_2026_11_21(table):
    p = table.models["gpt-5.6-sol"]
    assert (p.input, p.cached_input, p.output, p.cache_write) == (Decimal("5.0"), Decimal("0.50"), Decimal("30.0"), Decimal("6.25"))
    assert [earlier.until for earlier in p.before] == ["2026-11-22"]
    promo = p.at("2026-11-21T23:45:00Z")
    assert (promo.input, promo.cached_input, promo.output, promo.cache_write) == (Decimal("4.0"), Decimal("0.40"), Decimal("20.0"), Decimal("5.0"))
    assert p.at("2026-11-22T00:00:00Z") is p
    assert p.checked == "2026-12-08" and "2026-11-21" in p.note and "2026-11-22" in p.note


# The Standard table of the OpenAI pricing page, as its Markdown view lists it (read 2026-09-30). The HTML view draws
# only the first three rows and collapses the rest behind JavaScript, so `prices --refresh` can read the others only
# in this view (or on a model page, which shows no cache-write cell for the GPT-5.6 models).
OPENAI_PRICING_MD = "https://developers.openai.com/api/docs/pricing.md"
OPENAI_STANDARD_TABLE = """\
Prices per 1M tokens.

| Model | Short context input | Short context cached input | Short context cache writes | Short context output | Long context input | Long context cached input | Long context cache writes | Long context output |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt-6-astra | $10.00 | $1.00 | $12.50 | $50.00 | $20.00 | $2.00 | $25.00 | $75.00 |
| gpt-6.1-sol | $2.00 | $0.10 | $2.50 | $10.00 | $4.00 | $0.20 | $5.00 | $15.00 |
| gpt-6-luna | $0.10 | $0.01 | $0.125 | $0.50 | $0.20 | $0.02 | $0.25 | $0.75 |
| gpt-6-sol | $2.00 | $0.20 | $2.50 | $10.00 | $4.00 | $0.40 | $5.00 | $15.00 |
| gpt-5.6-sol | $4.00 | $0.40 | $5.00 | $20.00 | $8.00 | $0.80 | $10.00 | $30.00 |
| gpt-5.6-terra | $2.00 | $0.20 | $2.50 | $12.00 | $4.00 | $0.40 | $5.00 | $18.00 |
| gpt-5.6-luna | $0.20 | $0.02 | $0.25 | $1.20 | $0.40 | $0.04 | $0.50 | $1.80 |
"""
STANDARD_TABLE_MODELS = [row.split("|")[1].strip() for row in OPENAI_STANDARD_TABLE.splitlines() if row.startswith("| gpt-")]


def test_the_pricing_pages_standard_table_confirms_every_openai_row_it_lists(table):
    page = extract_text(OPENAI_STANDARD_TABLE, "text/markdown")
    on_sept = PriceTable(models={m: p.at("2026-09-30T00:00:00Z") for m, p in table.models.items()}, aliases=table.aliases)
    checks = check_page(page, on_sept, STANDARD_TABLE_MODELS)
    assert {model: check.status for model, check in checks.items()} == dict.fromkeys(STANDARD_TABLE_MODELS, "confirmed")


@pytest.mark.parametrize("model", sorted(OPENAI_5_6))
def test_gpt_5_6_rows_cite_the_page_view_that_shows_their_cache_writes(table, model):
    assert table.models[model].source == OPENAI_PRICING_MD


# The same table as its Markdown view lists it on 2026-12-08. The cache-write column became two (30-minute and 12-hour
# writes), output moved next to input, and three models joined. The rows of models that are not tabled (gpt-5.5 and older)
# are left out, as above.
OPENAI_STANDARD_TABLE_2026_12 = """\
Prices per 1M tokens.

### Standard pricing data

| Model | Short context input | Short context output | Short context cached input | Short context 30m write | Short context 12h write | Long context input | Long context output | Long context cached input | Long context 30m write | Long context 12h write |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt-6.2-astra | $8.00 | $40.00 | $0.40 | $10.00 | $20.00 | $16.00 | $60.00 | $0.80 | $20.00 | $40.00 |
| gpt-6.2-sol | $2.00 | $10.00 | $0.10 | $2.50 | $5.00 | $4.00 | $15.00 | $0.20 | $5.00 | $10.00 |
| gpt-6-astra | $10.00 | $50.00 | $1.00 | $12.50 | $25.00 | $20.00 | $75.00 | $2.00 | $25.00 | $50.00 |
| gpt-6.1-sol | $2.00 | $10.00 | $0.10 | $2.50 | $5.00 | $4.00 | $15.00 | $0.20 | $5.00 | $10.00 |
| gpt-6.1-terra | $1.00 | $5.00 | $0.05 | $1.25 | $2.50 | $2.00 | $7.50 | $0.10 | $2.50 | $5.00 |
| gpt-6-luna | $0.10 | $0.50 | $0.01 | $0.125 | $0.25 | $0.20 | $0.75 | $0.02 | $0.25 | $0.50 |
| gpt-6-sol | $2.00 | $10.00 | $0.20 | $2.50 | $5.00 | $4.00 | $15.00 | $0.40 | $5.00 | $10.00 |
| gpt-5.6-sol | $5.00 | $30.00 | $0.50 | $6.25 | $12.50 | $10.00 | $45.00 | $1.00 | $12.50 | $25.00 |
| gpt-5.6-terra | $2.00 | $12.00 | $0.20 | $2.50 | $5.00 | $4.00 | $18.00 | $0.40 | $5.00 | $10.00 |
| gpt-5.6-luna | $0.20 | $1.20 | $0.02 | $0.25 | $0.50 | $0.40 | $1.80 | $0.04 | $0.50 | $1.00 |
"""
STANDARD_TABLE_MODELS_2026_12 = [row.split("|")[1].strip() for row in OPENAI_STANDARD_TABLE_2026_12.splitlines() if row.startswith("| gpt-")]
EVERY_STANDARD_TABLE_MODEL = sorted({*STANDARD_TABLE_MODELS, *STANDARD_TABLE_MODELS_2026_12})

# OpenAI models added on 2026-12-08 from that table: input, cached input, output and 30-minute cache writes. gpt-6.2-astra and
# gpt-6.1-terra were in real Codex logs before they were here; gpt-6.2-sol is the one the Codex docs name for everyday coding.
OPENAI_2026_12 = {
    "gpt-6.2-astra": ("8.0", "0.40", "40.0", "10.0"),
    "gpt-6.2-sol": ("2.0", "0.10", "10.0", "2.5"),
    "gpt-6.1-terra": ("1.0", "0.05", "5.0", "1.25"),
}
# What one million tokens of a 12-hour cache write cost on the rows read that day (2.5x input). The schema has one write
# column for OpenAI, the 30-minute one, so the note carries this price.
OPENAI_12_HOUR_WRITES = {
    "gpt-5.6-sol": "12.50", "gpt-6.2-astra": "20.00", "gpt-6.2-sol": "5.00", "gpt-6.1-terra": "2.50", "gpt-6-luna": "0.25",
}


def test_the_standard_table_grew_by_the_three_models_added_in_december_2026():
    assert set(STANDARD_TABLE_MODELS_2026_12) - set(STANDARD_TABLE_MODELS) == set(OPENAI_2026_12)
    assert set(STANDARD_TABLE_MODELS) <= set(STANDARD_TABLE_MODELS_2026_12)


@pytest.mark.parametrize("model", sorted(OPENAI_2026_12))
def test_the_openai_models_added_in_december_2026_are_priced_as_published(table, model):
    p = table.models[model]
    assert (p.input, p.cached_input, p.output, p.cache_write) == tuple(Decimal(v) for v in OPENAI_2026_12[model])
    assert p.provider == "openai" and p.unverified_fields == () and p.cache_write_1h is None
    assert p.source == OPENAI_PRICING_MD and p.checked == "2026-12-08"
    assert table.priced(model) is p


def test_gpt_6_luna_was_read_again_where_the_page_still_shows_its_standard_row(table):
    """The HTML view of the pricing page draws the first rows of each table only, and on 2026-12-08 gpt-6-luna is not one of
    those of the Standard table any more: `prices --refresh` read its Flex row there and reported the price as changed. The
    Markdown view shows the row, with the price the table already had."""
    p = table.models["gpt-6-luna"]
    assert (p.input, p.cached_input, p.output, p.cache_write) == tuple(Decimal(v) for v in ("0.10", "0.01", "0.50", "0.125"))
    assert p.source == OPENAI_PRICING_MD and p.checked == "2026-12-08"


@pytest.mark.parametrize(("model", "price"), sorted(OPENAI_12_HOUR_WRITES.items()))
def test_rows_read_in_december_2026_say_what_a_12_hour_cache_write_costs(table, model, price):
    p = table.models[model]
    assert "cache_write is the 30-minute rate" in p.note and f"a 12-hour cache write costs {price} " in p.note
    assert Decimal(price) == p.input * Decimal("2.5") == p.cache_write * 2


def test_the_standard_table_read_in_december_2026_confirms_every_openai_row(table):
    """Read with the check `prices --refresh` runs. Every row in the Standard table, including gpt-5.6-sol at its post-promotion
    list price, is confirmed on the December 2026 page; the earlier promotional price of gpt-5.6-sol shows as changed against it."""
    page = extract_text(OPENAI_STANDARD_TABLE_2026_12, "text/markdown")
    checks = check_page(page, table, STANDARD_TABLE_MODELS_2026_12)
    assert {model: check.status for model, check in checks.items()} == dict.fromkeys(STANDARD_TABLE_MODELS_2026_12, "confirmed")
    earlier = PriceTable(models={m: p.at("2026-11-21T23:45:00Z") for m, p in table.models.items()}, aliases=table.aliases)
    was = check_page(page, earlier, STANDARD_TABLE_MODELS_2026_12)
    assert {model: check.status for model, check in was.items()} == {**dict.fromkeys(STANDARD_TABLE_MODELS_2026_12, "confirmed"), "gpt-5.6-sol": "changed"}
    shown = {field.field: field.page for field in was["gpt-5.6-sol"].fields}
    assert shown == {"input": Decimal("5.00"), "cached_input": Decimal("0.50"), "output": Decimal("30.00"), "cache_write": Decimal("6.25")}


@pytest.mark.parametrize("model", EVERY_STANDARD_TABLE_MODEL)
def test_notes_do_not_deny_a_row_the_pricing_page_lists(table, model):
    note = table.models[model].note
    assert "does not list" not in note and "lists only" not in note


def test_openai_long_context_rule_names_the_cache_rates(table):
    """The pricing page's long-context cells double the cached-input and cache-write rates too, not only input."""
    rows = {name: p for name, p in table.models.items() if p.provider == "openai" and "272K" in p.note}
    assert set(rows) == set(EVERY_STANDARD_TABLE_MODEL)
    for name, p in rows.items():
        assert "2x input and cache rates and 1.5x output" in p.note, name


def test_gpt_5_6_ids_are_not_the_gpt_6_models(table):
    for family in ("sol", "luna"):
        assert table.resolve(f"gpt-5.6-{family}") == f"gpt-5.6-{family}"
        assert table.resolve(f"gpt-6-{family}") == f"gpt-6-{family}"
        assert table.models[f"gpt-5.6-{family}"].input != table.models[f"gpt-6-{family}"].input


# The page the Google rows cite draws its tables with JavaScript since then: read without it, it names no model. Its Markdown
# view is written in Markdoc. Below, the heading and the Standard tab of each section that is a row of the table, as
# https://aistudio.google.com/docs/pricing.md was served on 2026-12-08, with nothing changed but the spaces that end some
# lines and the lines left out: the head of each section, the rows about grounding and data use, and the other tabs.
GOOGLE_PRICING_MD = "https://aistudio.google.com/docs/pricing.md"
GEMINI_STANDARD_TABS_2026_12 = """\
## Gemini 3.8 Flash  {% id="gemini-3.8-flash" %}

{% tabs %}
  {% tab title="Standard" %}
  {% table %}
  * Feature
  * Free Tier
  * Paid Tier, per 1M tokens in USD

  ---

  * Input price
  * Free of charge
  * $0.75 through December 31, 2026.
  $1.50 starting January 1, 2027.

  ---

  * Output price (including thinking tokens)
  * Free of charge
  * $3.75 through December 31, 2026.
  $7.50 starting January 1, 2027.

  ---

  * Context caching price
  * Free of charge
  * $0.075 through December 31, 2026.
  $0.15 starting January 1, 2027.
  $0.50 / 1,000,000 tokens per hour (storage price) through December 31, 2026.
  $1.00 / 1,000,000 tokens per hour (storage price) starting January 1, 2027.

  {% /table %}

  {% /tab %}

{% /tabs %}

## Gemini 3.6 Flash  {% id="gemini-3.6-flash" %}

{% tabs %}
  {% tab title="Standard" %}
  {% table %}
  * Feature
  * Free Tier
  * Paid Tier, per 1M tokens in USD

  ---

  * Input price
  * Free of charge
  * $0.75 through December 31, 2026.
  $1.50 starting January 1, 2027.

  ---

  * Output price (including thinking tokens)
  * Free of charge
  * $3.75 through December 31, 2026.
  $7.50 starting January 1, 2027.

  ---

  * Context caching price
  * Free of charge
  * $0.075 through December 31, 2026.
  $0.15 starting January 1, 2027.
  $0.50 / 1,000,000 tokens per hour (storage price) through December 31, 2026.
  $1.00 / 1,000,000 tokens per hour (storage price) starting January 1, 2027.

  {% /table %}

  {% /tab %}

{% /tabs %}

## Gemini 3.5 Flash-Lite  {% id="gemini-3.5-flash-lite" %}

{% tabs %}
  {% tab title="Standard" %}
  {% table %}
  * Feature
  * Free Tier
  * Paid Tier, per 1M tokens in USD

  ---

  * Input price
  * Free of charge
  * $0.30 (text / image / video / audio)

  ---

  * Output price (including thinking tokens)
  * Free of charge
  * $2.50

  ---

  * Context caching price
  * Not available
  * $0.03
  $1.00 / 1,000,000 tokens per hour (storage price)

  {% /table %}

  {% /tab %}

{% /tabs %}

## Gemini 3.1 Pro Preview  {% id="gemini-3.1-pro-preview" %}

{% tabs %}
  {% tab title="Standard" %}
  {% table %}
  * Feature
  * Free Tier
  * Paid Tier, per 1M tokens in USD

  ---

  * Input price
  * Not available
  * $2.00, prompts <= 200k tokens
  $4.00, prompts > 200k tokens

  ---

  * Output price (including thinking tokens)
  * Not available
  * $12.00, prompts <= 200k tokens
  $18.00, prompts > 200k

  ---

  * Context caching price
  * Not available
  * $0.20, prompts <= 200k tokens
  $0.40, prompts > 200k
  $4.50 / 1,000,000 tokens per hour (storage price)

  {% /table %}

  {% /tab %}

{% /tabs %}

## Gemini 3.1 Flash-Lite  {% id="gemini-3.1-flash-lite" %}

{% tabs %}
  {% tab title="Standard" %}
  {% table %}
  * Feature
  * Free Tier
  * Paid Tier, per 1M tokens in USD

  ---

  * Input price
  * Free of charge
  * $0.25 (text / image / video)
  $0.50 (audio)

  ---

  * Output price (including thinking tokens)
  * Free of charge
  * $1.50

  ---

  * Context caching price
  * Not available
  * $0.025 (text / image / video)
  $0.05 (audio)
  $1.00 / 1,000,000 tokens per hour (storage price)

  {% /table %}

  {% /tab %}

{% /tabs %}

## Gemini 3 Flash Preview  {% id="gemini-3-flash-preview" %}

{% tabs %}
  {% tab title="Standard" %}
  {% table %}
  * Feature
  * Free Tier
  * Paid Tier, per 1M tokens in USD

  ---

  * Input price
  * Free of charge
  * $0.50 (text / image / video)
  $1.00 (audio)

  ---

  * Output price (including thinking tokens)
  * Free of charge
  * $3.00

  ---

  * Context caching price
  * Free of charge
  * $0.05 (text / image / video)
  $0.10 (audio)
  $1.00 / 1,000,000 tokens per hour (storage price)

  {% /table %}

  {% /tab %}

{% /tabs %}

## Gemini 2.5 Flash-Lite  {% id="gemini-2.5-flash-lite" %}

{% tabs %}
  {% tab title="Standard" %}
  {% table %}
  * Feature
  * Free Tier
  * Paid Tier, per 1M tokens in USD

  ---

  * Input price (text, image, video)
  * Free of charge
  * $0.10 (text / image / video)
  $0.30 (audio)

  ---

  * Output price (including thinking tokens)
  * Free of charge
  * $0.40

  ---

  * Context caching price
  * Not available
  * $0.01 (text / image / video)
  $0.03 (audio)
  $1.00 / 1,000,000 tokens per hour (storage price)

  {% /table %}

  {% /tab %}

{% /tabs %}
"""

# What those tabs show for the rows of the table on 2026-12-08: input, cached input and output.
# gemini-3.6-flash and gemini-3.8-flash hold the 2027-01-01 rates on the row and keep the introductory rates through 2026-12-31 under `before`.
GEMINI_2026_12 = {
    "gemini-3.8-flash": ("0.75", "0.075", "3.75"),  # "through December 31, 2026"
    "gemini-3.6-flash": ("0.75", "0.075", "3.75"),  # the same
    "gemini-3.5-flash-lite": ("0.30", "0.03", "2.50"),
    "gemini-3.1-pro-preview": ("2.0", "0.20", "12.0"),  # "prompts <= 200k tokens"
    "gemini-3.1-flash-lite": ("0.25", "0.025", "1.50"),  # text, image and video
    "gemini-3-flash-preview": ("0.50", "0.05", "3.00"),  # text, image and video
    "gemini-2.5-flash-lite": ("0.10", "0.01", "0.40"),  # text, image and video
}
GEMINI_FLASH_2027 = {
    "gemini-3.6-flash": ("1.50", "0.15", "7.50"),
    "gemini-3.8-flash": ("1.50", "0.15", "7.50"),
}
# Google rows with no section on that page. Nothing was read for them on 2026-12-08, so each keeps its last reading.
GEMINI_NOT_ON_THE_PAGE = ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-3-flash", "gemini-3-pro-preview", "gemini-3.5-flash", "gemini-3.7-flash"]


def test_every_google_row_is_one_the_pricing_page_lists_or_one_it_dropped(table):
    assert {name for name, p in table.models.items() if p.provider == "google"} == {*GEMINI_2026_12, *GEMINI_NOT_ON_THE_PAGE}
    sections = [line.split('"')[1] for line in GEMINI_STANDARD_TABS_2026_12.splitlines() if line.startswith("## ")]
    assert sections == list(GEMINI_2026_12)


@pytest.mark.parametrize("model", sorted(GEMINI_2026_12))
def test_the_gemini_rows_the_pricing_page_lists_were_read_again_in_december_2026(table, model):
    p = table.models[model]
    on_2026_12_08 = p.at("2026-12-08T00:00:00Z")
    assert (on_2026_12_08.input, on_2026_12_08.cached_input, on_2026_12_08.output) == tuple(Decimal(v) for v in GEMINI_2026_12[model])
    assert p.provider == "google" and p.unverified_fields == () and p.cache_write is None and p.cache_write_1h is None
    assert p.source == GOOGLE_PRICING_MD and p.checked == "2026-12-08"
    assert table.priced(model) is p


@pytest.mark.parametrize("model", sorted(GEMINI_FLASH_2027))
def test_gemini_flash_rows_encode_the_2027_01_01_price_step(table, model):
    """Through 2026-12-31 the introductory rates apply; from 2027-01-01 UTC the rates double as published on Google's page."""
    p = table.models[model]
    assert (p.input, p.cached_input, p.output) == tuple(Decimal(v) for v in GEMINI_FLASH_2027[model])
    assert [earlier.until for earlier in p.before] == ["2027-01-01"]
    before = p.at("2026-12-31T23:45:00Z")
    assert (before.input, before.cached_input, before.output) == tuple(Decimal(v) for v in GEMINI_2026_12[model])
    assert p.at("2027-01-01T00:00:00Z") is p
    assert "2026-12-31" in p.note and "2027-01-01" in p.note and "1.50 / 0.15 / 7.50" in p.note


def test_the_gemini_pricing_page_confirms_the_rows_it_lists_and_names_no_other_google_row(table):
    """Read with the check `prices --refresh` runs (comparing against the price in force on the check date). A row with a
    shorter name is not read in the section of a longer one: gemini-3.5-flash under gemini-3.5-flash-lite, gemini-3-flash
    under gemini-3-flash-preview, gemini-2.5-flash under gemini-2.5-flash-lite."""
    page = extract_text(GEMINI_STANDARD_TABS_2026_12, "text/markdown")
    on_check_day = PriceTable(models={m: p.at("2026-12-08T00:00:00Z") for m, p in table.models.items()}, aliases=table.aliases)
    checks = check_page(page, on_check_day, [*GEMINI_2026_12, *GEMINI_NOT_ON_THE_PAGE])
    assert {model: check.status for model, check in checks.items()} == {
        **dict.fromkeys(GEMINI_2026_12, "confirmed"),
        **dict.fromkeys(GEMINI_NOT_ON_THE_PAGE, "not_found"),
    }
    assert all(checks[model].detail.startswith("not named on this page") for model in GEMINI_NOT_ON_THE_PAGE)
    # Against the December page (where the introductory rates appear first in each cell), the 2027 rates show as changed
    # with the December numbers; once the introductory line is gone in January, check_page confirms the 2027 rates.
    on_2027 = PriceTable(models={m: p.at("2027-01-01T00:00:00Z") for m, p in table.models.items()}, aliases=table.aliases)
    checks_dec = check_page(page, on_2027, sorted(GEMINI_FLASH_2027))
    assert {model: check.status for model, check in checks_dec.items()} == dict.fromkeys(GEMINI_FLASH_2027, "changed")
    jan_md = re.sub(r"\$[0-9.]+ through December 31, 2026\.\n\s*", "", GEMINI_STANDARD_TABS_2026_12)
    checks_jan = check_page(extract_text(jan_md, "text/markdown"), on_2027, sorted(GEMINI_FLASH_2027))
    assert {model: check.status for model, check in checks_jan.items()} == dict.fromkeys(GEMINI_FLASH_2027, "confirmed")


@pytest.mark.parametrize("model", [m for m in GEMINI_NOT_ON_THE_PAGE if m != "gemini-2.5-pro"])
def test_a_gemini_row_the_pricing_page_dropped_keeps_the_date_and_the_page_of_its_last_reading(table, model):
    """`checked` is the day the price was read at `source`. The page has no section for these rows any more, so there was
    nothing to read: a date of December 2026 here would say that there was."""
    p = table.models[model]
    assert p.checked == "2026-09-30" and urlparse(p.source).hostname == "ai.google.dev"


def test_gemini_2_5_pro_routes_to_gemini_3_8_flash_rates_since_2026_12_01(table):
    """Google's deprecations page states that effective 2026-12-01, API requests to gemini-2.5-pro automatically route to
    gemini-3.8-flash at Gemini 3.8 Flash rates (0.75 / 0.075 / 3.75 through 2026-12-31, 1.50 / 0.15 / 7.50 from 2027-01-01)."""
    p = table.models["gemini-2.5-pro"]
    assert p.source == "https://aistudio.google.com/docs/deprecations.md" and p.checked == "2026-12-08"
    assert [earlier.until for earlier in p.before] == ["2026-12-01", "2027-01-01"]
    nov = p.at("2026-11-30T23:45:00Z")
    assert (nov.input, nov.cached_input, nov.output) == (Decimal("1.25"), Decimal("0.125"), Decimal("10.0"))
    dec = p.at("2026-12-01T00:00:00Z")
    assert (dec.input, dec.cached_input, dec.output) == (Decimal("0.75"), Decimal("0.075"), Decimal("3.75"))
    assert p.at("2026-12-31T23:45:00Z") == dec
    jan = p.at("2027-01-01T00:00:00Z")
    assert jan is p and (jan.input, jan.cached_input, jan.output) == (Decimal("1.50"), Decimal("0.15"), Decimal("7.50"))
    assert "2026-12-01" in p.note and "2027-01-01" in p.note and "gemini-3.8-flash" in p.note


def test_every_model_has_provenance(table):
    for name, p in table.models.items():
        assert p.provider in PROVIDERS, name
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", p.checked), f"{name}: checked must be an ISO date"
        parsed = urlparse(p.source)
        assert parsed.scheme == "https" and parsed.hostname in OFFICIAL_HOSTS, f"{name}: source {p.source!r}"


def test_prices_are_numbers_or_the_unverified_literal(raw, table):
    for name, entry in raw["models"].items():
        parsed = table.models[name.lower()]
        for field in PRICE_FIELDS:
            if field not in entry:
                continue
            value = entry[field]
            if isinstance(value, str):
                assert value == UNVERIFIED, f"{name}.{field}: a number must not be a string ({value!r})"
                assert field in parsed.unverified_fields and getattr(parsed, field) is None
            else:
                assert isinstance(value, (int, float)) and not isinstance(value, bool), f"{name}.{field}"
                assert value >= 0, f"{name}.{field}"
                assert field not in parsed.unverified_fields and getattr(parsed, field) is not None


def test_every_model_declares_input_and_output(raw, table):
    for name, entry in raw["models"].items():
        for field in ("input", "output"):
            assert field in entry, f"{name} has no {field}: use a number or 'unverified'"
        priced = all(isinstance(entry[f], (int, float)) for f in ("input", "output"))
        assert table.models[name.lower()].priced is priced


def test_unverified_models_explain_why(table):
    for name in table.unverified_models():
        assert table.models[name].note, f"{name} has unverified fields but no note"


def test_unpriced_rows_hold_no_number_at_all(raw, table):
    unpriced = {name for name, p in table.models.items() if not p.priced}
    assert unpriced >= {"codex-auto-review", "gemini-3-flash", "gemini-3-pro-preview"}
    for name in unpriced:
        for field in PRICE_FIELDS:
            assert raw["models"][name].get(field, UNVERIFIED) == UNVERIFIED, f"{name}.{field} has a number on an unpriced row"
            assert getattr(table.models[name], field) is None, name


def test_codex_auto_review_stays_unverified_until_openai_publishes_a_price(table):
    p = table.models["codex-auto-review"]
    assert p.provider == "openai" and not p.priced
    assert set(p.unverified_fields) == {"input", "cached_input", "output"}
    assert (p.cache_write, p.cache_write_1h) == (None, None)
    assert "pricing.yaml" in p.note  # tells the reader how to price it themselves
    assert table.status("codex-auto-review") == UNVERIFIED
    assert "unverified" in table.warning_for("codex-auto-review")


def test_price_columns_are_sane(table):
    for name, p in table.models.items():
        if not p.priced:
            continue
        assert p.input > 0 and p.output >= p.input, f"{name}: output cheaper than input, columns swapped?"
        if p.cached_input is not None:
            assert p.cached_input <= p.input, name
        if p.cache_write is not None:
            assert p.cache_write >= p.input, name


# Anthropic prices cache writes at 1.25x input (5 minutes) or 2x (1 hour) and cache reads at 0.1x input,
# except these models (platform.claude.com pricing page, "Prompt caching"; claude-fable-5-2 read there on 2026-12-07,
# claude-sonnet-5-5 on 2026-12-08: 0.05x since 2026-10-07 and the usual 0.1x until then).
ANTHROPIC_CACHE_READ_MULTIPLIER = {
    "claude-fable-5-1": Decimal("0.025"), "claude-fable-5-2": Decimal("0.025"), "claude-opus-5-5": Decimal("0.05"), "claude-sonnet-5-5": Decimal("0.05"),
}


def test_anthropic_cache_columns_follow_the_published_multipliers(table):
    anthropic = {name: p for name, p in table.models.items() if p.provider == "anthropic"}
    assert anthropic
    for name, p in anthropic.items():
        assert p.cache_write == p.input * Decimal("1.25"), f"{name}: cache_write is not the 5-minute rate"
        assert p.cache_write_1h == p.input * 2, f"{name}: cache_write_1h is not the 1-hour rate (2x input)"
        assert p.cached_input == p.input * ANTHROPIC_CACHE_READ_MULTIPLIER.get(name, Decimal("0.1")), name
        assert p.cached_input < p.cache_write < p.cache_write_1h, name
    was = anthropic["claude-sonnet-5-5"].at("2026-10-06T23:45:00Z")  # an earlier price follows the multipliers of its time
    assert (was.cached_input, was.cache_write, was.cache_write_1h) == (was.input * Decimal("0.1"), was.input * Decimal("1.25"), was.input * 2)


def test_only_anthropic_has_a_1_hour_cache_write_rate(raw, table):
    for name, p in table.models.items():
        assert (p.cache_write_1h is not None) is (p.provider == "anthropic"), name
        assert ("cache_write_1h" in raw["models"][name]) is (p.provider == "anthropic"), name


def test_google_and_xai_publish_no_cache_write_rate(table):
    for name, p in table.models.items():
        if p.provider in ("google", "xai"):
            assert p.cache_write is None, f"{name}: {p.provider} has no cache-write price, so the input price applies"


def test_one_hour_writes_are_billed_at_their_own_rate_from_the_builtin_table(table):
    opus = table.models["claude-opus-5-5"]
    one_hour = usage_cost_ucents(Usage(cache_write_1h=1_000_000), opus)
    five_minute = usage_cost_ucents(Usage(cache_write=1_000_000), opus)
    assert one_hour == 8 * 100 * 1_000_000  # $8.00 per 1M tokens, in micro-cents
    assert five_minute == 5 * 100 * 1_000_000


# Rows whose price changes or whose model goes away on a known date carry that date in their note, so a
# refresh does not lose it (the schema has no field for it).
END_DATED = {
    "claude-haiku-4-5": "2026-10-15",
    "gpt-5.6-sol": "2026-11-21",
    "gemini-3.6-flash": "2026-12-31",
    "gemini-3.7-flash": "2026-12-31",
    "gemini-3.8-flash": "2026-12-31",
    "gemini-3.1-flash-lite": "2027-05-07",
}


@pytest.mark.parametrize(("model", "day"), sorted(END_DATED.items()))
def test_end_dated_rows_say_so_in_their_note(table, model, day):
    assert day in table.models[model].note


def test_openai_cache_writes_are_1_25x_input(table):
    with_cache_write = {name: p for name, p in table.models.items() if p.provider == "openai" and p.cache_write}
    assert with_cache_write
    for name, p in with_cache_write.items():
        assert p.cache_write == p.input * Decimal("1.25"), name


@pytest.mark.parametrize("model", LOGGED_MODELS)
def test_models_from_real_logs_are_in_the_table(table, model):
    assert table.get(model) is not None, f"{model} would be reported as not in the price table"


def test_only_the_codex_reviewer_alias_is_unpriced(table):
    unpriced = {m for m in LOGGED_MODELS if table.status(m) != "priced"}
    assert unpriced == {"codex-auto-review"}
    assert table.unverified_models() == ["codex-auto-review", "gemini-3-flash", "gemini-3-pro-preview"]


def test_router_models_from_default_config_are_priced(table):
    cfg = DEFAULT_CONFIG["router"]
    wanted = {m for m in cfg["recommend"].values() if m}
    for tiers in cfg["run"]["models"].values():
        wanted |= {m for m in tiers.values() if m}
    assert wanted
    for model in wanted:
        assert table.priced(model) is not None, f"default router model {model} is not priced"


def test_yaml_round_trips_without_changing_a_value(table, raw):
    header = "round trip header"
    again = parse_pricing(yaml.safe_load(dump_pricing(table, header)))
    assert again.models == table.models
    assert again.aliases == table.aliases
    assert set(again.models) == {k.lower() for k in raw["models"]}


def test_aliases_resolve_to_existing_models(table):
    assert table.aliases
    for alias, target in table.aliases.items():
        assert target in table.models, f"alias {alias} points to missing model {target}"
        assert table.resolve(alias) == target


@pytest.mark.parametrize(
    ("seen_in_a_log", "canonical"),
    [
        ("claude-haiku-4-5-20251001", "claude-haiku-4-5"),
        ("claude-opus-5[1m]", "claude-opus-5"),
        ("anthropic/claude-sonnet-5-5", "claude-sonnet-5-5"),
        ("anthropic.claude-opus-5-5", "claude-opus-5-5"),
        ("anthropic.claude-haiku-5-5", "claude-haiku-5-5"),
        ("global.anthropic.claude-fable-5-2", "claude-fable-5-2"),
        ("claude-fable-5-2[1m]", "claude-fable-5-2"),
        ("claude-haiku-4-5@20251001", "claude-haiku-4-5"),
        ("gemini-3.1-pro-preview-customtools", "gemini-3.1-pro-preview"),
        ("models/gemini-2.5-pro", "gemini-2.5-pro"),
        ("grok-4.7-latest", "grok-4.7"),
    ],
)
def test_vendor_spellings_resolve(table, seen_in_a_log, canonical):
    assert table.resolve(seen_in_a_log) == canonical


def test_builtin_prompt_tiers_match_documented_long_context_multipliers(table):
    haiku = table.models["claude-haiku-5-5"]
    assert [t.above_tokens for t in haiku.prompt_tiers] == [100_000]
    hi = haiku.for_prompt(100_001)
    assert (hi.input, hi.cached_input, hi.output, hi.cache_write, hi.cache_write_1h) == (
        haiku.input * 5, haiku.cached_input * 5, haiku.output * 5, haiku.cache_write * 5, haiku.cache_write_1h * 5
    )

    gem = table.models["gemini-3.1-pro-preview"]
    assert [t.above_tokens for t in gem.prompt_tiers] == [200_000]
    ghi = gem.for_prompt(200_001)
    assert (ghi.input, ghi.cached_input, ghi.output) == (Decimal("4.0"), Decimal("0.40"), Decimal("18.0"))

    openai_272k = (
        "gpt-5.6-luna", "gpt-5.6-sol", "gpt-5.6-terra",
        "gpt-6-astra", "gpt-6-luna", "gpt-6-sol",
        "gpt-6.1-sol", "gpt-6.1-terra", "gpt-6.2-astra", "gpt-6.2-sol",
    )
    for model in openai_272k:
        p = table.models[model]
        assert [t.above_tokens for t in p.prompt_tiers] == [272_000], model
        long_p = p.for_prompt(272_001)
        assert long_p.input == p.input * 2, model
        assert long_p.cached_input == p.cached_input * 2, model
        assert long_p.cache_write == p.cache_write * 2, model
        assert long_p.output == p.output * Decimal("1.5"), model
