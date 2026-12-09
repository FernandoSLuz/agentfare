"""Lines of a Codex rollout that are too long to hold in memory.

No line is held beyond ``base.LINE_LIMIT``. ``base.read_lines`` gives a longer line cut to its start and reads past the
rest of it, so a compressed rollout of a few kilobytes that decompresses into one line of gigabytes cannot take the memory
of the machine. The parser then gets from a cut line what the fixed start of a record says, its time, and nothing of what
the record holds: for a tool's output, whether the call failed.

A rollout with such a line is still read and stored, and is not an error: in the rollouts measured the long lines are tool
outputs and the records that carry tokens are short (``docs/LOG-FORMATS.md`` has the sizes).

Most tests give the reader a limit of a few thousand bytes. The last ones measure memory on one line of 48 MiB.
"""

from __future__ import annotations

import io
import tracemalloc
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest

from agentfare.config import Config
from agentfare.db import Store
from agentfare.ingest import ingest
from agentfare.models import Usage
from agentfare.parsers import base
from agentfare.parsers.codex import PARSER
from test_parser_codex import Log, counts, only_usage, parse
from test_parser_codex_compressed import compress, needs_zstd

LIMIT = 6000  # the limit these tests give the reader, in bytes: more than it keeps of a cut line, far less than the real one
FAILED = "Script failed\n"  # how the output of a failed call starts
HUGE = 48 * 1024 * 1024  # bytes of the one line of the memory tests
ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def short_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(base, "LINE_LIMIT", LIMIT)


def lines(data: bytes, limit: int = LIMIT) -> list[bytes]:
    return list(base.read_lines(io.BytesIO(data), limit))


def failed_call_on_a_line_of(log: Log, size: int) -> Log:
    """``log`` plus one tool call whose output says it failed, the output on a line of exactly ``size`` bytes."""
    log.call("c1").result("c1", FAILED)
    shortest = log.rows.pop()
    log.result("c1", FAILED + "x" * (size - len(shortest)))
    assert len(log.rows[-1].encode()) == size
    return log


# ---- the reader ------------------------------------------------------------------------------------------------------
def test_the_limit_is_more_than_the_reader_keeps_of_a_cut_line() -> None:
    assert base._KEPT < LIMIT < base.LINE_LIMIT


def test_lines_up_to_the_limit_come_whole_and_in_order() -> None:
    data = b"one\n" + b"\n" + b"x" * LIMIT + b"\n" + b"y" * LIMIT  # the last line has no newline, as in a log cut short
    assert lines(data) == data.splitlines(keepends=True)
    assert lines(b"") == []


@pytest.mark.parametrize("ending", [b"\n", b""])  # in the middle of the log, and as its last line with no newline
def test_one_byte_past_the_limit_and_the_line_comes_cut_to_its_start(ending: bytes) -> None:
    long = bytes(range(256)).replace(b"\n", b" ") * 24  # 6144 bytes, no two neighbours alike
    long = long[: LIMIT + 1]
    assert lines(b"a\n" + long + ending) == [b"a\n", long[: base._KEPT]]


@pytest.mark.parametrize("more", range(20))  # the newline falls on every place of a piece, its last byte and the next one's first
def test_the_line_after_a_long_one_is_read_from_its_own_start(monkeypatch: pytest.MonkeyPatch, more: int) -> None:
    monkeypatch.setattr(base, "_PIECE", 8)
    long = b"z" * (LIMIT + 1 + more)
    assert lines(long + b"\nnext\n" + long + b"\nlast") == [long[: base._KEPT], b"next\n", long[: base._KEPT], b"last"]
    assert lines(long + b"\n" + long) == [long[: base._KEPT]] * 2  # the end of the log comes in the middle of a long line


def test_without_a_limit_of_its_own_the_reader_takes_the_one_of_the_module(short_limit: None) -> None:
    data = b"x" * LIMIT + b"\n" + b"y" * (LIMIT + 1) + b"\n"
    assert list(base.read_lines(io.BytesIO(data))) == [b"x" * LIMIT + b"\n", b"y" * base._KEPT]


# ---- the parser ------------------------------------------------------------------------------------------------------
def test_a_line_as_long_as_the_limit_is_read_and_one_byte_more_is_not(tmp_path: Path, short_limit: None) -> None:
    at_the_limit = failed_call_on_a_line_of(Log(tmp_path / "a").turn("m").response(100), LIMIT)
    past_it = failed_call_on_a_line_of(Log(tmp_path / "b").turn("m").response(100), LIMIT + 1)
    assert (parse(at_the_limit).tool_calls, parse(at_the_limit).error_retries) == (1, 1)
    assert (parse(past_it).tool_calls, parse(past_it).error_retries) == (1, 0)


def test_a_long_tool_output_costs_the_session_only_the_verdict_of_that_call(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    log = Log(tmp_path).turn("gpt-6-astra").response(1000).call("c0").result("c0", "Script completed\n")
    path = failed_call_on_a_line_of(log, 3 * LIMIT).response(500).write()
    whole = parse(path)
    assert (whole.tool_calls, whole.error_retries, only_usage(whole)) == (2, 1, Usage(input=1500))
    monkeypatch.setattr(base, "LINE_LIMIT", LIMIT)
    assert parse(path) == replace(whole, error_retries=0)


def test_the_time_of_a_long_line_counts(tmp_path: Path, short_limit: None) -> None:
    """The long line is the last record and the only one of its second: without its time the session would end earlier."""
    log = Log(tmp_path).turn("m").response(100).call("c1")
    log.add("response_item", {"type": "custom_tool_call_output", "call_id": "c1", "output": "x" * (2 * LIMIT)}, at=600)
    record = parse(log)
    assert (record.started_at, record.ended_at) == ("2026-09-29T10:00:01Z", "2026-09-29T10:10:00Z")
    assert (record.wall_seconds, record.active_seconds) == (599, 599)


def test_a_long_line_is_not_read_whatever_its_kind(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Not a line that Codex writes: in the rollouts measured a record that carries tokens is under a kilobyte. The rule has
    no exception all the same, so what is cut is never half read."""
    log = Log(tmp_path).turn("m").response(100)
    path = log.usage_record({**counts(7000, 0, 0), "padding": "x" * LIMIT}).write()
    assert only_usage(parse(path)) == Usage(input=7100)
    monkeypatch.setattr(base, "LINE_LIMIT", LIMIT)
    assert only_usage(parse(path)) == Usage(input=100)


def test_a_line_that_does_not_start_as_a_record_is_passed_over_when_it_is_long_too(tmp_path: Path, short_limit: None) -> None:
    log = Log(tmp_path).turn("m").response(100).raw("x" * (2 * LIMIT)).raw('{"padding":"' + "x" * (2 * LIMIT) + '"}').response(50)
    assert only_usage(parse(log)) == Usage(input=150)


@needs_zstd
def test_a_rollout_with_a_long_line_gives_the_same_record_compressed(tmp_path: Path, short_limit: None) -> None:
    plain = failed_call_on_a_line_of(Log(tmp_path).turn("m").response(100), 3 * LIMIT).response(40).write()
    expected = parse(plain)
    packed = compress(plain)
    assert parse(packed) == replace(expected, source_path=str(packed))
    assert (expected.error_retries, only_usage(expected)) == (0, Usage(input=140))


def test_a_rollout_with_a_long_line_is_stored_and_is_not_an_error(
    tmp_path: Path, make_config: Callable[..., Config], short_limit: None
) -> None:
    folder = tmp_path / "codex" / "sessions" / "2026" / "09" / "29"
    path = failed_call_on_a_line_of(Log(folder).turn("m").response(100), 3 * LIMIT).response(40).write()
    cfg = make_config(timezone="UTC", sources={"codex": [str(tmp_path / "codex" / "sessions")]})
    with Store(tmp_path / "agentfare.db") as store:
        report = ingest(cfg, store, ["codex"])
        assert (report.files_seen, report.files_parsed, report.files_failed, report.errors) == (1, 1, 0, [])
        assert [store.session_copy(s.key) for s in store.iter_sessions()] == [(str(path), 140)]


# ---- memory ----------------------------------------------------------------------------------------------------------
def peak_while(read: Callable[[], object]) -> int:
    """The most memory Python held at one time while ``read`` ran, above what it held before, in bytes."""
    started_here = not tracemalloc.is_tracing()
    if started_here:
        tracemalloc.start()
    try:
        tracemalloc.reset_peak()
        before = tracemalloc.get_traced_memory()[0]
        read()
        return tracemalloc.get_traced_memory()[1] - before
    finally:
        if started_here:
            tracemalloc.stop()


def one_huge_line(folder: Path) -> Path:
    """A rollout that is one line of 48 MiB with no newline: not a record, so the session it gives is none."""
    path = folder / "rollout-2026-09-29T10-00-00-01a0d000-0000-7000-8000-000000000001.jsonl"
    path.write_bytes(b"x" * HUGE)
    return path


def test_a_plain_rollout_of_one_huge_line_is_read_in_a_fraction_of_its_size(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = one_huge_line(tmp_path)
    assert peak_while(lambda: PARSER.parse(path)) > HUGE  # with the real limit the line is held whole: the measure sees it
    monkeypatch.setattr(base, "LINE_LIMIT", 256 * 1024)
    assert PARSER.parse(path) == []
    assert peak_while(lambda: PARSER.parse(path)) < HUGE // 8


@needs_zstd
def test_a_compressed_rollout_of_one_huge_line_is_read_in_a_fraction_of_its_size(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = compress(one_huge_line(tmp_path))
    assert path.stat().st_size < 64 * 1024  # a few kilobytes on disk
    assert peak_while(lambda: PARSER.parse(path)) > HUGE
    monkeypatch.setattr(base, "LINE_LIMIT", 256 * 1024)
    assert PARSER.parse(path) == []
    assert peak_while(lambda: PARSER.parse(path)) < HUGE // 8


# ---- the pages -------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("page", ["docs/LOG-FORMATS.md", "docs/LIMITATIONS.md", "docs/LIMITATIONS.pt-BR.md"])
def test_the_pages_name_the_limit_of_the_code(page: str) -> None:
    assert base.LINE_LIMIT % 2**20 == 0
    assert f"{base.LINE_LIMIT // 2**20} MiB" in (ROOT / page).read_text(encoding="utf-8")


def test_the_page_of_the_formats_names_what_is_kept_of_a_long_line() -> None:
    assert base._KEPT % 2**10 == 0
    assert f"the first {base._KEPT // 2**10} KiB" in (ROOT / "docs/LOG-FORMATS.md").read_text(encoding="utf-8")
