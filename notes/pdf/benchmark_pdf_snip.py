"""Benchmark PDF Snip with a synthetic document, never with private PDFs."""

from __future__ import annotations

import argparse
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

import pymupdf


def write_fixture(path: Path, pages: int) -> None:
    with pymupdf.open() as doc:
        for index in range(pages):
            page = doc.new_page(width=612, height=792)
            page.insert_text((40, 30), "Sample header")
            page.insert_text((40, 770), "Sample footer")
            for row in range(38):
                page.insert_text(
                    (40, 105 + row * 15),
                    f"Page {index + 1:02} line {row + 1:02}: PDF crop benchmark, searchable source",
                    fontsize=10,
                )
        doc.save(path, deflate=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", type=int, default=24)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.pages < 1 or args.repeats < 1:
        parser.error("page count and repeats must be positive")
    cases = (
        ("compact", ["--compact"]),
        ("RGB / 200 DPI", ["--discard"]),
        ("RGB / 150 DPI", ["--discard", "--dpi", "150"]),
        ("grayscale / 150 DPI", ["--light"]),
        ("mono / 150 DPI", ["--color", "mono", "--dpi", "150"]),
    )
    with TemporaryDirectory(prefix="pdf-snip-benchmark-") as folder:
        root = Path(folder)
        source = root / "input.pdf"
        write_fixture(source, args.pages)
        print(f"Input: {args.pages} pages, {source.stat().st_size:,} bytes.")
        print(f"{'Mode':25} {'Bytes':>11} {'Median seconds':>16}")
        for index, (label, flags) in enumerate(cases):
            samples: list[float] = []
            sizes: list[int] = []
            for repeat in range(args.repeats):
                output = root / f"{index}-{repeat}.pdf"
                start = perf_counter()
                subprocess.run(
                    [sys.executable, "-m", "notes.pdf.pdf_snip", str(source),
                     str(output), "--trim", "0", "54", "0", "36", *flags],
                    check=True,
                    stdout=subprocess.DEVNULL,
                )
                samples.append(perf_counter() - start)
                sizes.append(output.stat().st_size)
                with pymupdf.open(output) as result:
                    if len(result) != args.pages or result[0].rect.height != 702:
                        raise RuntimeError(f"Unexpected output geometry in {label}.")
            print(f"{label:25} {median(sizes):>11,.0f} {median(samples):>16.3f}")


if __name__ == "__main__":
    main()
