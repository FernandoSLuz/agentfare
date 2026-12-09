"""Parser contract. One module per agent, each exposing a module-level ``PARSER``.

Rules every parser must follow (they are what the tests check):

* Read log files line by line, tolerate malformed/truncated lines and unknown record
  types (agents add new ones every release), never crash on a bad file.
* NEVER copy prompt text, assistant text, tool inputs/outputs or file contents into a
  SessionRecord. Only counts, ids, model names, timestamps and a project *name*.
* Normalise tokens into the five ``Usage`` buckets (see ``models.Usage``) and attribute
  them to the model that actually served each response (a session can use several).
* Fill ``SessionRecord.slots``: each response's tokens under the UTC 15-minute slot
  (``models.slot_of``) of its own timestamp, so money follows when it was spent. Per model the
  slots add up to ``usage``; a response with no usable timestamp counts at the session's first
  one. Bump ``parsers.PARSERS_VERSION`` whenever a parser's output for the same log changes.
* De-duplicate responses that the agent logs more than once (streaming chunks, replays
  after resume/compaction, forked threads) so tokens are never double counted.
* ``files_touched`` = distinct files written/edited, ``tool_calls`` = tool invocations,
  ``error_retries`` = tool calls whose result was an error, ``prompts`` = real user
  prompts (not tool results, not synthetic/injected messages).
* Timestamps are ISO-8601 UTC ``YYYY-MM-DDTHH:MM:SSZ``; ``active_seconds`` sums the gaps
  between consecutive events that are <= ``idle_gap_seconds``.
"""

from __future__ import annotations

import os
import stat
import sys
from collections.abc import Iterable, Iterator
from datetime import datetime
from pathlib import Path
from typing import BinaryIO, Protocol

from ..models import SessionRecord

try:  # standard library from Python 3.14 on; backports.zstd on Python 3.11 to 3.13
    from compression import zstd as _zstd
except ImportError:
    try:
        from backports import zstd as _zstd
    except ImportError:  # Python 3.11 to 3.13 without backports.zstd installed
        _zstd = None

ZSTD_SUFFIX = ".zst"
ZSTD_PYTHON = "3.14"  # the first Python whose standard library reads zstd
LINE_LIMIT = 128 * 1024 * 1024  # the most of one line that memory holds, in bytes (see ``read_lines``)
_KEPT = 4096  # what is kept of a longer line: its start, which says when the record was written and of what kind it is
_PIECE = 1024 * 1024  # the rest of such a line is read past in pieces of this size


class LogParser(Protocol):
    agent: str

    def discover(self, root: Path) -> Iterator[Path]:
        """Yield the log files under ``root`` that each describe one session (recursive)."""

    def signature(self, path: Path) -> str:
        """Cheap change detector for ``path`` (and anything merged into it). Default: size + mtime."""

    def parse(self, path: Path, *, idle_gap_seconds: int = 1800) -> list[SessionRecord]:
        """Parse one discovered file into zero or more session records (empty/no-usage sessions may be omitted)."""


def is_regular_file(path: Path | str) -> bool:
    """True for a regular file, or a symlink that leads to one. A FIFO, socket, device or directory (or a link to one) is
    not a log: opening a named pipe blocks forever, so a scan must never try. ``os.stat`` follows links; a dangling link is False."""
    try:
        return stat.S_ISREG(os.stat(path).st_mode)
    except (OSError, ValueError):
        return False


def regular_files(paths: Iterable[Path]) -> list[Path]:
    """``paths`` without anything that is not a regular file (see ``is_regular_file``), order kept."""
    return [p for p in paths if is_regular_file(p)]


def stat_signature(path: Path) -> str:
    st = os.stat(path)
    return f"{st.st_size}:{st.st_mtime_ns}"


def is_compressed(path: Path | str) -> bool:
    """True for a log that its agent compressed with zstd: the name of the plain log plus ``.zst``."""
    return os.fspath(path).endswith(ZSTD_SUFFIX)


def plain_path(path: Path | str) -> str:
    """The path a compressed log had before it was compressed, and any other path as it is."""
    text = os.fspath(path)
    return text[: -len(ZSTD_SUFFIX)] if text.endswith(ZSTD_SUFFIX) else text


def readable_here(path: Path | str) -> bool:
    """False for a compressed log when neither ``compression.zstd`` (Python 3.14+) nor ``backports.zstd`` can be imported.
    Nothing is wrong with such a file, so it is not an error of the file: it is counted, said once, and read once zstd is
    available."""
    return _zstd is not None or not is_compressed(path)


def this_python() -> str:
    """``3.12``: the running Python, as the message about a log it cannot read names it."""
    return f"{sys.version_info.major}.{sys.version_info.minor}"


def open_log(path: Path) -> BinaryIO:
    """``path`` opened to be read in binary, line by line: as it is, or through zstd when it is compressed. A compressed log is
    decompressed as a stream, so memory holds one line of it at a time, as for a plain log (``read_lines`` bounds that line)."""
    if not is_compressed(path):
        return path.open("rb")
    if _zstd is None:
        raise RuntimeError(f"a compressed log needs Python {ZSTD_PYTHON} or newer, or backports.zstd (this is Python {this_python()})")
    return _zstd.open(path, "rb")


def read_lines(fh: BinaryIO, limit: int | None = None) -> Iterator[bytes]:
    """The lines of an open log, in order, each one whole unless it is longer than ``limit`` bytes (``LINE_LIMIT`` when not
    given; the newline is not counted). A longer line comes cut to its first bytes, and the rest of it is read past a piece at
    a time. So memory never holds more than ``limit`` bytes of a line, whatever the file holds: a compressed log of a few
    kilobytes can decompress into one line of gigabytes. A cut line is not JSON any more: a parser gets from it what the
    start of a record says and nothing else."""
    limit = LINE_LIMIT if limit is None else limit
    while line := fh.readline(limit + 1):
        if len(line) > limit and not line.endswith(b"\n"):
            line = line[:_KEPT]
            while (rest := fh.readline(_PIECE)) and not rest.endswith(b"\n"):
                pass
        yield line


def project_name(path_like: str | None, fallback: str = "unknown") -> str:
    """Basename of a working directory, handling POSIX and Windows separators. Never returns a full path."""
    if not path_like:
        return fallback
    cleaned = path_like.strip().rstrip("/\\")
    name = cleaned.replace("\\", "/").rsplit("/", 1)[-1]
    return name or fallback


def active_seconds(timestamps: list[datetime], idle_gap_seconds: int) -> int:
    """Sum of gaps between consecutive (sorted) timestamps that do not exceed the idle threshold."""
    ts = sorted(timestamps)
    total = 0
    for a, b in zip(ts, ts[1:]):
        gap = (b - a).total_seconds()
        if 0 <= gap <= idle_gap_seconds:
            total += int(gap)
    return total
