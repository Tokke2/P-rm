"""Tester för #5 Utskriftshistorik med 'Skriv ut igen' (v1.14.1) —
data ur dagloggarna (kategori UTSKRIFT), filer i Export-mappen."""

from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Script import loggar  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
QT_SOURCE = (ROOT / "folder.py").read_text(encoding="utf-8")


class PrintHistorikTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.lm = loggar.LogManager(Path(self.tmp.name))
        self.lm.log_app(
            "Utskrift skickad till standardskrivaren: a.pdf",
            kategori="UTSKRIFT",
        )
        self.lm.log_app("PDF skapad: b.pdf", kategori="PDF")
        self.lm.log_app(
            "Utskrift skickad till standardskrivaren: c.pdf",
            kategori="UTSKRIFT",
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_returns_only_utskrift_entries(self) -> None:
        hist = self.lm.print_history()
        self.assertEqual(len(hist), 2)
        self.assertEqual({h["fil"] for h in hist}, {"a.pdf", "c.pdf"})

    def test_latest_first_and_limit(self) -> None:
        hist = self.lm.print_history(limit=1)
        self.assertEqual(len(hist), 1)
        self.assertEqual(hist[0]["fil"], "c.pdf")  # senaste först

    def test_older_days_included(self) -> None:
        gammal = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d")
        self.lm.day_file_path(gammal).write_text(
            '{"ts": "2026-11-28 09:00:00", "nivå": "INFO", '
            '"kategori": "UTSKRIFT", "meddelande": "Utskrift skickad '
            'till standardskrivaren: gammal.pdf"}\n',
            encoding="utf-8",
        )
        hist = self.lm.print_history(days=3)
        self.assertEqual({h["fil"] for h in hist},
                         {"a.pdf", "c.pdf", "gammal.pdf"})


class GuiVakterTests(unittest.TestCase):
    def test_ui_elements(self) -> None:
        for fragment in (
            "utskrift_list", "_print_selected_again", "_populate_utskrift",
            "🖨 Utskriftshistorik (senaste 10)", "🖨 Skriv ut igen",
        ):
            self.assertIn(fragment, QT_SOURCE)

    def test_print_again_checks_file_and_logs(self) -> None:
        block = QT_SOURCE.split("def _print_selected_again")[1].split(
            "\n    def "
        )[0]
        self.assertIn('os.startfile(str(path), "print")', block)
        self.assertIn('kategori="UTSKRIFT"', block)
        self.assertIn("finns inte i Export-mappen", block)

    def test_restart_uses_popen_and_quit(self) -> None:
        """v1.14.1: Popen (robust) + QApplication.quit i stället för execv."""
        block = QT_SOURCE.split("def _restart_app")[1].split("\n    def ")[0]
        self.assertIn("subprocess.Popen(", block)
        self.assertIn("QApplication.quit()", block)
        self.assertNotIn("os.execv", block)


if __name__ == "__main__":
    unittest.main()
