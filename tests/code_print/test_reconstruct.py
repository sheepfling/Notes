from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, replace
from html import unescape
from pathlib import Path
from subprocess import run
from sys import executable

import pytest

from notes.code_print import code_print
from notes.code_print import reconstruct as r


def packet(tmp_path: Path, raw: bytes) -> tuple[r.Page, r.Page]:
    """Get the actual writer's displayed cells, not a reimplementation of its wrap logic."""
    path = tmp_path / "input.txt"
    path.write_bytes(raw)
    source = code_print.read_source(path, tmp_path, "utf-8-sig")
    html = code_print.render(
        [source], "Synthetic", "letter", False, 20, 4, False, False, True
    )
    parts = tuple(
        r.Fragment(gutter, "" if text == "&#8203;" else unescape(text))
        for gutter, text in re.findall(
            r'<td class="number">([^<]+)</td><td class="code" dir="ltr">(.*?)</td>',
            html,
        )
    )
    h = r.Header(1, 1, source.name, len(source.lines))
    wraps = sum("+" in row.gutter for row in parts)
    trailer = r.Trailer(
        1,
        1,
        source.name,
        h.lines,
        wraps,
        len(raw),
        "final newline"
        if source.eof_newline
        else "no final newline"
        if source.lines
        else "empty",
        source.digest,
        re.search(r"Transcript SHA-256: <code>([0-9a-f]{64})", html)[1],
    )
    split = min(1, len(parts))
    return (
        r.Page(1, 2, (h, *parts[:split])),
        r.Page(
            2, 2, (h, *parts[split:], trailer, r.PacketEnd(1, h.lines, wraps, len(raw)))
        ),
    )


@pytest.mark.parametrize(
    "raw",
    [
        b"a" * 16 + b"  " + b"b" * 10 + b"\n",
        b"\xef\xbb\xbf"
        + b"a" * 65
        + b"\r\n\tindent \r\n\r\n"
        + "漢字 café e\u0301".encode(),
        b"\t" + b" " * 58 + b"x\n",
        b"x" * 52 + b" " * 65 + b"y",
        ("e\u0301" * 41 + "\n\u200e control").encode(),
        b"",
        b"\n",
        b"\r\n",
        b"      ",
        b"a\n    ",
        b"x" + b" " * 55,
        b"a\n\n",
    ],
)
def test_round_trip_against_writer(tmp_path: Path, raw: bytes) -> None:
    pages = packet(tmp_path, raw)
    (out,) = r.recover(pages)
    p = tmp_path / "recovered.txt"
    p.write_bytes(out.data)
    recovered = code_print.read_source(p, tmp_path, "utf-8-sig")
    assert (
        code_print.transcript_digest(recovered.lines, 4)
        == out.receipt.transcript_sha256
    )
    assert len(recovered.lines) == out.receipt.lines
    assert out.matches_original == (out.data == raw)
    if raw.startswith(b"a" * 16):
        assert r.Fragment("1+ S2", "b" * 10) in pages[1].rows
        assert (
            out.receipt.transcript_sha256
            == "1f57c40c1e52b8123b591d7cb91125d44407027570c3cd95b111c0256532f8fe"
        )


def test_fragment_failures(tmp_path: Path) -> None:
    first, last = packet(
        tmp_path, b"x" * 20 + b"y" * 20 + b"z" * 20 + b"a" * 5 + b"\nsecond\n"
    )
    h, a, b, c, line, trailer, end = last.rows
    assert all(isinstance(v, r.Fragment) for v in (a, b, c, line))
    for code, rows in [
        ("missing_repeat_header", (a, b, c, line, trailer, end)),
        ("fragment_count", (h, a, c, line, trailer, end)),
        ("fragment_count", (h, a, a, b, c, line, trailer, end)),
        ("duplicate_or_disordered_line", (h, a, b, c, line, line, trailer, end)),
        ("ambiguous_continuation", (h, line, a, b, c, trailer, end)),
        ("invalid_gutter", (h, r.Fragment("1 +S1", "x"), b, c, line, trailer, end)),
        ("checksum_mismatch", (h, c, b, a, line, trailer, end)),
        (
            "checksum_mismatch",
            (h, r.Fragment("1+", "0" * 20), b, c, line, trailer, end),
        ),
        ("missing_packet_end", (h, a, b, c, line, trailer)),
        ("packet_totals", (h, a, b, c, line, trailer, r.PacketEnd(1, 0, 0, 0))),
    ]:
        with pytest.raises(r.RecoveryError) as exc:
            r.recover((first, replace(last, rows=rows)))
        assert exc.value.code == code


@pytest.mark.parametrize(
    ("indices", "code"),
    [((1,), "missing_page"), ((1, 1), "duplicate_page"), ((2, 1), "page_order")],
)
def test_page_order(tmp_path: Path, indices: tuple[int, ...], code: str) -> None:
    pages = packet(tmp_path, b"test")
    with pytest.raises(r.RecoveryError) as exc:
        r.recover(tuple(pages[i - 1] for i in indices))
    assert exc.value.code == code


def typed_json(pages: tuple[r.Page, ...]) -> str:
    kind = {
        r.Header: "header",
        r.Fragment: "fragment",
        r.Trailer: "trailer",
        r.PacketEnd: "packet_end",
    }
    return json.dumps(
        {
            "tabsize": 4,
            "pages": [
                {
                    "number": p.number,
                    "total": p.total,
                    "rows": [
                        {"kind": kind[type(row)], **asdict(row)} for row in p.rows
                    ],
                }
                for p in pages
            ],
        }
    )


def test_cli_writes_only_after_whole_packet_verified(tmp_path: Path) -> None:
    source = tmp_path / "pages.json"
    raw = b"line\n"
    p1, p2 = packet(tmp_path, raw)
    header, trailer, end = p2.rows
    assert isinstance(header, r.Header) and isinstance(trailer, r.Trailer)
    fake_path = "../../outside.txt"
    h = replace(header, name=fake_path)
    p1 = replace(p1, rows=(h, *p1.rows[1:]))
    trailer = replace(trailer, name=fake_path)
    p2 = replace(p2, rows=(h, trailer, end))
    out = tmp_path / "out"
    args = [executable, "-m", "notes.code_print.reconstruct", str(source)]
    source.write_text(
        typed_json(
            (
                p1,
                replace(
                    p2, rows=(h, replace(trailer, transcript_sha256="1" * 64), end)
                ),
            )
        ),
        encoding="utf-8",
    )
    failed = run(
        [*args, "--out", str(out)], check=False, capture_output=True, text=True
    )
    assert failed.returncode == 2 and "checksum_mismatch" in failed.stderr
    assert not out.exists()
    source.write_text(typed_json((p1, p2)), encoding="utf-8")
    assert (
        run([*args, "--verify-only"], check=True, capture_output=True).returncode == 0
    )
    good = run([*args, "--out", str(out)], check=True, capture_output=True, text=True)
    assert "original bytes also match" in good.stdout
    assert list(out.iterdir()) == [out / "0001.txt"]
    assert (out / "0001.txt").read_bytes() == raw
    assert (
        run([*args, "--out", str(out)], check=False, capture_output=True).returncode
        == 2
    )


def test_json_defends_ambiguity() -> None:
    for text in (
        '{"tabsize":4,"pages":[],"pages":[]}',
        '{"tabsize":true,"pages":[]}',
        '{"tabsize":4,"pages":[{"number":1,"total":1,"rows":[{"kind":"fragment","text":""}]}]}',
    ):
        with pytest.raises(r.RecoveryError, match="invalid_json"):
            r.parse_transcription(text)


def test_two_files_and_late_failure(tmp_path: Path) -> None:
    one = hashlib.sha256(b"first\n").hexdigest()
    two = hashlib.sha256(b"\n").hexdigest()
    rows = (
        r.Header(1, 2, "a", 1),
        r.Fragment("1", "first"),
        r.Trailer(1, 2, "a", 1, 0, 6, "final newline", one, one),
        r.Header(2, 2, "b", 1),
        r.Fragment("1", ""),
        r.Trailer(2, 2, "b", 1, 0, 1, "final newline", two, two),
        r.PacketEnd(2, 2, 0, 7),
    )
    got = r.recover((r.Page(1, 1, rows),))
    assert [f.data for f in got] == [b"first\n", b"\n"]
    with pytest.raises(r.RecoveryError, match="after_packet_end"):
        r.recover((r.Page(1, 1, (*rows, r.Fragment("1", "extra"))),))
