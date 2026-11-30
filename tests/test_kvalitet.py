"""Kvalitets-vakter (v1.15.0, §11): skärpa/DPI, energi/disk, minne,
tydlighet — källkontroller som fångar regressioner i kvalitetskraven."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QT_SOURCE = (ROOT / "folder.py").read_text(encoding="utf-8")
LOGO_SOURCE = (ROOT / "Script" / "logotyp.py").read_text(encoding="utf-8")
UPD_SOURCE = (ROOT / "Script" / "updater.py").read_text(encoding="utf-8")


def _main_block() -> str:
    start = QT_SOURCE.index("def main() -> None:")
    nxt = QT_SOURCE.find("\ndef ", start + 10)
    return QT_SOURCE[start:] if nxt < 0 else QT_SOURCE[start:nxt]


def _method_block(name: str) -> str:
    start = QT_SOURCE.index(f"def {name}")
    return QT_SOURCE[start:QT_SOURCE.index("\n    def ", start + 4)]


class SkarpaDpiTests(unittest.TestCase):
    def test_dpi_policy_set_before_qapplication(self) -> None:
        """PassThrough FÖRE QApplication — annars verkar den ej (§11)."""
        block = _main_block()
        dpi_line = block.index("setHighDpiScaleFactorRoundingPolicy")
        app_line = block.index("QApplication(sys.argv)")
        self.assertLess(dpi_line, app_line)
        self.assertIn("HighDpiScaleFactorRoundingPolicy.PassThrough", block)

    def test_logo_oversampling_3x(self) -> None:
        """3x överupplösning → skarp nersampling till 300 dpi (§11)."""
        self.assertIn("SVG_EXPORT_DPI_FACTOR = 3.0", LOGO_SOURCE)
        self.assertIn("DPI = 300", LOGO_SOURCE)  # print-upplösning oförändrad


class EnergiDiskTests(unittest.TestCase):
    def test_splitter_save_debounced(self) -> None:
        """Ingen disk-skrivning vid varje pixeldrag (§11 energi)."""
        moved = _method_block("_on_splitter_moved")
        self.assertNotIn("self.save_settings()", moved)
        self.assertIn("self._splitter_save_timer.start()", moved)
        persist = _method_block("_persist_splitter_sizes")
        self.assertIn("self.save_settings()", persist)
        cls_start = QT_SOURCE.index("class MainWindow(QMainWindow):")
        init_src = (
            QT_SOURCE[cls_start:].split("def __init__")[1].split("def ")[0]
        )
        self.assertIn("_splitter_save_timer = QTimer(self)", init_src)
        self.assertIn("setSingleShot(True)", init_src)
        self.assertIn("setInterval(400)", init_src)

    def test_midnight_single_shot_no_polling(self) -> None:
        """Midnatts-schema = en lång singleShot, ingen poll-loop (energi)."""
        self.assertIn("def next_midnight_delay", UPD_SOURCE)
        sched = _method_block("_schedule_auto_update")
        self.assertIn("QTimer.singleShot(max(1000, delay_ms)", sched)


class MinneTydlighetTests(unittest.TestCase):
    def test_daemon_threads(self) -> None:
        """Alla bakgrundstrådar är daemon → ingen hängande process."""
        self.assertGreaterEqual(QT_SOURCE.count("daemon=True"), 3)

    def test_label_rows_deleted_later(self) -> None:
        """Rader städas med deleteLater (minne — inga kvarglömda widgets)."""
        upd = _method_block("update_label_fields")
        self.assertIn("widget.deleteLater()", upd)

    def test_list_qss_legibility(self) -> None:
        """Listor/träd: 26 px rader, tydlig markering (§11 tydlighet)."""
        self.assertIn("QListWidget::item, QTreeWidget::item {{", QT_SOURCE)
        self.assertIn("min-height: 26px", QT_SOURCE)
        self.assertIn("QListWidget::item:selected", QT_SOURCE)

    def test_startup_minimized_default_true(self) -> None:
        """§9 HÅRD: appen startar minimerad (kvalitetsupplevelse)."""
        from Script import settings_store
        self.assertIs(settings_store.DEFAULT_SETTINGS["start_minimized"], True)


if __name__ == "__main__":
    unittest.main()
