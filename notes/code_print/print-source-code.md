# Print source code you can read back

> Type: how-to
> Status: current
> Updated: 2026-12-07
> Tags: printing, python, ocr, source-code

Printing from the editor can clip a long line or leave a stack of pages with no
obvious file boundaries. [Code Print](code_print.py) makes a separate, searchable
HTML packet without changing the source. It starts with a file index, repeats
filenames across page breaks, and labels a wrapped piece of line 42 as `42+`.
That plus sign is in the gutter, not in the code.

## Make the packet

Run from the repository root with Python 3.10 or newer. No third-party packages
are needed to generate the HTML.

```shell
python -m notes.code_print.code_print src include --landscape -o review.html
```

Replace `src include` with the files or directories you want. Directory scans
select common source extensions and skip common build and dependency directories;
use explicit paths to control the selection. Open the HTML in Edge and use
**Print** or **Save as PDF**. Match the requested paper size and orientation.
Check the preview; choose a new output filename to regenerate.

If the packet will go through a printer and scanner, start with this:

```shell
python -m notes.code_print.code_print notes/code_print/example --ocr --landscape -o scan.html
```

`--ocr` uses 11-point monospaced code, shorter wrap targets, and a transcript
checksum. It does not add barcodes or change how the code reads. Try scanning
a single sheet at 300 dpi in grayscale before scanning the whole stack; keep the
full gutter and page footer in frame. Save the unmodified scan before applying
OCR. Where you still have the original generated PDF, extract its text layer
before attempting OCR.

## Read and check the scan

For a structured gutter-and-text transcription, use the
[reconstruction walkthrough](reconstruct-transcript.md) to rejoin and
verify the complete packet before writing recovered files. The original
manual recovery steps are below.

1. Sort by **Page X / Y**. For each file, check that all numbered lines are
   present and that its **END FILE** matches the index. Check **END PACKET**
   against the totals. These are completeness checks, not proof of correct OCR.
2. Keep the gutter available as a guide, but discard it from the transcription.
   Join each `42+` fragment back to its source line without a newline.
   If the gutter says `42+ S2`, insert two spaces before that fragment;
   without an `S` count, do not insert a separator. Restore indentation and blank lines. Compare uncertain characters
   against the scan, especially `0/O`, `1/l/I`, quotes, and operators like
   `=` versus `==`. A mismatched hash does not identify the bad line.
3. Save each reconstructed file as UTF-8. Recalculate its transcript receipt
   using the same tab width shown on the packet (four by default):

```shell
python -m notes.code_print.code_print --check-transcript recovered-sample.txt
```

The **transcript SHA-256** checks the displayed code, before visual wrapping:
tabs expand to spaces, trailing ASCII spaces are ignored, and line delimiters
are canonicalized. Leading whitespace and blank logical lines still count. A
match does not establish the original encoding, byte-for-byte whitespace, or
newline style. It also does not prove that the recovered code runs the same:
a tab can be required by a Make recipe, and a trailing space can be part of
a Python triple-quoted string. Unicode control characters show as bracketed
code points.

The separate **original-bytes SHA-256** is for checking an original file, not
OCR output. On PowerShell, use `Get-FileHash -Algorithm SHA256 -LiteralPath 'file.py'`.
When exact archival recovery matters, keep the original source files or a ZIP
alongside the human-readable print packet.

## Reproduce the checks

```shell
python -m pip install pytest
python -m pytest tests/code_print
```

The [synthetic input](example/sample.py) contains long lines, indentation, and
easily confused glyphs. Tests check wrapping, missing final newlines, raw-byte
hashes, and transcript checksums that accept print normalization but reject
changed indentation or operators. The test packet was rendered to PDF in Edge
on Windows. This verifies PDF output, not OCR accuracy after a physical
print/scan cycle; fonts, print quality, and OCR engine settings can change that.
