"""Select PDF pages and optionally discard everything outside a visible box."""
from __future__ import annotations

import argparse
import math
import os
import re
import sys
import tempfile
from pathlib import Path

import pymupdf

POINTS_PER_UNIT = {"pt": 1.0, "in": 72.0, "mm": 72.0 / 25.4}


def page_numbers(spec: str, count: int) -> set[int]:
    """Parse inclusive, one-based ranges; return zero-based page indices."""
    result: set[int] = set()
    for item in spec.split(","):
        match = re.fullmatch(r"\s*([0-9]+)(?:\s*-\s*([0-9]+))?\s*", item)
        if match is None:
            raise ValueError(f"Invalid page range: {item!r}. Use, e.g., 1,4-6.")
        first = int(match[1])
        last = int(match[2] or match[1])
        if not 1 <= first <= last <= count:
            raise ValueError(f"Page range {item!r} must be ascending and within 1-{count}.")
        result.update(range(first - 1, last))
    return result


def crop_rect(
    bounds: pymupdf.Rect,
    box: list[float] | None,
    trim: list[float] | None,
) -> pymupdf.Rect:
    if trim is not None:
        if any(not math.isfinite(v) or v < 0 for v in trim):
            raise ValueError("Trim margins must be finite and nonnegative.")
        left, top, right, bottom = trim
        rect = pymupdf.Rect(left, top, bounds.width - right, bounds.height - bottom)
    else:
        assert box is not None
        rect = pymupdf.Rect(box)
    if not (
        all(math.isfinite(v) for v in rect)
        and 0 <= rect.x0 < rect.x1 <= bounds.width
        and 0 <= rect.y0 < rect.y1 <= bounds.height
    ):
        raise ValueError(
            f"Crop must have positive area and fit the {bounds.width:g} x "
            f"{bounds.height:g} pt displayed page."
        )
    return rect


def drag_box(
    start: tuple[float, float],
    end: tuple[float, float],
    canvas_size: tuple[int, int],
    page_size: tuple[float, float],
) -> list[float]:
    def axis(a: float, b: float, pixels: int, points: float) -> tuple[float, float]:
        lo, hi = sorted((a, b))
        return (min(max(lo, 0.0), pixels) / pixels * points,
                min(max(hi, 0.0), pixels) / pixels * points)

    x0, x1 = axis(start[0], end[0], canvas_size[0], page_size[0])
    y0, y1 = axis(start[1], end[1], canvas_size[1], page_size[1])
    return [x0, y0, x1, y1]


def pick_box(
    page: pymupdf.Page, page_number: int, *, unit: str = "in",
    initial: pymupdf.Rect | None = None, preview_only: bool = False,
) -> list[float] | None:
    try:
        import tkinter as tk
    except ImportError as exc:
        raise ValueError("The box picker needs Tkinter; use --box or --trim instead.") from exc
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        raise ValueError("Cannot open the box picker; use --box or --trim instead.") from exc
    selected: list[float] | None = None
    try:
        root.title(f"PDF Snip � page {page_number}")
        scale = min(1000, root.winfo_screenwidth() * 0.8) / page.rect.width
        scale = min(scale, min(850, root.winfo_screenheight() * 0.72) / page.rect.height)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale))
        photo = tk.PhotoImage(data=pix.tobytes("png"))
        tk.Label(root, text="Drag a box around what to keep on every retained page.").pack()
        canvas = tk.Canvas(root, width=pix.width, height=pix.height, highlightthickness=0)
        canvas.pack()
        canvas.create_image(0, 0, image=photo, anchor="nw")
        overlay = canvas.create_rectangle(0, 0, 0, 0, outline="#00a5ff", width=2)
        unit_scale = POINTS_PER_UNIT[unit]
        dimensions = tk.StringVar()
        tk.Label(root, textvariable=dimensions).pack()
        start = (0.0, 0.0)
        pending = list(initial) if initial is not None else None

        def show_dimensions(box: list[float] | None) -> None:
            rect = [0.0, 0.0, page.rect.width, page.rect.height] if box is None else box
            x0, y0, x1, y1 = rect
            trim = (x0, y0, page.rect.width - x1, page.rect.height - y1)
            margin_text = " / ".join(f"{v / unit_scale:.3f}" for v in trim)
            dimensions.set(
                f"Page {page.rect.width / unit_scale:.3f} x {page.rect.height / unit_scale:.3f} {unit}"
                f"  |  Trim L / T / R / B: {margin_text} {unit}"
            )

        def show_preview() -> None:
            if pending is None:
                return
            area = pymupdf.Rect(pending)
            preview = tk.Toplevel(root)
            preview.title(f"Kept area � page {page_number}")
            cropped = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=area)
            picture = tk.PhotoImage(data=cropped.tobytes("png"))
            label = tk.Label(preview, image=picture)
            label.image = picture  # Keep alive for the lifetime of the window.
            label.pack()
            tk.Button(preview, text="Back to selection", command=preview.destroy).pack(pady=4)
            preview.bind("<Escape>", lambda _: preview.destroy())
            preview.transient(root)
            preview.grab_set()
        bar = tk.Frame(root)
        bar.pack(pady=8)

        def begin(event: tk.Event) -> None:
            nonlocal start, pending
            start = (event.x, event.y)
            pending = None
            if not preview_only:
                apply.configure(state="disabled")
            preview_button.configure(state="disabled")
            move(event)

        def move(event: tk.Event) -> None:
            canvas.coords(overlay, *start, event.x, event.y)
            show_dimensions(drag_box(start, (event.x, event.y), (pix.width, pix.height),
                                     (page.rect.width, page.rect.height)))

        def finish(event: tk.Event) -> None:
            nonlocal pending
            move(event)
            candidate = drag_box(start, (event.x, event.y), (pix.width, pix.height),
                                 (page.rect.width, page.rect.height))
            if candidate[0] < candidate[2] and candidate[1] < candidate[3]:
                pending = candidate
                if not preview_only:
                    apply.configure(state="normal")
                preview_button.configure(state="normal")

        def accept() -> None:
            nonlocal selected
            selected = pending
            root.quit()

        enabled = "normal" if pending is not None else "disabled"
        preview_button = tk.Button(bar, text="Preview kept area", command=show_preview, state=enabled)
        preview_button.pack(side="left", padx=4)
        if not preview_only:
            apply = tk.Button(bar, text="Use this box", command=accept, state=enabled)
            apply.pack(side="left", padx=4)
        tk.Button(bar, text="Close" if preview_only else "Cancel",
                  command=root.quit).pack(side="left", padx=4)
        if pending is not None:
            x0, y0, x1, y1 = pending
            canvas.coords(overlay, x0 / page.rect.width * pix.width,
                          y0 / page.rect.height * pix.height,
                          x1 / page.rect.width * pix.width, y1 / page.rect.height * pix.height)
        show_dimensions(pending)
        root.protocol("WM_DELETE_WINDOW", root.quit)
        root.bind("<Escape>", lambda _: root.quit())
        canvas.bind("<Button-1>", begin)
        canvas.bind("<B1-Motion>", move)
        canvas.bind("<ButtonRelease-1>", finish)
        root.mainloop()
    finally:
        root.destroy()
    if preview_only:
        return pending
    if selected is None:
        raise ValueError("Box selection cancelled. No PDF written.")
    return selected


def set_display_crop(page: pymupdf.Page, visible: pymupdf.Rect) -> None:
    """Translate a displayed crop into the unrotated existing CropBox frame."""
    original = page.cropbox
    display_width = original.height if page.rotation in (90, 270) else original.width
    # Page.rect includes UserUnit scaling; the rotation matrix and CropBox do not.
    scale = display_width / page.rect.width
    unrotated = (visible * scale) * page.derotation_matrix
    offset = original.tl
    page.set_cropbox(pymupdf.Rect(unrotated.tl + offset, unrotated.br + offset))


def pack_monochrome(samples: bytes, width: int, height: int, threshold: int) -> bytes:
    """Pack gray pixels MSB first, padding each row to a whole byte."""
    stride = (width + 7) // 8
    tables = [bytes((128 >> bit) if value >= threshold else 0 for value in range(256))
              for bit in range(8)]
    padding = bytes([255]) * (8 * stride - width)
    output = bytearray()
    for offset in range(0, width * height, width):
        row = samples[offset:offset + width] + padding
        packed = 0
        for bit, table in enumerate(tables):
            packed |= int.from_bytes(row[bit::8].translate(table), "big")
        output.extend(packed.to_bytes(stride, "big"))
    return bytes(output)


def insert_monochrome(page: pymupdf.Page, gray: pymupdf.Pixmap, threshold: int) -> None:
    doc = page.parent
    xref = doc.get_new_xref()
    doc.update_object(xref, f"<< /Type /XObject /Subtype /Image /Width {gray.width}"
                      f" /Height {gray.height} /ColorSpace /DeviceGray /BitsPerComponent 1 >>")
    doc.update_stream(xref, pack_monochrome(gray.samples, gray.width, gray.height, threshold))
    page.insert_image(page.rect, xref=xref, keep_proportion=False)


def write_new_pdf(result: pymupdf.Document, path: Path) -> None:
    # Complete the PDF before publishing its name. Never replace an existing file.
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".pdf", delete=False) as tmp:
        temporary = Path(tmp.name)
    try:
        result.save(temporary, garbage=2, deflate=True)
        if os.name == "nt":
            temporary.rename(path)  # Windows rename fails if the destination exists.
        else:
            os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def format_box(box: list[float], unit: str) -> str:
    values = " ".join(f"{v / POINTS_PER_UNIT[unit]:.10g}" for v in box)
    return f"--units {unit} --box {values}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Keep/drop PDF pages and optionally crop all retained pages."
    )
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path, nargs="?", help="Omit when using --preview.")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--keep", help="Keep these original page numbers, e.g. 2-5,9.")
    selection.add_argument("--drop", help="Remove these original page numbers, e.g. 1,4-6.")
    crop = parser.add_mutually_exclusive_group()
    crop.add_argument("--box", type=float, nargs=4, metavar=("X0", "Y0", "X1", "Y1"),
                      help="Retain this box from the displayed top-left; see --units.")
    crop.add_argument("--trim", type=float, nargs=4, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"),
                      help="Remove these edge margins on each page; see --units.")
    crop.add_argument("--pick-page", type=int, metavar="PAGE",
                      help="Drag a keep box on an original page, then apply it to all retained pages.")
    parser.add_argument("--units", choices=POINTS_PER_UNIT,
                        help="Units for --box and --trim: pt (default), in, or mm. 1 in = 72 pt.")
    parser.add_argument("--preview", type=int, metavar="PAGE",
                        help="Review or draw a box on this original page without writing a PDF.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--discard", action="store_true", help="Discard cropped margins (default).")
    modes.add_argument("--compact", action="store_true",
                        help="Fast, searchable visual crop. Margins remain in the PDF; not redaction.")
    profiles = parser.add_mutually_exclusive_group()
    profiles.add_argument("--light", action="store_true",
                          help="Discard mode: grayscale at 150 DPI unless --dpi is supplied.")
    profiles.add_argument("--color", choices=("rgb", "gray", "mono"),
                          help="Discard color: rgb (default), gray, or 1-bit black and white.")
    parser.add_argument("--threshold", type=int, metavar="1-255",
                        help="For mono: raise it to retain fainter marks (default 180).")
    parser.add_argument("--dpi", type=int, help="Discard resolution (default 200, or 150 with --light).")
    parser.add_argument("--jpeg-quality", type=int, metavar="1-100",
                        help="Smaller discard-mode PDF for scans/photos; lossy (try 85).")
    args = parser.parse_args(argv)
    try:
        if args.preview is None:
            if args.output is None or args.output.suffix.lower() != ".pdf":
                raise ValueError("Give a new output filename ending in .pdf, or use --preview PAGE.")
            if args.output.exists() or args.output.is_symlink():
                raise ValueError(f"Output already exists: {args.output}")
        elif args.output is not None or args.pick_page is not None:
            raise ValueError("--preview does not take an output filename or --pick-page.")
        color = "gray" if args.light else (args.color or "rgb")
        dpi = args.dpi if args.dpi is not None else (150 if args.light else 200)
        threshold = args.threshold if args.threshold is not None else 180
        using_profile = args.light or args.color is not None or args.threshold is not None
        if using_profile and (args.preview is not None or args.compact):
            raise ValueError("Color profiles use discard mode; do not combine with --compact or --preview.")
        if (using_profile or args.discard) and args.preview is None and (
            args.box is None and args.trim is None and args.pick_page is None
        ):
            args.trim = [0.0] * 4  # Re-encode the full visible page, including existing crops.
        if args.threshold is not None and (color != "mono" or not 1 <= threshold <= 255):
            raise ValueError("--threshold requires --color mono and a value between 1 and 255.")
        if args.jpeg_quality is not None:
            if color == "mono":
                raise ValueError("Mono output is packed losslessly; omit --jpeg-quality.")
            if not 1 <= args.jpeg_quality <= 100:
                raise ValueError("--jpeg-quality must be between 1 and 100.")
            if args.compact or (args.box is None and args.trim is None and args.pick_page is None):
                raise ValueError("--jpeg-quality needs a discard-mode crop.")
        for key in ("box", "trim"):
            values = getattr(args, key)
            if values is not None:
                setattr(args, key, [v * POINTS_PER_UNIT[args.units or "pt"] for v in values])
        if not 36 <= dpi <= 600:
            raise ValueError("--dpi must be between 36 and 600.")
        with pymupdf.open(args.input) as source, pymupdf.open() as result:
            if not source.is_pdf or source.needs_pass:
                raise ValueError("Input must be an unlocked PDF.")
            if args.preview is not None:
                if not 1 <= args.preview <= len(source):
                    raise ValueError(f"--preview must be between 1 and {len(source)}.")
                page = source[args.preview - 1]
                initial = (crop_rect(page.rect, args.box, args.trim)
                           if args.box is not None or args.trim is not None else None)
                picked = pick_box(page, args.preview, unit=args.units or "in", initial=initial, preview_only=True)
                if picked is not None:
                    print("No PDF written. Reuse " + format_box(picked, args.units or "in"))
                return 0
            chosen = set(range(len(source)))
            if args.keep is not None:
                chosen = page_numbers(args.keep, len(source))
            if args.drop is not None:
                chosen -= page_numbers(args.drop, len(source))
            if not chosen:
                raise ValueError("No pages would remain.")
            pages = sorted(chosen)
            if args.pick_page is not None:
                if not 1 <= args.pick_page <= len(source):
                    raise ValueError(f"--pick-page must be between 1 and {len(source)}.")
                args.box = pick_box(source[args.pick_page - 1], args.pick_page, unit=args.units or "in")
                assert args.box is not None
                print("Selected " + format_box(args.box, args.units or "in"))
            cropping = args.box is not None or args.trim is not None
            if (args.compact or args.discard) and not cropping:
                raise ValueError("Choose a crop with --box, --trim, or --pick-page.")
            raster = cropping and not args.compact
            if cropping:
                jobs: list[tuple[int, pymupdf.Rect]] = []
                for index in pages:
                    try:
                        rect = crop_rect(source[index].rect, args.box, args.trim)
                        scale = dpi / 72
                        if raster and (math.ceil(rect.width * scale) + 1) * (math.ceil(rect.height * scale) + 1) > 40_000_000:
                            raise ValueError("Crop exceeds 40 million pixels; lower --dpi.")
                    except ValueError as exc:
                        raise ValueError(f"Original page {index + 1}: {exc}") from exc
                    jobs.append((index, rect))
            if raster:
                for index, rect in jobs:
                    space = pymupdf.csRGB if color == "rgb" else pymupdf.csGRAY
                    pixels = source[index].get_pixmap(clip=rect, dpi=dpi, colorspace=space)
                    dest = result.new_page(width=rect.width, height=rect.height)
                    if color == "mono":
                        insert_monochrome(dest, pixels, threshold)
                    elif args.jpeg_quality is None:
                        dest.insert_image(dest.rect, pixmap=pixels, keep_proportion=False)
                    else:
                        jpg = pixels.tobytes("jpeg", jpg_quality=args.jpeg_quality)
                        dest.insert_image(dest.rect, stream=jpg, keep_proportion=False)
            else:
                # Filter first so unselected pages are not imported.
                source.select(pages)
                result.insert_pdf(source)
                if args.compact:
                    for output_index, (_, rect) in enumerate(jobs):
                        set_display_crop(result[output_index], rect)
            write_new_pdf(result, args.output)
        mode = f" (cropped, image-only; {color}, {dpi} DPI)" if raster else ""
        if args.compact:
            mode = " (visual crop only; hidden margins remain recoverable)"
        print(f"Wrote {len(pages)} page(s) to {args.output}{mode}")
        return 0
    except (ValueError, OSError, RuntimeError, pymupdf.FileDataError) as exc:
        print(f"pdf-snip: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
