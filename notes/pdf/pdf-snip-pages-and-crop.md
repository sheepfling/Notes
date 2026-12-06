# Cropping a PDF without making the file enormous

> Type: how-to
> Status: current
> Updated: 2026-12-05
> Tags: pdf, python, document-tools

I wanted to drop a few pages from a PDF and trim the same header and footer from
the rest. The first version did exactly that, but it rendered every retained
page to an image. On a 24-page text fixture, trimming the margins turned a
219 kB file into 7.79 MB. Worse, I couldn't select the text anymore.

The missing distinction was simple: **should the margins disappear from view,
or disappear from the file?** Those are different operations, and they deserve
different names.

## A small tool with three choices

[PDF Snip](pdf_snip.py) treats page selection, the keep rectangle, and the
export mode as separate decisions.

1. **Remove whole pages.** With no crop, the retained pages still have searchable
   text and vector graphics.
2. **Hide the margins with `--compact`.** This changes the PDF's CropBox,
   essentially its viewing window. It doesn't turn text into pixels.
   **Anything outside that window is recoverable. Don't use this mode to
   remove confidential material.**
3. **Discard the margins with `--discard`.** This builds a new image-only PDF
   from the visible area inside the box. It doesn't embed the original source
   pages. Searchable text, interactive links, and forms don't survive this
   export. Discard is the default whenever you crop without `--compact`.

The script always writes a new file and refuses to overwrite an existing
destination. It's a crop tool, not a general redaction or sanitization tool.
Review the result, especially if important content touches the cut line.

## Get the box right before exporting

From the repository root, use a virtual environment with Python 3.14 (the
tested version) and install the [pinned dependency](requirements.txt):

```shell
python -m pip install -r notes/pdf/requirements.txt
python -m notes.pdf.pdf_snip input.pdf --preview 2
```

This opens original page 2. Drag around what you want to **keep**. The window
shows the left, top, right, and bottom margins as you drag. Click **Preview kept
area** to see the result without committing to an export. When you close the
picker, the terminal prints reusable box flags in PDF points, regardless of the
picker display units. This preserves the selected boundaries when you paste the
flags back into the CLI. Tkinter is needed for the picker, but not for numeric
crops.

You can preview specific numbers too:

```shell
python -m notes.pdf.pdf_snip input.pdf --preview 2 --units in --trim 0 0.75 0 0.5
```

That's three-quarters of an inch off the top and half an inch off the bottom.
The order is **left, top, right, bottom**. The picker displays inches by default.
Numeric flags default to PDF points, where 72 points equal one inch; set
`--units in` or `--units mm` to avoid converting by hand.

A numeric `--box X0 Y0 X1 Y1` starts at the displayed top-left, even on rotated
pages. One box must fit every retained page. On a mixed-size document, the same
edge margins often work better than the same box coordinates.

## Export the version you actually need

```shell
# Drop whole pages, leaving retained page content intact.
python -m notes.pdf.pdf_snip input.pdf selected.pdf --drop 1,4-6

# Draw once on original page 2, then make a fast, searchable review copy.
python -m notes.pdf.pdf_snip input.pdf review.pdf --drop 1,4-6 --pick-page 2 --compact

# Discard the margins and save a smaller grayscale PDF.
python -m notes.pdf.pdf_snip input.pdf gray.pdf --units in --trim 0 0.75 0 0.5 --light

# Discard the margins and use packed black-and-white pixels for clean text.
python -m notes.pdf.pdf_snip input.pdf mono.pdf --units in --trim 0 0.75 0 0.5 --color mono --dpi 150
```

All page numbers are one-based and refer to the original PDF. Ranges include
both endpoints. Use `--keep 2-5,9` instead of `--drop` when it's easier to name
the pages you want. Either way, the output keeps their original order.

Start with `--light` (150 DPI grayscale) for an ordinary document that must
lose its margins. Try one-bit `--color mono` for clean print and line art.
Its threshold can erase faint marks and shading, so inspect a representative
page first. Raising `--threshold` from its default of 180 keeps more faint
marks but can also darken a noisy background. Keep RGB if color carries
information. On photo-heavy pages, `--jpeg-quality 85` is another option
for RGB or grayscale; it's lossy. Higher DPI can help small print.

You can also run `--light` on an already-cropped PDF without a box: it
re-encodes the full visible area. If the original is available, use that
instead of resampling an already-rasterized copy.

## What the size test showed

| Export mode         | Output size | Median time |
| ------------------- | ----------: | ----------: |
| Compact crop        |      219 kB |     0.181 s |
| 200 DPI RGB discard |     7.79 MB |     1.618 s |
| 150 DPI RGB discard |     6.09 MB |     1.038 s |
| 150 DPI grayscale   |     3.37 MB |     0.539 s |
| 150 DPI mono        |       97 kB |     0.380 s |

The input was a synthetic 24-page, 219 kB letter-size PDF with black text.
All modes used the same crop. Times are medians of three runs on Windows with
Python 3.14.6 and PyMuPDF 1.28.2, including CLI startup. This is a
text-fixture comparison, not a prediction for a scanned or photo-heavy PDF.

The difference is in what gets written. Compact stores a different page
boundary. RGB stores three channels per pixel, grayscale needs one, and mono
packs eight black-or-white pixels into a byte before compression. Reducing
DPI also reduces pixels in both dimensions. The PDF gets smaller by changing
what it stores, not by finding a magic compression level.

## Run the checks and reproduce the benchmark

```shell
python -m pip install -r notes/pdf/requirements.txt pytest
python -m pytest -q tests/pdf
python -m notes.pdf.benchmark_pdf_snip --pages 24 --repeats 3
```

The tests use synthetic PDFs. They check page order, overwrite protection,
searchable text in a compact crop, recoverable compact margins, pixel-level
crop alignment across rotations, and exact one-bit image samples. The
[benchmark script](benchmark_pdf_snip.py) creates its fixture and outputs in a
temporary directory. See the [PyMuPDF rendering API](https://pymupdf.readthedocs.io/en/latest/page.html#Page.get_pixmap)
for the clip, resolution, and color-space options used here.
