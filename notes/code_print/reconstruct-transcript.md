# Reassemble a Code Print transcript

> Type: how-to
> Status: needs-review
> Updated: 2026-12-09
> Tags: printing, python, ocr, source-code

[Code Print guide](print-source-code.md) · [Structured example](example/wrapped-transcription.json)

Use this after a human or an OCR-assisted transcription has separated
the printed gutter, content, and receipts. It needs a Code Print
**scan-mode** packet (generated with `--ocr`) and Python 3.10 or later.
It does not run OCR, infer columns from flattened OCR text, or change
the printed format. The JSON just transcribes marks already on paper.

## From paper to verified text

1. Record the packet tab width and every printed page number and total.
   Keep pages in ascending order. Transcribe each page’s table entries in
   reading order. Skip the packet title, index, decorative instructions,
   and the unnumbered “(empty file)” placeholder.
2. Enter each file header as a `header` with file index, total files, name,
   and source line count. If the browser repeated a file header on a new
   page, copy the same header as that page’s first row. That’s how recovery
   checks that a cross-page continuation belongs to the right file.
3. For each source cell, enter a `fragment` with its exact gutter and its
   displayed text. Preserve leading spaces and use an empty string for a
   numbered blank row. Keep `42+ S2` in the gutter; do not manually add
   those two spaces to the fragment. Keep displayed Unicode escapes and
   expanded tabs as printed. Put the complete `trailer` and `packet_end`
   receipts in their original order, using JSON numbers without commas.
4. Check the packet before creating output:

~~~shell
python3 -m notes.code_print.reconstruct notes/code_print/example/wrapped-transcription.json --verify-only
python3 -m notes.code_print.reconstruct notes/code_print/example/wrapped-transcription.json --out recovered
python3 -m notes.code_print.code_print --check-transcript recovered/0001.txt
~~~

The example reassembles 16 a’s, two spaces and 10 b’s. Its transcript
hash is `1f57c40c1e52b8123b591d7cb91125d44407027570c3cd95b111c0256532f8fe`.
This synthetic example also matches the original-byte receipt; that
does not happen in general. Use the tab width from the packet when
calling the standalone checker if it differs from the default.

The CLI checks all files and totals before writing anything. It requires
a new output folder and uses numbered `.txt` filenames. The printed
names are reported, not used as paths. To use the typed API, pass
`Page` objects to `recover(pages, tabsize=4)`; or use
`parse_transcription(text)` on the example JSON first. A failed recovery
raises `RecoveryError` with a short code and context; the CLI exits 2.

## What a pass means

Numbered starts must be consecutive. A continuation must belong to
the current line. Repeated continuation gutters are normal: the existing
format does not number individual pieces of a wrapped line. Missing or
extra pieces show up in the trailer count; a same-count swap that changes
recovered text shows up in the checksum. A permutation of identical
pieces is indistinguishable and does not change recovered text. A
checksum failure does not tell you which character to fix; compare the
reported file against the scan, then rerun. The utility never searches
for likely fixes.

Output represents **normalized displayed source**, usually UTF-8 with
LF as the separator. Trailing ASCII spaces are removed; a final blank
logical line without a final newline uses one placeholder space so
the existing verifier still counts the line. Tabs, control-character
escapes, encodings, and original line endings are not reverse-engineered.
The separate byte-match status means this one candidate has both the
printed byte count and SHA-256. A match on the normalized receipt alone
does not establish byte identity or unchanged behavior.

~~~shell
python3 -m pytest -q tests/code_print
~~~

Tests use synthetic rows and the writer’s rendered cells. These are
protocol checks, not physical print-and-scan accuracy measurements.
