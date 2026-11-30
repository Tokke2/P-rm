"""Tray-aktivering (v1.15.1): klick på tray-ikonen MÅSTE öppna appen.

Användarrapport: "funkar ej att starta från tray" — tray-ikonen saknade
activated-koppling (klick gjorde ingenting) och _show_from_tray använde
show() som kan återställa fönstret MINIMERAT (osynligt)."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QT_SOURCE = (ROOT / "folder.py").read_text(encoding="utf-8")


def _method_block(name: str) -> str:
    start = QT_SOURCE.index(f"def {name}")
    return QT_SOURCE[start:QT_SOURCE.index("\n    def ", start + 4)]


class TrayAktiveringTests(unittest.TestCase):
    def test_activated_connected(self) -> None:
        """Tray-ikonen kopplar activated → handler (klick fungerar)."""
        setup = _method_block("_setup_tray")
        self.assertIn("self.tray.activated.connect(self._on_tray_activated)",
                      setup)

    def test_trigger_and_doubleclick_open_window(self) -> None:
        """Vänsterklick (Trigger) + dubbelklick öppnar appen."""
        handler = _method_block("_on_tray_activated")
        self.assertIn("QSystemTrayIcon.Trigger", handler)
        self.assertIn("QSystemTrayIcon.DoubleClick", handler)
        self.assertIn("self._show_from_tray()", handler)

    def test_show_from_tray_clears_minimized(self) -> None:
        """showNormal + WindowMinimized rensas — aldrig barä show()."""
        block = _method_block("_show_from_tray")
        self.assertIn("~Qt.WindowState.WindowMinimized", block)
        self.assertIn("self.showNormal()", block)
        self.assertIn("self.raise_()", block)
        self.assertIn("self.activateWindow()", block)
        # gammal fällan får inte komma tillbaka:
        self.assertNotIn("self.show()\n", block)

    def test_tray_notice_mentions_click_to_open(self) -> None:
        self.assertIn("klicka på ikonen", QT_SOURCE)

    def test_start_minimized_flow_uses_tray_notify(self) -> None:
        """§9 HÅRD: start-minimerad i tray — notis + ingen show()."""
        main_src = QT_SOURCE[QT_SOURCE.index("def main() -> None:"):]
        self.assertIn('saved.get("start_minimized")', main_src)
        self.assertIn("Appen startade minimerad", main_src)


if __name__ == "__main__":
    unittest.main()
