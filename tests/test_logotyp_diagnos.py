"""Logotyp-diagnos (v1.15.5) — filer sparade från webbläsaren
(filnamn .svg/.png men innehåll = HTML, typkolumnen visar 'Microsoft
Edge HTML Document') avvisas med TYDLIG orsak i stället för den fagra
'kunde inte läsas' (HÅRD: fel aldrig tysta/famliga)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from Script import label as LabelModule  # noqa: E402
from Script import logotyp as LogoModule  # noqa: E402

HTML_SIDAN = (
    "<!DOCTYPE html><html><head><title>Exempel</title></head>"
    "<body><img src=\"bild.png\"></body></html>"
)
RIKTIG_SVG = (
    "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"100\" "
    "height=\"40\"><rect width=\"100\" height=\"40\" "
    "fill=\"#1E3A5F\"/></svg>"
)


class DiagnosTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _file(self, name: str, content: bytes | str) -> Path:
        path = Path(self.tmp.name) / name
        path.write_text(content, encoding="utf-8") if isinstance(
            content, str
        ) else path.write_bytes(content)
        return path

    def test_html_as_svg_gets_clear_reason(self) -> None:
        path = self._file("hemsida.svg", HTML_SIDAN)
        reason = LogoModule.diagnose_logo_file(str(path))
        self.assertIn("WEBBSIDA sparad från webbläsaren", reason)
        self.assertIn("Spara bild som", reason)
        self.assertIsNone(
            LogoModule.load_and_resize_logo(str(path))
        )
        self.assertIn("WEBBSIDA", LogoModule.last_logo_error())

    def test_html_as_png_gets_clear_reason(self) -> None:
        path = self._file("bild.png", "<html><body>hei</body></html>")
        reason = LogoModule.diagnose_logo_file(str(path))
        self.assertIn("WEBBSIDA sparad från webbläsaren", reason)
        self.assertIsNone(
            LogoModule.load_and_resize_logo(str(path))
        )

    def test_empty_file_gets_reason(self) -> None:
        path = self._file("tom.svg", b"")
        reason = LogoModule.diagnose_logo_file(str(path))
        self.assertIn("0 byte", reason)
        self.assertIsNone(
            LogoModule.load_and_resize_logo(str(path))
        )

    def test_svg_without_svg_block_gets_reason(self) -> None:
        path = self._file("text.svg", "bara text, ingen svg alls")
        reason = LogoModule.diagnose_logo_file(str(path))
        self.assertIn("<svg>", reason)

    def test_real_svg_still_loads_and_clears_error(self) -> None:
        path = self._file("riktig.svg", RIKTIG_SVG)
        img = LogoModule.load_and_resize_logo(str(path))
        self.assertIsNotNone(img)
        self.assertEqual(LogoModule.last_logo_error(), "")

    def test_fully_transparent_render_rejected(self) -> None:
        """v1.15.6: SVG som renderar HELT transparent (inget innehåll)
        avvisas med Illustratör-vänlig orsak — inte tyst accepterad."""
        path = self._file(
            "tom_render.svg",
            '<svg xmlns="http://www.w3.org/2000/svg" width="100" '
            'height="40"><rect width="100" height="40" fill="none" '
            'stroke="none"/></svg>',
        )
        self.assertIsNone(
            LogoModule.load_and_resize_logo(str(path))
        )
        reason = LogoModule.last_logo_error()
        self.assertIn("helt tomt (transparent)", reason)
        self.assertIn("PNG", reason)  # export-tips för Illustratör

    def test_white_logo_still_loads_for_inverse_backing(self) -> None:
        """Vit logotyp (opak) LADDAS — får mörk baksida i PDF:en."""
        path = self._file(
            "vit.svg",
            '<svg xmlns="http://www.w3.org/2000/svg" width="100" '
            'height="40"><rect width="100" height="40" fill="#FFFFFF"/>'
            "</svg>",
        )
        self.assertIsNotNone(
            LogoModule.load_and_resize_logo(str(path))
        )

    def test_illustrator_style_text_svg_loads(self) -> None:
        """Illustrator-stil: svart <text>, transparent bakgrund, bold."""
        path = self._file(
            "exempel.svg",
            '<svg xmlns="http://www.w3.org/2000/svg" width="200" '
            'height="60"><text x="5" y="45" font-family="Arial" '
            'font-size="40" font-weight="bold" fill="#000">EXEMPEL AB'
            "</text></svg>",
        )
        img = LogoModule.load_and_resize_logo(str(path))
        self.assertIsNotNone(img)
        self.assertEqual(LogoModule.last_logo_error(), "")

    def test_gui_shows_reason(self) -> None:
        """GUI-dialogen + loggen innehåller ORSAK (aldrig fagligt)."""
        src = (ROOT / "folder.py").read_text(encoding="utf-8")
        self.assertIn("LogoModule.last_logo_error()", src)
        self.assertIn("ORSAK: {orsak}", src)
        self.assertIn('"LOGO_LOAD"', src)


class SkuggaTests(unittest.TestCase):
    """v1.15.7: estimate_logo_shade — klassificering på ENBART opaka
    pixlar. Regression: mean-luminans-mot-vitt felklassade tunna svarta
    textlogotyper som "vit" → mörkt band bakom → text osynlig."""

    def setUp(self) -> None:
        from PIL import Image, ImageDraw, ImageFont
        self.Image, self.ImageDraw = Image, ImageDraw
        try:
            self.font = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28
            )
        except Exception:
            self.font = ImageFont.load_default()

    def test_thin_black_text_on_transparent_is_dark(self) -> None:
        """ANVÄNDAR-FALLET: svart text, transparent bg — ALDRIG 'light'."""
        img = self.Image.new("RGBA", (590, 78), (0, 0, 0, 0))
        self.ImageDraw.Draw(img).text(
            (5, 20), "EXEMPEL AB", font=self.font, fill=(0, 0, 0, 255)
        )
        self.assertEqual(LogoModule.estimate_logo_shade(img), "dark")

    def test_white_rect_is_light(self) -> None:
        img = self.Image.new("RGBA", (100, 40), (255, 255, 255, 255))
        self.assertEqual(LogoModule.estimate_logo_shade(img), "light")

    def test_white_bg_with_dark_text_is_mixed(self) -> None:
        img = self.Image.new("RGBA", (200, 60), (255, 255, 255, 255))
        self.ImageDraw.Draw(img).text(
            (5, 12), "EXEMPEL", font=self.font, fill=(0, 0, 0, 255)
        )
        self.assertEqual(LogoModule.estimate_logo_shade(img), "mixed")

    def test_no_opaque_pixels_is_none(self) -> None:
        img = self.Image.new("RGBA", (100, 40), (0, 0, 0, 0))
        self.assertIsNone(LogoModule.estimate_logo_shade(img))
        self.assertIsNone(LogoModule.estimate_logo_shade(None))

    def test_thin_black_logo_gets_no_dark_backing_in_pdf(self) -> None:
        """Ände-till-ände: tunn svart logotyp i verifikat → INGET mörkt
        band (svart text 100% synlig på vit etikett)."""
        import io
        from reportlab.pdfgen.canvas import Canvas
        import pymupdf
        img = self.Image.new("RGBA", (590, 78), (0, 0, 0, 0))
        self.ImageDraw.Draw(img).text(
            (5, 20), "EXEMPEL AB", font=self.font, fill=(0, 0, 0, 255)
        )
        c = Canvas("/tmp/skugga_test.pdf", pagesize=(595.27, 841.89))
        LabelModule.draw_single_label(
            c, 28.35, 841.89 - 28.35 - 181.42, 161.57, 181.42,
            "VERIFIKAT\nDEC\n1\n2026",
            prepared_logo_image=img, fill_text=True, logo_contrast=True,
        )
        c.save()
        page = pymupdf.open("/tmp/skugga_test.pdf")[0]
        dark_blue = [
            dr for dr in page.get_drawings()
            if dr.get("fill") and abs(dr["fill"][0] - 30 / 255) < 0.02
            and abs(dr["fill"][2] - 95 / 255) < 0.02
        ]
        self.assertEqual(dark_blue, [], "mörkt band bakom svart logotyp!")
        self.assertGreaterEqual(len(page.get_images()), 1)


if __name__ == "__main__":
    unittest.main()
