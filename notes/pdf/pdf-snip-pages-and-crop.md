# Remove PDF pages and crop headers or footers with PDF Snip

> Type: how-to
> Status: current
> Updated: 2026-12-05
> Tags: pdf, python, document-tools

PDF Snip drops or keeps whole pages and applies the same crop to every retained page. It writes a new PDF and refuses to overwrite an existing file.

## Setup

Run these commands from the directory containing `pdf_snip.py`. Python 3.14 and PyMuPDF 1.28.2 were tested. The visual picker and preview require Tkinter.

```shell
python -m pip install PyMuPDF==1.28.2
python pdf_snip.py --help
```

## Find the right crop without rewriting the PDF

```shell
python pdf_snip.py input.pdf --preview 2
python pdf_snip.py input.pdf --preview 2 --units in --trim 0 0.75 0 0.5
```

Drag around what to **keep** and use **Preview kept area** to see the cropped result. The picker shows the page dimensions and four margins as you drag. When you close it, copy the printed box flags to reuse the selection. Preview mode does not write a PDF.

`--trim LEFT TOP RIGHT BOTTOM` measures inward from each edge. The example above trims ¾ inch off the top and ½ inch off the bottom. `--box X0 Y0 X1 Y1` takes coordinates from the displayed upper-left, even on rotated pages. Numeric input defaults to points; specify `--units in` or `--units mm` explicitly. One inch is 72 points. For mixed sizes, prefer margins to a fixed box.

## Export

```shell
# Drop original pages 1 and 4–6 without cropping.
python pdf_snip.py input.pdf selected.pdf --drop 1,4-6

# Draw a box on original page 2 and export a fast visual crop.
python pdf_snip.py input.pdf cropped.pdf --drop 1,4-6 --pick-page 2 --compact

# Actually discard the top/bottom outside the retained area.
python pdf_snip.py input.pdf cropped.pdf --units in --trim 0 0.75 0 0.5 --discard --dpi 150
```

Use `--keep 2-5,9` instead of `--drop` to select only those pages. Page numbers are one-based, inclusive, and refer to the original PDF. Output stays in original page order.

| Mode | What you get |
| --- | --- |
| Page selection only | Retained text stays searchable and vectors stay sharp. |
| `--compact` | Fast visual crop, searchable text, and no conversion to page images. **The hidden margins remain in the PDF and can be recovered. Not for confidential removal.** |
| `--discard` (crop default) | Only the rasterized kept area is embedded in a new PDF. Text is not selectable or searchable. The default is 200 DPI; try 150 for a smaller result, or `--jpeg-quality 85` for lossy compression on scans. |

Check the output, especially where content touches the cut line or page sizes differ. This is a crop tool, not a general-purpose PDF sanitizer or redaction workflow.

## Shrink a discard-mode PDF

```shell
python pdf_snip.py input.pdf out.pdf --units in --trim 0 0.75 0 0.5 --light
python pdf_snip.py input.pdf out.pdf --units in --trim 0 0.75 0 0.5 --color mono --dpi 150
```

`--light` chooses 150 DPI grayscale. It keeps shades but drops color. `--color mono` writes a one-bit black-and-white image, best for clean text and line art. Check fine print and faint marks. Use grayscale for shaded figures; keep RGB when color carries information. Both profiles force discard mode, even without crop dimensions, in which case they re-encode the full visible page. Neither can be combined with `--compact`.

On the 24-page synthetic text fixture, RGB at 200 DPI produced 7.79 MB, grayscale `--light` 3.37 MB, and 150 DPI mono 97 kB. Thirteen tests passed, including exact one-bit pixel comparisons.

## Verification

Ten synthetic-PDF tests and automated Tk preview/picker checks passed on Windows. The tests cover rotated pages, offset crop boxes, scaled PDF units, actual off-box margin removal in discard mode, retained text in compact mode, and overwrite protection.

For a 24-page synthetic text PDF, compact mode took 0.17 s and produced 219 kB. The original image-only mode took 1.63 s and produced 7.78 MB on the same input. File size and timing will vary with the document.

See the [PyMuPDF page rendering API](https://pymupdf.readthedocs.io/en/latest/page.html#Page.get_pixmap) for the clip and resolution parameters.
