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

from Script import logotyp as LogoModule  # noqa: E402

HTML_SIDAN = (
    "<!DOCTYPE html><html><head><title>Tadega</title></head>"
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
            "tadega.svg",
            '<svg xmlns="http://www.w3.org/2000/svg" width="200" '
            'height="60"><text x="5" y="45" font-family="Arial" '
            'font-size="40" font-weight="bold" fill="#000">TADEGA AB'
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


if __name__ == "__main__":
    unittest.main()
