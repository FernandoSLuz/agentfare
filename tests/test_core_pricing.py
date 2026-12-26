import re
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
import yaml

from agentfare.config import Config
from agentfare.pricing import (
    MAX_BEFORE,
    PRICE_FIELDS,
    UNVERIFIED,
    EarlierPrice,
    ModelPrice,
    PriceTable,
    PricingError,
    builtin_path,
    dump_pricing,
    load_pricing,
    missing_builtin_models,
    parse_pricing,
)

SAMPLE = """\
schema: 1
models:
  gpt-6.1-sol:
    provider: openai
    input: 2.0
    cached_input: 0.10
    output: 10.0
    source: https://example.test/pricing
    checked: 2026-09-30
    note: hand written
  claude-opus-5-5:
    provider: anthropic
    input: 5
    cached_input: 0.5
    cache_write: 6.25
    cache_write_1h: 10
    output: 25
  gemini-3-pro:
    provider: google
    input: unverified
    output: 12.0
  gpt-6-astra:
    input: 10
    cached_input: unverified
    output: 50
aliases:
  opus: claude-opus-5-5
  dangling: not-a-model
"""


@pytest.fixture
def table() -> PriceTable:
    return parse_pricing(yaml.safe_load(SAMPLE))


def bad_entry(**fields: Any) -> dict[str, Any]:
    return {"models": {"m": {"input": 1, "output": 1, **fields}}}


class TestParse:
    def test_numbers_become_exact_decimals(self, table: PriceTable) -> None:
        p = table.models["gpt-6.1-sol"]
        assert (p.input, p.cached_input, p.output) == (Decimal("2.0"), Decimal("0.10"), Decimal("10.0"))
        assert all(isinstance(v, Decimal) for v in (p.input, p.cached_input, p.output))
        assert p.cache_write is None
        assert (p.provider, p.source, p.checked, p.note) == ("openai", "https://example.test/pricing", "2026-09-30", "hand written")
        assert p.priced and p.unverified_fields == ()

    def test_yaml_floats_do_not_bring_binary_noise(self) -> None:
        t = parse_pricing(yaml.safe_load("models:\n  m: {input: 0.1, output: 1.0e-7, cached_input: '0.30'}\n"))
        p = t.models["m"]
        assert (p.input, p.output, p.cached_input) == (Decimal("0.1"), Decimal("0.0000001"), Decimal("0.30"))

    def test_integers_and_zero_are_valid_prices(self) -> None:
        p = parse_pricing({"models": {"free": {"input": 0, "output": 0}}}).models["free"]
        assert p.input == 0 and p.output == 0 and p.priced

    def test_unverified_marker(self, table: PriceTable) -> None:
        p = table.models["gemini-3-pro"]
        assert p.input is None and p.unverified_fields == ("input",)
        assert not p.priced
        assert p.output == Decimal("12.0")

    @pytest.mark.parametrize("marker", ["unverified", "UNVERIFIED", "  Unverified "])
    def test_marker_is_case_and_space_insensitive(self, marker: str) -> None:
        p = parse_pricing({"models": {"m": {"input": marker, "output": marker}}}).models["m"]
        assert p.unverified_fields == ("input", "output") and not p.priced

    def test_model_names_are_normalised_to_lowercase(self) -> None:
        t = parse_pricing({"models": {" GPT-Test ": {"input": 1, "output": 1}}, "aliases": {"Alias": "GPT-TEST"}})
        assert list(t.models) == ["gpt-test"] and t.models["gpt-test"].model == "gpt-test"
        assert t.aliases == {"alias": "gpt-test"}
        assert t.get("ALIAS") is t.models["gpt-test"]

    def test_absent_fields_are_none_not_unverified(self, table: PriceTable) -> None:
        p = table.models["gemini-3-pro"]
        assert p.cached_input is None and p.cache_write is None and p.source == "" and p.checked == ""

    def test_null_text_fields_are_empty_not_the_word_none(self) -> None:
        p = parse_pricing({"models": {"m": {"input": 1, "output": 1, "provider": None, "source": None, "note": None}}}).models["m"]
        assert (p.provider, p.source, p.checked, p.note) == ("", "", "", "")

    def test_fallback_rates(self, table: PriceTable) -> None:
        sol = table.models["gpt-6.1-sol"]
        assert sol.cached_rate == Decimal("0.10") and sol.cache_write_rate == Decimal("2.0")  # no cache_write: input rate
        opus = table.models["claude-opus-5-5"]
        assert opus.cache_write_rate == Decimal("6.25")
        astra = table.models["gpt-6-astra"]
        assert astra.cached_rate == Decimal("10")  # unverified cached price: input rate

    def test_one_hour_cache_write_price_is_an_optional_exact_decimal(self, table: PriceTable) -> None:
        assert table.models["claude-opus-5-5"].cache_write_1h == Decimal("10")
        assert table.models["gpt-6.1-sol"].cache_write_1h is None
        assert "cache_write_1h" in PRICE_FIELDS

    def test_one_hour_rate_falls_back_to_the_cache_write_rate_then_to_the_input_rate(self, table: PriceTable) -> None:
        assert table.models["claude-opus-5-5"].cache_write_1h_rate == Decimal("10")  # its own price
        only_5m = parse_pricing({"models": {"m": {"input": 3, "output": 15, "cache_write": 3.75}}}).models["m"]
        assert only_5m.cache_write_1h is None and only_5m.cache_write_1h_rate == Decimal("3.75")
        neither = table.models["gpt-6.1-sol"]
        assert neither.cache_write_1h_rate == Decimal("2.0")  # the input rate
        astra = table.models["gpt-6-astra"]  # cached price unverified: irrelevant to writes
        assert astra.cache_write_1h_rate == Decimal("10")

    def test_an_unverified_5_minute_price_leaves_the_1h_rate_at_the_input_rate(self) -> None:
        p = parse_pricing({"models": {"m": {"input": 3, "output": 15, "cache_write": "unverified"}}}).models["m"]
        assert p.cache_write_1h_rate == Decimal("3")

    def test_table_remembers_the_path(self, tmp_path: Path) -> None:
        assert parse_pricing({"models": {}}, tmp_path / "p.yaml").path == tmp_path / "p.yaml"


class TestRejected:
    @pytest.mark.parametrize("value", [-1, -0.01, "-3"])
    def test_negative_price(self, value: Any) -> None:
        with pytest.raises(PricingError, match=r"m\.input: negative"):
            parse_pricing(bad_entry(input=value))

    @pytest.mark.parametrize("value", [True, False])
    def test_bool_price(self, value: bool) -> None:
        with pytest.raises(PricingError, match=r"m\.cached_input"):
            parse_pricing(bad_entry(cached_input=value))

    @pytest.mark.parametrize(("value", "message"), [(-1, "negative"), (True, "number or 'unverified'"), ("dear", "number or 'unverified'")])
    def test_one_hour_cache_write_price_is_validated_like_the_others(self, value: Any, message: str) -> None:
        with pytest.raises(PricingError, match=rf"m\.cache_write_1h: .*{message}"):
            parse_pricing(bad_entry(cache_write_1h=value))

    @pytest.mark.parametrize("value", ["cheap", "", [1], {"a": 1}, "1,5"])
    def test_non_numeric_price(self, value: Any) -> None:
        with pytest.raises(PricingError, match=r"m\.output"):
            parse_pricing(bad_entry(output=value))

    @pytest.mark.parametrize("text", [".nan", ".inf", "-.inf"])
    def test_non_finite_price(self, text: str) -> None:
        doc = yaml.safe_load(f"models:\n  m: {{input: 1, output: {text}}}\n")
        with pytest.raises(PricingError, match=r"m\.output"):
            parse_pricing(doc)

    @pytest.mark.parametrize("doc", [[], "text", None, {}, {"models": []}, {"models": "x"}, {"schema": 1}])
    def test_missing_models_mapping(self, doc: Any) -> None:
        with pytest.raises(PricingError, match="models"):
            parse_pricing(doc)

    @pytest.mark.parametrize("entry", [5, None, ["input"], "gpt"])
    def test_entry_must_be_a_mapping(self, entry: Any) -> None:
        with pytest.raises(PricingError, match="expected a mapping"):
            parse_pricing({"models": {"m": entry}})

    def test_aliases_must_be_a_mapping(self) -> None:
        with pytest.raises(PricingError, match="aliases"):
            parse_pricing({"models": {}, "aliases": ["a", "b"]})

    def test_missing_aliases_is_fine(self) -> None:
        assert parse_pricing({"models": {}, "aliases": None}).aliases == {}


class TestResolve:
    @pytest.mark.parametrize(
        "logged",
        [
            "claude-opus-5-5",
            "  Claude-Opus-5-5 ",
            "claude-opus-5-5-20260101",
            "claude-opus-5-5-2026-01-01",
            "claude-opus-5-5[1m]",
            "claude-opus-5-5-20260101[1m]",
            "claude-opus-5-5-latest",
            "anthropic/claude-opus-5-5",
            "anthropic/claude-opus-5-5-20260101[1m]",
            "opus",  # alias
            "anthropic/opus",
            "OPUS",
        ],
    )
    def test_spellings_that_reach_a_model(self, table: PriceTable, logged: str) -> None:
        assert table.resolve(logged) == "claude-opus-5-5"
        assert table.get(logged) is table.models["claude-opus-5-5"]

    @pytest.mark.parametrize(
        ("logged", "canonical"),
        [
            ("openai/gpt-6.1-sol", "gpt-6.1-sol"),
            ("gpt-6.1-sol-2026-09-30", "gpt-6.1-sol"),
            ("models/gemini-3-pro", "gemini-3-pro"),
            ("google/gemini-3-pro-latest", "gemini-3-pro"),
        ],
    )
    def test_other_providers(self, table: PriceTable, logged: str, canonical: str) -> None:
        assert table.resolve(logged) == canonical

    @pytest.mark.parametrize(
        "logged",
        ["nope", "", "claude-opus-5", "claude-opus-5-5-preview", "gpt-6.1", "claude-opus-5-5-2026", "dangling", "unknown/claude-opus-5-5"],
    )
    def test_no_fuzzy_matching(self, table: PriceTable, logged: str) -> None:
        assert table.resolve(logged) is None
        assert table.get(logged) is None and table.priced(logged) is None
        assert table.status(logged) == "unknown"

    def test_a_dated_entry_beats_the_undated_one(self) -> None:
        t = parse_pricing({"models": {"m-a": {"input": 1, "output": 1}, "m-a-20260101": {"input": 9, "output": 9}}})
        assert t.resolve("m-a-20260101") == "m-a-20260101"
        assert t.resolve("m-a-20260202") == "m-a"

    def test_priced_returns_only_models_with_dollar_math(self, table: PriceTable) -> None:
        assert table.priced("gpt-6.1-sol") is table.models["gpt-6.1-sol"]
        assert table.priced("gemini-3-pro") is None  # unverified input
        assert table.priced("gpt-6-astra") is table.models["gpt-6-astra"]  # only the cached price is unverified

    def test_status(self, table: PriceTable) -> None:
        assert table.status("opus") == "priced"
        assert table.status("gemini-3-pro") == UNVERIFIED
        assert table.status("gpt-6-astra") == "priced"
        assert table.status("mystery-model") == "unknown"


class TestWarnings:
    def test_clean_models_have_no_warning(self, table: PriceTable) -> None:
        assert table.warning_for("gpt-6.1-sol") is None
        assert table.warning_for("anthropic/opus") is None

    def test_unknown_model(self, table: PriceTable) -> None:
        msg = table.warning_for("mystery-model") or ""
        assert msg.startswith("mystery-model:") and "not in the price table" in msg and "not counted" in msg

    def test_unverified_model_is_named_and_excluded(self, table: PriceTable) -> None:
        msg = table.warning_for("gemini-3-pro-20260101") or ""
        assert msg.startswith("gemini-3-pro-20260101:") and "unverified" in msg and "not counted" in msg

    def test_unverified_output_is_also_unpriced(self) -> None:
        t = parse_pricing({"models": {"m": {"input": 1, "output": "unverified"}}})
        assert t.priced("m") is None and "unverified" in (t.warning_for("m") or "")

    def test_partially_unverified_cached_price_warns_but_stays_priced(self, table: PriceTable) -> None:
        msg = table.warning_for("gpt-6-astra") or ""
        assert "cached-input price is unverified" in msg and "input rate" in msg
        assert table.priced("gpt-6-astra") is not None

    def test_unverified_cache_write_price_warns_too(self) -> None:
        t = parse_pricing({"models": {"m": {"input": 3, "output": 15, "cache_write": "unverified"}}})
        msg = t.warning_for("m") or ""
        assert "cache-write price is unverified" in msg and "input rate" in msg
        assert t.priced("m") is not None and t.models["m"].cache_write_rate == Decimal("3")

    def test_both_cache_prices_unverified_in_one_message(self) -> None:
        t = parse_pricing({"models": {"m": {"input": 3, "output": 15, "cache_write": "unverified", "cached_input": "unverified"}}})
        msg = t.warning_for("m") or ""
        assert "cached-input" in msg and "cache-write" in msg

    def test_unverified_one_hour_price_warns_and_bills_1h_writes_at_the_5_minute_rate(self) -> None:
        t = parse_pricing({"models": {"m": {"input": 3, "output": 15, "cache_write": 3.75, "cache_write_1h": "unverified"}}})
        assert t.warning_for("m") == "m: 1-hour cache-write price is unverified, 1-hour cache writes are billed at the 5-minute cache-write rate"
        assert t.priced("m") is not None and t.models["m"].unverified_fields == ("cache_write_1h",)
        assert t.models["m"].cache_write_1h_rate == Decimal("3.75") and t.unverified_models() == ["m"]

    def test_unverified_one_hour_price_without_a_5_minute_price_falls_to_the_input_rate(self) -> None:
        t = parse_pricing({"models": {"m": {"input": 3, "output": 15, "cache_write_1h": "unverified"}}})
        assert t.warning_for("m") == "m: 1-hour cache-write price is unverified, 1-hour cache writes are billed at the input rate"

    def test_both_cache_write_prices_unverified_are_named_in_one_message(self) -> None:
        t = parse_pricing({"models": {"m": {"input": 3, "output": 15, "cache_write": "unverified", "cache_write_1h": "unverified"}}})
        assert t.warning_for("m") == (
            "m: cache-write and 1-hour cache-write prices are unverified, "
            "cache writes are billed at the input rate; 1-hour cache writes are billed at the input rate"
        )

    def test_all_three_optional_prices_unverified(self) -> None:
        odd = {"input": 3, "output": 15, "cached_input": "unverified", "cache_write": "unverified", "cache_write_1h": "unverified"}
        msg = parse_pricing({"models": {"m": odd}}).warning_for("m") or ""
        assert msg.startswith("m: cached-input, cache-write and 1-hour cache-write prices are unverified, cache reads and writes are billed at the input rate")

    def test_the_warning_names_the_model_as_logged(self) -> None:
        t = parse_pricing({"models": {"m": {"input": 3, "output": 15, "cache_write_1h": "unverified"}}})
        assert (t.warning_for("M-20260101") or "").startswith("M-20260101: 1-hour cache-write price")

    def test_unverified_models_lists_every_model_needing_attention(self, table: PriceTable) -> None:
        assert table.unverified_models() == ["gemini-3-pro", "gpt-6-astra"]

    def test_fully_verified_table_has_none(self) -> None:
        assert parse_pricing({"models": {"m": {"input": 1, "output": 1}}}).unverified_models() == []


class TestDump:
    def roundtrip(self, table: PriceTable) -> PriceTable:
        return parse_pricing(yaml.safe_load(dump_pricing(table)))

    def test_round_trip_preserves_values_and_unverified_markers(self, table: PriceTable) -> None:
        again = self.roundtrip(table)
        assert again.models == table.models
        assert again.aliases == table.aliases
        assert again.models["gemini-3-pro"].unverified_fields == ("input",)
        assert again.models["gpt-6-astra"].unverified_fields == ("cached_input",)
        assert again.models["gpt-6.1-sol"].cached_input == Decimal("0.10")

    def test_one_hour_price_and_its_marker_round_trip_after_the_5_minute_price(self) -> None:
        t = parse_pricing({"models": {
            "a": {"input": 5, "output": 25, "cache_write": 6.25, "cache_write_1h": 10},
            "b": {"input": 5, "output": 25, "cache_write_1h": "unverified"},
        }})
        text = dump_pricing(t)
        assert "    cache_write: 6.25\n    cache_write_1h: 10.0\n" in text
        assert "    cache_write_1h: unverified\n" in text
        again = self.roundtrip(t)
        assert again.models == t.models
        assert again.models["a"].cache_write_1h == Decimal("10") and again.models["b"].unverified_fields == ("cache_write_1h",)

    def test_dump_is_stable(self, table: PriceTable) -> None:
        once = dump_pricing(table)
        assert dump_pricing(self.roundtrip(table)) == once

    def test_dump_writes_the_marker_word_and_never_exponents(self) -> None:
        t = parse_pricing(yaml.safe_load("models:\n  m: {input: unverified, output: 1.0e-7, cache_write: 12}\n"))
        text = dump_pricing(t)
        assert "input: unverified" in text
        assert "output: 0.0000001" in text and "e-" not in text.lower()
        assert "cache_write: 12.0" in text
        assert self.roundtrip(t).models == t.models

    def test_each_model_gets_a_source_and_date_comment(self, table: PriceTable) -> None:
        text = dump_pricing(table)
        assert "# gpt-6.1-sol | source: https://example.test/pricing | checked: 2026-09-30" in text
        assert "# claude-opus-5-5 | source: n/a | checked: n/a" in text

    def test_header_becomes_comments(self) -> None:
        text = dump_pricing(parse_pricing({"models": {}}), header="line one\n\nline three")
        assert text.startswith("# line one\n#\n# line three\n\nschema: 1\nmodels:\n")

    def test_models_and_aliases_are_sorted(self, table: PriceTable) -> None:
        text = dump_pricing(table)
        names = [ln.strip()[:-1] for ln in text.splitlines() if ln.startswith("  ") and ln.endswith(":") and not ln.startswith("    ")]
        assert names == sorted(names) == ["claude-opus-5-5", "gemini-3-pro", "gpt-6-astra", "gpt-6.1-sol"]
        assert text.index("  dangling:") < text.index("  opus:")

    def test_awkward_free_text_survives_a_round_trip(self) -> None:
        nasty = {
            "provider": "open: ai",
            "source": "https://example.test/a?b=c#frag: draft",
            "checked": "2026-09-30",
            "note": "line one\nline two: still #note",
        }
        models = {
            "plain": {"input": 1, "output": 2, **nasty},
            "null": {"input": 1, "output": 2, "note": "yes"},
            "12345": {"input": 1, "output": 2, "note": "  padded  "},
            "ünï-cödé": {"input": 1, "output": 2, "note": "ção: é #"},
            "multi\nline": {"input": 1, "output": 2, "source": "a\nb"},
        }
        table = parse_pricing({"models": models, "aliases": {"true": "plain", "a: b": "null"}})
        again = self.roundtrip(table)
        assert again.models == table.models
        assert again.aliases == table.aliases
        assert again.models["plain"].note == "line one\nline two: still #note"
        assert again.models["null"].note == "yes"

    @pytest.mark.parametrize("char", ["\x07", "\x1b", "\x7f", "\x00", "\ufffe"])
    def test_characters_yaml_cannot_read_never_reach_the_file_raw(self, char: str) -> None:
        # the regenerated comment above each model repeats the name and source: it may not break the file
        models = {f"model{char}one": {"input": 1, "output": 2, "source": f"https://example.test/{char}", "note": f"n{char}"}}
        table = parse_pricing({"models": models, "aliases": {f"alias{char}": f"model{char}one"}})
        text = dump_pricing(table, header=f"refreshed{char}today")
        assert char not in text
        again = parse_pricing(yaml.safe_load(text))
        assert again.models == table.models
        assert again.aliases == table.aliases

    @pytest.mark.parametrize("separator", ["\u2028", "\u2029", "\x85"])
    def test_a_line_separator_inside_a_name_still_reads_back_as_a_key(self, separator: str) -> None:
        # a quoted key must fit on one line, and YAML counts these characters as line breaks
        models = {f"model{separator}one": {"input": 1, "output": 2, "note": f"a{separator}b"}}
        table = parse_pricing({"models": models, "aliases": {f"alias{separator}one": f"model{separator}one"}})
        again = self.roundtrip(table)
        assert again.models == table.models
        assert again.aliases == table.aliases

    @pytest.mark.parametrize("text", ["2026-02-30", "2026-13-01", "2026-09-31 10:00:00", "!!float abc", "!!timestamp abc", "!!bool maybe"])
    def test_text_that_looks_like_an_impossible_yaml_value_is_quoted_not_a_crash(self, text: str) -> None:
        # unquoted, these make PyYAML raise while reading (ValueError, KeyError...); a mistyped "checked" date is the likely way in
        table = parse_pricing({"models": {text: {"input": 1, "output": 2, "checked": text, "note": text}}, "aliases": {text: text}})
        again = self.roundtrip(table)
        assert again.models == table.models
        assert again.aliases == table.aliases

    def test_a_date_typed_checked_field_stays_a_plain_date(self) -> None:
        t = parse_pricing({"models": {"m": {"input": 1, "output": 1, "checked": date(2026, 9, 30)}}})
        assert t.models["m"].checked == "2026-09-30"
        assert "    checked: 2026-09-30\n" in dump_pricing(t)


DATED = """\
schema: 1
models:
  m-1:
    provider: acme
    input: 2.0
    cached_input: 0.10
    output: 10.0
    cache_write: 2.5
    cache_write_1h: 4.0
    source: https://example.test/pricing
    checked: 2026-12-08
    note: cache reads cost half since 2026-10-07
    before:
      - until: 2026-07-01
        input: 3
        output: 15
      - until: 2026-10-07
        input: 2.0
        cached_input: 0.20
        output: 10.0
        cache_write: 2.5
        cache_write_1h: 4.0
  m-2:
    input: 1
    output: 5
"""
WAS = {"until": "2026-10-07", "input": 2, "output": 10}  # one well-formed earlier price, to be spoiled one key at a time


def dated_entry(*before: Any, **fields: Any) -> dict[str, Any]:
    return {"models": {"m": {"input": 1, "output": 1, **fields, "before": list(before)}}}


class TestEarlierPrices:
    """A row holds the newest price of a model. ``before`` holds what it cost until a day, and usage is priced at what the model
    cost in the slot it was spent in."""

    @pytest.fixture
    def table(self, tmp_path: Path) -> PriceTable:
        """DATED as a price file is read: with the digits it was written with."""
        path = tmp_path / "dated.yaml"
        path.write_text(DATED, encoding="utf-8")
        return load_pricing(path=path)

    @pytest.fixture
    def dated(self, table: PriceTable) -> ModelPrice:
        return table.models["m-1"]

    def test_the_row_keeps_the_newest_price_and_lists_the_earlier_ones_oldest_first(self, dated: ModelPrice) -> None:
        assert [str(getattr(dated, f)) for f in PRICE_FIELDS] == ["2.0", "0.10", "10.0", "2.5", "4.0"]
        assert dated.before == (
            EarlierPrice("2026-07-01", (("input", Decimal("3")), ("output", Decimal("15")))),
            EarlierPrice("2026-10-07", (
                ("input", Decimal("2.0")), ("cached_input", Decimal("0.20")), ("output", Decimal("10.0")),
                ("cache_write", Decimal("2.5")), ("cache_write_1h", Decimal("4.0")),
            )),
        )
        assert str(dict(dated.before[1].prices)["cached_input"]) == "0.20"  # the digits it was written with, like a row's

    @pytest.mark.parametrize(
        ("when", "prices"),
        [
            ("2020-01-01T00:00:00Z", ["3", None, "15", None, None]),  # before the oldest day: the oldest price
            ("2026-06-30T23:45:00Z", ["3", None, "15", None, None]),  # the last slot of the oldest price
            ("2026-07-01T00:00:00Z", ["2.0", "0.20", "10.0", "2.5", "4.0"]),  # the day a price names is its first
            ("2026-10-06T23:45:00Z", ["2.0", "0.20", "10.0", "2.5", "4.0"]),
            ("2026-10-07T00:00:00Z", ["2.0", "0.10", "10.0", "2.5", "4.0"]),  # the row from then on
            ("2026-10-07", ["2.0", "0.10", "10.0", "2.5", "4.0"]),  # the bare day is its own first instant
            ("2031-01-01T00:00:00Z", ["2.0", "0.10", "10.0", "2.5", "4.0"]),
        ],
    )
    def test_a_price_is_the_one_in_force_in_the_slot_and_changes_at_midnight_utc(self, dated: ModelPrice, when: str, prices: list[str | None]) -> None:
        got = dated.at(when)
        assert [None if getattr(got, f) is None else str(getattr(got, f)) for f in PRICE_FIELDS] == prices

    def test_an_earlier_price_is_whole_and_takes_nothing_from_the_row(self, dated: ModelPrice) -> None:
        """The oldest price states input and output only. The row has cache prices, and they are not the oldest one's: what
        it leaves out was not published then, so the input rate applies, as for a row that leaves it out."""
        oldest = dated.at("2026-06-30T23:45:00Z")
        assert (oldest.cached_input, oldest.cache_write, oldest.cache_write_1h) == (None, None, None)
        assert (oldest.cached_rate, oldest.cache_write_rate, oldest.cache_write_1h_rate) == (Decimal("3"),) * 3
        assert dated.cached_rate == Decimal("0.10")

    def test_the_price_of_an_earlier_time_is_the_same_row_with_the_numbers_of_that_time(self, dated: ModelPrice) -> None:
        was = dated.at("2026-10-06T23:45:00Z")
        assert (was.model, was.provider, was.source, was.checked, was.note) == (dated.model, dated.provider, dated.source, dated.checked, dated.note)
        assert was.priced and was.before == () and was.unverified_fields == ()
        assert was.at("2020-01-01T00:00:00Z") is was  # it has no earlier price of its own

    def test_the_price_of_today_and_of_a_row_without_earlier_prices_is_the_row_itself(self, table: PriceTable, dated: ModelPrice) -> None:
        plain = table.models["m-2"]
        assert plain.before == ()
        assert all(plain.at(when) is plain for when in ("2020-01-01T00:00:00Z", "2026-10-06T23:45:00Z", "2031-01-01T00:00:00Z"))
        assert dated.at("2026-10-07T00:00:00Z") is dated

    def test_asking_again_gives_the_same_price_and_a_copy_of_the_row_gives_its_own(self, dated: ModelPrice) -> None:
        """The earlier rows are built once per row. A row copied with another field (``--write`` moves ``checked``) answers
        with its own."""
        assert dated.at("2026-10-06T23:45:00Z") is dated.at("2026-08-01T00:00:00Z")
        moved = replace(dated, checked="2026-12-25")
        assert moved.at("2026-10-06T23:45:00Z").checked == "2026-12-25" and dated.at("2026-10-06T23:45:00Z").checked == "2026-12-08"
        assert moved.before == dated.before and moved != dated

    def test_two_rows_are_equal_whether_or_not_an_earlier_price_was_asked_of_one(self) -> None:
        one, other = (parse_pricing(yaml.safe_load(DATED)).models["m-1"] for _ in range(2))
        one.at("2026-01-01T00:00:00Z")
        assert one == other and hash(one) == hash(other) and repr(one) == repr(other)

    def test_an_earlier_price_is_verified_even_when_the_row_has_an_unverified_price(self) -> None:
        p = parse_pricing(dated_entry({**WAS, "cached_input": 0.2}, cached_input="unverified")).models["m"]
        assert p.unverified_fields == ("cached_input",) and p.cached_rate == Decimal("1")  # today: unverified, the input rate
        was = p.at("2026-10-06T23:45:00Z")
        assert was.unverified_fields == () and was.cached_rate == Decimal("0.2")

    @pytest.mark.parametrize("until", [date(2026, 10, 7), "2026-10-07"])
    def test_the_day_is_read_from_a_yaml_date_or_from_its_text(self, until: Any) -> None:
        p = parse_pricing(dated_entry({**WAS, "until": until})).models["m"]
        assert p.before == (EarlierPrice("2026-10-07", (("input", Decimal("2")), ("output", Decimal("10")))),)

    @pytest.mark.parametrize("before", [None, []])
    def test_an_empty_before_is_no_earlier_price(self, before: Any) -> None:
        assert parse_pricing({"models": {"m": {"input": 1, "output": 1, "before": before}}}).models["m"].before == ()

    def test_as_many_earlier_prices_as_the_limit_are_read(self) -> None:
        entries = [{**WAS, "until": f"20{year:02d}-01-01"} for year in range(1, MAX_BEFORE + 1)]
        p = parse_pricing(dated_entry(*entries)).models["m"]
        assert len(p.before) == MAX_BEFORE == 20
        with pytest.raises(PricingError, match=r"^m\.before: 21 earlier prices, at most 20 are kept for a model$"):
            parse_pricing(dated_entry(*entries, {**WAS, "until": "2099-01-01"}))

    @pytest.mark.parametrize("before", ["2026-10-07", {"until": "2026-10-07", "input": 2, "output": 10}, 5, True])
    def test_before_must_be_a_list(self, before: Any) -> None:
        with pytest.raises(PricingError, match=r"^m\.before: expected a list of earlier prices, got "):
            parse_pricing({"models": {"m": {"input": 1, "output": 1, "before": before}}})

    @pytest.mark.parametrize("item", [5, None, "2026-10-07", ["until", "2026-10-07"]])
    def test_an_earlier_price_must_be_a_mapping(self, item: Any) -> None:
        with pytest.raises(PricingError, match=r"^m\.before\[2\]: expected 'until' and the prices of that time, got "):
            parse_pricing(dated_entry({**WAS, "until": "2026-01-01"}, item))

    @pytest.mark.parametrize("key", ["since", "Until", "checked", "note", "cached", "cache_read", 7, None])
    def test_a_key_that_is_not_the_day_or_a_price_is_refused(self, key: Any) -> None:
        with pytest.raises(PricingError, match=r"^m\.before\[1\]: unknown key .* \(expected until, input, cached_input, output, cache_write, cache_write_1h\)$"):
            parse_pricing(dated_entry({**WAS, key: 1}))

    def test_an_earlier_price_needs_its_day(self) -> None:
        with pytest.raises(PricingError, match=r"^m\.before\[1\]: needs 'until', the first day of the next price \(YYYY-MM-DD\)$"):
            parse_pricing(dated_entry({"input": 2, "output": 10}))

    @pytest.mark.parametrize(
        "until",
        [
            None, "", "2026-10", "07/10/2026", "2026-10-7", " 2026-10-07", "2026-10-07 ", "2026-10-07T00:00:00Z", "2026-02-30", "2026-13-01",
            "0000-01-01", "20261007", "2026-W41-3",  # two more ways ISO 8601 writes a day, which Python reads: one form is enough
            20261007, 2026.1007, True, datetime(2026, 10, 7, 12, 0), ["2026-10-07"], {"day": "2026-10-07"},
        ],
    )
    def test_the_day_must_be_a_calendar_day(self, until: Any) -> None:
        with pytest.raises(PricingError, match=r"^m\.before\[1\]\.until: expected a day as YYYY-MM-DD, got "):
            parse_pricing(dated_entry({**WAS, "until": until}))

    @pytest.mark.parametrize(
        ("value", "message"),
        [
            ("unverified", r"an earlier price is a number \(leave the key out when no such price was published then\)$"),
            (None, r"an earlier price is a number \(leave the key out when no such price was published then\)$"),
            (-1, r"negative price"),
            (True, r"expected a number or 'unverified', got True"),
            ("dear", r"expected a number or 'unverified', got 'dear'"),
            ([1], r"expected a number or 'unverified', got "),
            (float("nan"), r"expected a number or 'unverified', got "),
            (10**7, r"is more than 1,000,000 USD per 1M tokens"),
        ],
    )
    @pytest.mark.parametrize("field", PRICE_FIELDS)
    def test_every_price_of_an_earlier_time_is_a_number_checked_like_a_row_s(self, field: str, value: Any, message: str) -> None:
        with pytest.raises(PricingError, match=rf"^m\.before\[1\]\.{field}: .*{message}"):
            parse_pricing(dated_entry({**WAS, field: value}))

    @pytest.mark.parametrize("missing", ["input", "output"])
    def test_an_earlier_price_states_its_input_and_output_prices(self, missing: str) -> None:
        entry = {k: v for k, v in {**WAS, "cached_input": 0.2}.items() if k != missing}
        with pytest.raises(PricingError, match=r"^m\.before\[1\]: an earlier price states its input and output prices, and nothing is taken from the row$"):
            parse_pricing(dated_entry(entry))

    @pytest.mark.parametrize("second", ["2026-10-07", "2026-10-06", "2020-01-01"])
    def test_the_days_must_go_forward(self, second: str) -> None:
        with pytest.raises(PricingError, match=rf"^m\.before\[2\]\.until: {second} is not after 2026-10-07 \(earlier prices are listed oldest first\)$"):
            parse_pricing(dated_entry(WAS, {**WAS, "until": second}))

    @pytest.mark.parametrize("fields", [{"input": "unverified"}, {"output": "unverified"}, {"input": "unverified", "output": "unverified"}])
    def test_a_row_without_a_verified_price_cannot_have_an_earlier_one(self, fields: dict[str, Any]) -> None:
        with pytest.raises(PricingError, match=r"^m\.before: an earlier price needs a row whose input and output prices are verified$"):
            parse_pricing(dated_entry(WAS, **fields))

    def test_a_file_with_a_day_that_does_not_exist_is_an_error_and_not_a_crash(self, tmp_path: Path) -> None:
        path = tmp_path / "p.yaml"
        for day in ("2026-02-30", "2026-13-01", "2026-10-07 25:00:00"):  # unquoted, PyYAML itself raises ValueError for these
            path.write_text(f"models:\n  m:\n    input: 1\n    output: 1\n    before:\n      - until: {day}\n        input: 2\n        output: 10\n", encoding="utf-8")
            with pytest.raises(PricingError):
                load_pricing(path=path)

    def test_earlier_prices_are_written_after_the_note_and_read_back_the_same(self, table: PriceTable, dated: ModelPrice, tmp_path: Path) -> None:
        text = dump_pricing(table)
        assert (
            "    note: cache reads cost half since 2026-10-07\n"
            "    before:\n"
            "      - until: 2026-07-01\n"
            "        input: 3.0\n"
            "        output: 15.0\n"
            "      - until: 2026-10-07\n"
            "        input: 2.0\n"
            "        cached_input: 0.20\n"
            "        output: 10.0\n"
            "        cache_write: 2.5\n"
            "        cache_write_1h: 4.0\n"
            "\n"
            "  # m-2 | source: n/a | checked: n/a\n"
            "  m-2:\n"
        ) in text
        assert text.count("before:") == 1  # the row without earlier prices has no such key
        written = tmp_path / "written.yaml"
        written.write_text(text, encoding="utf-8")
        again = load_pricing(path=written)
        assert again.models == table.models and again.models["m-1"].before == dated.before
        assert dump_pricing(again) == text

    @pytest.mark.parametrize(
        ("page", "heading", "sentence", "limit", "rules"),
        [
            (
                "PRICES.md", "### A price that changed", "cache reads cost $0.20 per 1M tokens until 2026-10-06 and $0.10 from 2026-10-07 on", "at most {} for a model",
                ("The list price is the one the row holds, the newest, also for a period from before a change.", "the numbers of the row are on no page yet."),
            ),
            (
                "PRICES.pt-BR.md", "### Um preço que mudou", "as leituras de cache custam $0.20 por 1M de tokens até 2026-10-06 e $0.10 a partir de 2026-10-07", "no máximo {} por modelo",
                ("O preço de tabela é o que a linha guarda, o mais novo, também em um período anterior a uma mudança.", "os números da linha ainda não estão em página nenhuma."),
            ),
        ],
    )
    def test_the_example_of_the_guide_is_read_and_priced_as_the_guide_says(self, page: str, heading: str, sentence: str, limit: str, rules: tuple[str, ...]) -> None:
        """``rules``: what the guide says of ``models`` and of ``--write`` with a change written ahead of its day, the two
        behaviours tests/test_cli_reports.py and tests/test_prices_cmd.py pin."""
        text = (Path(__file__).parent.parent / "docs" / page).read_text(encoding="utf-8")
        section = text.split(heading + "\n", 1)[1].split("\n### ", 1)[0]
        [block] = re.findall(r"```yaml\n(.*?)```", section, flags=re.DOTALL)
        row = parse_pricing(yaml.safe_load(block)).models["example-model"]
        assert sentence in section and limit.format(MAX_BEFORE) in section
        assert [rule for rule in rules if rule not in section] == []
        assert (row.at("2026-10-06T23:45:00Z").cached_rate, row.at("2026-10-07T00:00:00Z").cached_rate) == (Decimal("0.20"), Decimal("0.10"))
        assert row.at("2026-10-06T23:45:00Z").input == row.input and row.at("2026-10-06T23:45:00Z").output == row.output

    def test_the_packaged_table_reads_back_the_same_with_its_earlier_prices(self) -> None:
        table = load_pricing()
        again = parse_pricing(yaml.safe_load(dump_pricing(table)))
        assert {m: p.before for m, p in again.models.items()} == {m: p.before for m, p in table.models.items()}


class TestLoad:
    def test_explicit_path(self, tmp_path: Path) -> None:
        path = tmp_path / "mine.yaml"
        path.write_text(SAMPLE, encoding="utf-8")
        t = load_pricing(path=path)
        assert t.path == path and "opus" in t.aliases

    def test_builtin_table_is_the_default_and_round_trips(self) -> None:
        t = load_pricing()
        assert t.path == builtin_path() and builtin_path().is_file()
        assert t.models
        again = parse_pricing(yaml.safe_load(dump_pricing(t)))
        assert again.models == t.models and again.aliases == t.aliases

    def test_prices_keep_the_digits_they_were_written_with(self, tmp_path: Path) -> None:
        path = tmp_path / "p.yaml"
        path.write_text(
            "models:\n  m: {input: 0.1234567890123456789, cached_input: 0.10, output: 10.0, cache_write: 1_2.50}\n",
            encoding="utf-8",
        )
        p = load_pricing(path=path).models["m"]
        assert str(p.input) == "0.1234567890123456789"  # more digits than a binary float can hold
        assert str(p.cached_input) == "0.10" and str(p.output) == "10.0" and str(p.cache_write) == "12.50"
        text = dump_pricing(load_pricing(path=path))
        assert "    cached_input: 0.10\n" in text and "    input: 0.1234567890123456789\n" in text

    @pytest.mark.parametrize("value", [".inf", "-.inf", ".nan"])
    def test_non_finite_numbers_in_a_file_are_rejected(self, tmp_path: Path, value: str) -> None:
        path = tmp_path / "p.yaml"
        path.write_text(f"models:\n  m: {{input: 1, output: {value}}}\n", encoding="utf-8")
        with pytest.raises(PricingError, match=r"m\.output"):
            load_pricing(path=path)

    def test_user_override_wins_over_the_builtin_table(self, tmp_path: Path) -> None:
        (tmp_path / "pricing.yaml").write_text("models:\n  only-mine: {input: 1, output: 2}\n", encoding="utf-8")
        cfg = Config.load(home=tmp_path)
        t = load_pricing(cfg)
        assert list(t.models) == ["only-mine"] and t.path == tmp_path / "pricing.yaml"

    def test_configured_pricing_file_is_the_override(self, tmp_path: Path) -> None:
        (tmp_path / "custom.yaml").write_text("models:\n  custom: {input: 1, output: 2}\n", encoding="utf-8")
        (tmp_path / "config.yaml").write_text("pricing_file: custom.yaml\n", encoding="utf-8")
        cfg = Config.load(home=tmp_path)
        assert list(load_pricing(cfg).models) == ["custom"]

    def test_a_configured_pricing_file_that_is_missing_is_an_error(self, tmp_path: Path) -> None:
        (tmp_path / "pricing.yaml").write_text("models:\n  home-file: {input: 1, output: 2}\n", encoding="utf-8")
        (tmp_path / "config.yaml").write_text("pricing_file: typo.yaml\n", encoding="utf-8")
        with pytest.raises(PricingError, match=r"^pricing_file .*typo\.yaml does not exist$"):
            load_pricing(Config.load(home=tmp_path))  # the file in the home directory does not stand in for it

    def test_explicit_path_beats_the_override(self, tmp_path: Path) -> None:
        (tmp_path / "pricing.yaml").write_text("models:\n  from-home: {input: 1, output: 2}\n", encoding="utf-8")
        explicit = tmp_path / "explicit.yaml"
        explicit.write_text("models:\n  explicit: {input: 1, output: 2}\n", encoding="utf-8")
        assert list(load_pricing(Config.load(home=tmp_path), explicit).models) == ["explicit"]

    def test_no_override_file_falls_back_to_the_builtin_table(self, tmp_path: Path) -> None:
        assert load_pricing(Config.load(home=tmp_path)).path == builtin_path()

    @pytest.mark.parametrize("body", ["models: [unclosed\n", "- just\n- a list\n", "", "schema: 1\n", "models:\n  m: 5\n"])
    def test_malformed_file_raises_pricing_error(self, tmp_path: Path, body: str) -> None:
        path = tmp_path / "bad.yaml"
        path.write_text(body, encoding="utf-8")
        with pytest.raises(PricingError):
            load_pricing(path=path)

    @pytest.mark.parametrize("value", ["2026-02-30", "2026-13-01", "!!float abc", "!!timestamp abc", "!!bool maybe"])
    def test_well_formed_yaml_with_an_impossible_value_raises_pricing_error(self, tmp_path: Path, value: str) -> None:
        # PyYAML raises ValueError, KeyError and more instead of YAMLError for these; a mistyped date must not end in a traceback
        path = tmp_path / "typo.yaml"
        path.write_text(f"models:\n  m: {{input: 1, output: 2, checked: {value}}}\n", encoding="utf-8")
        with pytest.raises(PricingError, match="cannot read"):
            load_pricing(path=path)

    def test_missing_file_raises_pricing_error(self, tmp_path: Path) -> None:
        with pytest.raises(PricingError, match="cannot read"):
            load_pricing(path=tmp_path / "missing.yaml")

    def test_undecodable_file_raises_pricing_error(self, tmp_path: Path) -> None:
        path = tmp_path / "binary.yaml"
        path.write_bytes(b"\xff\xfe\x00\x81")
        with pytest.raises(PricingError, match="cannot read"):
            load_pricing(path=path)


def test_model_price_is_hashable_and_frozen() -> None:
    p = ModelPrice("m", input=Decimal(1), output=Decimal(2))
    assert p in {p}
    with pytest.raises(AttributeError):
        p.input = Decimal(3)  # type: ignore[misc]


class TestCollisions:
    """Two entries that normalise to the same id must not silently replace each other's price."""

    def test_model_ids_that_differ_only_in_case_or_padding_are_refused(self) -> None:
        with pytest.raises(PricingError, match="duplicate.*gpt-x"):
            parse_pricing({"models": {"GPT-X": {"input": 1, "output": 1}, " gpt-x": {"input": 9, "output": 9}}})

    def test_alias_names_that_differ_only_in_case_are_refused(self) -> None:
        models = {"a": {"input": 1, "output": 1}, "b": {"input": 2, "output": 2}}
        with pytest.raises(PricingError, match="duplicate.*x"):
            parse_pricing({"models": models, "aliases": {"X": "a", "x": "b"}})

    def test_an_alias_that_names_a_model_is_dead_and_the_model_wins(self) -> None:
        t = parse_pricing({"models": {"a": {"input": 1, "output": 1}, "b": {"input": 2, "output": 2}}, "aliases": {"a": "b"}})
        assert t.resolve("a") == "a" and t.resolve("a-20260101") == "a"

    def test_an_alias_beats_the_date_stripped_model(self) -> None:
        t = parse_pricing({"models": {"m": {"input": 1, "output": 1}, "n": {"input": 2, "output": 2}}, "aliases": {"m-20260101": "n"}})
        assert t.resolve("m-20260101") == "n" and t.resolve("m-20260202") == "m"


class TestMissingBuiltinModels:
    def test_builtin_table_has_no_missing_models(self) -> None:
        table = load_pricing(path=builtin_path())
        assert missing_builtin_models(table) == []

    def test_override_reports_canonical_models_missing_from_it(self, tmp_path: Path) -> None:
        packaged = load_pricing(path=builtin_path())
        first, second, *rest = sorted(packaged.models)
        override = tmp_path / "pricing.yaml"
        override.write_text(dump_pricing(PriceTable(models={first: packaged.models[first]}, aliases={second: first})), encoding="utf-8")
        loaded = load_pricing(path=override)
        assert missing_builtin_models(loaded, packaged) == rest

    def test_complete_override_reports_nothing_missing(self, tmp_path: Path) -> None:
        packaged = load_pricing(path=builtin_path())
        override = tmp_path / "pricing.yaml"
        override.write_text(dump_pricing(packaged), encoding="utf-8")
        loaded = load_pricing(path=override)
        assert missing_builtin_models(loaded, packaged) == []


class TestPromptTiers:
    def test_parses_prompt_tiers_and_selects_strictly_above_threshold(self) -> None:
        from agentfare.pricing import PromptTier

        doc = {
            "models": {
                "tiered": {
                    "provider": "anthropic",
                    "input": 1,
                    "cached_input": 0.1,
                    "output": 5,
                    "cache_write": 1.25,
                    "prompt_tiers": [
                        {"above_tokens": 100_000, "input": 2, "cached_input": 0.2, "output": 10},
                        {"above_tokens": 200_000, "input": 4, "cached_input": 0.4, "output": 15, "cache_write": 5},
                    ],
                }
            }
        }
        p = parse_pricing(doc).models["tiered"]
        assert len(p.prompt_tiers) == 2
        assert isinstance(p.prompt_tiers[0], PromptTier)
        assert p.for_prompt(None) is p
        assert p.for_prompt(100_000) is p
        t1 = p.for_prompt(100_001)
        assert (t1.input, t1.cached_input, t1.output) == (Decimal("2"), Decimal("0.2"), Decimal("10"))
        assert t1.cache_write is None and t1.cache_write_rate == Decimal("2")
        assert t1.prompt_tiers == () and t1.before == ()
        t2 = p.for_prompt(250_000)
        assert (t2.input, t2.cached_input, t2.output, t2.cache_write) == (Decimal("4"), Decimal("0.4"), Decimal("15"), Decimal("5"))

    @pytest.mark.parametrize(
        "tiers",
        [
            "not-a-list",
            [{"above_tokens": 0, "input": 2, "output": 10}],
            [{"above_tokens": -10, "input": 2, "output": 10}],
            [{"above_tokens": True, "input": 2, "output": 10}],
            [{"above_tokens": 100_000, "input": 2}],
            [{"above_tokens": 100_000, "input": "unverified", "output": 10}],
            [{"above_tokens": 100_000, "input": 2, "output": 10, "extra": 1}],
            [
                {"above_tokens": 200_000, "input": 4, "output": 15},
                {"above_tokens": 200_000, "input": 8, "output": 30},
            ],
            [
                {"above_tokens": 200_000, "input": 4, "output": 15},
                {"above_tokens": 100_000, "input": 2, "output": 10},
            ],
        ],
    )
    def test_invalid_prompt_tiers_are_rejected(self, tiers: Any) -> None:
        with pytest.raises(PricingError):
            parse_pricing(bad_entry(prompt_tiers=tiers))

    def test_unverified_base_cannot_have_prompt_tiers(self) -> None:
        doc = {"models": {"m": {"input": "unverified", "output": 5, "prompt_tiers": [{"above_tokens": 100_000, "input": 2, "output": 10}]}}}
        with pytest.raises(PricingError):
            parse_pricing(doc)

    def test_prompt_tiers_round_trip_through_dump_pricing(self) -> None:
        doc = {
            "models": {
                "m": {
                    "provider": "openai",
                    "input": 2.0,
                    "cached_input": 0.10,
                    "output": 10.0,
                    "cache_write": 2.5,
                    "prompt_tiers": [{"above_tokens": 272_000, "input": 4.0, "cached_input": 0.20, "output": 15.0, "cache_write": 5.0}],
                }
            }
        }
        original = parse_pricing(doc)
        reloaded = parse_pricing(yaml.safe_load(dump_pricing(original)))
        assert reloaded.models["m"].prompt_tiers == original.models["m"].prompt_tiers
