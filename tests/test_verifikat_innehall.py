"""ÄKTA PDF-tester för verifikat/etikett-innehåll (v1.15.2).

Användarrapport: "helt toma även om man val logotyp och verifikat" —
fill-lägets guard gjorde tidig retur FÖRE texten → alla PDF:er sedan
v1.10.0 saknade text (ram + logotyp ritades). Testerna skapar RIKTIGA
PDF:er (reportlab) och extraherar innehåll (PyMuPDF) — de hade fångat
buggen direkt."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import pymupdf
from PIL import Image
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from Script import label as LabelModule  # noqa: E402

A4 = (595.27, 841.89)
VERK_W, VERK_H = 57 * 2.834645669, 64 * 2.834645669  # 57×64 mm i pt


def _render(path: str, text: str, logo: Image.Image | None,
            fill: bool, contrast: bool = False) -> None:
    c = Canvas(path, pagesize=A4)
    LabelModule.draw_single_label(
        c, 10 * 2.834645669, A4[1] - 10 * 2.834645669 - VERK_H,
        VERK_W, VERK_H, text,
        prepared_logo_image=logo, fill_text=fill,
        logo_contrast=contrast,
    )
    c.save()


def _page(path: str) -> pymupdf.Page:
    return pymupdf.open(path)[0]


class FillLageInnehallTests(unittest.TestCase):
    """P0-regression: fill-läget MÅSTE rita texten (v1.10.0–1.15.1: tyst)."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dark_logo = Image.new("RGBA", (472, 80), (30, 58, 95, 255))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _pdf(self, name: str) -> str:
        return str(Path(self.tmp.name) / name)

    def test_fill_text_renders_text(self) -> None:
        """VERIFIKAT-fallet: fill_text=True → månadsnamn i PDF:en."""
        path = self._pdf("fill.pdf")
        _render(path, "Januari 2026", self.dark_logo, fill=True)
        self.assertIn("Januari 2026", _page(path).get_text())

    def test_fill_text_renders_logo(self) -> None:
        path = self._pdf("fill_logo.pdf")
        _render(path, "Januari 2026", self.dark_logo, fill=True)
        self.assertGreaterEqual(len(_page(path).get_images()), 1)

    def test_non_fill_renders_text(self) -> None:
        """Regression: auto-shrink-vägen (fill_text=False) fortsatt OK."""
        path = self._pdf("nofill.pdf")
        _render(path, "Januari 2026", self.dark_logo, fill=False)
        self.assertIn("Januari 2026", _page(path).get_text())

    def test_multiline_verifikat_each_part_own_centered_line(self) -> None:
        """v1.15.4: VERIFIKAT\nDEC\n1\n2026 = 4 rader (EN för varje del),
        centrerade — inte en lång rad med \n som glyfer (□)."""
        path = self._pdf("multirad.pdf")
        _render(path, "VERIFIKAT\nDEC\n1\n2026", self.dark_logo, fill=True)
        rader = [
            r for r in _page(path).get_text().strip().splitlines()
            if r.strip()
        ]
        self.assertEqual(rader, ["VERIFIKAT", "DEC", "1", "2026"])

    def test_multiline_filling_size_larger_than_initial(self) -> None:
        """Gemensam font som FYLLER (större än 12 pt startstorlek)."""
        import pymupdf as _pm
        path = self._pdf("storlek.pdf")
        _render(path, "VERIFIKAT\nDEC\n1\n2026", None, fill=True)
        page = _page(path)
        spans = []
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    if span["text"].strip():
                        spans.append(span["size"])
        self.assertTrue(spans and max(spans) > 12.0, spans)

    def test_empty_text_still_draws_frame_and_logo(self) -> None:
        path = self._pdf("tom.pdf")
        _render(path, "", self.dark_logo, fill=True)
        page = _page(path)
        self.assertEqual(page.get_text().strip(), "")
        self.assertGreaterEqual(len(page.get_images()), 1)
        self.assertGreaterEqual(len(page.get_drawings()), 1)


class LogotypKontrastTests(unittest.TestCase):
    """v1.15.2: nästan vit logotyp på vit etikett → mörk baksida."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.white_logo = Image.new("RGBA", (200, 60), (255, 255, 255, 255))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_white_logo_gets_dark_backing(self) -> None:
        path = str(Path(self.tmp.name) / "vit.pdf")
        _render(path, "Februari 2026", self.white_logo,
                fill=True, contrast=True)
        fills = [
            d.get("fill")
            for d in _page(path).get_drawings() if d.get("fill")
        ]
        dark = (30 / 255, 58 / 255, 95 / 255)  # LABEL_BACKING_DARK #1E3A5F
        self.assertTrue(
            any(
                f and abs(f[0] - dark[0]) < 0.02
                and abs(f[1] - dark[1]) < 0.02
                and abs(f[2] - dark[2]) < 0.02
                for f in fills
            ),
            f"ingen mörk baksida hittades: {fills}",
        )

    def test_white_logo_dark_backing_even_unchecked(self) -> None:
        """v1.15.4: vit logotyp på vit etikett = osynlig — mörk baksida
        gäller ALLTID, även när kontrast-kryssrutan är av."""
        path = str(Path(self.tmp.name) / "vit_av.pdf")
        _render(path, "Maj 2026", self.white_logo, fill=True,
                contrast=False)
        fills = [
            d.get("fill")
            for d in _page(path).get_drawings() if d.get("fill")
        ]
        dark = (30 / 255, 58 / 255, 95 / 255)
        self.assertTrue(
            any(
                f and abs(f[0] - dark[0]) < 0.02
                and abs(f[1] - dark[1]) < 0.02
                and abs(f[2] - dark[2]) < 0.02
                for f in fills
            ),
            f"ingen mörk baksida utan kryssruta: {fills}",
        )

    def test_dark_logo_no_backing_when_unchecked(self) -> None:
        """Mörk logotyp + av-kryssruta → ingen baksida alls (som förut)."""
        path = str(Path(self.tmp.name) / "mork_av.pdf")
        mork = Image.new("RGBA", (200, 60), (10, 10, 10, 255))
        _render(path, "Juni 2026", mork, fill=True, contrast=False)
        fills = [
            d.get("fill")
            for d in _page(path).get_drawings() if d.get("fill")
        ]
        self.assertEqual(fills, [], fills)

    def test_logo_contrast_default_true(self) -> None:
        from Script import settings_store
        self.assertIs(settings_store.DEFAULT_SETTINGS["logo_contrast"], True)

    def test_dark_logo_keeps_white_backing(self) -> None:
        path = str(Path(self.tmp.name) / "mork.pdf")
        mork = Image.new("RGBA", (200, 60), (10, 10, 10, 255))
        _render(path, "Mars 2026", mork, fill=True, contrast=True)
        self.assertIn("Mars 2026", _page(path).get_text())


class LogotypfelLoggasTests(unittest.TestCase):
    """HÅRD regel (fel aldrig tysta): logotypfel vid PDF-ritning → sink."""

    def test_sink_called_on_logo_draw_failure(self) -> None:
        errors: list[str] = []
        original_reader = LabelModule.ImageReader

        def _trasig_reader(_img):  # noqa: ANN001
            raise RuntimeError("trasig bild")

        LabelModule.ImageReader = _trasig_reader
        try:
            LabelModule.set_logo_error_sink(errors.append)
            tmp = tempfile.TemporaryDirectory()
            try:
                path = str(Path(tmp.name) / "fel.pdf")
                _render(path, "April 2026",
                        Image.new("RGBA", (50, 20), (0, 0, 0, 255)),
                        fill=True)
            finally:
                tmp.cleanup()
        finally:
            LabelModule.ImageReader = original_reader
            LabelModule.set_logo_error_sink(None)
        self.assertTrue(errors and "Logotypfel" in errors[0], errors)

    def test_folder_wires_sink_to_logg(self) -> None:
        src = (ROOT / "folder.py").read_text(encoding="utf-8")
        self.assertIn("set_logo_error_sink", src)
        self.assertIn('"LOGO_DRAW"', src)


if __name__ == "__main__":
    unittest.main()
