"""Reconstruct Code Print --ocr packets from ordered, structured transcriptions."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from .code_print import transcript_digest

Ending = Literal["final newline", "no final newline", "empty"]
MARKER = re.compile(r"([1-9][0-9]*)(\+)?(?: S([1-9][0-9]*))?")
DIGEST = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class Header:
    index: int
    total: int
    name: str
    lines: int


@dataclass(frozen=True)
class Fragment:
    gutter: str
    text: str


@dataclass(frozen=True)
class Trailer:
    index: int
    total: int
    name: str
    lines: int
    wraps: int
    original_bytes: int
    ending: Ending
    original_sha256: str
    transcript_sha256: str


@dataclass(frozen=True)
class PacketEnd:
    files: int
    lines: int
    wraps: int
    original_bytes: int


Row = Header | Fragment | Trailer | PacketEnd


@dataclass(frozen=True)
class Page:
    number: int
    total: int
    rows: tuple[Row, ...]


@dataclass(frozen=True)
class RecoveredFile:
    receipt: Trailer
    data: bytes

    @property
    def matches_original(self) -> bool:
        """This exact candidate matches original length and byte checksum."""
        return len(self.data) == self.receipt.original_bytes and (
            hashlib.sha256(self.data).hexdigest() == self.receipt.original_sha256
        )


class RecoveryError(ValueError):
    """Recovery failed without guessing a correction."""

    def __init__(self, code: str, details: str) -> None:
        self.code = code
        super().__init__(f"{code}: {details}")


@dataclass
class _OpenFile:
    header: Header
    lines: list[list[str]] = field(default_factory=list)
    wraps: int = 0


def _nonnegative(*values: int) -> bool:
    return all(type(value) is int and value >= 0 for value in values)


def recover(pages: Sequence[Page], *, tabsize: int = 4) -> tuple[RecoveredFile, ...]:
    """Validate and recover an entire packet; never return unchecked files."""
    if not _nonnegative(tabsize) or not 1 <= tabsize <= 16:
        raise RecoveryError("invalid_tabsize", "expected 1–16 spaces")
    if not pages:
        raise RecoveryError("missing_page", "no pages were supplied")
    total = pages[0].total
    seen: set[int] = set()
    for expected, page in enumerate(pages, 1):
        if (
            not _nonnegative(page.number, page.total)
            or not 1 <= page.number <= page.total
        ):
            raise RecoveryError(
                "invalid_page", f"bad page number: {page.number}/{page.total}"
            )
        if page.total != total:
            raise RecoveryError("page_total", f"page {page.number}: inconsistent total")
        if page.number in seen:
            raise RecoveryError("duplicate_page", str(page.number))
        seen.add(page.number)
    for expected, page in enumerate(pages, 1):
        if page.number != expected:
            code = "missing_page" if len(seen) < total else "page_order"
            raise RecoveryError(code, f"expected page {expected}, got {page.number}")
    if len(pages) != total:
        raise RecoveryError("missing_page", f"expected {total}, got {len(pages)}")

    files: list[RecoveredFile] = []
    names: set[str] = set()
    active: _OpenFile | None = None
    file_total: int | None = None
    finished = False

    for page in pages:
        if active is not None and (not page.rows or page.rows[0] != active.header):
            raise RecoveryError(
                "missing_repeat_header",
                f"page {page.number}: expected {active.header.name!r}",
            )
        for offset, row in enumerate(page.rows, 1):
            where = f"page {page.number}, row {offset}"
            if finished:
                raise RecoveryError("after_packet_end", where)
            if isinstance(row, Header):
                if (
                    not _nonnegative(row.index, row.total, row.lines)
                    or not 1 <= row.index <= row.total
                    or not row.name
                ):
                    raise RecoveryError("invalid_header", where)
                if active is not None:
                    if offset == 1 and row == active.header:
                        continue
                    raise RecoveryError("unexpected_header", where)
                if row.index != len(files) + 1 or row.name in names:
                    raise RecoveryError("file_order_or_duplicate", where)
                if file_total is not None and row.total != file_total:
                    raise RecoveryError("file_total", where)
                file_total = row.total
                names.add(row.name)
                active = _OpenFile(row)
            elif isinstance(row, Fragment):
                if active is None:
                    raise RecoveryError("fragment_outside_file", where)
                hit = MARKER.fullmatch(row.gutter) if len(row.gutter) <= 40 else None
                if hit is None:
                    raise RecoveryError("invalid_gutter", f"{where}: {row.gutter!r}")
                number = int(hit[1])
                continuation, spaces = hit[2], int(hit[3] or 0)
                if (not continuation and spaces) or spaces > 160:
                    raise RecoveryError("ambiguous_spaces", where)
                if any(
                    unicodedata.category(ch) in {"Cc", "Cf", "Zl", "Zp", "Cs"}
                    for ch in row.text
                ):
                    raise RecoveryError(
                        "invalid_display_text",
                        f"{where}: expected displayed code, not control characters",
                    )
                if continuation:
                    if not active.lines or number != len(active.lines):
                        raise RecoveryError("ambiguous_continuation", where)
                    if active.lines[-1][-1].endswith(" "):
                        raise RecoveryError(
                            "ambiguous_spaces",
                            f"{where}: preceding fragment already ends in spaces",
                        )
                    active.wraps += 1
                    active.lines[-1].extend((" " * spaces, row.text))
                else:
                    expected = len(active.lines) + 1
                    if number != expected or number > active.header.lines:
                        code = (
                            "duplicate_or_disordered_line"
                            if number < expected
                            else "line_gap"
                        )
                        raise RecoveryError(
                            code, f"{where}: expected {expected}, got {number}"
                        )
                    active.lines.append([row.text])
            elif isinstance(row, Trailer):
                if active is None or (row.index, row.total, row.name, row.lines) != (
                    active.header.index,
                    active.header.total,
                    active.header.name,
                    active.header.lines,
                ):
                    raise RecoveryError("trailer_mismatch", where)
                if not _nonnegative(
                    row.index, row.total, row.lines, row.wraps, row.original_bytes
                ) or (
                    not DIGEST.fullmatch(row.original_sha256)
                    or not DIGEST.fullmatch(row.transcript_sha256)
                ):
                    raise RecoveryError("invalid_receipt", where)
                if len(active.lines) != row.lines or active.wraps != row.wraps:
                    raise RecoveryError(
                        "fragment_count",
                        f"{where}: expected {row.lines} lines / {row.wraps} continuations; "
                        f"got {len(active.lines)} / {active.wraps}",
                    )
                if row.ending not in ("final newline", "no final newline", "empty") or (
                    (row.ending == "empty") != (row.lines == 0)
                ):
                    raise RecoveryError("invalid_ending", where)
                lines = ["".join(parts).rstrip(" ") for parts in active.lines]
                actual = transcript_digest(lines, tabsize)
                if actual != row.transcript_sha256:
                    raise RecoveryError(
                        "checksum_mismatch",
                        f"{where}, {row.name!r}: expected {row.transcript_sha256}, got {actual}; "
                        "check text and continuation order against the page",
                    )
                suffix = "\n" if row.ending == "final newline" else ""
                # A final blank line without LF needs a placeholder or a subsequent
                # read_source would treat it as a missing line (or even an empty file).
                if row.ending == "no final newline" and lines[-1] == "":
                    lines[-1] = " "
                files.append(
                    RecoveredFile(row, ("\n".join(lines) + suffix).encode("utf-8"))
                )
                active = None
            elif isinstance(row, PacketEnd):
                values = (row.files, row.lines, row.wraps, row.original_bytes)
                observed = (
                    len(files),
                    sum(f.receipt.lines for f in files),
                    sum(f.receipt.wraps for f in files),
                    sum(f.receipt.original_bytes for f in files),
                )
                if active is not None:
                    raise RecoveryError("missing_trailer", where)
                if (
                    not _nonnegative(*values)
                    or values != observed
                    or row.files != file_total
                ):
                    raise RecoveryError(
                        "packet_totals", f"{where}: expected {values}, got {observed}"
                    )
                finished = True
            else:
                raise RecoveryError("unknown_row", where)

    if active is not None:
        raise RecoveryError("missing_trailer", repr(active.header.name))
    if not finished:
        raise RecoveryError("missing_packet_end", "expected END PACKET")
    return tuple(files)


def _object(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise RecoveryError("invalid_json", "expected an object")
    return value


def _count(value: object) -> int:
    if type(value) is not int or value < 0:
        raise RecoveryError("invalid_json", "expected a nonnegative integer")
    return value


def _string(value: object) -> str:
    if not isinstance(value, str):
        raise RecoveryError("invalid_json", "expected a string")
    return value


def _array(value: object) -> list[object]:
    if not isinstance(value, list):
        raise RecoveryError("invalid_json", "expected an array")
    return value


def _row(value: object) -> Row:
    data = _object(value)
    kind = data.get("kind")
    fields = {
        "header": ("index", "total", "name", "lines"),
        "fragment": ("gutter", "text"),
        "trailer": (
            "index",
            "total",
            "name",
            "lines",
            "wraps",
            "original_bytes",
            "ending",
            "original_sha256",
            "transcript_sha256",
        ),
        "packet_end": ("files", "lines", "wraps", "original_bytes"),
    }
    if (
        not isinstance(kind, str)
        or kind not in fields
        or data.keys() != {"kind", *fields[kind]}
    ):
        raise RecoveryError("invalid_json", f"wrong fields for row kind {kind!r}")
    if kind == "fragment":
        return Fragment(_string(data["gutter"]), _string(data["text"]))
    if kind == "packet_end":
        return PacketEnd(
            _count(data["files"]),
            _count(data["lines"]),
            _count(data["wraps"]),
            _count(data["original_bytes"]),
        )
    index, total, name, lines = (
        _count(data["index"]),
        _count(data["total"]),
        _string(data["name"]),
        _count(data["lines"]),
    )
    if kind == "header":
        return Header(index, total, name, lines)
    ending = _string(data["ending"])
    if ending not in ("final newline", "no final newline", "empty"):
        raise RecoveryError("invalid_json", "invalid file ending")
    return Trailer(
        index,
        total,
        name,
        lines,
        _count(data["wraps"]),
        _count(data["original_bytes"]),
        ending,
        _string(data["original_sha256"]),
        _string(data["transcript_sha256"]),
    )


def parse_transcription(text: str) -> tuple[int, tuple[Page, ...]]:
    """Read page JSON: a typed transcription of marks on the printed packet."""

    def reject_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise RecoveryError("invalid_json", f"duplicate key {key!r}")
            result[key] = value
        return result

    packet = _object(json.loads(text, object_pairs_hook=reject_duplicates))
    if packet.keys() != {"tabsize", "pages"}:
        raise RecoveryError("invalid_json", "packet needs tabsize and pages")
    pages = []
    for raw in _array(packet["pages"]):
        page = _object(raw)
        if page.keys() != {"number", "total", "rows"}:
            raise RecoveryError("invalid_json", "page needs number, total and rows")
        pages.append(
            Page(
                _count(page["number"]),
                _count(page["total"]),
                tuple(map(_row, _array(page["rows"]))),
            )
        )
    return _count(packet["tabsize"]), tuple(pages)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcription", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--out", type=Path, help="new folder for verified numbered .txt files"
    )
    mode.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    try:
        tabsize, pages = parse_transcription(
            args.transcription.read_text(encoding="utf-8")
        )
        files = recover(pages, tabsize=tabsize)
        if args.out is not None:
            args.out.mkdir()
        for index, entry in enumerate(files, 1):
            # Do not use a name read from paper as a filesystem path.
            name = f"{index:04}.txt"
            if args.out is not None:
                with (args.out / name).open("xb") as stream:
                    stream.write(entry.data)
            evidence = (
                "original bytes also match"
                if entry.matches_original
                else "original bytes not recovered"
            )
            print(
                f"{name}  {entry.receipt.name!r}: normalized transcript verified; {evidence}"
            )
    except (OSError, ValueError, RecursionError) as exc:
        print(f"code-print recovery: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc


if __name__ == "__main__":
    main()
