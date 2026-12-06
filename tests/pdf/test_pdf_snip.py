"""Disposable fixtures; run from the repo root with python -m pytest tests/pdf."""
import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import pymupdf

from notes.pdf.pdf_snip import drag_box, main, page_numbers

CLI = ("-m", "notes.pdf.pdf_snip")


class Tests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="pdf snip ")
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name) / "original file.pdf"
        self.output = Path(directory.name) / "edited file.pdf"
        with pymupdf.open() as doc:
            for index in range(4):
                width, height = (200, 300) if index != 3 else (300, 200)
                page = doc.new_page(width=width, height=height)
                if index == 3:
                    page.set_rotation(90)
                for y0, y1, color in ((0, 40, (1, 0, 0)), (55, 180, (0, 1, 0)),
                                      (255, 300, (0, 0, 1))):
                    rect = pymupdf.Rect(0, y0, 200, y1) * page.derotation_matrix
                    page.draw_rect(rect, color=None, fill=color)
                page.insert_text((60, 140), f"BODY-{index + 1}")
            doc.set_metadata({"title": "Do not copy in crop mode"})
            doc.save(self.source)
        self.before = self.source.read_bytes()

    def command(self, *args, output=None):
        return subprocess.run(
            [sys.executable, *CLI, str(self.source), str(output or self.output), *args],
            capture_output=True, text=True
        )

    def assert_cropped(self, count):
        self.assertEqual(self.source.read_bytes(), self.before)
        with pymupdf.open(self.output) as doc:
            self.assertEqual(len(doc), count)
            self.assertFalse(doc.metadata.get("title"))
            for page in doc:
                self.assertEqual(tuple(page.rect), (0, 0, 180, 200))
                self.assertEqual(page.get_text(), "")
                image, = page.get_images()
                self.assertEqual(image[2:4], (180, 200))
                pix = pymupdf.Pixmap(doc, image[0])
                self.assertEqual(pix.pixel(90, 15), (0, 255, 0))
                colors = set(zip(*[iter(pix.samples)] * 3))
                self.assertNotIn((255, 0, 0), colors)
                self.assertNotIn((0, 0, 255), colors)

    def test_drop_and_trim_rotated(self):
        result = self.command("--drop", "1,3", "--trim", "10", "50", "10", "50", "--dpi", "72")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_cropped(2)

    def test_keep_and_crop_box(self):
        result = self.command("--keep", "1-2", "--box", "10", "50", "190", "250", "--dpi", "72")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_cropped(2)

    def test_picker_flags_round_trip_at_page_edges(self):
        cases = (
            ("in", 1, [0.0, 0.0, 200.0, 300.0], (200, 300)),
            ("mm", 4, [0.0, 50.0, 200.0, 250.0], (200, 200)),
        )
        for units, page, box, size in cases:
            with self.subTest(units=units, page=page):
                stdout = io.StringIO()
                with patch("notes.pdf.pdf_snip.pick_box", return_value=box) as picker, redirect_stdout(stdout):
                    status = main([str(self.source), "--preview", str(page), "--units", units])
                self.assertEqual(status, 0)
                self.assertEqual(picker.call_args.kwargs["unit"], units)
                flags = stdout.getvalue().split("Reuse ", 1)[1].split()
                output = self.output.with_stem(f"round trip {page}")
                result = self.command("--keep", str(page), "--dpi", "72", *flags, output=output)
                self.assertEqual(result.returncode, 0, result.stderr)
                with pymupdf.open(output) as doc:
                    self.assertEqual((doc[0].rect.width, doc[0].rect.height), size)
                self.assertEqual(self.source.read_bytes(), self.before)

    def test_pages_only_keeps_searchable_text_and_order(self):
        result = self.command("--keep", "3,1,3")
        self.assertEqual(result.returncode, 0, result.stderr)
        with pymupdf.open(self.output) as doc:
            self.assertEqual([p.get_text().strip() for p in doc], ["BODY-1", "BODY-3"])

    def test_invalid_inputs_leave_no_output(self):
        for args in (("--drop", "1-4"), ("--keep", "0"), ("--keep", "3-1"),
                     ("--keep", "1,5"), ("--trim", "0", "151", "0", "151"),
                     ("--box", "0", "0", "201", "300"),
                     ("--box", "nan", "1", "100", "100"), ("--pick-page", "5")):
            with self.subTest(args=args):
                result = self.command(*args)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertFalse(self.output.exists())

    def test_never_overwrites_original_or_existing_output(self):
        self.output.write_bytes(b"existing")
        self.assertEqual(self.command("--drop", "1").returncode, 2)
        self.assertEqual(self.output.read_bytes(), b"existing")
        self.assertEqual(self.command("--drop", "1", output=self.source).returncode, 2)
        self.assertEqual(self.source.read_bytes(), self.before)

    def test_drag_conversion_reverse_and_clamp(self):
        self.assertEqual(drag_box((240, 110), (-9, 10), (200, 120), (400, 240)),
                         [0, 20, 400, 220])

    def test_page_parser_deduplicates_overlaps(self):
        self.assertEqual(page_numbers("2-4,3, 1", 4), {0, 1, 2, 3})


    def test_compact_preserves_text_and_leaves_recoverable_margins(self):
        result = self.command("--keep", "1", "--compact", "--units", "in",
                              "--trim", "0", "0.625", "0", "0.625")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("recoverable", result.stdout)
        with pymupdf.open(self.output) as doc:
            page = doc[0]
            self.assertEqual(tuple(page.rect), (0, 0, 200, 210))
            self.assertEqual(page.get_text().strip(), "BODY-1")
            self.assertEqual(page.get_images(), [])
            self.assertEqual(page.get_pixmap().pixel(1, 1), (255, 255, 255))
            page.set_cropbox(pymupdf.Rect(0, 0, 200, 300))
            self.assertEqual(page.get_pixmap().pixel(1, 1), (255, 0, 0))

    def test_compact_mapping_matches_rendered_crop_for_shifted_cropboxes(self):
        source = self.source.with_name("shifted.pdf")
        with pymupdf.open() as doc:
            for angle in (0, 90, 180, 270):
                page = doc.new_page(width=300, height=400)
                page.set_mediabox(pymupdf.Rect(21, 17, 321, 417))
                for x, y, fill in ((15, 27, (1, 0, 0)), (100, 27, (0, 1, 0)),
                                   (15, 180, (0, 0, 1)), (100, 180, (1, 1, 0))):
                    page.draw_rect(pymupdf.Rect(x, y, x+100, y+160), color=None, fill=fill)
                page.set_cropbox(pymupdf.Rect(31, 41, 271, 341))
                doc.xref_set_key(page.xref, "UserUnit", "2")
                page.set_rotation(angle)
            doc.save(source)
        result = subprocess.run([sys.executable, *CLI, str(source), str(self.output),
                                 "--box", "10", "20", "130", "140", "--compact"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        with pymupdf.open(source) as original, pymupdf.open(self.output) as edited:
            for i, page in enumerate(edited):
                expected = original[i].get_pixmap(clip=pymupdf.Rect(10, 20, 130, 140))
                actual = page.get_pixmap()
                self.assertEqual((actual.width, actual.height), (120, 120))
                self.assertEqual(actual.samples, expected.samples, f"rotation {page.rotation}")

    def test_discard_jpeg_in_mm(self):
        result = self.command("--keep", "1", "--units", "mm", "--trim",
                              "0", "25.4", "0", "25.4", "--discard", "--jpeg-quality", "85")
        self.assertEqual(result.returncode, 0, result.stderr)
        with pymupdf.open(self.output) as doc:
            self.assertEqual(tuple(doc[0].rect), (0, 0, 200, 156))
            self.assertEqual(doc[0].get_text(), "")
            image, = doc[0].get_images()
            self.assertEqual(doc.extract_image(image[0])["ext"], "jpeg")


    def test_light_reencodes_existing_visible_pages(self):
        result = self.command("--keep", "1", "--light")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("gray, 150 DPI", result.stdout)
        with pymupdf.open(self.output) as doc:
            page = doc[0]
            self.assertEqual(tuple(page.rect), (0, 0, 200, 300))
            image, = page.get_images()
            self.assertEqual(image[4], 8)
            self.assertEqual(pymupdf.Pixmap(doc, image[0]).n, 1)
            self.assertEqual(image[2:4], (417, 625))
            self.assertEqual(page.get_text(), "")

    def test_mono_crop_has_real_one_bit_image_and_correct_pixel_order(self):
        result = self.command("--keep", "1", "--box", "10", "45", "191", "250",
                              "--color", "mono", "--dpi", "72", "--threshold", "240")
        self.assertEqual(result.returncode, 0, result.stderr)
        with pymupdf.open(self.output) as doc:
            page = doc[0]
            image, = page.get_images()
            self.assertEqual(image[2:6], (181, 205, 1, "DeviceGray"))
            actual = pymupdf.Pixmap(doc, image[0])
            with pymupdf.open(self.source) as source:
                gray = source[0].get_pixmap(clip=pymupdf.Rect(10, 45, 191, 250),
                                             colorspace=pymupdf.csGRAY, dpi=72)
                self.assertEqual(actual.samples, bytes(255 if v >= 240 else 0 for v in gray.samples))

    def test_invalid_color_combinations(self):
        for args in (("--light", "--compact"), ("--color", "mono", "--jpeg-quality", "85"),
                     ("--color", "gray", "--threshold", "200"),
                     ("--color", "mono", "--threshold", "256")):
            with self.subTest(args=args):
                result = self.command(*args)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertFalse(self.output.exists())
