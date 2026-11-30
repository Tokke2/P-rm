"""Tester för v1.13.0: starta minimerad i tray + P1-fix för inställnings-
persistens (minimize_to_tray/separate_row_pdfs sparades aldrig)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Script import settings_store  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
QT_SOURCE = (ROOT / "folder.py").read_text(encoding="utf-8")


class StartMinimeradTests(unittest.TestCase):
    def test_setting_exists_with_true_default(self) -> None:
        """HÅRD regel (v1.14.0): 'starta alltid minimerat' → default True."""
        self.assertIs(
            settings_store.DEFAULT_SETTINGS.get("start_minimized"), True
        )

    def test_checkbox_exists_and_saved(self) -> None:
        self.assertIn("🔽 Starta minimerad i systemfältet (tray)", QT_SOURCE)
        self.assertIn("start_minimized_check", QT_SOURCE)
        self.assertIn('"start_minimized": self.start_minimized_check.isChecked()', QT_SOURCE)

    def test_main_starts_hidden_in_tray(self) -> None:
        """main(): skippar window.show() när start_minimized + tray finns."""
        self.assertIn('saved.get("start_minimized")', QT_SOURCE)
        self.assertIn("getattr(window, \"tray\", None) is not None", QT_SOURCE)
        self.assertIn("App startad minimerad i tray", QT_SOURCE)
        # show() anropas i else-grenen (fallback utan tray)
        self.assertIn("window.show()", QT_SOURCE)


class PersistensP1FixTests(unittest.TestCase):
    """P1 (v1.13.0): minimize_to_tray + separate_row_pdfs sparades aldrig
    — current_settings saknade widget-läsningarna (sparade gamla värden)."""

    def test_all_checkboxes_in_current_settings(self) -> None:
        for fragment in (
            '"minimize_to_tray": self.tray_checkbox.isChecked()',
            '"separate_row_pdfs": self.separate_rows_check.isChecked()',
            '"start_minimized": self.start_minimized_check.isChecked()',
        ):
            self.assertIn(fragment, QT_SOURCE)

    def test_defaults_present(self) -> None:
        for key in ("minimize_to_tray", "separate_row_pdfs"):
            self.assertIn(key, settings_store.DEFAULT_SETTINGS)
            self.assertIs(settings_store.DEFAULT_SETTINGS[key], False)
        # start_minimized: "starta alltid minimerat" → True sedan v1.14.0
        self.assertIs(settings_store.DEFAULT_SETTINGS["start_minimized"], True)


if __name__ == "__main__":
    unittest.main()
