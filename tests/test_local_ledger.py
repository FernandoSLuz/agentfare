"""Local-model work ledger: provider separation, API-equivalent value, declared energy/hardware cost."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest
from typer.testing import CliRunner

from agentfare.cli import app
from agentfare.config import Config, ConfigError, DEFAULT_CONFIG
from agentfare.db import SCHEMA_VERSION, Store, StoredSession
from agentfare.models import SessionRecord, Usage
from agentfare.parsers import get_parser
from agentfare.pricing import load_pricing, parse_pricing

runner = CliRunner()


def _make_session(
    *,
    key: str,
    agent: str,
    model: str,
    provider: str,
    usage: Usage,
    slot: str = "2026-12-20T10:00:00Z",
    duration_ms: int = 0,
) -> StoredSession:
    return StoredSession(
        key=key,
        agent=agent,
        session_id=key.split(":", 1)[1],
        project="demo",
        started_at=slot,
        ended_at=slot,
        wall_seconds=60,
        active_seconds=60,
        tool_calls=1,
        files_touched=1,
        error_retries=0,
        turns=1,
        prompts=1,
        primary_model=model,
        source_path=f"/logs/{key}.jsonl",
        usage={model: usage},
        slots={(slot, model): usage},
        providers={model: provider} if provider else {},
        slot_durations_ms={(slot, model): duration_ms} if duration_ms else {},
    )


def test_local_cost_calculation_and_missing_configuration_never_says_free() -> None:
    from agentfare.local_ledger import compute_local_cost_ucents

    assert compute_local_cost_ucents(3_600_000, power_watts=None, kwh_usd=None, amortization_usd_per_hour=None) == (
        None,
        "local cost not configured",
    )
    assert compute_local_cost_ucents(3_600_000, power_watts=Decimal("100"), kwh_usd=None, amortization_usd_per_hour=None) == (
        None,
        "local cost incomplete (set both power_watts and kwh_usd)",
    )
    assert compute_local_cost_ucents(0, power_watts=Decimal("100"), kwh_usd=Decimal("0.20"), amortization_usd_per_hour=None) == (
        None,
        "no response duration recorded",
    )
    # 1 hour at 250W * $0.20/kWh = $0.05; + $0.10/h amortization = $0.15 = 15_000_000 ucents
    cost, status = compute_local_cost_ucents(
        3_600_000,
        power_watts=Decimal("250"),
        kwh_usd=Decimal("0.20"),
        amortization_usd_per_hour=Decimal("0.10"),
    )
    assert cost == 15_000_000
    assert status == "configured"


def test_build_local_ledger_separates_paid_and_local_usage() -> None:
    from agentfare.local_ledger import build_local_ledger

    table = parse_pricing(
        {
            "models": {
                "ref-paid": {"provider": "openai", "input": 2.0, "cached_input": 0.10, "output": 10.0},
            }
        }
    )
    cfg = Config(
        home=Path("/tmp/fake"),
        data={
            **DEFAULT_CONFIG,
            "local": {
                "providers": ["ollama", "vllm"],
                "reference_model": "ref-paid",
                "power_watts": 200,
                "kwh_usd": 0.15,
                "amortization_usd_per_hour": None,
            },
        },
    )
    sessions = [
        _make_session(
            key="pi:local-1",
            agent="pi",
            model="local-qwen",
            provider="vllm",
            usage=Usage(input=1_000_000, output=100_000),
            duration_ms=1_800_000,  # 0.5 h -> 0.5 * 0.2 * 0.15 = $0.015 = 1_500_000 ucents
        ),
        _make_session(
            key="codex:paid-1",
            agent="codex",
            model="ref-paid",
            provider="openai",
            usage=Usage(input=500_000, output=50_000),
        ),
    ]
    report = build_local_ledger(sessions, cfg, table)
    assert report["paid"]["sessions"] == 1
    assert report["paid"]["cost"]["ucents"] == 150_000_000  # $1.50
    assert report["local"]["sessions"] == 1
    assert report["local"]["duration_ms"] == 1_800_000
    assert report["local"]["reference_model"] == "ref-paid"
    assert report["local"]["equivalent_api_cost"]["ucents"] == 300_000_000  # $3.00
    assert report["local"]["cost"]["ucents"] == 1_500_000  # $0.015
    assert "free" not in str(report["local"]["cost_status"]).lower()


def test_pi_parser_extracts_provider_and_duration_ms(tmp_path: Path) -> None:
    log = tmp_path / "s1.jsonl"
    log.write_text(
        "\n".join(
            [
                '{"type":"session","id":"sess-local","timestamp":"2026-12-20T10:00:00.000Z","cwd":"/home/demo/proj"}',
                '{"type":"message","id":"m1","timestamp":"2026-12-20T10:00:05.000Z","message":{"role":"assistant","provider":"ollama","model":"qwen-local","durationMs":1250,"usage":{"input":100,"output":50,"cacheRead":0,"cacheWrite":0,"totalTokens":150}}}',
                '{"type":"message","id":"m1","timestamp":"2026-12-20T10:00:05.000Z","message":{"role":"assistant","provider":"ollama","model":"qwen-local","durationMs":1500,"usage":{"input":100,"output":50,"cacheRead":0,"cacheWrite":0,"totalTokens":150}}}',
                '{"type":"message","id":"m2","timestamp":"2026-12-20T10:00:10.000Z","message":{"role":"assistant","provider":"ollama","model":"qwen-local","durationMs":500,"usage":{"input":200,"output":10,"cacheRead":0,"cacheWrite":0,"totalTokens":210}}}',
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    [rec] = get_parser("pi").parse(log)
    assert rec.providers == {"qwen-local": "ollama"}
    assert rec.slot_durations_ms == {("2026-12-20T10:00:00Z", "qwen-local"): 2000}


def test_store_v4_persists_provider_and_duration_and_local_cli_runs(tmp_path: Path) -> None:
    import json

    assert SCHEMA_VERSION >= 4
    db_path = tmp_path / "agentfare.db"
    with Store(db_path) as store:
        rec = SessionRecord(
            agent="pi",
            session_id="abc12345",
            source_path="/logs/abc.jsonl",
            project="proj",
            started_at="2026-12-20T10:00:00Z",
            ended_at="2026-12-20T10:01:00Z",
            wall_seconds=60,
            active_seconds=60,
            usage={"qwen-local": Usage(input=1000, output=100)},
            slots={("2026-12-20T10:00:00Z", "qwen-local"): Usage(input=1000, output=100)},
            providers={"qwen-local": "vllm"},
            slot_durations_ms={("2026-12-20T10:00:00Z", "qwen-local"): 4000},
            turns=1,
            prompts=1,
        )
        store.upsert_session(rec)
        [loaded] = store.sessions()
        assert loaded.providers == {"qwen-local": "vllm"}
        assert loaded.slot_durations_ms == {("2026-12-20T10:00:00Z", "qwen-local"): 4000}

    cfg = tmp_path / "config.yaml"
    cfg.write_text("timezone: UTC\nlocal:\n  providers: [vllm]\n", encoding="utf-8")
    res = runner.invoke(app, ["--home", str(tmp_path), "--config", str(cfg), "--no-ingest", "local", "--json"])
    assert res.exit_code == 0, res.output
    payload = json.loads(res.stdout)
    assert payload["local"]["sessions"] == 1
    assert payload["local"]["cost"] is None
    assert payload["local"]["cost_status"] == "local cost not configured"

    txt_res = runner.invoke(app, ["--home", str(tmp_path), "--config", str(cfg), "--no-ingest", "local"])
    assert txt_res.exit_code == 0, txt_res.output
    assert "local cost not configured" in txt_res.stdout
    assert "free" not in txt_res.stdout.lower()


def test_local_config_validation_rejects_invalid_numbers(tmp_path: Path) -> None:
    cfg = tmp_path / "config.yaml"
    cfg.write_text("local:\n  power_watts: -5\n", encoding="utf-8")
    with pytest.raises(ConfigError):
        Config.load(path=cfg, home=tmp_path).check()
