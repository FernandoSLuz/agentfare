"""Pi session logs -> ``SessionRecord``.

On-disk layout under ``~/.pi/agent/sessions`` (or ``$PI_CODING_AGENT_DIR/sessions``)::

    <encoded-cwd>/<timestamp>_<session-uuid>.jsonl

One JSON object per line (Pi session format v3). Rules:

* **Reasoning tokens.** Real Pi logs include ``usage.reasoning`` inside ``usage.output``
  (``input + cacheRead + cacheWrite + cacheWrite1h + output == totalTokens``), so ``output`` is
  mapped directly without adding ``reasoning`` a second time.
* **De-duplication.** Repeated assistant records sharing ``id`` are merged with bucket-wise ``max``;
  tool calls are deduplicated by ``toolCall.id`` and failed tool results by ``toolResult.toolCallId``.
* **Privacy.** Only counts, ids, model names, timestamps and the working-directory basename are kept;
  no prompts, assistant text, thinking blocks, tool arguments or file contents are stored.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..config import fmt_iso, parse_iso
from ..models import SessionRecord, Usage, slot_of
from .base import active_seconds, is_regular_file, open_log, project_name, read_lines, stat_signature

_EDIT_TOOLS = frozenset({"edit", "write", "multi_edit", "apply_patch"})


def _timestamp(raw: Any) -> datetime | None:
    if isinstance(raw, str) and raw.strip():
        try:
            return parse_iso(raw)
        except ValueError:
            return None
    if isinstance(raw, (int, float)) and not isinstance(raw, bool) and raw > 0:
        try:
            # Pi message timestamps may be epoch milliseconds.
            secs = raw / 1000.0 if raw >= 1e12 else float(raw)
            return datetime.fromtimestamp(secs, tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    return None


def _count(raw: dict[str, Any], key: str) -> int:
    value = raw.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return 0
    return value


def _usage(raw: Any) -> Usage | None:
    if not isinstance(raw, dict):
        return None
    u = Usage(
        input=_count(raw, "input"),
        cache_read=_count(raw, "cacheRead"),
        cache_write=_count(raw, "cacheWrite"),
        output=_count(raw, "output"),
        cache_write_1h=_count(raw, "cacheWrite1h"),
    )
    return None if u.is_empty() else u


def _peak(a: Usage, b: Usage) -> Usage:
    return Usage(
        input=max(a.input, b.input),
        cache_read=max(a.cache_read, b.cache_read),
        cache_write=max(a.cache_write, b.cache_write),
        output=max(a.output, b.output),
        cache_write_1h=max(a.cache_write_1h, b.cache_write_1h),
    )


def _written_path(args: Any) -> str | None:
    if not isinstance(args, dict):
        return None
    for key in ("path", "file_path"):
        val = args.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None


class _Parser:
    agent = "pi"

    def discover(self, root: Path) -> Iterator[Path]:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames.sort()
            for name in sorted(filenames):
                candidate = Path(dirpath, name)
                if name.endswith(".jsonl") and is_regular_file(candidate):
                    yield candidate

    def signature(self, path: Path) -> str:
        return stat_signature(path)

    def parse(self, path: Path, *, idle_gap_seconds: int = 1800) -> list[SessionRecord]:
        session_id = path.stem
        cwd: str | None = None
        fallback_model = ""
        fallback_provider = ""
        timestamps: list[datetime] = []
        responses: dict[str, tuple[Usage, str, datetime | None, str, int]] = {}
        anon_seq = 0
        prompts = 0
        seen_tools: set[str] = set()
        anon_tools = 0
        files: set[str] = set()
        seen_errors: set[str] = set()
        anon_errors = 0

        try:
            with open_log(path) as fh:
                for raw_line in read_lines(fh):
                    try:
                        rec = json.loads(raw_line)
                    except (UnicodeDecodeError, ValueError):
                        continue
                    if not isinstance(rec, dict):
                        continue

                    stamp = _timestamp(rec.get("timestamp"))
                    msg = rec.get("message") if isinstance(rec.get("message"), dict) else None
                    if stamp is None and msg is not None:
                        stamp = _timestamp(msg.get("timestamp"))
                    if stamp is not None:
                        timestamps.append(stamp)

                    rec_type = rec.get("type")
                    if rec_type == "session":
                        rid = rec.get("id")
                        if isinstance(rid, str) and rid.strip():
                            session_id = rid.strip()
                        raw_cwd = rec.get("cwd")
                        if isinstance(raw_cwd, str) and raw_cwd.strip():
                            cwd = raw_cwd
                        continue

                    if rec_type == "model_change":
                        model_id = rec.get("modelId")
                        if isinstance(model_id, str) and model_id.strip():
                            fallback_model = model_id.strip()
                        prov = rec.get("provider")
                        if isinstance(prov, str) and prov.strip():
                            fallback_provider = prov.strip().lower()
                        continue

                    if rec_type != "message" or msg is None:
                        continue

                    role = msg.get("role")
                    if role == "user":
                        if msg.get("content"):
                            prompts += 1
                        continue

                    if role == "toolResult":
                        if msg.get("isError") is True:
                            call_id = msg.get("toolCallId")
                            if isinstance(call_id, str) and call_id.strip():
                                seen_errors.add(call_id.strip())
                            else:
                                anon_errors += 1
                        continue

                    if role != "assistant":
                        continue

                    content = msg.get("content")
                    if isinstance(content, list):
                        for block in content:
                            if not isinstance(block, dict) or block.get("type") != "toolCall":
                                continue
                            tid = block.get("id")
                            if isinstance(tid, str) and tid.strip():
                                seen_tools.add(tid.strip())
                            else:
                                anon_tools += 1
                            name = str(block.get("name") or "").strip().lower()
                            if name in _EDIT_TOOLS:
                                target = _written_path(block.get("arguments"))
                                if target:
                                    files.add(target)

                    usage = _usage(msg.get("usage"))
                    if usage is None:
                        continue

                    raw_model = msg.get("model")
                    model = raw_model.strip() if isinstance(raw_model, str) and raw_model.strip() else (fallback_model or "unknown")
                    raw_provider = msg.get("provider")
                    provider = raw_provider.strip().lower() if isinstance(raw_provider, str) and raw_provider.strip() else fallback_provider
                    raw_dur = msg.get("durationMs")
                    duration_ms = raw_dur if isinstance(raw_dur, int) and not isinstance(raw_dur, bool) and raw_dur > 0 else 0
                    rid = rec.get("id")
                    if isinstance(rid, str) and rid.strip():
                        key = rid.strip()
                    else:
                        anon_seq += 1
                        key = f"_anon_{anon_seq}"

                    prev = responses.get(key)
                    if prev is None:
                        responses[key] = (usage, model, stamp, provider, duration_ms)
                    else:
                        prev_usage, prev_model, prev_stamp, prev_provider, prev_dur = prev
                        responses[key] = (
                            _peak(prev_usage, usage),
                            model or prev_model,
                            stamp or prev_stamp,
                            provider or prev_provider,
                            max(prev_dur, duration_ms),
                        )
        except OSError:
            return []

        if not responses:
            return []

        if not timestamps:
            return []
        started = min(timestamps).replace(microsecond=0)
        ended = max(timestamps).replace(microsecond=0)

        usage_by_model: dict[str, Usage] = {}
        slots: dict[tuple[str, str], Usage] = {}
        providers: dict[str, str] = {}
        slot_durations_ms: dict[tuple[str, str], int] = {}
        for u, model, stamp, provider, duration_ms in responses.values():
            usage_by_model[model] = usage_by_model[model] + u if model in usage_by_model else u
            slot_key = (slot_of(stamp or started), model)
            slots[slot_key] = slots[slot_key] + u if slot_key in slots else u
            if provider and model not in providers:
                providers[model] = provider
            if duration_ms > 0:
                slot_durations_ms[slot_key] = slot_durations_ms.get(slot_key, 0) + duration_ms

        return [
            SessionRecord(
                agent="pi",
                session_id=session_id,
                source_path=str(path),
                project=project_name(cwd),
                started_at=fmt_iso(started),
                ended_at=fmt_iso(ended),
                wall_seconds=max(0, int((ended - started).total_seconds())),
                active_seconds=active_seconds(timestamps, idle_gap_seconds),
                usage=usage_by_model,
                slots=slots,
                tool_calls=len(seen_tools) + anon_tools,
                files_touched=len(files),
                error_retries=len(seen_errors) + anon_errors,
                turns=len(responses),
                prompts=prompts,
                providers=providers,
                slot_durations_ms=slot_durations_ms,
            )
        ]


PARSER = _Parser()
