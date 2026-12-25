"""Tests for the Pi session log parser (``agentfare.parsers.pi``)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from agentfare.config import Config, deep_merge, DEFAULT_CONFIG
from agentfare.db import Store
from agentfare.ingest import ingest
from agentfare.models import AGENTS, MAX_NAME_CHARS, Usage, slot_of
from agentfare.parsers import PARSERS_VERSION, get_parser

CANARY = "PRIVACY-CANARY-PI-9f8e7d"


def _write_jsonl(path: Path, records: list[dict | str]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [r if isinstance(r, str) else json.dumps(r) for r in records]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _sample_session_lines(*, cwd: str = "/home/demo/projects/my-pi-repo") -> list[dict | str]:
    return [
        {"type": "session", "version": 3, "id": "pi-sess-001", "timestamp": "2026-12-20T10:00:00.123Z", "cwd": cwd},
        {"type": "model_change", "id": "mc1", "parentId": None, "timestamp": "2026-12-20T10:00:01.000Z", "provider": "spark", "modelId": "fallback-model"},
        {"type": "thinking_level_change", "id": "tl1", "timestamp": "2026-12-20T10:00:02.000Z", "thinkingLevel": "high"},
        {"type": "session_info", "id": "si1", "timestamp": "2026-12-20T10:00:03.000Z", "name": f"Title {CANARY}"},
        {"type": "message", "id": "sys1", "timestamp": "2026-12-20T10:00:04.000Z", "message": {"role": "system", "content": CANARY}},
        {"type": "message", "id": "u1", "timestamp": "2026-12-20T10:00:10.000Z", "message": {"role": "user", "content": [{"type": "text", "text": f"Fix bug {CANARY}"}]}},
        # Streaming/duplicate snapshot for id="a1" followed by final larger counts.
        # Note: in real Pi logs, usage.reasoning is ALREADY included in usage.output (input + output == totalTokens).
        {
            "type": "message",
            "id": "a1",
            "timestamp": "2026-12-20T10:01:00.000Z",
            "message": {
                "role": "assistant",
                "provider": "spark",
                "model": "qwen4-35b-a3b",
                "content": [{"type": "thinking", "thinking": CANARY}],
                "usage": {"input": 1000, "output": 20, "cacheRead": 200, "cacheWrite": 10, "reasoning": 5, "totalTokens": 1230},
                "stopReason": "toolUse",
            },
        },
        {
            "type": "message",
            "id": "a1",
            "timestamp": "2026-12-20T10:01:05.000Z",
            "message": {
                "role": "assistant",
                "provider": "spark",
                "model": "qwen4-35b-a3b",
                "content": [
                    {"type": "thinking", "thinking": CANARY},
                    {"type": "text", "text": f"Editing {CANARY}"},
                    {"type": "toolCall", "id": "tc1", "name": "edit", "arguments": {"path": f"/home/demo/projects/my-pi-repo/src/{CANARY}.py", "edits": []}},
                    {"type": "toolCall", "id": "tc2", "name": "read", "arguments": {"path": f"/home/demo/projects/my-pi-repo/README-{CANARY}.md"}},
                    {"type": "toolCall", "id": "tc3", "name": "bash", "arguments": {"command": f"echo {CANARY}"}},
                ],
                "usage": {"input": 2000, "output": 300, "cacheRead": 500, "cacheWrite": 50, "cacheWrite1h": 25, "reasoning": 120, "totalTokens": 2875},
                "stopReason": "toolUse",
            },
        },
        # Duplicate tool result with isError=True must count once.
        {"type": "message", "id": "tr1", "timestamp": "2026-12-20T10:01:10.000Z", "message": {"role": "toolResult", "toolCallId": "tc3", "toolName": "bash", "content": [{"type": "text", "text": CANARY}], "isError": True}},
        {"type": "message", "id": "tr1-dup", "timestamp": "2026-12-20T10:01:11.000Z", "message": {"role": "toolResult", "toolCallId": "tc3", "toolName": "bash", "content": [{"type": "text", "text": CANARY}], "isError": True}},
        # Aborted message with zero tokens: skipped from turns/usage, keeps timestamp tolerance.
        {
            "type": "message",
            "id": "a-aborted",
            "timestamp": "2026-12-20T10:01:20.000Z",
            "message": {
                "role": "assistant",
                "provider": "spark",
                "model": "qwen4-35b-a3b",
                "content": [],
                "usage": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0, "totalTokens": 0},
                "stopReason": "aborted",
            },
        },
        # Second response in a different 15-minute slot using model_change fallback (no message.model).
        {
            "type": "message",
            "id": "a2",
            "timestamp": "2026-12-20T10:20:00.000Z",
            "message": {
                "role": "assistant",
                "content": [
                    {"type": "toolCall", "id": "tc4", "name": "Write", "arguments": {"file_path": "/home/demo/projects/my-pi-repo/out.txt", "content": CANARY}},
                    {"type": "toolCall", "id": "tc5", "name": "edit", "arguments": {"path": f"/home/demo/projects/my-pi-repo/src/{CANARY}.py", "edits": []}},
                ],
                "usage": {"input": 400, "output": 80, "cacheRead": 100, "cacheWrite": -99, "reasoning": 30, "totalTokens": 580},
                "stopReason": "stop",
            },
        },
        # Malformed JSON and unknown record types must be tolerated.
        "{truncated-json",
        {"type": "compaction", "timestamp": "2026-12-20T10:20:05.000Z", "summary": CANARY},
        {"type": "context_edit", "timestamp": "2026-12-20T10:20:06.000Z"},
        {"type": "usage", "timestamp": "2026-12-20T10:20:07.000Z"},
        {"type": "future_unknown_type", "payload": CANARY},
    ]


def test_pi_is_registered_and_parsers_version_bumped() -> None:
    assert "pi" in AGENTS
    assert PARSERS_VERSION >= 5
    parser = get_parser("pi")
    assert parser.agent == "pi"


def test_pi_parse_counts_dedup_slots_reasoning_and_privacy(tmp_path: Path) -> None:
    path = _write_jsonl(tmp_path / "--my-pi-repo--" / "2026-12-20_pi-sess-001.jsonl", _sample_session_lines())
    parser = get_parser("pi")
    records = parser.parse(path, idle_gap_seconds=1800)
    assert len(records) == 1
    rec = records[0]

    assert rec.agent == "pi"
    assert rec.session_id == "pi-sess-001"
    assert rec.project == "my-pi-repo"
    assert rec.started_at == "2026-12-20T10:00:00Z"
    assert rec.ended_at == "2026-12-20T10:20:07Z"
    assert rec.wall_seconds == 1207
    assert rec.prompts == 1
    assert rec.turns == 2
    assert rec.tool_calls == 5  # tc1, tc2, tc3, tc4, tc5 (deduplicated across a1 replays)
    assert rec.files_touched == 2  # distinct edited/written paths only (read excluded, repeat edit deduped)
    assert rec.error_retries == 1  # tc3 error deduplicated

    # CRITICAL: usage.reasoning (120 and 30) is already included in usage.output (300 and 80).
    assert rec.usage["qwen4-35b-a3b"] == Usage(input=2000, cache_read=500, cache_write=50, output=300, cache_write_1h=25)
    assert rec.usage["fallback-model"] == Usage(input=400, cache_read=100, cache_write=0, output=80, cache_write_1h=0)

    # Slot invariant: per model, slots add up to usage.
    for model, total in rec.usage.items():
        slot_sum = Usage()
        for (_, m), u in rec.slots.items():
            if m == model:
                slot_sum = slot_sum + u
        assert slot_sum == total
    assert rec.slots[("2026-12-20T10:00:00Z", "qwen4-35b-a3b")] == rec.usage["qwen4-35b-a3b"]
    assert rec.slots[("2026-12-20T10:15:00Z", "fallback-model")] == rec.usage["fallback-model"]

    # Privacy canary must never leak into any stored field.
    assert CANARY not in repr(rec)


def test_pi_empty_or_aborted_only_session_is_omitted(tmp_path: Path) -> None:
    path = _write_jsonl(
        tmp_path / "empty.jsonl",
        [
            {"type": "session", "version": 3, "id": "empty-1", "timestamp": "2026-12-20T10:00:00Z", "cwd": "/tmp/demo"},
            {"type": "message", "id": "a0", "timestamp": "2026-12-20T10:00:01Z", "message": {"role": "assistant", "model": "m", "usage": {"input": 0, "output": 0, "totalTokens": 0}, "stopReason": "aborted"}},
        ],
    )
    assert get_parser("pi").parse(path) == []


def test_pi_discover_skips_fifos_and_broken_symlinks(tmp_path: Path) -> None:
    root = tmp_path / "sessions"
    valid = _write_jsonl(root / "proj" / "ok.jsonl", _sample_session_lines())
    os.mkfifo(root / "proj" / "pipe.jsonl")
    (root / "proj" / "dangling.jsonl").symlink_to(tmp_path / "missing.jsonl")
    (root / "proj" / "notes.txt").write_text("not a session", encoding="utf-8")

    found = sorted(get_parser("pi").discover(root))
    assert found == [valid]


def test_pi_relocation_env_and_ingest_end_to_end(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    agent_dir = tmp_path / "custom-pi"
    _write_jsonl(agent_dir / "sessions" / "--repo--" / "s1.jsonl", _sample_session_lines())
    monkeypatch.setenv("PI_CODING_AGENT_DIR", str(agent_dir))

    cfg = Config(home=tmp_path / "af-home", data=deep_merge(DEFAULT_CONFIG, {"timezone": "UTC"}), base_dir=tmp_path)
    assert cfg.sources("pi") == [agent_dir.absolute() / "sessions"]

    store = Store(cfg.db_path)
    rep1 = ingest(cfg, store, agents=["pi"])
    assert rep1.sessions == 1
    assert rep1.by_agent == {"pi": 1}
    assert CANARY.encode() not in cfg.db_path.read_bytes()

    rep2 = ingest(cfg, store, agents=["pi"])
    assert rep2.files_unchanged == 1
    assert rep2.sessions == 0


def test_pi_long_names_are_bounded_on_ingest(tmp_path: Path) -> None:
    long_model = "m" * (MAX_NAME_CHARS + 50)
    path = _write_jsonl(
        tmp_path / "sessions" / "long.jsonl",
        [
            {"type": "session", "version": 3, "id": "s-" + "x" * (MAX_NAME_CHARS + 20), "timestamp": "2026-12-20T10:00:00Z", "cwd": "/tmp/" + "p" * (MAX_NAME_CHARS + 20)},
            {"type": "message", "id": "a1", "timestamp": "2026-12-20T10:00:01Z", "message": {"role": "assistant", "model": long_model, "usage": {"input": 10, "output": 5, "totalTokens": 15}}},
        ],
    )
    cfg = Config(home=tmp_path / "af-home", data=deep_merge(DEFAULT_CONFIG, {"timezone": "UTC", "sources": {"pi": [str(tmp_path / "sessions")]}}), base_dir=tmp_path)
    store = Store(cfg.db_path)
    ingest(cfg, store, agents=["pi"])
    stored = store.sessions()
    assert len(stored) == 1
    assert len(stored[0].session_id) <= MAX_NAME_CHARS
    assert len(stored[0].project) <= MAX_NAME_CHARS
    assert all(len(m) <= MAX_NAME_CHARS for m in stored[0].usage)
