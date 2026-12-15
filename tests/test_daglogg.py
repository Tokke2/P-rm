"""Tester för det avancerade dagliga loggsystemet (v1.11.0).

Dagliga JSONL-filer (Loggar/dagar/YYYY-MM-DD.jsonl) med nivåer +
kategorier, dagssammanfattning, textexport och konfigurerbar retention.
"""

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


class DagLoggTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.lm = loggar.LogManager(Path(self.tmp.name))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _fyll(self) -> str:
        self.lm.log_app("App startad", kategori="START")
        self.lm.log_app("PDF skapad: a.pdf (2 etiketter)", kategori="PDF")
        self.lm.log_app(
            "Utskrift skickad till standardskrivaren: a.pdf",
            kategori="UTSKRIFT",
        )
        self.lm.log_app("Ny release v9 finns", "VARNING", kategori="UPPDATERING")
        self.lm.log_error("TESTFEL", "något gick fel")
        return datetime.now().strftime("%Y-%m-%d")

    def test_log_app_writes_day_file_with_category(self) -> None:
        self.lm.log_app("hej", kategori="TEST")
        day = datetime.now().strftime("%Y-%m-%d")
        entries = self.lm.load_day(day)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["kategori"], "TEST")
        self.assertEqual(entries[0]["nivå"], "INFO")

    def test_log_error_writes_day_file_with_code(self) -> None:
        self.lm.log_error("LOGO_DRAW", "kunde inte ritas")
        day = datetime.now().strftime("%Y-%m-%d")
        entries = self.lm.load_day(day)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["kategori"], "LOGO_DRAW")
        self.assertIn("LOGO_DRAW", entries[0]["meddelande"])

    def test_list_days_sorted_desc(self) -> None:
        day = self._fyll()
        self.assertEqual(self.lm.list_days()[0], day)

    def test_load_day_filters_level_and_query(self) -> None:
        day = self._fyll()
        self.assertEqual(len(self.lm.load_day(day, nivå="FEL")), 1)
        self.assertEqual(len(self.lm.load_day(day, nivå="VARNING")), 1)
        self.assertEqual(len(self.lm.load_day(day, nivå="Alla")), 5)
        self.assertEqual(len(self.lm.load_day(day, query="pdf")), 2)
        self.assertEqual(len(self.lm.load_day(day, query="TESTFEL")), 1)

    def test_day_summary_counters(self) -> None:
        day = self._fyll()
        s = self.lm.day_summary(day)
        self.assertEqual(s["poster"], 5)
        self.assertEqual(s["start"], 1)
        self.assertEqual(s["pdf"], 1)
        self.assertEqual(s["utskrift"], 1)
        self.assertEqual(s["uppdatering"], 1)
        self.assertEqual(s["varning"], 1)
        self.assertEqual(s["fel"], 1)
        self.assertEqual(s["kategorier"].get("START"), 1)
        self.assertEqual(s["kategorier"].get("PDF"), 1)

    def test_export_day_text_readable(self) -> None:
        day = self._fyll()
        text = self.lm.export_day_text(day)
        self.assertIn(f"daglogg {day}", text)
        self.assertIn("[START]", text)
        self.assertIn("[FEL]", text)
        self.assertIn("[UTSKRIFT]", text)

    def test_cleanup_days_respects_retention(self) -> None:
        self.lm.log_app("gammal", kategori="GAMMAL")
        gammal_dag = (datetime.now() - timedelta(days=91)).strftime("%Y-%m-%d")
        self.lm.day_file_path(gammal_dag).write_text(
            '{"ts": "x", "nivå": "INFO", "meddelande": "gammal"}\n',
            encoding="utf-8",
        )
        deleted = self.lm.cleanup_days(90)
        self.assertIn(f"{gammal_dag}.jsonl", deleted)
        self.assertFalse(self.lm.day_file_path(gammal_dag).exists())
        self.assertTrue(self.lm.day_file_path(
            datetime.now().strftime("%Y-%m-%d")
        ).exists())

    def test_housekeeping_includes_day_retention(self) -> None:
        result = self.lm.daily_housekeeping()
        self.assertIn("raderade_dagar", result)

    def test_corrupt_day_lines_skipped(self) -> None:
        day = self._fyll()
        path = self.lm.day_file_path(day)
        with path.open("a", encoding="utf-8") as handle:
            handle.write("{OGILTIG\n")
        self.assertEqual(len(self.lm.load_day(day)), 5)


class DagLoggGuiTests(unittest.TestCase):
    """Loggar-fliken: dag-/nivå-/sökval + sammanfattning + export."""

    def test_gui_has_advanced_controls(self) -> None:
        for fragment in (
            "logg_dag_combo", "logg_niva_combo", "logg_sok",
            "_export_logg_day", "_render_logg_day", "_populate_logg_days",
            "logg_sammanfattning", "Sök i loggen…", "💾 Exportera",
        ):
            self.assertIn(fragment, QT_SOURCE)

    def test_retention_setting_wired(self) -> None:
        self.assertIn("log_retention_days", QT_SOURCE)
        self.assertIn('"log_retention_days"', (
            ROOT / "Script" / "settings_store.py"
        ).read_text(encoding="utf-8"))
        self.assertIn("log_retention_spin", QT_SOURCE)

    def test_categories_at_call_sites(self) -> None:
        for kategori in ("START", "PDF", "UTSKRIFT", "LOGO"):
            self.assertIn(f'kategori="{kategori}"', QT_SOURCE)

    def test_housekeeping_passes_retention(self) -> None:
        self.assertIn("daily_housekeeping(\n", QT_SOURCE.replace(
            "            ", "\n"
        )) or self.assertIn("daily_housekeeping(", QT_SOURCE)


if __name__ == "__main__":
    unittest.main()


class LayoutV112Tests(unittest.TestCase):
    """v1.12.0: layout-anpassning — QSplitter, logotyp-header, tooltips."""

    def test_splitter_between_panels(self) -> None:
        for fragment in (
            "QSplitter(Qt.Orientation.Horizontal)",
            "setChildrenCollapsible(False)",
            "_on_splitter_moved", "splitter_sizes",
        ):
            self.assertIn(fragment, QT_SOURCE)

    def test_splitter_persisted_in_settings(self) -> None:
        self.assertIn('"splitter_sizes"', (
            ROOT / "Script" / "settings_store.py"
        ).read_text(encoding="utf-8"))
        self.assertIn("splitterMoved.connect", QT_SOURCE)

    def test_brand_header_in_left_panel(self) -> None:
        # Logotypen syns i appen (40px ikon + namn överst i panelen)
        self.assertIn("app_logotyp_128.png", QT_SOURCE)
        self.assertIn("Pärmetikett Generator", QT_SOURCE)
        self.assertIn("QPixmap(str(logo_file))", QT_SOURCE)

    def test_left_panel_resizable_not_fixed(self) -> None:
        self.assertIn("setMinimumWidth(330)", QT_SOURCE)
        self.assertNotIn("setFixedWidth(330)", QT_SOURCE)

    def test_splitter_handle_styled(self) -> None:
        self.assertIn("QSplitter::handle", QT_SOURCE)
        self.assertIn("QSplitter::handle:hover", QT_SOURCE)


class KopieraDagensLoggarTests(unittest.TestCase):
    """v1.19.4: kopiera alla kvarvarande ej åtgärdade fel + alla dagens loggar (endast idag)."""

    def test_copies_all_unresolved_errors_and_only_all_of_todays_logs(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            mgr = loggar.LogManager(Path(td) / "Loggar")
            today = datetime.now().strftime("%Y-%m-%d")
            yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

            # Dagens händelser + fel som åtgärdas vs fel som kvarstår
            mgr.log_app("App startad idag", kategori="START")
            mgr.log_app("Varning idag vid utskrift", nivå="VARNING", kategori="UTSKRIFT")
            mgr.log_error("PDF_CREATE", "Kunde inte skriva till låst fil idag")
            mgr.log_error("FIXED_ERR", "Tillfälligt fel som sedan åtgärdades")
            mgr.resolve_error("FIXED_ERR")

            # Extra rad från idag i app_log.jsonl → ska med!
            app_rows = mgr._read(mgr.app_path)
            app_rows.append({
                "ts": f"{today} 23:59:01",
                "nivå": "INFO",
                "kategori": "EXTRA",
                "meddelande": "Extra rad i live-applogg idag",
            })
            # Gårdagens rad i app_log.jsonl → får EJ med!
            app_rows.insert(0, {
                "ts": f"{yesterday} 21:00:00",
                "nivå": "INFO",
                "kategori": "IGAR",
                "meddelande": "GARDAGENS_APPLOGG_SKA_EJ_MED",
            })
            mgr._write(mgr.app_path, app_rows)

            # Gårdagens daglogg + gårdagens arkiv → får EJ med!
            mgr._write(
                mgr.day_file_path(yesterday),
                [{"ts": f"{yesterday} 14:00:00", "nivå": "INFO", "meddelande": "GARDAGENS_DAGLOGG_SKA_EJ_MED"}],
            )
            mgr._write(
                mgr.arkiv_dir / f"fel_log_{yesterday}.jsonl",
                [{"ts": f"{yesterday} 22:10:00", "nivå": "FEL", "kod": "OLD_ARCH", "meddelande": "ARKIVFEL_SKA_EJ_MED"}],
            )

            # Kvarvarande ej åtgärdat fel i fel_log.jsonl från igår → SKA MED!
            fel_rows = mgr._read(mgr.fel_path)
            fel_rows.append({
                "ts": f"{yesterday} 10:00:00",
                "nivå": "FEL",
                "kod": "UNRESOLVED_FROM_YESTERDAY",
                "antal": 2,
                "meddelande": "Kvarvarande ej åtgärdat fel sedan igår",
            })
            mgr._write(mgr.fel_path, fel_rows)

            txt = mgr.format_todays_logs_text(app_version="1.19.4")
            self.assertIn("KVARVARANDE EJ ÅTGÄRDADE FEL", txt)
            self.assertIn("v1.19.4", txt)

            # 1) Båda kvarvarande ej åtgärdade fel är med, men åtgärdat fel är borta ur fellogg-sektionen:
            fel_section = txt.split("=== 2. ALLA DAGENS LOGGRADER")[0]
            self.assertIn("[PDF_CREATE]", fel_section)
            self.assertIn("[UNRESOLVED_FROM_YESTERDAY]", fel_section)
            self.assertIn("Kvarvarande ej åtgärdat fel sedan igår", fel_section)
            self.assertNotIn("[FIXED_ERR]", fel_section)

            # 2) Alla dagens loggrader är med (inkl. den som loggades innan FIXED_ERR åtgärdades):
            day_section = txt.split("=== 2. ALLA DAGENS LOGGRADER")[1]
            self.assertIn("App startad idag", day_section)
            self.assertIn("Varning idag vid utskrift", day_section)
            self.assertIn("Extra rad i live-applogg idag", day_section)
            self.assertEqual(day_section.count("App startad idag"), 1)

            # 3) INGA gårdagsloggar eller arkivfiler får finnas med:
            self.assertNotIn("GARDAGENS_APPLOGG_SKA_EJ_MED", txt)
            self.assertNotIn("GARDAGENS_DAGLOGG_SKA_EJ_MED", txt)
            self.assertNotIn("ARKIVFEL_SKA_EJ_MED", txt)
            self.assertNotIn("ARKIVERADE LOGGAR", txt)

            # Även bakåtkompatibel wrapper ignorerar äldre dag/filter:
            txt_alias = mgr.format_all_logs_text(
                selected_day=yesterday,
                app_version="1.19.4",
                filter_level="FEL",
                search_query="inget_som_matchar",
            )
            self.assertIn("[UNRESOLVED_FROM_YESTERDAY]", txt_alias)
            self.assertIn("App startad idag", txt_alias)
            self.assertNotIn("GARDAGENS_DAGLOGG_SKA_EJ_MED", txt_alias)

    def test_format_todays_logs_redacts_home_paths_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            mgr = loggar.LogManager(Path(td) / "Loggar")
            mgr.log_error(
                "PATH_TEST",
                r"Kunde inte läsa C:\Users\hemlig_anvandare\Documents\test.pdf "
                "eller /home/hemlig_anvandare/test.pdf",
            )
            txt = mgr.format_todays_logs_text(app_version="1.19.3")
            self.assertNotIn("hemlig_anvandare", txt)

    def test_copy_todays_logs_wired_across_gui_and_admin_panel(self) -> None:
        from Script import ikoner as IkonerModule

        self.assertIn("copy_logs", IkonerModule.ICON_SVGS)
        self.assertEqual(
            IkonerModule.TEXT_TO_ICON.get("📋 Kopiera dagens loggar"),
            "copy_logs",
        )
        for fragment in (
            "def copy_all_logs_clicked(self) -> None:",
            "format_todays_logs_text(",
            "QApplication.clipboard()",
            'setShortcut("Ctrl+Shift+C")',
            '"📋 Kopiera dagens loggar": "📋 Copy today\'s logs"',
        ):
            self.assertIn(fragment, QT_SOURCE, fragment)
        self.assertGreaterEqual(
            QT_SOURCE.count("📋 Kopiera dagens loggar"), 5
        )


class AiryLayoutV1200Tests(unittest.TestCase):
    """v1.20.0: luftig kortlayout, 2-kolumnskort, vertikal logg-splitter & synkad Antal-spin."""

    def test_qss_has_rubrik_rows_card_and_spacious_groupbox_padding(self) -> None:
        for expected in (
            "QLabel#rubrik",
            "QFrame#rowsCard",
            "padding: 20px 16px 14px 16px;",
            "border-radius: 12px;",
        ):
            self.assertIn(expected, QT_SOURCE, expected)

    def test_generator_has_synced_antal_spin_and_rows_card(self) -> None:
        for expected in (
            "self.antal_gen_spin = ParmSpinBox()",
            "def _sync_antal_spins(self, val: int)",
            'rows_card.setObjectName("rowsCard")',
            "self.rows_layout.setSpacing(10)",
        ):
            self.assertIn(expected, QT_SOURCE, expected)

    def test_settings_help_and_logs_use_balanced_multi_column_and_splitter_layout(self) -> None:
        for expected in (
            "Underhåll, säkerhetskopia & felsökning",
            "Snabbverktyg & support",
            "QSplitter(Qt.Orientation.Vertical)",
        ):
            self.assertIn(expected, QT_SOURCE, expected)
