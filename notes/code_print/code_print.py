#!/usr/bin/env python3
"""Build an offline, printable HTML packet from source files (Python 3.10+)."""

from __future__ import annotations

import argparse
import os
import unicodedata
from dataclasses import dataclass
from hashlib import sha256
from html import escape
from pathlib import Path

EXTENSIONS = {
    ".c",
    ".cc",
    ".cpp",
    ".cxx",
    ".h",
    ".hh",
    ".hpp",
    ".hxx",
    ".py",
    ".pyi",
    ".rs",
    ".go",
    ".java",
    ".cs",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".gd",
    ".lua",
    ".sh",
    ".ps1",
    ".cmake",
    ".toml",
    ".ini",
    ".yaml",
    ".yml",
    ".json",
    ".md",
    ".sql",
    ".proto",
}
NAMES = {"CMakeLists.txt", "Makefile", "Dockerfile"}
SKIP = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "build",
    "dist",
    "out",
    "cmake-build-debug",
    "cmake-build-release",
    "target",
}


@dataclass(frozen=True)
class Source:
    name: str
    lines: list[str]
    eof_newline: bool
    byte_count: int
    digest: str


def collect(inputs: list[Path], root: Path, output: Path) -> list[Path]:
    picked: dict[Path, None] = {}
    for path in inputs:
        path = (root / path).resolve(strict=True)
        if path.is_file():
            if path == output:
                raise ValueError("output also named as an input")
            picked[path] = None
        elif path.is_dir():
            for directory, dirs, names in os.walk(path, onerror=_raise):
                dirs[:] = sorted(
                    d
                    for d in dirs
                    if not d.startswith(".") and d.casefold() not in SKIP
                )
                for name in sorted(names):
                    if name.startswith(".") or (
                        Path(name).suffix.lower() not in EXTENSIONS
                        and name not in NAMES
                    ):
                        continue
                    child = Path(directory) / name
                    if (
                        not child.is_symlink()
                        and child.is_file()
                        and child.resolve() != output
                    ):
                        picked[child.resolve()] = None
        else:
            raise ValueError(f"not a regular file or directory: {path}")
    if not picked:
        raise ValueError("no matching source files")
    return list(picked)


def _raise(error: OSError) -> None:
    raise error


def read_source(path: Path, root: Path, encoding: str) -> Source:
    try:
        name = path.relative_to(root).as_posix()
    except ValueError:
        name = path.as_posix()
    raw = path.read_bytes()
    text = raw.decode(encoding).replace("\r\n", "\n").replace("\r", "\n")
    if "\0" in text:
        raise ValueError(f"NUL byte in {name}; check encoding or exclude binary input")
    lines = text.split("\n") if text else []
    if text.endswith("\n"):
        lines.pop()
    return Source(name, lines, text.endswith("\n"), len(raw), sha256(raw).hexdigest())


def cells(ch: str) -> int:
    if unicodedata.category(ch) in {"Mn", "Me"}:
        return 0
    return 2 if unicodedata.east_asian_width(ch) in {"W", "F"} else 1


def display(line: str, tabsize: int, marks: bool) -> str:
    pieces: list[str] = []
    column = 0
    for ch in line:
        if ch == "\t":
            n = tabsize - column % tabsize
            piece = ("→" + "·" * (n - 1)) if marks else " " * n
        elif ch == " " and marks:
            piece = "·"
        elif unicodedata.category(ch) in {"Cc", "Cf", "Zl", "Zp"}:
            piece = f"[U+{ord(ch):04X}]"
        else:
            piece = ch
        pieces.append(piece)
        column += sum(map(cells, piece))
    return "".join(pieces)


def transcript_digest(lines: list[str], tabsize: int) -> str:
    # Include a separator for every logical line, including empty lines.
    digest = sha256()
    for line in lines:
        digest.update(display(line, tabsize, False).rstrip(" ").encode("utf-8"))
        digest.update(b"\n")
    return digest.hexdigest()


def wrap(line: str, limit: int) -> list[str]:
    parts: list[str] = []
    start = 0
    while start < len(line):
        width = 0
        end = start
        while end < len(line) and width + cells(line[end]) <= limit:
            width += cells(line[end])
            end += 1
        if end < len(line):
            # Prefer a nearby whitespace boundary without discarding it.
            near = start + (end - start) * 2 // 3
            cut = max(line.rfind(" ", near, end), line.rfind("·", near, end))
            if cut >= 0 and cells(line[cut + 1]) != 0:
                end = cut + 1
        parts.append(line[start:end])
        start = end
    return parts or [""]


def render(
    sources: list[Source],
    title: str,
    paper: str,
    landscape: bool,
    columns: int,
    tabsize: int,
    marks: bool,
    new_page: bool,
    ocr: bool = False,
) -> str:
    orientation = "landscape" if landscape else "portrait"
    gutter = max(5, *(len(str(len(s.lines))) + 1 for s in sources))
    t = escape(title)
    inventory = []
    listings = []
    total_continuations = 0
    for i, source in enumerate(sources, 1):
        name = escape(source.name)
        count = len(source.lines)
        longest = max(
            (sum(map(cells, display(line, tabsize, False))) for line in source.lines),
            default=0,
        )
        eof = "; no final newline" if count and not source.eof_newline else ""
        stats = f"{count:,} source lines · longest {longest:,} columns{eof}"
        inventory.append(
            f'<li><a href="#file-{i}">{name}</a> <small>({stats})</small></li>'
        )
        rows = []
        for number, line in enumerate(source.lines, 1):
            fragments = wrap(display(line, tabsize, marks), columns)
            pending_spaces = 0
            for part, fragment in enumerate(fragments):
                marker = f"{number}+" if part else str(number)
                if ocr and pending_spaces:
                    marker += f" S{pending_spaces}"
                if ocr and part < len(fragments) - 1:
                    visible = fragment.rstrip(" ")
                    pending_spaces = len(fragment) - len(visible)
                    fragment = visible
                rows.append(
                    f'<tr><td class="number">{marker}</td>'
                    f'<td class="code" dir="ltr">{escape(fragment) or "&#8203;"}</td></tr>'
                )
        continuations = len(rows) - count
        total_continuations += continuations
        ending = (
            "final newline"
            if source.eof_newline
            else ("no final newline" if count else "empty")
        )
        rows = rows or ['<tr><td></td><td class="code">(empty file)</td></tr>']
        transcript = (
            f"<br>Transcript SHA-256: <code>{transcript_digest(source.lines, tabsize)}</code>"
            if ocr
            else ""
        )
        rows.append(
            f'<tr><td colspan="2" class="trailer"><strong>END FILE {i}/{len(sources)} · {name}</strong>'
            f"<br>{count:,} source lines · {continuations:,} wrap continuations · "
            f"{source.byte_count:,} original bytes · {ending}"
            f"<br>SHA-256 (original bytes): <code>{source.digest}</code>{transcript}</td></tr>"
        )
        style = ' class="fresh"' if new_page and i > 1 else ""
        listings.append(
            f'<section{style} id="file-{i}"><table><colgroup><col class="gutter"><col></colgroup>'
            f'<thead><tr><th colspan="2"><span>{i}/{len(sources)} · {name}</span><small>{stats}</small></th></tr></thead>'
            f"<tbody>{''.join(rows)}</tbody></table></section>"
        )
    css = """
body { font: 10pt system-ui, sans-serif; color: #111; margin: 0; }
h1 { font-size: 18pt; margin: 0 0 4pt; overflow-wrap: anywhere; }
p { margin: 4pt 0; }
ol { margin: 8pt 0 15pt; padding-left: 20pt; overflow-wrap: anywhere; }
li { break-inside: avoid; }
small { color: #333; }
a { color: inherit; }
table { table-layout: fixed; border-collapse: collapse; width: 100%; }
thead { display: table-header-group; }
th { text-align: left; border-top: 1pt solid #222; border-bottom: .5pt solid #777; padding: 4pt 2pt; overflow-wrap: anywhere; }
th small { display: block; font-weight: normal; }
tr { break-inside: avoid; }
td { vertical-align: top; padding: 0; }
.number, .code { font: 8.5pt/1.24 Consolas, "Liberation Mono", "Courier New", monospace; font-variant-ligatures: none; }
.number { text-align: right; padding-right: 6pt; color: #444; white-space: nowrap; }
.code { white-space: break-spaces; overflow-wrap: anywhere; unicode-bidi: isolate; }
.trailer, .packet-end { border-top: .6pt solid #777; padding: 4pt 2pt; overflow-wrap: anywhere; }
.packet-end { break-inside: avoid; }
section { margin-bottom: 10pt; }
@media screen { body { margin: 16px auto; padding: 0 16px; max-width: 1100px; } }
@media print { .fresh { break-before: page; } }
"""
    if ocr:
        css += """
.number, .code { font-size: 11pt; }
.number { color: #111; }
.trailer code { font-size: 9pt; }
"""
        gutter = (gutter + 5) * 1.3
    scan_note = (
        "<p>Scan layout. Transcript hashes check rejoined lines with tabs expanded "
        "and trailing ASCII spaces ignored. Keep leading spaces and blank lines. "
        "S2 after a continuation means insert two spaces before that fragment.</p>"
        if ocr
        else ""
    )
    ws = "Space = ·, tab = → followed by dots." if marks else "Tabs render as spaces."
    return (
        f'<!doctype html>\n<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        f"<title>{t}</title><style>@page {{ size: {paper} {orientation}; margin: .5in; "
        '@bottom-right { content: "Page " counter(page) " / " counter(pages); '
        "font: 8pt system-ui, sans-serif; color: #444; } }"
        f".gutter {{ width: {gutter * 5.2 + 8}pt; }}{css}</style><body>"
        f"<h1>{t}</h1><p>{len(sources):,} files · {sum(len(s.lines) for s in sources):,} source lines</p>"
        f"<p>A line number followed by + continues the same source line. Tab stops: {tabsize}. {ws}</p>"
        f"{scan_note}<ol>{''.join(inventory)}</ol>{''.join(listings)}"
        f'<footer class="packet-end"><strong>END PACKET</strong><br>{len(sources):,} files · '
        f"{sum(len(s.lines) for s in sources):,} source lines · {total_continuations:,} wrap continuations · "
        f"{sum(s.byte_count for s in sources):,} original bytes"
        "<br>Match each file trailer to the opening index. Compare SHA-256 with the original file, "
        "not text copied from this printout.</footer></body></html>\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "paths", nargs="+", type=Path, help="explicit files or directories to scan"
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("code-print.html"),
        help="new HTML file",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="base for input paths and displayed relative names",
    )
    parser.add_argument("--title", default="Source code packet")
    parser.add_argument("--paper", choices=["letter", "a4"], default="letter")
    parser.add_argument("--landscape", action="store_true")
    parser.add_argument(
        "--ocr",
        action="store_true",
        help="larger text, shorter rows, and a transcript checksum",
    )
    parser.add_argument(
        "--check-transcript",
        action="store_true",
        help="print the normalized checksum and line count of one reassembled text file",
    )
    parser.add_argument(
        "--columns",
        type=int,
        help="wrap target; defaults to 88 portrait or 120 landscape",
    )
    parser.add_argument("--tabsize", type=int, default=4)
    parser.add_argument("--show-whitespace", action="store_true")
    parser.add_argument("--new-page-per-file", action="store_true")
    parser.add_argument(
        "--encoding",
        default="utf-8-sig",
        help="input encoding; decoding errors are not ignored",
    )
    args = parser.parse_args()
    default_width = (
        (92 if args.landscape else 66) if args.ocr else (120 if args.landscape else 88)
    )
    width = args.columns if args.columns is not None else default_width
    if not 20 <= width <= 160 or not 1 <= args.tabsize <= 16:
        parser.error("use 20–160 columns and 1–16 spaces per tab stop")
    if args.ocr and args.show_whitespace:
        parser.error("--ocr and --show-whitespace are separate modes")
    try:
        if args.check_transcript:
            if len(args.paths) != 1:
                parser.error("--check-transcript needs one reassembled text file")
            root = args.root.resolve(strict=True)
            source = read_source(root / args.paths[0], root, args.encoding)
            print(f"{len(source.lines):,} source lines")
            print(
                f"Transcript SHA-256: {transcript_digest(source.lines, args.tabsize)}"
            )
            return
        root, output = args.root.resolve(strict=True), args.output.resolve()
        if output.suffix.lower() not in {".html", ".htm"}:
            raise ValueError("output must end in .html or .htm")
        paths = collect(args.paths, root, output)
        sources = [read_source(path, root, args.encoding) for path in paths]
        packet = render(
            sources,
            args.title,
            args.paper,
            args.landscape,
            width,
            args.tabsize,
            args.show_whitespace,
            args.new_page_per_file,
            args.ocr,
        )
        with output.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(packet)
    except (OSError, ValueError, LookupError) as error:
        parser.exit(2, f"code-print: {error}\n")
    print(
        f"{output} — {len(sources)} files, {sum(len(s.lines) for s in sources)} source lines"
    )


if __name__ == "__main__":
    main()
