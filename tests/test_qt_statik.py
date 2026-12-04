"""Statisk Qt-audit (alltid körbar — även i miljöer utan PySide6).

folder.py är sedan v1.6.0 Qt-appen (tkinter ersatt) och kan inte
importeras här (PySide6 kräver libGL som sandboxen saknar) — därför
analyseras KÄLLKODEN med AST/strängsökning. På Windows körs dessutom
riktiga offscreen-Qt-tester.
"""

from __future__ import annotations

import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QT_SOURCE = (ROOT / "folder.py").read_text(encoding="utf-8")
TREE = ast.parse(QT_SOURCE)
LAUNCHER_SOURCE = (ROOT / "folder_qt.py").read_text(encoding="utf-8")


class FolderQtStrukturTests(unittest.TestCase):
    """Qt-versionen ska spegla tkinter-versionens layout och funktioner."""

    def test_file_parses(self) -> None:
        self.assertTrue(TREE)

    def test_mainwindow_class_exists(self) -> None:
        classes = [
            node.name for node in ast.walk(TREE)
            if isinstance(node, ast.ClassDef)
        ]
        self.assertIn("MainWindow", classes)

    def test_same_tabs_as_tkinter_version(self) -> None:
        for text in ("Generator", "Hjälp", "Loggar"):
            self.assertIn(f'"{text}"', QT_SOURCE)

    def test_same_buttons_as_tkinter_version(self) -> None:
        for text in (
            "📄 SKAPA PDF",
            "🗂 Skapa arkivindex (A4)",
            "⬇️ Sök uppdatering",
            "🕒 Auto-uppdatering 00:00 varje dag",
            "🚀 Autostart vid inloggning",
            "⭐ Använd appens logotyp (vektor)",
            "🧾 Skapa BÅDA (1 & 2 per månad)",
            "🖨 Skriv ut direkt",
        ):
            self.assertIn(text, QT_SOURCE, f"Saknad knapptext: {text}")

    def test_qss_uses_logotype_colors(self) -> None:
        # Logotypens djupblå + orange finns i QSS-designen.
        self.assertIn("#1E3A5F", QT_SOURCE)
        self.assertIn("#F6A03C", QT_SOURCE)

    def test_reuses_all_script_modules(self) -> None:
        for module in (
            "label", "logotyp", "settings_store", "verifikat",
            "arkivindex", "streckkod", "loggar", "skarm", "updater",
            "autostart",
        ):
            self.assertIn(f"{module} as", QT_SOURCE, f"Modulen {module} saknas")

    def test_core_gui_functions_exist(self) -> None:
        methods = [
            node.name for node in ast.walk(TREE)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        for name in (
            "create_pdf", "create_verifikat_pdf", "create_verifikat_both",
            "create_arkivindex_pdf", "_included_texts", "_barcode_text_for",
            "update_label_fields", "check_updates_clicked",
            "_schedule_auto_update", "_trigger_auto_update",
            "_on_autostart_toggled", "_refresh_loggar",
            "_clear_selected_errors", "choose_logo", "use_app_logo",
        ):
            self.assertIn(name, methods, f"Metoden {name} saknas")

    def test_no_terminal_window_helpers(self) -> None:
        # §9: pythonw-skydd FÖRST i modulen (innan andra imports används)
        # och CREATE_NO_WINDOW ligger i logotyp._run (skanning).
        self.assertLess(
            QT_SOURCE.find("ensure_no_console_streams()"),
            QT_SOURCE.find("from Script import ("),
        )
        logotyp_source = (ROOT / "Script" / "logotyp.py").read_text(
            encoding="utf-8"
        )
        self.assertIn("CREATE_NO_WINDOW", logotyp_source)

    def test_start_geometry_uses_skarm_module(self) -> None:
        # §11: max höjd-läge via samma geometri-logik som tkinter-versionen
        self.assertIn("compute_start_geometry", QT_SOURCE)
        self.assertIn("availableGeometry", QT_SOURCE)

    def test_sorting_and_moving_table(self) -> None:
        # §10: inbyggd sortering + kolumnflyttning i Loggar-tabellen
        self.assertIn("setSortingEnabled(True)", QT_SOURCE)
        self.assertIn("setSectionsMovable(True)", QT_SOURCE)

    def test_autostart_uses_pythonw(self) -> None:
        autostart_source = (ROOT / "Script" / "autostart.py").read_text(
            encoding="utf-8"
        )
        self.assertIn("pythonw.exe", autostart_source)
        self.assertIn("CurrentVersion\\Run", autostart_source)

    def test_settings_has_autostart_compatible_keys(self) -> None:
        # §4: ingen gamla nyckel borttagen; auto_update_daily finns i båda
        settings_source = (ROOT / "Script" / "settings_store.py").read_text(
            encoding="utf-8"
        )
        for key in (
            "auto_update_daily", "verifikat_period", "verifikat_language",
            "barcode_labels", "corner_marks", "logo_contrast", "label_type",
        ):
            self.assertIn(f'"{key}"', settings_source)

    def test_folder_py_is_qt_no_tkinter_left(self) -> None:
        """v1.6.0: tkinter är ERSATT — folder.py ska ha noll tkinter."""
        self.assertNotIn("import tkinter", QT_SOURCE)
        self.assertNotIn("ttkthemes", QT_SOURCE)
        self.assertIn("PySide6", QT_SOURCE)
        self.assertIn("QMainWindow", QT_SOURCE)

    def test_combobox_selection_wired(self) -> None:
        """Qt-sätt att binda val: currentTextChanged (inte ttk-signaler)."""
        self.assertGreaterEqual(QT_SOURCE.count("currentTextChanged"), 2)

    def test_launcher_keeps_old_paths_working(self) -> None:
        """folder_qt.py = kompatibel startare → folder.main() (gamla
        genvägar/autostart pekar dit)."""
        self.assertIn("from folder import main", LAUNCHER_SOURCE)
        self.assertIn("main()", LAUNCHER_SOURCE)

    def test_requirements_declare_pyside6(self) -> None:
        """§4: PySide6 deklarerat; tkinter-ttd-ttkthemes borttaget."""
        req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn("PySide6", req)
        self.assertNotIn("ttkthemes", req)


class MenyOchStodTests(unittest.TestCase):
    """Menyer (Uppdatera + Hjälp & Stöd) + TaskBord-mönstret för stöd."""

    def test_menus_exist(self) -> None:
        self.assertIn('addMenu("&Uppdatera")', QT_SOURCE)
        self.assertIn('addMenu("💖 &Donera / Stöd")', QT_SOURCE)
        self.assertIn('addMenu("&Hjälp & Stöd")', QT_SOURCE)

    def test_support_menu_and_links(self) -> None:
        self.assertIn("Stöd Pärmetikett Generator…", QT_SOURCE)
        self.assertIn("_show_support_dialog", QT_SOURCE)
        self.assertIn("Visa donationsuppgifter…", QT_SOURCE)
        self.assertIn("paypal.me/Rickard3dPrint", QT_SOURCE)
        self.assertIn("ko-fi.com/tokke2", QT_SOURCE)
        self.assertIn("github.com/Tokke2/P-rm", QT_SOURCE)

    def test_support_opens_in_browser(self) -> None:
        # Länkar öppnas i standardwebbläsaren (QDesktopServices), inte
        # i appen — TaskBord-mönstret.
        self.assertIn("QDesktopServices.openUrl", QT_SOURCE)

    def test_context_menu_on_window(self) -> None:
        self.assertIn("customContextMenuRequested", QT_SOURCE)
        self.assertIn("_show_context_menu", QT_SOURCE)

    def test_menu_syncs_with_checkboxes(self) -> None:
        # Toggle-actions dubbelbinds till checkboxarna (ensam sanningskälla).
        self.assertIn("self.act_auto_update.setChecked", QT_SOURCE)
        self.assertIn("self.act_autostart.setChecked", QT_SOURCE)

    def test_about_shows_version(self) -> None:
        self.assertIn("read_installed_version", QT_SOURCE)
        self.assertIn("Om Pärmetikett Generator", QT_SOURCE)

    def test_support_md_exists_and_adapted(self) -> None:
        support_path = ROOT / "SUPPORT.md"
        self.assertTrue(support_path.is_file())
        text = support_path.read_text(encoding="utf-8")
        for fragment in (
            "Stöd Pärmetikett Generator",
            "paypal.me/Rickard3dPrint",
            "ko-fi.com/tokke2",
            "github.com/Tokke2/P-rm",
            "gratis, reklamfri",
            "Betalning och integritet",
        ):
            self.assertIn(fragment, text)
        # Mallens TaskBord-egennamn ska vara bortanpassade:
        self.assertNotIn("TaskBord", text)
        self.assertNotIn("Thunderbird", text)

    def test_readme_links_support_md(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("SUPPORT.md", readme)
        self.assertIn("Stöd Pärmetikett Generator", readme)
        self.assertIn("paypal.me/Rickard3dPrint", readme)
        self.assertIn("ko-fi.com/tokke2", readme)


class QtImportTackningTests(unittest.TestCase):
    """P0-regression v1.7.2: alla Qt-namn som ANVÄNDS måste importeras.

    v1.7.0-krisen: en import-redigering rapporterade 'success' men QAction/
    QMenu/QDesktopServices/QUrl kom aldrig in i folder.py — py_compile
    hittar inte NameError och smoke-testet skippar i sandbox (libGL).
    Denna AST-audit körs ALLTID och fångar undefined Qt-namn statiskt.
    """

    def _imported_qt_names(self) -> set:
        imported = set()
        for node in ast.walk(TREE):
            if (isinstance(node, ast.ImportFrom) and node.module
                    and node.module.startswith("PySide6")):
                for alias in node.names:
                    imported.add(alias.asname or alias.name)
        return imported

    def test_every_qt_name_used_is_imported(self) -> None:
        imported = self._imported_qt_names()
        used = {
            node.id for node in ast.walk(TREE)
            if isinstance(node, ast.Name) and node.id.startswith("Q")
        }
        missing = sorted(used - imported)
        self.assertEqual(
            missing, [],
            "Qt-namn använda men ej importerade (NameError i kö): "
            + ", ".join(missing),
        )

    def test_meny_namn_importerades(self) -> None:
        """De fyra namn som v1.7.0-menyerna behöver — explicit vakt."""
        imported = self._imported_qt_names()
        for name in ("QAction", "QMenu", "QDesktopServices", "QUrl"):
            self.assertIn(name, imported)

    def test_pyflakes_undefined_names(self) -> None:
        """Om pyflakes finns: noll undefined names i folder.py (hela
        namntäckningen, inte bara Qt). Skippar annars."""
        try:
            from pyflakes.api import check
            from pyflakes.reporter import Reporter
        except ImportError:
            self.skipTest("pyflakes saknas i miljön")
        import io
        out = io.StringIO()
        check(QT_SOURCE, "folder.py", Reporter(out, out))
        # Endast undefined names är kraschklassen; 'imported but unused'
        # är ofarliga (t.ex. BarcodeModule som dokumentation).
        problems = [
            line for line in out.getvalue().splitlines()
            if "undefined name" in line
        ]
        self.assertEqual(
            problems, [],
            "pyflakes hittade undefined names (NameError i kö)",
        )


    def test_qt_names_in_correct_modules(self) -> None:
        """P0-regression v1.7.3: Qt-namn måste importeras från RÄTT modul
        (QUrl bor i QtCore, inte QtGui — ImportError på Windows).

        Sanningskälla = PySide6:s .pyi-stubbar (textfiler — validerar
        även där libGL saknar riktig GUI-import). Skippar om stubbar
        saknas i miljön.
        """
        try:
            import PySide6
        except ImportError:
            self.skipTest("PySide6 saknas i miljön")
        stub_root = Path(PySide6.__file__).resolve().parent
        stubs = {}
        for mod in ("QtCore", "QtGui", "QtWidgets"):
            stub_path = stub_root / f"{mod}.pyi"
            if not stub_path.is_file():
                self.skipTest("PySide6-stubbar saknas")
                return
            stubs[mod] = set(re.findall(
                r"^(?:class|def) (\w+)",
                stub_path.read_text(encoding="utf-8", errors="ignore"),
                re.MULTILINE,
            ))
        for node in ast.walk(TREE):
            if (isinstance(node, ast.ImportFrom) and node.module
                    and node.module.startswith("PySide6.")):
                mod = node.module.split(".")[1]
                for alias in node.names:
                    self.assertIn(
                        alias.name, stubs.get(mod, set()),
                        f"{alias.name} finns INTE i PySide6.{mod} "
                        "(fel modul → ImportError på Windows)",
                    )


class V1_8FunktionerTests(unittest.TestCase):
    """v1.8.0: tray (#1), skriv ut (#2), separata PDF:er (#5), GUI-språk
    (#7), settings-diagnos (#9), mushjul på omarkerade rullgardiner,
    start utan terminal (vbs + skrivbordsgenväg)."""

    def test_wheel_only_on_focused_widgets(self) -> None:
        # v1.15.8 (användarönskemål): mushjul ändrar ENDAST aktivt
        # markerade fält — Parm-subklasserna vaktar hasFocus + ignore.
        self.assertIn("class ParmComboBox(QComboBox)", QT_SOURCE)
        self.assertIn("class ParmSpinBox(QSpinBox)", QT_SOURCE)
        self.assertNotIn("Qt.WheelFocus", QT_SOURCE)
        self.assertEqual(
            QT_SOURCE.count("Qt.FocusPolicy.StrongFocus"), 2,
            "båda Parm-klasserna ska använda StrongFocus",
        )
        self.assertEqual(
            QT_SOURCE.count("QComboBox("), 0,
            "ingen rå QComboBox-användning (använd ParmComboBox)",
        )
    def test_tray_icon(self) -> None:
        self.assertIn("QSystemTrayIcon", QT_SOURCE)
        self.assertIn("isSystemTrayAvailable()", QT_SOURCE)
        self.assertIn("setContextMenu", QT_SOURCE)
        self.assertIn("Avsluta", QT_SOURCE)
        self.assertIn("_tray_notify", QT_SOURCE)

    def tray_close_event(self) -> None:  # namnbeskydd — körs via testet nedan
        pass

    def test_minimize_to_tray_checkbox_and_close(self) -> None:
        self.assertIn("minimize_to_tray", QT_SOURCE)
        self.assertIn("Minimera till systemfältet vid stängning", QT_SOURCE)
        self.assertIn("event.ignore()", QT_SOURCE)
        self.assertIn("Minimerad till systemfältet", QT_SOURCE)

    def test_print_directly(self) -> None:
        self.assertIn("🖨 Skriv ut direkt", QT_SOURCE)
        self.assertIn('os.startfile(str(out_path), "print")', QT_SOURCE)
        self.assertIn("print_after", QT_SOURCE)

    def test_separate_row_pdfs(self) -> None:
        self.assertIn("separate_rows_check", QT_SOURCE)
        self.assertIn("separate_row_pdfs", QT_SOURCE)
        self.assertIn("Separata PDF:er skapade", QT_SOURCE)

    def test_gui_language_switch(self) -> None:
        self.assertIn("_I18N", QT_SOURCE)
        self.assertIn("_I18N_REVERSE", QT_SOURCE)
        self.assertIn("def apply_language", QT_SOURCE)
        self.assertIn("_switch_language", QT_SOURCE)
        self.assertIn("🌍 Språk / Language", QT_SOURCE)
        # Minst 40 statiska texter översatta (sv→en)
        import ast as _ast
        match = _ast.parse(QT_SOURCE)
        for node in _ast.walk(match):
            if isinstance(node, _ast.Assign):
                for target in node.targets:
                    if getattr(target, "id", "") == "_I18N":
                        count = sum(1 for k in node.value.keys
                                    if isinstance(k, _ast.Constant))
                        self.assertGreaterEqual(count, 40)
        settings_src = (ROOT / "Script" / "settings_store.py").read_text(
            encoding="utf-8"
        )
        self.assertIn('"gui_language"', settings_src)

    def test_settings_diagnosis_wired(self) -> None:
        self.assertIn("diagnose_settings()", QT_SOURCE)
        settings_src = (ROOT / "Script" / "settings_store.py").read_text(
            encoding="utf-8"
        )
        self.assertIn("def diagnose_settings", settings_src)
        self.assertIn("SETTINGS_BAK_PATH", settings_src)
        self.assertIn("tmp.replace(path)", settings_src)  # atomisk sparning

    def test_desktop_shortcut_and_vbs(self) -> None:
        # Skrivbordsgenväg via PowerShell (utan konsol-blink)
        self.assertIn("CreateShortcut", QT_SOURCE)
        self.assertIn("GetFolderPath('Desktop')", QT_SOURCE)
        self.assertIn("CREATE_NO_WINDOW", QT_SOURCE)
        # Levererad dubbelklicks-startare
        vbs = ROOT / "Starta_Parmetikett.vbs"
        self.assertTrue(vbs.is_file())
        vbs_text = vbs.read_text(encoding="utf-8")
        self.assertIn("pythonw.exe", vbs_text)
        self.assertIn("folder.py", vbs_text)
        self.assertIn(", 0, False", vbs_text)

    def test_current_settings_persists_new_keys(self) -> None:
        for key in ("minimize_to_tray", "separate_row_pdfs", "gui_language"):
            self.assertIn(key, QT_SOURCE)


class P0_1_8_1Tests(unittest.TestCase):
    """P0-regression v1.8.1: QGroupBox har title()/setTitle() — inte
    text()/setText(). apply_language kraschade vid språktillämpning."""

    def test_groupbox_uses_title_api(self) -> None:
        self.assertIn("elif isinstance(widget, QGroupBox):", QT_SOURCE)
        self.assertIn("widget.setTitle(mapping[text])", QT_SOURCE)
        self.assertIn("widget.title()", QT_SOURCE)
        # QLabel/QCheckBox-körs med text(); QGroupBox är SEPARAT gren
        self.assertIn(
            "(QCheckBox, QRadioButton, QPushButton, QLabel)", QT_SOURCE
        )

    def test_settings_groupbox_translatable(self) -> None:
        self.assertIn('"Inställningar"', QT_SOURCE)
        self.assertIn("Inställningar", QT_SOURCE)


class DesignTests(unittest.TestCase):
    """v1.9.0: modern design — snyggare/enklare/proffsigare GUI."""

    def test_qss_modern_system(self) -> None:
        """QSS innehåller moderna byggstenar (kort, fokus, tooltip)."""
        self.assertIn("QGroupBox::title", QT_SOURCE)
        self.assertIn("border-radius: 10px", QT_SOURCE)
        self.assertIn(":focus", QT_SOURCE)
        self.assertIn("QToolTip", QT_SOURCE)
        self.assertIn("QMenuBar::item:selected", QT_SOURCE)
        self.assertIn("QMenu::item:selected", QT_SOURCE)
        self.assertIn("alternate-background-color", QT_SOURCE)
        self.assertIn("QTabBar::tab:selected", QT_SOURCE)
        self.assertIn("QPushButton#accent", QT_SOURCE)
        # Brandfärgerna kvar i paletten (ägna konstanter):
        self.assertIn('#1E3A5F', QT_SOURCE)
        self.assertIn('#F6A03C', QT_SOURCE)

    def test_no_dev_suffixes_in_gui(self) -> None:
        """Enklare UI: inga utvecklar-suffix i synliga etiketter."""
        for fragment in ("(#1)", "(#2)", "(#16)", "(#22)", "(REQ-K4)"):
            self.assertNotIn(
                fragment, QT_SOURCE,
                f"Dev-suffix {fragment} ska inte synas i GUI-texter",
            )

    def test_clean_window_title_and_app_icon(self) -> None:
        # Årtal i fönstertitel = brus; ikon i aktivitetsfältet = proffs.
        self.assertIn('self.setWindowTitle("Pärmetikett Generator")', QT_SOURCE)
        self.assertIn("app.setWindowIcon", QT_SOURCE)

    def test_simpler_layout_details(self) -> None:
        # Antal etiketter = horisontell rad; logg-tabellen ränder.
        self.assertIn("antal_row = QHBoxLayout()", QT_SOURCE)
        self.assertIn("setAlternatingRowColors(True)", QT_SOURCE)

    def test_wheel_focus_still_active(self) -> None:
        # Design-uppdateringen fick inte tappa mushjuls-funktionen.
        self.assertIn("class ParmComboBox(QComboBox)", QT_SOURCE)
        self.assertIn("class ParmSpinBox(QSpinBox)", QT_SOURCE)
        self.assertIn("if self.hasFocus():", QT_SOURCE)


if __name__ == "__main__":
    unittest.main()
