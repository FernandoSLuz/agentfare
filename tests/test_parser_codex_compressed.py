"""Codex CLI rollouts that Codex compressed: ``rollout-<...>.jsonl.zst``.

Codex compresses a rollout it has not written to for a week (``<name>.jsonl`` becomes ``<name>.jsonl.zst``, one zstd frame
holding the same lines) and turns it back into the plain file when the thread is written to again. Its own rule for a
folder that holds both is that the plain file is the thread. Read on 2026-12-07 in ``codex-rs/rollout/src/compression.rs``
of openai/codex (``docs/LOG-FORMATS.md`` has the link).

The standard library reads zstd from Python 3.14 on (``compression.zstd``), and Python 3.11 to 3.13 use
``backports.zstd``. The tests that decompress run wherever either module is importable, and the others make any
Python behave like one without zstd, where a compressed rollout is found, counted, said once and never opened.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from dataclasses import replace
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner, Result

from agentfare import ingest as ingest_mod
from agentfare.cli import app
from agentfare.commands import doctor as doctor_mod
from agentfare.config import Config
from agentfare.db import Store
from agentfare.ingest import IngestReport, ingest, unsupported_warning
from agentfare.models import SessionRecord, Usage
from agentfare.parsers import base
from agentfare.parsers import codex as codex_mod
from agentfare.parsers.codex import PARSER
from test_parser_codex import THREAD, Log, fixture_file, only_usage

try:
    from compression import zstd
except ImportError:  # Python 3.11 to 3.13
    try:
        from backports import zstd
    except ImportError:
        zstd = None

needs_zstd = pytest.mark.skipif(zstd is None, reason="needs compression.zstd (Python 3.14+) or backports.zstd")
FRAME = bytes.fromhex("28b52ffd20031900007b7d0a")  # a real zstd frame (level 3) of the three bytes ``{}\n``: a rollout that says nothing
OTHER = "01a0e000-0000-7000-8000-000000000002"
THIRD = "01a0f000-0000-7000-8000-000000000003"
NAME = "rollout-2026-09-29T10-00-00-%s.jsonl"


# ---- what Codex does to a file --------------------------------------------------------------------------------------
def compress(plain: Path) -> Path:
    """An idle rollout as Codex leaves it: ``name.jsonl.zst`` holds the same bytes and ``name.jsonl`` is gone."""
    packed = plain.with_name(plain.name + ".zst")
    packed.write_bytes(zstd.compress(plain.read_bytes(), level=3))
    plain.unlink()
    return packed


def write_again(packed: Path, more: str = "") -> Path:
    """A compressed rollout that Codex wrote to again: the plain file is back with ``more`` after it, the compressed one gone."""
    plain = packed.with_name(packed.name.removesuffix(".zst"))
    plain.write_bytes(zstd.decompress(packed.read_bytes()) + more.encode())
    packed.unlink()
    return plain


def rollout(folder: Path, thread: str = THREAD, tokens: int = 1000) -> Log:
    """A rollout of one response of ``tokens`` input tokens, not written yet."""
    return Log(folder, NAME % thread, id=thread).turn("gpt-6-astra").response(tokens)


@pytest.fixture
def sessions(tmp_path: Path) -> Path:
    return tmp_path / "codex" / "sessions" / "2026" / "09" / "29"


@pytest.fixture
def old_python(monkeypatch: pytest.MonkeyPatch) -> None:
    """Any Python behaves like one before 3.14: no zstd in the standard library, and the version it says is 3.12."""
    monkeypatch.setattr(base, "_zstd", None)
    for module in (base, ingest_mod, doctor_mod):  # every module that names the running Python in a message
        monkeypatch.setattr(module, "this_python", lambda: "3.12")


class Bench:
    """One database and the Codex folder of the test: ``run()`` ingests it, as often as the test asks."""

    def __init__(self, cfg: Config, store: Store) -> None:
        self.cfg, self.store = cfg, store

    def run(self) -> IngestReport:
        return ingest(self.cfg, self.store, ["codex"])

    def stored(self) -> dict[str, tuple[str, int] | None]:
        """session id -> (the file it was read from, its tokens)."""
        return {s.session_id: self.store.session_copy(s.key) for s in self.store.iter_sessions()}


@pytest.fixture
def bench(tmp_path: Path, make_config: Callable[..., Config]) -> Iterator[Bench]:
    cfg = make_config(timezone="UTC", sources={"codex": [str(tmp_path / "codex" / "sessions")]})
    with Store(tmp_path / "agentfare.db") as store:
        yield Bench(cfg, store)


# ---- discovery ------------------------------------------------------------------------------------------------------
def test_the_frame_these_tests_plant_is_a_real_one() -> None:
    assert FRAME[:4] == bytes.fromhex("28b52ffd")  # the magic number of a zstd frame
    if zstd is not None:
        assert zstd.decompress(FRAME) == b"{}\n"


def test_discover_finds_compressed_rollouts_and_leaves_out_the_one_with_its_plain_form_beside_it(sessions: Path) -> None:
    plain = rollout(sessions).write()
    packed = sessions / (NAME % OTHER + ".zst")
    packed.write_bytes(FRAME)
    both = rollout(sessions, THIRD).write()
    hidden = both.with_name(both.name + ".zst")
    hidden.write_bytes(FRAME)
    for name in ("rollout-compress-locked-Ab12Cd.tmp",  # what Codex writes while it compresses
                 NAME % OTHER + ".zst.tmp", NAME % OTHER + ".bak", NAME % OTHER + ".zstd", "rollout-notes.zst", "notes.jsonl.zst"):
        (sessions / name).write_bytes(FRAME)
    (sessions / "rollout-a-folder.jsonl.zst").mkdir()
    assert list(PARSER.discover(sessions.parents[2])) == sorted([plain, packed, both])
    both.unlink()  # the thread is compressed again: now the compressed file is the thread
    assert list(PARSER.discover(sessions.parents[2])) == sorted([plain, packed, hidden])


def test_a_compressed_rollout_in_the_flat_archive_is_found_too(tmp_path: Path) -> None:
    flat = tmp_path / "archived_sessions" / (NAME % OTHER + ".zst")
    flat.parent.mkdir()
    flat.write_bytes(FRAME)
    assert list(PARSER.discover(flat.parent)) == [flat]


def test_the_signature_of_a_compressed_rollout_changes_when_the_file_does(sessions: Path) -> None:
    sessions.mkdir(parents=True)
    packed = sessions / (NAME % THREAD + ".zst")
    packed.write_bytes(FRAME)
    before = PARSER.signature(packed)
    packed.write_bytes(FRAME + FRAME)
    assert PARSER.signature(packed) != before


# ---- reading (Python 3.14 and newer) --------------------------------------------------------------------------------
@needs_zstd
def test_a_compressed_rollout_gives_the_record_of_its_plain_form(sessions: Path) -> None:
    """The whole fixture session, hand-computed in ``test_parser_codex.py``: every field but the file it came from."""
    sessions.mkdir(parents=True)
    plain = sessions / fixture_file().name
    plain.write_bytes(fixture_file().read_bytes())
    (expected,) = PARSER.parse(plain)
    packed = compress(plain)
    (record,) = PARSER.parse(packed)
    assert record == replace(expected, source_path=str(packed))
    assert record.usage == {"gpt-6-astra": Usage(input=40_000, cache_read=60_000, cache_write=0, output=6_000)}
    assert (record.turns, record.tool_calls, record.files_touched, record.error_retries, record.prompts) == (6, 5, 2, 1, 1)


@needs_zstd
def test_the_session_id_comes_from_the_name_of_a_compressed_rollout_too(sessions: Path) -> None:
    named = compress(Log(sessions, with_meta=False).turn("m").response(10).write())
    assert PARSER.parse(named)[0].session_id == THREAD
    odd = compress(Log(sessions, "rollout-odd-name.jsonl", with_meta=False).turn("m").response(10).write())
    assert PARSER.parse(odd)[0].session_id == "rollout-odd-name"


@needs_zstd
def test_a_rollout_compressed_in_several_frames_is_read_whole(sessions: Path) -> None:
    log = rollout(sessions).response(2000)
    plain = log.write()
    rows = plain.read_bytes().splitlines(keepends=True)
    packed = plain.with_name(plain.name + ".zst")
    packed.write_bytes(zstd.compress(b"".join(rows[:3])) + zstd.compress(b"".join(rows[3:])))
    plain.unlink()
    assert only_usage(PARSER.parse(packed)[0]) == Usage(input=3000)


@needs_zstd
@pytest.mark.parametrize("damage", ["not zstd at all", "cut short"])
def test_a_damaged_compressed_rollout_raises_so_the_ingest_report_names_it(sessions: Path, bench: Bench, damage: str) -> None:
    good = compress(rollout(sessions).write())
    bad = compress(rollout(sessions, OTHER, 5000).write())
    bad.write_bytes(b"PRIVACY-CANARY-CODEX is not a frame\n" if damage == "not zstd at all" else bad.read_bytes()[:-9])
    with pytest.raises((zstd.ZstdError, EOFError)):
        PARSER.parse(bad)
    report = bench.run()
    assert (report.files_seen, report.files_parsed, report.files_failed, report.files_unsupported) == (2, 1, 1, 0)
    (error,) = report.errors
    assert error.startswith(f"codex: {bad}: ") and "PRIVACY-CANARY" not in error
    assert bench.stored() == {THREAD: (str(good), 1000)}


# ---- one thread, plain and compressed, in the database ---------------------------------------------------------------
@needs_zstd
def test_a_rollout_is_one_session_before_and_after_codex_compresses_it(sessions: Path, bench: Bench) -> None:
    plain = rollout(sessions).response(2000).write()
    first = bench.run()
    assert (first.files_parsed, first.sessions, first.duplicates) == (1, 1, 0)
    assert bench.stored() == {THREAD: (str(plain), 3000)}
    packed = compress(plain)
    second = bench.run()
    assert (second.files_seen, second.files_parsed, second.files_unchanged, second.duplicates) == (1, 1, 0, 0)
    assert bench.stored() == {THREAD: (str(packed), 3000)}  # the same session with the same tokens, now read from the compressed file
    third = bench.run()
    assert (third.files_seen, third.files_parsed, third.files_unchanged, third.duplicates) == (1, 0, 1, 0)
    assert bench.store.count() == 1


@needs_zstd
def test_a_compressed_rollout_that_codex_writes_to_again_updates_its_session(sessions: Path, bench: Bench) -> None:
    log = rollout(sessions)
    packed = compress(log.write())
    bench.run()
    assert bench.stored() == {THREAD: (str(packed), 1000)}
    before = len(log.rows)
    log.response(4000)
    plain = write_again(packed, "\n".join(log.rows[before:]) + "\n")
    again = bench.run()
    assert (again.files_seen, again.files_parsed, again.duplicates) == (1, 1, 0)
    assert bench.stored() == {THREAD: (str(plain), 5000)}


@needs_zstd
def test_with_both_forms_in_the_folder_the_plain_one_is_the_thread(sessions: Path, bench: Bench) -> None:
    """A compressed copy left behind while the plain file went on growing: only the plain file is read."""
    log = rollout(sessions)
    stale = compress(log.write())
    log.response(4000)
    plain = log.write()
    assert stale.is_file() and plain.is_file()
    report = bench.run()
    assert (report.files_seen, report.files_parsed, report.duplicates) == (1, 1, 0)
    assert bench.stored() == {THREAD: (str(plain), 5000)}


@needs_zstd
def test_the_same_thread_compressed_in_two_folders_is_still_reported_as_a_copy(tmp_path: Path, sessions: Path, bench: Bench) -> None:
    """Two files in two places are two copies, whatever their form: the rule about a log and its compressed form is about one name."""
    live = compress(rollout(sessions).write())
    elsewhere = tmp_path / "codex" / "sessions" / "2026" / "10" / "01"
    copy = rollout(elsewhere).response(7000).write()
    report = bench.run()
    assert (report.files_seen, report.duplicates) == (2, 1)
    assert bench.stored() == {THREAD: (str(copy), 8000)}  # the copy with the most tokens
    assert live.is_file()


# ---- the same two rules without opening a file: they hold on every Python --------------------------------------------
def test_to_the_ingest_a_log_and_its_compressed_form_are_one_file(make_record: Callable[..., SessionRecord]) -> None:
    plain = make_record("t1", agent="codex", source_path="/logs/2026/rollout-a.jsonl")
    packed = replace(plain, source_path="/logs/2026/rollout-a.jsonl.zst")
    copies: set[str] = set()
    with Store(":memory:") as store:
        store.upsert_session(plain)
        assert ingest_mod._keeps(store, packed, copies) and not copies  # compressed where it was: the same file
        store.upsert_session(packed)
        assert ingest_mod._keeps(store, plain, copies) and not copies  # written to again: still the same file
        ingest_mod._keeps(store, replace(plain, source_path="/logs/archive/rollout-a.jsonl.zst"), copies)
        assert copies == {plain.key}  # the same name in another folder is another copy


def test_the_thread_id_is_in_the_name_of_either_form() -> None:
    assert codex_mod._file_id(Path(NAME % THREAD)) == codex_mod._file_id(Path(NAME % THREAD + ".zst")) == THREAD
    assert codex_mod._file_id(Path("rollout-odd-name.jsonl")) == codex_mod._file_id(Path("rollout-odd-name.jsonl.zst")) == "rollout-odd-name"


# ---- a Python without zstd ------------------------------------------------------------------------------------------
def test_on_an_older_python_a_compressed_rollout_is_counted_and_never_opened(sessions: Path, bench: Bench, old_python: None) -> None:
    plain = rollout(sessions).write()
    packed = [sessions / (NAME % thread + ".zst") for thread in (OTHER, THIRD)]
    for path in packed:
        path.write_bytes(FRAME)
    report = bench.run()
    assert (report.files_seen, report.files_parsed, report.files_unchanged, report.files_failed, report.files_unsupported) == (3, 1, 0, 0, 2)
    assert report.errors == []  # nothing is wrong with the files
    assert bench.stored() == {THREAD: (str(plain), 1000)}
    assert [bench.store.file_signature(str(path)) for path in packed] == [None, None]  # not marked as read: a newer Python reads them
    again = bench.run()
    assert (again.files_parsed, again.files_unchanged, again.files_unsupported) == (0, 1, 2)  # and said again while it lasts


def test_on_an_older_python_the_parser_refuses_a_compressed_rollout_with_the_reason(sessions: Path, old_python: None) -> None:
    sessions.mkdir(parents=True)
    packed = sessions / (NAME % THREAD + ".zst")
    packed.write_bytes(FRAME)
    with pytest.raises(RuntimeError, match=r"a compressed log needs Python 3\.14 or newer, or backports\.zstd \(this is Python 3\.12\)"):
        PARSER.parse(packed)


@needs_zstd
def test_what_an_older_python_left_unread_is_read_by_the_first_run_on_a_newer_one(sessions: Path, bench: Bench, monkeypatch: pytest.MonkeyPatch) -> None:
    plain = rollout(sessions).write()
    first, second = compress(rollout(sessions, OTHER, 2000).write()), compress(rollout(sessions, THIRD, 3000).write())
    with monkeypatch.context() as older:
        older.setattr(base, "_zstd", None)
        assert bench.run().files_unsupported == 2
        assert bench.stored() == {THREAD: (str(plain), 1000)}
    report = bench.run()
    assert (report.files_seen, report.files_parsed, report.files_unchanged, report.files_unsupported) == (3, 2, 1, 0)
    assert bench.stored() == {THREAD: (str(plain), 1000), OTHER: (str(first), 2000), THIRD: (str(second), 3000)}


def test_the_warning_says_how_many_what_they_need_and_what_is_missing(old_python: None) -> None:
    assert unsupported_warning(1) == ("1 compressed log was not read: decompressing it needs Python 3.14 or newer, or backports.zstd, and this is Python 3.12. "
                                      "Its session is missing from every total")
    assert unsupported_warning(3645) == ("3,645 compressed logs were not read: decompressing them needs Python 3.14 or newer, or backports.zstd, and this is "
                                         "Python 3.12. Their sessions are missing from every total")


def test_the_python_in_the_warning_is_the_running_one() -> None:
    import sys

    assert base.this_python() == f"{sys.version_info[0]}.{sys.version_info[1]}"
    assert base.readable_here("rollout.jsonl") and base.readable_here(Path("rollout.jsonl"))
    assert base.readable_here("rollout.jsonl.zst") is (zstd is not None)
    assert base._zstd is not None  # stdlib on 3.14+, backports.zstd on 3.11 to 3.13


# ---- the commands, on a Python without zstd --------------------------------------------------------------------------
@pytest.fixture
def machine(tmp_path: Path, sessions: Path, old_python: None) -> Path:
    """A config whose Codex folder holds one plain rollout and two compressed ones, on a Python that cannot read those."""
    rollout(sessions).write()
    for thread in (OTHER, THIRD):
        (sessions / (NAME % thread + ".zst")).write_bytes(FRAME)
    config = tmp_path / "config.yaml"
    config.write_text(yaml.safe_dump({"sources": {"claude": [], "codex": [str(tmp_path / "codex" / "sessions")], "gemini": []}, "timezone": "UTC"}))
    return config


WARNING = ("warning: 2 compressed logs were not read: decompressing them needs Python 3.14 or newer, or backports.zstd, and this is Python 3.12. "
           "Their sessions are missing from every total")


def cli(config: Path, home: Path, *args: str) -> Result:
    return CliRunner().invoke(app, ["--config", str(config), "--home", str(home), *args], env={"COLUMNS": "80", "AGENTFARE_NOW": "2026-09-30T12:00:00Z"})


def warnings(result: Result) -> list[str]:
    return [line for line in result.stderr.splitlines() if line.startswith("warning:")]


def test_ingest_says_it_once_on_stderr_and_counts_it_in_its_last_line(tmp_path: Path, machine: Path) -> None:
    result = cli(machine, tmp_path / "home", "ingest")
    assert result.exit_code == 0, result.output  # files that need a newer Python are no reason to fail
    assert warnings(result) == [WARNING]
    out = result.stdout.splitlines()
    assert out[0] == "read 1 session record from 3 files (1 parsed, 0 unchanged); the database holds 1 distinct session"
    assert out[-1] == "2 compressed files not read (the warning on stderr says why)"
    assert "\x1b" not in result.stderr


def test_ingest_json_counts_them_and_the_counts_add_up(tmp_path: Path, machine: Path) -> None:
    result = cli(machine, tmp_path / "home", "ingest", "--json")
    report = json.loads(result.stdout)
    assert report["files_unsupported"] == 2 and report["errors"] == [] and report["files_failed"] == 0
    assert report["files_seen"] == report["files_parsed"] + report["files_unchanged"] + report["files_failed"] + report["files_unsupported"] == 3
    assert warnings(result) == [WARNING]  # on stderr, so the JSON on stdout stays whole


def test_a_run_with_nothing_left_out_has_no_such_line_and_a_zero_in_the_json(tmp_path: Path, sessions: Path) -> None:
    rollout(sessions).write()
    config = tmp_path / "config.yaml"
    config.write_text(yaml.safe_dump({"sources": {"claude": [], "codex": [str(tmp_path / "codex" / "sessions")], "gemini": []}, "timezone": "UTC"}))
    result = cli(config, tmp_path / "home", "ingest")
    assert warnings(result) == [] and not any("not read" in line for line in result.stdout.splitlines())
    assert json.loads(cli(config, tmp_path / "home", "ingest", "--json").stdout)["files_unsupported"] == 0


def test_a_normal_command_says_it_too(tmp_path: Path, machine: Path) -> None:
    result = cli(machine, tmp_path / "home", "summary", "--json")
    assert result.exit_code == 0, result.output
    assert warnings(result) == [WARNING]
    assert json.loads(result.stdout)["sessions"] == 1
    assert warnings(cli(machine, tmp_path / "home", "summary", "--json")) == [WARNING]  # every run: the totals still lack them


def test_init_says_it_and_counts_it(tmp_path: Path, machine: Path) -> None:
    result = cli(machine, tmp_path / "home", "init")
    assert result.exit_code == 0, result.output
    assert warnings(result) == [WARNING]
    assert "2 compressed files not read (the warning above says why)." in result.stdout.splitlines()
    data = json.loads(cli(machine, tmp_path / "home2", "init", "--json").stdout)
    assert data["ingest"]["files_unsupported"] == 2


def test_doctor_warns_on_the_codex_logs_and_gives_the_way_out(tmp_path: Path, machine: Path) -> None:
    result = cli(machine, tmp_path / "home", "doctor", "--json")
    check = {c["id"]: c for c in json.loads(result.stdout)["checks"]}["logs.codex"]
    assert check["status"] == "warn"
    assert check["detail"].startswith("found 3 files, ")
    assert check["detail"].endswith("; 2 of them are compressed, and Python 3.12 cannot decompress them, so their sessions are missing from every total")
    assert check["fix"] == "install backports.zstd or run AgentFare on Python 3.14 or newer"
    assert check["data"]["files"] == 3 and check["data"]["unsupported"] == 2


def test_doctor_says_one_file_in_the_singular(tmp_path: Path, machine: Path, sessions: Path) -> None:
    (sessions / (NAME % THIRD + ".zst")).unlink()
    check = {c["id"]: c for c in json.loads(cli(machine, tmp_path / "home", "doctor", "--json").stdout)["checks"]}["logs.codex"]
    assert check["detail"].endswith("; 1 of them is compressed, and Python 3.12 cannot decompress it, so its session is missing from every total")


# ---- the pages that describe it ---------------------------------------------------------------------------------------
REPO = Path(__file__).parent.parent


@pytest.mark.parametrize("page", ["docs/COMMANDS.md", "docs/COMMANDS.pt-BR.md", "docs/LOG-FORMATS.md"])
def test_the_docs_quote_the_warning_as_it_is_printed(page: str, old_python: None) -> None:
    assert f"`{unsupported_warning(2)}`" in (REPO / page).read_text(encoding="utf-8")


@pytest.mark.parametrize("page", ["docs/COMMANDS.md", "docs/COMMANDS.pt-BR.md"])
def test_the_commands_page_names_every_key_of_ingest_json(tmp_path: Path, machine: Path, page: str) -> None:
    text = (REPO / page).read_text(encoding="utf-8")
    keys = list(json.loads(cli(machine, tmp_path / "home", "ingest", "--json").stdout))
    assert keys[-1] == "files_unsupported"
    assert [key for key in keys if f"`{key}`" not in text] == []


def test_the_pages_say_which_python_reads_a_compressed_rollout() -> None:
    assert base.ZSTD_PYTHON == "3.14"
    for page in ("docs/LOG-FORMATS.md", "docs/LIMITATIONS.md", "docs/LIMITATIONS.pt-BR.md", "docs/COMMANDS.md", "docs/COMMANDS.pt-BR.md"):
        text = (REPO / page).read_text(encoding="utf-8")
        assert ".jsonl.zst" in text and "Python 3.14" in text and "backports.zstd" in text, page


@needs_zstd
def test_doctor_has_nothing_to_say_about_compressed_rollouts_on_a_python_that_reads_them(tmp_path: Path, sessions: Path) -> None:
    compress(rollout(sessions).write())
    config = tmp_path / "config.yaml"
    config.write_text(yaml.safe_dump({"sources": {"claude": [], "codex": [str(tmp_path / "codex" / "sessions")], "gemini": []}, "timezone": "UTC"}))
    check = {c["id"]: c for c in json.loads(cli(config, tmp_path / "home", "doctor", "--json").stdout)["checks"]}["logs.codex"]
    assert (check["status"], check["data"]["files"], check["data"]["unsupported"]) == ("ok", 1, 0)
    assert "compressed" not in check["detail"]
