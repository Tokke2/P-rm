"""Tester för v1.14.0: automatisk omstart efter alla uppdateringar (HÅRD
regel) + starta ALLTID minimerad i tray (default True)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Script import settings_store  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
QT_SOURCE = (ROOT / "folder.py").read_text(encoding="utf-8")


class AutoOmstartTests(unittest.TestCase):
    def test_restart_method_exists(self) -> None:
        self.assertIn("def _restart_app", QT_SOURCE)
        # v1.14.1: Popen + quit (robustare på Windows än os.execv)
        self.assertIn("subprocess.Popen(", QT_SOURCE)
        self.assertIn("QApplication.quit()", QT_SOURCE)
        self.assertIn("Omstart efter uppdatering", QT_SOURCE)

    def test_manual_update_restarts(self) -> None:
        """Efter OK-dialog vid lyckad manuell uppdatering → _restart_app."""
        block = QT_SOURCE.split("def _show_update_result")[1].split("\n    def ")[0]
        self.assertIn("self._restart_app()", block)
        self.assertIn("startas om automatiskt", block)

    def test_auto_update_restarts(self) -> None:
        """00:00-auto-uppdatering: notis → omstart (ingen manuell prompt)."""
        block = QT_SOURCE.split("def _poll_auto_update")[1].split("\n    # ")[0]
        self.assertIn("startar om automatiskt", block)
        self.assertIn("QTimer.singleShot(3000, self._restart_app)", block)
        self.assertIn("return", block)  # schemar inte om — nya instansen gör det


class StartMinimeradDefaultTests(unittest.TestCase):
    def test_default_is_true(self) -> None:
        """'starta alltid minimerat' — default True (HÅRD regel)."""
        self.assertIs(
            settings_store.DEFAULT_SETTINGS.get("start_minimized"), True
        )

    def test_graceful_fallback_still_there(self) -> None:
        """Utan tray startar fönstret normalt (window.show() kvar)."""
        self.assertIn("window.show()", QT_SOURCE)
        self.assertIn('getattr(window, "tray", None) is not None', QT_SOURCE)


if __name__ == "__main__":
    unittest.main()
