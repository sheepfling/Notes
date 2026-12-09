from __future__ import annotations

import hashlib
from pathlib import Path
from subprocess import run
from sys import executable

import pytest

from notes.code_print import code_print


@pytest.mark.parametrize(
    "value", ["X" * 100_000, "abc def " * 50, "漢字" * 100, "e\u0301" * 100, ""]
)
def test_wrap_does_not_discard_characters(value: str) -> None:
    fragments = code_print.wrap(value, 20)
    assert "".join(fragments) == value
    assert all(sum(map(code_print.cells, part)) <= 20 for part in fragments)


def test_count_and_hash_original_bytes(tmp_path: Path) -> None:
    path = tmp_path / "fixture.py"
    raw = b"\xef\xbb\xbfline\r\n\r\nlast"
    path.write_bytes(raw)
    source = code_print.read_source(path, tmp_path, "utf-8-sig")
    assert source.lines == ["line", "", "last"]
    assert not source.eof_newline
    assert source.byte_count == len(raw)
    assert source.digest == hashlib.sha256(raw).hexdigest()


def test_transcript_changes_are_detected() -> None:
    digest = code_print.transcript_digest
    assert digest(["\tvalue  ", "", "return a == b"], 4) == digest(
        ["    value", "", "return a == b"], 4
    )
    assert digest(["    value"], 4) != digest(["   value"], 4)
    assert digest(["x == y"], 4) != digest(["x = y"], 4)
    assert digest([], 4) != digest([""], 4)


def test_print_cli_and_transcript_round_trip(tmp_path: Path) -> None:
    source = tmp_path / "with spaces.py"
    long_line = "<script>" + "x" * 180 + "</script>"
    original = f"\tstart  \r\n\r\n{long_line}".encode()
    source.write_bytes(original)
    (tmp_path / "build").mkdir()
    (tmp_path / "build" / "skip.py").write_text("skip", encoding="utf-8")
    out = tmp_path / "packet.html"
    cli = [executable, "-m", "notes.code_print.code_print"]
    command = cli + [
        str(source),
        str(tmp_path),
        "--root",
        str(tmp_path),
        "--ocr",
        "-o",
        str(out),
    ]
    result = run(command, check=False, capture_output=True)
    assert result.returncode == 0, result.stderr
    html = out.read_text(encoding="utf-8")
    assert "skip.py" not in html
    assert "END FILE 1/1" in html and "END PACKET" in html
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert ">3+<" in html and "font-size: 11pt" in html
    assert hashlib.sha256(original).hexdigest() in html
    assert run(command, check=False, capture_output=True).returncode == 2
    assert source.read_bytes() == original
    assert out.read_text(encoding="utf-8") == html

    transcript = tmp_path / "transcript.txt"
    transcript.write_text(f"    start\n\n{long_line}\n", encoding="utf-8")
    observed = run(
        cli + ["--check-transcript", str(transcript)],
        check=True,
        capture_output=True,
        text=True,
    )
    assert observed.stdout.splitlines()[0] == "3 source lines"
    checksum = observed.stdout.splitlines()[1].removeprefix("Transcript SHA-256: ")
    assert checksum in html


def test_ocr_gutter_records_spaces_at_wrap_boundary() -> None:
    line = "a" * 16 + "  " + "b" * 10
    source = code_print.Source("sample.txt", [line], False, len(line), "a" * 64)
    html = code_print.render(
        [source], "Scan", "letter", False, 20, 4, False, False, True
    )
    assert ">1+ S2<" in html
    assert "a" * 16 + "</td>" in html
