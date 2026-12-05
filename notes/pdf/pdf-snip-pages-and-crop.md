# Remove PDF pages and crop headers or footers with PDF Snip

> Type: how-to
> Status: current
> Updated: 2026-12-05
> Tags: pdf, python, document-tools

Use `pdf_snip.py` to remove whole pages, crop the retained pages, or do both in one pass. It writes a separate PDF and refuses to overwrite an existing output. The original stays unchanged.

## Setup

Run these commands from the folder containing the PDF Snip script. Python 3.14 and PyMuPDF 1.28.2 were tested. Tkinter is needed only for the visual picker.

```shell
python -m pip install PyMuPDF==1.28.2
python pdf_snip.py --help
```

## Choose pages and a crop

```shell
# Remove original pages 1 and 4–6; keep searchable text.
python pdf_snip.py input.pdf selected.pdf --drop 1,4-6

# Keep only original pages 2–5 and 9.
python pdf_snip.py input.pdf selected.pdf --keep 2-5,9

# Remove pages and draw the keep box on original page 2.
python pdf_snip.py input.pdf cropped.pdf --drop 1,4-6 --pick-page 2

# Remove 54 points from the top and 36 from the bottom of each page.
python pdf_snip.py input.pdf cropped.pdf --trim 0 54 0 36

# Keep an explicit rectangle, at 300 DPI.
python pdf_snip.py input.pdf cropped.pdf --box 36 54 576 738 --dpi 300
```

Page numbers are one-based and always refer to the input PDF. Ranges are inclusive, and retained pages stay in their original order. `--keep` and `--drop` are alternatives. Omit both to retain all pages.

The box encloses the area to **keep**, not what to delete. For `--box`, coordinates are `X0 Y0 X1 Y1` from the displayed upper-left, even on rotated pages. A single box must fit every retained page. `--trim LEFT TOP RIGHT BOTTOM` measures in from each page edge, which is useful for mixed page sizes. All measurements are in points (72 points per inch).

## What the output preserves

- **Page selection only:** retained text stays searchable and vector content stays sharp.
- **With cropping:** PDF Snip renders only the chosen area into a fresh, image-only PDF. It does not just set a PDF crop box and leave the original content behind. Selectable text, interactive links, and forms are not retained. The default is 200 DPI; try 300 for small print.

Check the output before sharing it. In particular, inspect pages with different sizes or content close to the cut line. This is a crop tool, not a general-purpose PDF sanitizer or redaction workflow. If the cut is wrong, rerun from the original using a fresh output name.

## Verification

On Windows, seven tests passed using synthetic PDFs, including checks of rotated pages, retained page order, searchable text in page-only mode, removal of colored margins from the embedded output images, and overwrite protection. A separate automated Tk drag exercised the visual picker.

See the [PyMuPDF page rendering API](https://pymupdf.readthedocs.io/en/latest/page.html#Page.get_pixmap) for the clipping and resolution options used by the tool.
