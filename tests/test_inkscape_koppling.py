"""Inkscape-koppling (v1.16.2) — knapp kopplar ihop appen med användarens
Inkscape (VALFIK integration: Inkscape är ALDRIG ett krav; kopplad väg
prioriteras FÖRST, PyMuPDF huvudväg/fallback oförändrad)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from Script import logotyp as LogoModule  # noqa: E402
from Script import settings_store  # noqa: E402

QT_SOURCE = (ROOT / "folder.py").read_text(encoding="utf-8")


def _method_block(name: str) -> str:
    start = QT_SOURCE.index(f"def {name}")
    return QT_SOURCE[start:QT_SOURCE.index("\n    def ", start + 4)]


class KopplingsLogikTests(unittest.TestCase):
    def setUp(self) -> None:
        LogoModule.set_preferred_inkscape("")

    def tearDown(self) -> None:
        LogoModule.set_preferred_inkscape("")

    def test_default_empty_and_roundtrip(self) -> None:
        self.assertEqual(LogoModule.get_preferred_inkscape(), "")
        LogoModule.set_preferred_inkscape("C:/x/inkscape.exe")
        self.assertEqual(
            LogoModule.get_preferred_inkscape(), "C:/x/inkscape.exe"
        )

    def test_invalid_path_skipped_in_find_inkscape(self) -> None:
        """Ogiltig kopplad väg → find_inkscape hoppar över den."""
        LogoModule.set_preferred_inkscape(r"C:\finns\ej\inkscape.exe")
        self.assertEqual(LogoModule.find_inkscape(), None)

    def test_validate_rejects_missing(self) -> None:
        self.assertIsNone(
            LogoModule.validate_inkscape(r"C:\finns\ej\inkscape.exe")
        )
        self.assertIsNone(LogoModule.validate_inkscape(""))

    def test_svg_loads_without_inkscape(self) -> None:
        """HUVUDVÄGEN oförändrad: SVG laddas utan Inkscape (krav-regeln)."""
        svg = (
            ROOT / "tests" / "test_logotyp_diagnos.py"
        )
        # riktig SVG via tempfile
        import tempfile
        tmp = tempfile.TemporaryDirectory()
        try:
            path = Path(tmp.name) / "riktig.svg"
            path.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" width="100" '
                'height="40"><rect width="100" height="40" '
                'fill="#1E3A5F"/></svg>', encoding="utf-8",
            )
            img = LogoModule.load_and_resize_logo(str(path))
            self.assertIsNotNone(img)
        finally:
            tmp.cleanup()


class GuiKopplingTests(unittest.TestCase):
    def test_button_and_status(self) -> None:
        self.assertIn('QPushButton("🔗 Koppla Inkscape")', QT_SOURCE)
        self.assertIn("toggle_inkscape_link", QT_SOURCE)
        self.assertIn("_update_inkscape_status", QT_SOURCE)
        self.assertIn("✓ Inkscape kopplad:", QT_SOURCE)
        self.assertIn("Inkscape ej kopplad (valfri", QT_SOURCE)

    def test_auto_detect_then_manual_pick(self) -> None:
        block = _method_block("toggle_inkscape_link")
        self.assertIn("LogoModule.find_inkscape()", block)
        self.assertIn("validate_inkscape", block)
        self.assertIn("QFileDialog.getOpenFileName", block)
        self.assertIn("inkscape.exe", block)

    def test_persisted_and_loaded(self) -> None:
        """Kopplingen sparas i settings + laddas vid start (P1-vakt)."""
        self.assertIn("inkscape_path", settings_store.DEFAULT_SETTINGS)
        self.assertEqual(
            settings_store.DEFAULT_SETTINGS["inkscape_path"], ""
        )
        self.assertIn('"inkscape_path": LogoModule.get_preferred_inkscape()',
                      QT_SOURCE)
        cls_start = QT_SOURCE.index("class MainWindow(QMainWindow):")
        init_src = (
            QT_SOURCE[cls_start:].split("def __init__")[1].split("def ")[0]
        )
        self.assertIn("set_preferred_inkscape", init_src)
        self.assertIn('get("inkscape_path"', init_src)

    def test_never_required_rule_intact(self) -> None:
        """HÅRD: koppling är valfik — huvudvägen PyMuPDF är kvar."""
        logo_src = (ROOT / "Script" / "logotyp.py").read_text(
            encoding="utf-8"
        )
        self.assertIn("_render_with_pymupdf(source, out, width_px, svg=True)",
                      logo_src)
        self.assertIn("kopplad Inkscape misslyckades", logo_src)


if __name__ == "__main__":
    unittest.main()
