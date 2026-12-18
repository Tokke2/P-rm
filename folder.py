# Fil: folder.py — Pärmetikett Generator i Qt6 (PySide6)
# © Copyright Tokke2 {get_copyright_year()} - All rights reserved
#
# ERSÄTTER tkinter-GUI:t (v1.6.0): detta är nu appens ENDASTE gränssnitt,
# byggt på Qt6 med samma layout som tidigare:
#   * Naturlig hög-DPI-skärpa (Qt6 skalar automatiskt — skarp text, §11)
#   * QSS-design i logotypens färger (djupblå #1E3A5F + orange #F6A03C)
#   * Loggar-tabell med INBYGGD sortering (klick) och kolumnflyttning
#     (dra) enligt §10
#   * Autostart vid inloggning (Script/autostart.py, pythonw — §9)
#   * Auto-uppdatering 00:00 varje dag
#   * Utan terminalfönster: starta med pythonw.exe (§9)
#
# Alla beräkningsmoduler är GUI-oberoende och återanvänds oförändrat:
#   Script/{label, logotyp, verifikat, arkivindex, streckkod, loggar,
#           skarm, updater, autostart, settings_store}.py
#
# Kör: python folder.py   (kräver: python -m pip install PySide6)
# folder_qt.py är ett kompatibelt startskript (gamla genvägar/autostart
# pekar dit) som bara anropar folder.main().

from __future__ import annotations

import os
import queue
import re
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from Script import skarm as SkarmModule

# §9: pythonw startar utan stdout/stderr — skydda print FÖRST av allt.
SkarmModule.ensure_no_console_streams()

# v1.22.0: använd alltid systemets Python + autoinstallera/läk saknade tillägg
# (inkl. msvc-runtime & DLL-sökvägar för QtCore på Windows) FÖRE import av Qt6.
from Script import tillagg as TillaggModule

TillaggModule.bootstrap_runtime(
    app_root=Path(__file__).resolve().parent,
    script_path=Path(__file__).resolve(),
)

try:
    from PySide6.QtCore import QSize, QTimer, QUrl, Qt
    from PySide6.QtGui import (
        QAction, QDesktopServices, QFont, QIcon, QPixmap,
    )
    from PySide6.QtWidgets import (
        QApplication, QCheckBox, QComboBox, QFileDialog, QFrame,
        QGridLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel,
        QLineEdit,
        QListWidget, QMainWindow, QMenu, QMessageBox, QPlainTextEdit,
        QPushButton,
        QRadioButton, QScrollArea, QSpinBox, QStatusBar, QSplitter,
        QSystemTrayIcon,
        QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
    )
except ImportError as exc:  # tydligt fel om autoinstallationen ej kunde nå PyPI
    raise SystemExit(
        "PySide6 kunde inte laddas efter automatisk reparation.\n"
        "Kontrollera internetanslutningen eller kör med systemets Python:\n"
        "  python -m pip install --upgrade msvc-runtime PySide6\n"
        f"Logg: {Path(__file__).resolve().parent / 'Loggar' / 'tillagg_install.log'}\n"
        f"(originalfel: {exc})"
    ) from exc

from Script import (
    appbrand as BrandModule,
    arkivindex as ArkivindexModule,
    diagnostik as DiagnostikModule,
    autostart as AutostartModule,
    gui_helpers as GuiHelpersModule,
    ikoner as IkonerModule,
    label as LabelModule,
    loggar as LoggModule,
    logotyp as LogoModule,
    lokal_backup as LokalBackupModule,
    settings_store as SettingsModule,
    sjalvlakning as SjalvlakningModule,
    streckkod as BarcodeModule,
    updater as UpdaterModule,
    verifikat as VerifikatModule,
)

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

# ──────────────────────────────────────────────────────────
# KONSTANTER (samma som tkinter-versionen)
# ──────────────────────────────────────────────────────────
BINDER_SMALL_WIDTH = 41 * mm
BINDER_THICK_WIDTH = 57 * mm
BINDER_HEIGHT = 64 * mm
PDF_SIDE_MARGIN = 10 * mm
PDF_TOP_MARGIN = 10 * mm
PDF_SPACING = 5 * mm
A4_WIDTH, A4_HEIGHT = A4

CUT_LINE_COLOR = "#B0B7C0"        # grå klipplinje
PRIMARY = "#1E3A5F"               # logotypens djupblå
PRIMARY_LIGHT = "#2C5282"
ACCENT = "#F6A03C"                # logotypens orange
BG = "#F4F6F9"

DEFAULT_LOGO_FOLDER = Path(__file__).parent / "Logotyp"
ASSETS_FOLDER = Path(__file__).parent / "assets"
ICONS_FOLDER = ASSETS_FOLDER / "ikoner"
APP_LOGOTYP_SVG = ASSETS_FOLDER / "app_logotyp.svg"
APP_LOGOTYP_ICON = ASSETS_FOLDER / "app_logotyp_512.png"
APP_LOGOTYP_ICO = ASSETS_FOLDER / "app_logotyp.ico"

# Stöd (frivilligt — appen är gratis och reklamfri, inga konton krävs)
SUPPORT_LINKS = (
    ("Donera via PayPal", "https://paypal.me/Rickard3dPrint"),
    ("Bjud på en kaffe via Ko-fi", "https://ko-fi.com/tokke2"),
)
GITHUB_PROJECT = "https://github.com/Tokke2/P-rm"
GITHUB_ISSUES = GITHUB_PROJECT + "/issues"
APP_ROOT = Path(__file__).resolve().parent
DESKTOP_SHORTCUT_NAME = "Pärmetikett Generator.lnk"

# ── Mushjul ändrar ENDAST aktivt markerade fält (v1.15.8) ──
# Användarönskemål: textfält/rullgardiner ska EJ reagera på musscroll
# om de inte är aktivt markerade (klickade i). Regeln: StrongFocus +
# wheelEvent-vakt — utan fokus ignoreras hjulet (event.ignore()) så
# omgivande scroll-område rullar i stället; MED fokus ändras värdet
# som vanligt. (Ångrar bekvämligheten från v1.8.0 med medveten vilja.)
class ParmComboBox(QComboBox):
    """Rullgardin: mushjul ändrar värdet ENDAST vid aktiv markering."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def wheelEvent(self, event) -> None:  # noqa: N802 (Qt-API)
        if self.hasFocus():
            super().wheelEvent(event)
        else:
            event.ignore()


class ParmSpinBox(QSpinBox):
    """Spinbox: mushjul ändrar värdet ENDAST vid aktiv markering."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def wheelEvent(self, event) -> None:  # noqa: N802 (Qt-API)
        if self.hasFocus():
            super().wheelEvent(event)
        else:
            event.ignore()


# ── GUI-språk sv/en (#7) & Tema (v1.21.0) ────────────────
# Svenska = källtexter. _I18N mappar sv→en; apply_language() går igenom
# alla widgets och översätter statiska texter (fungerar live, utan omstart).
CURRENT_LANGUAGE = "sv"
VALID_THEMES = ("light", "office", "dark")
CURRENT_THEME = "light"

THEME_LABELS_SV = {
    "light": "Ljust (standard)",
    "office": "Mjukt kontorstema",
    "dark": "Mörkt tema",
}

_I18N: dict = {
    # Flikar
    "Hjälp": "Help",
    "Loggar": "Logs",
    # Menyer
    "&Uppdatera": "&Update",
    "⬇️ Sök uppdatering nu": "⬇️ Check for updates now",
    "&Hjälp & Stöd": "&Help & Support",
    "💖 &Donera / Stöd": "💖 &Donate / Support",
    "💖 Stöd Pärmetikett Generator…": "💖 Support Pärmetikett Generator…",
    "💖 Visa donationsuppgifter…": "💖 Show donation details…",
    "💖 Stöd / Donera": "💖 Support / Donate",
    "🔄 Dubbelsidig rygglapp (innehåll på baksidan)":
        "🔄 Double-sided spine label (contents on back)",
    "📦 Säkerhetskopiera lokal data (ZIP)":
        "📦 Back up local data (ZIP)",
    "📥 Återställ lokal backup (ZIP)…":
        "📥 Restore local backup (ZIP)…",
    "📋 Kopiera dagens loggar": "📋 Copy today's logs",
    "📋 Kopiera alla loggar": "📋 Copy all logs",
    "Antal:": "Count:",
    "Underhåll, säkerhetskopia & felsökning":
        "Maintenance, backup & troubleshooting",
    "Snabbverktyg & support": "Quick tools & support",
    "▸ Avancerade vektorverktyg": "▸ Advanced vector tools",
    "▾ Avancerade vektorverktyg": "▾ Advanced vector tools",
    "☑ Markera alla": "☑ Select all",
    "☐ Avmarkera alla": "☐ Deselect all",
    "📋 Klistra in lista": "📋 Paste list",
    "🗑 Rensa rader": "🗑 Clear rows",
    "↩ Ångra": "↩ Undo",
    "🌓 Tema": "🌓 Theme",
    "🌓 Tema / Theme": "🌓 Theme",
    "Tema:": "Theme:",
    "Ljust (standard)": "Light (default)",
    "Mjukt kontorstema": "Soft office",
    "Mörkt tema": "Dark theme",
    "Donera via PayPal": "Donate via PayPal",
    "Bjud på en kaffe via Ko-fi": "Buy a coffee via Ko-fi",
    "⭐ Ge en stjärna på GitHub": "⭐ Star on GitHub",
    "🌐 GitHub-projektet": "🌐 GitHub project",
    "🐞 Rapportera fel / förslag": "🐞 Report bugs / suggestions",
    "ℹ️ Om Pärmetikett Generator": "ℹ️ About Pärmetikett Generator",
    "📎 Skapa skrivbordsgenväg":
        "📎 Create desktop shortcut",
    # Etikettyp
    "Etikettyp": "Label type",
    "Smal (41×64 mm)": "Slim (41×64 mm)",
    "Tjock (57×64 mm)": "Wide (57×64 mm)",
    # Logotyp
    "Logotyp": "Logo",
    "📁 Välj logotyp (PDF/SVG/EPS…)": "📁 Choose logo (PDF/SVG/EPS…)",
    "⭐ Använd appens logotyp (vektor)": "⭐ Use the app logo (vector)",
    "⭐ Appens logotyp (vektor)": "⭐ App logo (vector)",
    "🎨 Exportera tryckvektor (SVG + CMYK-PDF)":
        "🎨 Export print vector (SVG + CMYK-PDF)",
    "📂 Öppna Logotyp-mappen": "📂 Open logo folder",
    "Ingen logotyp vald": "No logo selected",
    "✕ Ta bort logotyp": "✕ Remove logo",
    # Inställningar
    "Inställningar": "Settings",
    "Autoanpassa text": "Auto-fit text",
    "Flera etiketter": "Multiple labels",
    "Klipplinjer (kant till kant)": "Cut lines (edge to edge)",
    "Förstärkta hörnmarkeringar": "Reinforced corner marks",
    "Streckkod (Code 128) på etiketten": "Barcode (Code 128) on label",
    "Automatisk logotypkontrast": "Automatic logo contrast",
    "Antal etiketter:": "Number of labels:",
    "📄 SKAPA PDF": "📄 CREATE PDF",
    "🖨 Skriv ut direkt": "🖨 Print now",
    "🗂 Skapa arkivindex (A4)":
        "🗂 Create archive index (A4)",
    "📤 Öppna Export-mappen": "📤 Open Export folder",
    "⬇️ Sök uppdatering": "⬇️ Check for updates",
    "🕒 Auto-uppdatering 00:00 varje dag": "🕒 Auto-update 00:00 daily",
    "🚀 Autostart vid inloggning":
        "🚀 Auto-start at login",
    "📁 Minimera till systemfältet vid stängning":
        "📁 Minimize to system tray on close",
    "📄 Skapa även en PDF per rad":
        "📄 Also create separate PDFs per row (in addition to combined)",
    # Verifikat
    "Verifikat (hela året)": "Vouchers (full year)",
    "Period:": "Period:",
    "Språk:": "Language:",
    "År:": "Year:",
    "Lappar/mån:": "Notes/month:",
    "🧾 Skapa valt antal / månad": "🧾 Create selected count / month",
    "🧾 Skapa BÅDA (1 & 2 per månad)": "🧾 Create BOTH (1 & 2 per month)",
    # Höger panel
    "Etiketttext": "Label text",
    # Loggar
    "Fellogg — aktiva fel (åtgärdade fel försvinner automatiskt)":
        "Error log — active errors (fixed errors disappear automatically)",
    "Tid": "Time",
    "Kod": "Code",
    "Meddelande": "Message",
    "Antal": "Count",
    "✕ Rensa valda fel": "✕ Clear selected errors",
    "🗑 Rensa alla": "🗑 Clear all",
    "🔄 Uppdatera": "🔄 Refresh",
    "Applogg (senaste 100)": "App log (latest 100)",
    # Tray
    "Visa Pärmetikett Generator": "Show Pärmetikett Generator",
    "Avsluta": "Quit",
    "🔽 Starta minimerad i systemfältet (tray)":
        "🔽 Start minimized to system tray",
    "Logotyp": "Logo",
    "🧾 Skapa STANDARD (2 / månad)": "🧾 Create STANDARD (2 / month)",
    "📋 Skapa diagnostikrapport": "📋 Create diagnostics report",
    "🩺 Självläkning & kontrollera filer": "🩺 Self-heal & verify files",
    "🔗 Koppla Inkscape": "🔗 Link Inkscape",
    "🔌 Koppla bort Inkscape": "🔌 Unlink Inkscape",
    "🖨 Utskriftshistorik (senaste 10)": "🖨 Print history (latest 10)",
    "🖨 Skriv ut igen": "🖨 Print again",
    "Spara dagliga loggar (dagar):": "Keep daily logs (days):",
    "Pärmetikett Generator": "Label Generator",
    "Dag:": "Day:",
    "Nivå:": "Level:",
    "Sök i loggen…": "Search the log…",
    "💾 Exportera": "💾 Export",
    "Live-applogg (senaste 25 — full historik ovan)":
        "Live log (latest 25 — full history above)",
    # Inställningar-fliken (v1.10.0)
    "Etiketter & utskrift": "Labels & printing",
    "App & system": "App & system",
    "Texten anpassas alltid automatiskt: den fyller etiketten "
    "med 5 px marginal från kanterna och delas aldrig upp på "
    "flera rader.":
        "Text is always auto-fitted: it fills the label with a 5 px "
        "margin from the edges and is never split across lines.",
}
_I18N_REVERSE: dict = {value: key for key, value in _I18N.items()}


def tr_text(text: str) -> str:
    """Översätter en statisk UI-text enligt CURRENT_LANGUAGE."""
    if CURRENT_LANGUAGE == "en":
        return _I18N.get(text, text)
    if CURRENT_LANGUAGE == "sv":
        return _I18N_REVERSE.get(text, text)
    return text


_ICON_CACHE: Dict[Tuple[str, str], QIcon] = {}


def _build_app_qicon() -> QIcon:
    """Bygger skarp multi-size QIcon (16–512 px + .ico) för fönster & tray."""
    icon = QIcon()
    for px, filename in sorted(BrandModule.ICON_SIZES.items()):
        png = ASSETS_FOLDER / filename
        if png.is_file():
            pix = QPixmap(str(png))
            if not pix.isNull():
                icon.addPixmap(pix)
    if icon.isNull() and APP_LOGOTYP_ICO.is_file():
        icon = QIcon(str(APP_LOGOTYP_ICO))
    elif icon.isNull() and APP_LOGOTYP_ICON.is_file():
        icon = QIcon(str(APP_LOGOTYP_ICON))
    return icon


def _brand_pixmap_hidpi(logical_px: int = 44) -> Optional[QPixmap]:
    """Returnerar HiDPI-skalad QPixmap av appens logotyp (knivskarp på 4K)."""
    screen = QApplication.primaryScreen()
    dpr = max(1.0, float(screen.devicePixelRatio()) if screen else 1.0)
    target_phys = max(logical_px, int(round(logical_px * dpr)))
    if target_phys <= 128:
        logo_file = ASSETS_FOLDER / "app_logotyp_128.png"
    elif target_phys <= 256:
        logo_file = ASSETS_FOLDER / "app_logotyp_256.png"
    else:
        logo_file = ASSETS_FOLDER / "app_logotyp_512.png"
    if not logo_file.is_file():
        logo_file = APP_LOGOTYP_ICON
    if not logo_file.is_file():
        return None
    raw = QPixmap(str(logo_file))
    if raw.isNull():
        return None
    scaled = raw.scaled(
        target_phys, target_phys,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    scaled.setDevicePixelRatio(dpr)
    return scaled


def _make_vector_qicon(icon_name: str, variant: str = "default") -> QIcon:
    """Bygger cachad multi-DPI QIcon (1x + 2x) ur SVG-ikon i Script/ikoner.py."""
    cache_key = (icon_name, variant)
    if cache_key in _ICON_CACHE:
        return _ICON_CACHE[cache_key]
    icon = QIcon()
    for base_px in (18, 24):
        raw_1x = IkonerModule.render_icon_png_bytes(
            icon_name, base_px, variant=variant, icons_dir=ICONS_FOLDER
        )
        if raw_1x:
            pix1 = QPixmap()
            if pix1.loadFromData(raw_1x, "PNG"):
                icon.addPixmap(pix1)
        raw_2x = IkonerModule.render_icon_png_bytes(
            icon_name, base_px * 2, variant=variant, icons_dir=ICONS_FOLDER
        )
        if raw_2x:
            pix2 = QPixmap()
            if pix2.loadFromData(raw_2x, "PNG"):
                pix2.setDevicePixelRatio(2.0)
                icon.addPixmap(pix2)
    _ICON_CACHE[cache_key] = icon
    return icon


def _default_icon_variant() -> str:
    """Standardvariant för vektorikoner enligt aktivt tema."""
    return "dark" if CURRENT_THEME == "dark" else "default"


def _decorate_action_icon(action: QAction) -> None:
    """Sätter skarp vektorikon på en QAction (bevarar i18n-nyckel)."""
    sv_key = action.property("i18n_sv")
    if not sv_key:
        txt = action.text()
        sv_key = _I18N_REVERSE.get(txt, txt)
        action.setProperty("i18n_sv", sv_key)
    icon_name = IkonerModule.TEXT_TO_ICON.get(str(sv_key))
    if not icon_name:
        return
    qicon = _make_vector_qicon(icon_name, variant=_default_icon_variant())
    if not qicon.isNull():
        action.setIcon(qicon)
        base_txt = (
            _I18N.get(str(sv_key), str(sv_key))
            if CURRENT_LANGUAGE == "en" else str(sv_key)
        )
        clean = IkonerModule.strip_leading_symbol(base_txt)
        if clean:
            action.setText(clean)


def _apply_vector_icons(window) -> None:
    """Applicerar enhetliga skarpa vektorikoner på flikar, knappar & menyer."""
    base_var = _default_icon_variant()
    tabs = getattr(window, "tabs", None)
    if isinstance(tabs, QTabWidget):
        tabs.setIconSize(QSize(20, 20))
        for idx in range(tabs.count()):
            sv_tab = tabs.tabBar().tabData(idx)
            if not sv_tab:
                t = tabs.tabText(idx)
                sv_tab = _I18N_REVERSE.get(t, t)
                tabs.tabBar().setTabData(idx, sv_tab)
            icon_name = IkonerModule.TEXT_TO_ICON.get(str(sv_tab))
            if icon_name:
                qic = _make_vector_qicon(icon_name, variant=base_var)
                if not qic.isNull():
                    tabs.setTabIcon(idx, qic)

    for widget in QApplication.allWidgets():
        if isinstance(widget, QPushButton):
            sv_key = widget.property("i18n_sv")
            if not sv_key:
                t = widget.text()
                sv_key = _I18N_REVERSE.get(t, t)
                widget.setProperty("i18n_sv", sv_key)
            icon_name = IkonerModule.TEXT_TO_ICON.get(str(sv_key))
            if not icon_name:
                continue
            variant = (
                "on_accent" if widget.objectName() == "accent" else base_var
            )
            qic = _make_vector_qicon(icon_name, variant=variant)
            if not qic.isNull():
                widget.setIcon(qic)
                widget.setIconSize(QSize(19, 19))
                base_txt = (
                    _I18N.get(str(sv_key), str(sv_key))
                    if CURRENT_LANGUAGE == "en" else str(sv_key)
                )
                widget.setText(IkonerModule.strip_leading_symbol(base_txt))

    for top_action in window.menuBar().actions():
        _decorate_action_icon(top_action)
        menu = top_action.menu()
        if menu is None:
            continue
        for action in menu.actions():
            _decorate_action_icon(action)
            if action.menu() is not None:
                for sub in action.menu().actions():
                    _decorate_action_icon(sub)

    tray = getattr(window, "tray", None)
    if tray is not None and tray.contextMenu() is not None:
        for action in tray.contextMenu().actions():
            _decorate_action_icon(action)
            if action.menu() is not None:
                for sub in action.menu().actions():
                    _decorate_action_icon(sub)

    sok = getattr(window, "logg_sok", None)
    if isinstance(sok, QLineEdit):
        s_icon = _make_vector_qicon("search", variant=base_var)
        if not s_icon.isNull() and not sok.property("has_search_icon"):
            sok.addAction(s_icon, QLineEdit.ActionPosition.LeadingPosition)
            sok.setProperty("has_search_icon", True)


def apply_language(window) -> None:
    """Går igenom alla widgets/menyer och översätter statiska texter.

    Kallas vid start och vid språkbyte — ingen omstart behövs.
    """
    mapping = _I18N if CURRENT_LANGUAGE == "en" else _I18N_REVERSE
    if CURRENT_LANGUAGE not in ("sv", "en"):
        return
    for widget in QApplication.allWidgets():
        if isinstance(widget, QTabWidget):
            for index in range(widget.count()):
                text = widget.tabText(index)
                if text in mapping:
                    widget.setTabText(index, mapping[text])
        elif isinstance(
            widget, (QCheckBox, QRadioButton, QPushButton, QLabel)
        ):
            sv_saved = widget.property("i18n_sv")
            if sv_saved:
                target = (
                    _I18N.get(str(sv_saved), str(sv_saved))
                    if CURRENT_LANGUAGE == "en" else str(sv_saved)
                )
                widget.setText(target)
            else:
                text = widget.text()
                if text in mapping:
                    widget.setText(mapping[text])
        elif isinstance(widget, QGroupBox):
            # QGroupBox har title()/setTitle() — INTE text()/setText()
            # (P0-fix v1.8.1: AttributeError vid språktillämpning).
            text = widget.title()
            if text in mapping:
                widget.setTitle(mapping[text])
    # Menybar (två nivåer: toppmeny → valfria submenyer)
    for top_action in window.menuBar().actions():
        if top_action.text() in mapping:
            top_action.setText(mapping[top_action.text()])
        menu = top_action.menu()
        if menu is None:
            continue
        for action in menu.actions():
            sv_act = action.property("i18n_sv")
            if sv_act:
                action.setText(
                    _I18N.get(str(sv_act), str(sv_act))
                    if CURRENT_LANGUAGE == "en" else str(sv_act)
                )
            elif action.text() in mapping:
                action.setText(mapping[action.text()])
            if action.menu() is not None:
                for sub in action.menu().actions():
                    sv_sub = sub.property("i18n_sv")
                    if sv_sub:
                        sub.setText(
                            _I18N.get(str(sv_sub), str(sv_sub))
                            if CURRENT_LANGUAGE == "en" else str(sv_sub)
                        )
                    elif sub.text() in mapping:
                        sub.setText(mapping[sub.text()])
    combo = getattr(window, "theme_combo", None)
    if combo is not None:
        combo.blockSignals(True)
        for idx in range(combo.count()):
            code = str(combo.itemData(idx) or "")
            if code in THEME_LABELS_SV:
                combo.setItemText(idx, tr_text(THEME_LABELS_SV[code]))
        combo.blockSignals(False)
    # Loggar-tabellrubriker
    fel_table = getattr(window, "fel_table", None)
    if fel_table is not None:
        fel_table.setHorizontalHeaderLabels(
            [tr_text(t) for t in ("Tid", "Kod", "Meddelande", "Antal")]
        )
    # Hjälp-texten (fullständig en-version)
    help_view = getattr(window, "help_view", None)
    if help_view is not None:
        help_view.setPlainText(build_help_text())
    _apply_vector_icons(window)


def build_help_text() -> str:
    """Hjälp-texten på aktuellt GUI-språk (sv/en)."""
    tools = LogoModule.check_tools()
    if tools["pymupdf"]:
        tool_text = (
            "Logotypmotor: PyMuPDF ✓ (ingår — inga externa verktyg "
            "krävs; Inkscape är aldrig ett krav)"
        )
    else:
        tool_text = (
            "Logotypmotor: PyMuPDF ✗ SAKNAS — kör: "
            "python -m pip install pymupdf"
        )
    export_folder = LabelModule.get_export_folder()
    if CURRENT_LANGUAGE == "en":
        return f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Pärmetikett Generator (Qt6) — {get_copyright_notice()}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

LOGOS & PRINT VECTOR:
  • PDF (first page), SVG, EPS, AI and raster
    (PNG, JPG, BMP, GIF, TIFF, WEBP)
  • SVG & PDF vector logos are embedded as TRUE EDITABLE VECTOR
    curves in generated PDFs (infinite sharpness for print!)
  • 'Export print vector (SVG + CMYK-PDF)' exports editable print
    originals (layered SVG + CMYK PDF with crop marks) to export/
  • {tool_text}

LABEL TYPES:
  • Slim spine: 41 × 64 mm
  • Wide spine: 57 × 64 mm
  • Index:      12 rows on A4 with numbering

VOUCHERS — FULL YEAR:
  • Period: months, quarters (Q1–Q4) or half-year (H1–H2)
  • Language: se / en / no controls month abbreviations
  • "Create BOTH" makes voucher_<year>_1 and _2 per month

NEW FEATURES:
  • Checkbox per label row — choose what gets printed
  • Barcode (Code 128-B) at the bottom of each label
  • Reinforced corner marks for exact trimming
  • Automatic logo contrast (dark logos → white backing)
  • Archive index (A4) with location codes A1-01, A1-02 …

LOGS (§8):
  • Error log = ACTIVE errors only; fixed ones disappear
  • Manual clearing (selected/all) on the Logs tab
  • Yesterday's entries are archived; archive kept 7 days
  • Table: sort (click header), move columns (drag)

UPDATER (REQ-K4, §3):
  • Compares files (name + sha256) against latest Latest release
  • Backup removed ONLY after the update is verified
  • AUTO-UPDATE 00:00 daily (silent, logged in the app log)
  • Tray notification when an auto-update installs something

AUTO-START (§9):
  • 'Auto-start at login' starts the app with pythonw.exe —
    NO terminal window, neither at start nor scanning
  • 'Create desktop shortcut' adds a one-click launcher
  • Starta_Parmetikett.vbs in the app folder works too

SUPPORT (voluntary — the app is free, ad-free):
  • Menu '💖 Donate / Support' or right-click → '💖 Support Pärmetikett Generator…'
  • Donate via PayPal (paypal.me/Rickard3dPrint) or buy a coffee
    via Ko-fi (ko-fi.com/tokke2) — opens in your web browser
  • The app never handles card or payment details

SCREEN & SHARPNESS (§11):
  • Qt6 scales automatically for high-DPI → sharp text on 4K
  • The window starts in max-height mode with custom width

EXPORT:
  • All PDFs are saved in {export_folder}

SHORTCUTS:
  • Ctrl+N: new label field
        """
    return f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Pärmetikett Generator (Qt6) — {get_copyright_notice()}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

LOGOTYPER & TRYCKVEKTOR:
  • PDF (första sidan), SVG, EPS, AI och raster
    (PNG, JPG, BMP, GIF, TIFF, WEBP)
  • SVG- & PDF-logotyper ritas som ÄKTA REDIGERBAR VEKTOR direkt i
    PDF:erna (oändlig skärpa för tryck, redigerbar i Illustrator/Inkscape)
  • 'Exportera tryckvektor (SVG + CMYK-PDF)' sparar redigerbara
    tryckoriginal med lager & skärmärken i export-mappen
  • {tool_text}

ETIKETTYPER:
  • Rygg Smal:  41 × 64 mm
  • Rygg Tjock: 57 × 64 mm
  • Index:      12 rader på A4 med numrering

VERIFIKAT — HELA ÅRET:
  • Period: månader, kvartal (Q1–Q4) eller halvår (H1–H2)
  • Språk: se / en / no styr månadsförkortningarna
  • "Skapa BÅDA" gör verifikat_&lt;år&gt;_1_per_manad.pdf och
    verifikat_&lt;år&gt;_2_per_manad.pdf

NYA FUNKTIONER:
  • Checkruta per etikettrad — kryssa för vad som skrivs ut
  • Streckkod (Code 128-B) i etikettens underkant
  • Förstärkta hörnmarkeringar för exakt trimning
  • Automatisk logotypkontrast (mörka logotyper → vit baksida)
  • Arkivindex (A4) med platskoder A1-01, A1-02 …

LOGGAR (§8):
  • '📋 Kopiera dagens loggar' (Ctrl+Shift+C) på Loggar, Inställningar & Hjälp
    kopierar alla kvarvarande ej åtgärdade fel + alla dagens loggar (endast idag)
  • Fellogg = alla AKTIVA fel; åtgärdade försvinner automatiskt
  • Manuell rensning (valda/alla) på Loggar-fliken
  • Gårdagens poster arkiveras; arkivet rensas efter 7 dagar
  • Tabellen: sortera (klick på kolumnhuvud), flytta (dra)

UPDATER (REQ-K4, §3):
  • Jämför filer (namn + sha256) mot senaste Latest-release
  • Backup tas bort FÖRST när uppdateringen verifierats
  • AUTO-UPDATERING 00:00 varje dag (tyst, loggas i apploggen)
  • Tray-notis när auto-uppdatering installerat något

AUTOSTART (§9):
  • 'Autostart vid inloggning' startar appen automatiskt med
    pythonw.exe — INGET terminalfönster, varken vid start eller
    skanning
  • 'Skapa skrivbordsgenväg' ger en enklicksstartare
  • Starta_Parmetikett.vbs i programmappen gör samma sak

STÖD (frivilligt — appen är gratis och reklamfri):
  • Menyn '💖 Donera / Stöd', högerklick → '💖 Stöd Pärmetikett Generator…'
    eller menyn 'Hjälp & Stöd'
  • Donera via PayPal (paypal.me/Rickard3dPrint) eller bjud på en
    kaffe via Ko-fi (ko-fi.com/tokke2) — länken öppnas i din
    standardwebbläsare; kontrollera mottagare och belopp hos
    betaltjänsten innan du bekräftar
  • Appen hanterar inga kort- eller betalningsuppgifter
  • Hjälp till utan att donera: ge stjärna på GitHub, rapportera
    fel/förslag (Issues), dela projektet — se SUPPORT.md

SKÄRM & SKÄRPA (§11):
  • Qt6 skalar automatiskt för hög-DPI → skarp text på 4K
  • Fönstret startar i max höjd-läge med anpassad bredd

EXPORT:
  • Alla PDF:er sparas i {export_folder}

KORTKOMMANDON:
  • Ctrl+N: nytt etikettfält
        """

VALID_LABEL_TYPES = {"rygg_smal", "rygg_tjock", "index"}

LOGO_FILE_FILTER = (
    "Logotyper (*.pdf *.svg *.eps *.ai *.png *.jpg *.jpeg *.bmp *.gif "
    "*.tiff *.tif *.webp);;Alla filer (*)"
)


def get_copyright_year() -> int:
    return datetime.now().year


def get_copyright_notice() -> str:
    return (
        f"© Copyright Tokke2 {get_copyright_year()} "
        f"- All rights reserved"
    )


# ──────────────────────────────────────────────────────────
# DESIGN (QSS) — logotypens färger, tydlig och skarp
# ──────────────────────────────────────────────────────────

def build_qss(theme: str = "light") -> str:
    """Modern design-system med 3 teman (v1.21.0):
      • 'light'  — Ljust standardtema (marinblå #1E3A5F + orange #F6A03C)
      • 'office' — Mjukt kontorstema (dämpad varmgrå utan bländande helvitt)
      • 'dark'   — Mörkt kvällstema (djup skifferblå + krispig ljus text)
    """
    t = theme if theme in VALID_THEMES else "light"
    if t == "dark":
        pal = {
            "bg": "#121B26",
            "fg": "#E7EFF8",
            "heading": "#F2F7FC",
            "muted": "#9AB0C7",
            "pane_bg": "#162130",
            "pane_border": "#273A50",
            "card_bg": "#1A2738",
            "card_border": "#2C425B",
            "input_bg": "#213146",
            "input_border": "#36506D",
            "btn_bg": "#1F2F44",
            "btn_fg": "#EAF2FA",
            "btn_border": "#36506D",
            "btn_hover_bg": "#283D57",
            "btn_hover_border": "#4D739B",
            "btn_pressed_bg": "#192636",
            "btn_disabled_fg": "#657B92",
            "btn_disabled_bg": "#182331",
            "btn_disabled_border": "#25364A",
            "accent_fg": "#10233B",
            "sel_bg": "#3A2E1E",
            "sel_fg": "#FFE2BD",
            "check_border": "#637F9C",
            "table_grid": "#24364B",
            "table_alt": "#1E2D40",
            "hdr_bg": "#223348",
            "hdr_fg": "#DCE8F5",
            "menu_bg": "#192535",
            "menu_hover": "#25374E",
            "menu_sep": "#2A3E56",
            "scroll_handle": "#46607B",
            "splitter": "#283B52",
            "status_bg": "#162130",
            "subtle_fg": "#B7CBE0",
        }
    elif t == "office":
        pal = {
            "bg": "#EAEEF3",
            "fg": "#1C2938",
            "heading": PRIMARY,
            "muted": "#596A7D",
            "pane_bg": "#F1F4F8",
            "pane_border": "#CFD9E5",
            "card_bg": "#F7F9FB",
            "card_border": "#CBD6E3",
            "input_bg": "#FCFDFF",
            "input_border": "#B8C6D6",
            "btn_bg": "#F8FAFC",
            "btn_fg": PRIMARY,
            "btn_border": "#BCCAD9",
            "btn_hover_bg": "#EDF3FA",
            "btn_hover_border": PRIMARY_LIGHT,
            "btn_pressed_bg": "#E2ECF6",
            "btn_disabled_fg": "#9BA9B8",
            "btn_disabled_bg": "#EEF2F6",
            "btn_disabled_border": "#D5DEE8",
            "accent_fg": PRIMARY,
            "sel_bg": "#FDEBD2",
            "sel_fg": PRIMARY,
            "check_border": "#8FA2B7",
            "table_grid": "#E2E8F0",
            "table_alt": "#F1F5F9",
            "hdr_bg": "#E4ECF5",
            "hdr_fg": "#2E4966",
            "menu_bg": "#F7F9FB",
            "menu_hover": "#E6EEF7",
            "menu_sep": "#D8E1EC",
            "scroll_handle": "#AEBECE",
            "splitter": "#D8E2ED",
            "status_bg": "#F4F7FA",
            "subtle_fg": "#355272",
        }
    else:
        pal = {
            "bg": BG,
            "fg": "#1E2A38",
            "heading": PRIMARY,
            "muted": "#6B7A8C",
            "pane_bg": "#F9FBFD",
            "pane_border": "#E2E9F1",
            "card_bg": "white",
            "card_border": "#DCE5EF",
            "input_bg": "white",
            "input_border": "#C7D3E0",
            "btn_bg": "white",
            "btn_fg": PRIMARY,
            "btn_border": "#C7D3E0",
            "btn_hover_bg": "#F4F8FC",
            "btn_hover_border": PRIMARY_LIGHT,
            "btn_pressed_bg": "#E9F1F8",
            "btn_disabled_fg": "#A6B3C2",
            "btn_disabled_bg": "#F6F8FA",
            "btn_disabled_border": "#DFE6ED",
            "accent_fg": PRIMARY,
            "sel_bg": "#FDEBD2",
            "sel_fg": PRIMARY,
            "check_border": "#9FB0C2",
            "table_grid": "#EDF1F5",
            "table_alt": "#F8FAFC",
            "hdr_bg": "#EEF3F8",
            "hdr_fg": "#34506E",
            "menu_bg": "white",
            "menu_hover": "#EEF3F8",
            "menu_sep": "#E7EDF3",
            "scroll_handle": "#B9C6D4",
            "splitter": "#E6EEF6",
            "status_bg": "white",
            "subtle_fg": "#355272",
        }

    return f"""
QWidget {{ background: {pal["bg"]}; color: {pal["fg"]}; font-size: 10pt; }}
QLabel {{ background: transparent; }}
QCheckBox, QRadioButton {{ background: transparent; }}
QLabel#h1 {{ font-size: 13.5pt; font-weight: 700; color: {pal["heading"]}; }}
QLabel#rubrik {{ font-size: 13.5pt; font-weight: 700; color: {pal["heading"]}; }}
QLabel#muted {{ color: {pal["muted"]}; font-size: 9pt; }}

/* Flikar — luftiga, platta "understryknings"-flikar */
QTabWidget::pane {{
    border: 1px solid {pal["pane_border"]}; background: {pal["pane_bg"]};
    border-radius: 12px; top: 8px;
}}
QTabBar::tab {{
    padding: 11px 26px; margin-right: 6px;
    background: transparent; color: {pal["muted"]};
    border-bottom: 3px solid transparent; font-weight: 600;
}}
QTabBar::tab:hover {{ color: {pal["heading"]}; }}
QTabBar::tab:selected {{ color: {pal["heading"]}; border-bottom: 3px solid {ACCENT}; }}

/* Kort (QGroupBox) — generös toppmarginal så rubrik aldrig krockar med innehåll */
QGroupBox {{
    font-weight: 600; color: {pal["heading"]};
    border: 1px solid {pal["card_border"]}; border-radius: 12px;
    margin-top: 16px; background: {pal["card_bg"]};
    padding: 20px 16px 14px 16px;
}}
QGroupBox::title {{
    subcontrol-origin: margin; left: 14px; right: 14px; top: 2px;
    padding: 0 6px; background: transparent;
}}
QFrame#rowsCard {{
    background: {pal["card_bg"]}; border: 1px solid {pal["card_border"]}; border-radius: 12px;
}}
QWidget#rowsContainer {{ background: {pal["card_bg"]}; }}
QPlainTextEdit#helpView {{
    padding: 14px 18px; border-radius: 10px;
    background: {pal["card_bg"]}; border: 1px solid {pal["card_border"]};
}}

/* Knappar: tysta sekundära + fyllda accentknappar + diskret sektionstoggle */
QPushButton {{
    background: {pal["btn_bg"]}; color: {pal["btn_fg"]};
    border: 1px solid {pal["btn_border"]}; border-radius: 8px;
    padding: 8px 14px; font-weight: 600;
}}
QPushButton:hover {{ border-color: {pal["btn_hover_border"]}; background: {pal["btn_hover_bg"]}; }}
QPushButton:pressed {{ background: {pal["btn_pressed_bg"]}; }}
QPushButton:disabled {{
    color: {pal["btn_disabled_fg"]};
    border-color: {pal["btn_disabled_border"]};
    background: {pal["btn_disabled_bg"]};
}}
QPushButton#accent {{ background: {ACCENT}; color: {pal["accent_fg"]}; border: none; }}
QPushButton#accent:hover {{ background: #FFB55C; }}
QPushButton#accent:pressed {{ background: #E8912D; }}
QPushButton#subtleToggle {{
    background: transparent; color: {pal["subtle_fg"]};
    border: 1px dashed {pal["btn_border"]}; border-radius: 7px;
    padding: 5px 10px; font-weight: 600; text-align: left;
}}
QPushButton#subtleToggle:hover {{
    border-color: {ACCENT}; background: {pal["btn_hover_bg"]};
}}
QPushButton#compactTool {{
    padding: 5px 11px; border-radius: 7px; font-size: 9.5pt;
}}

/* Inmatningar */
QLineEdit, QPlainTextEdit, QTextEdit, QSpinBox, QComboBox {{
    border: 1px solid {pal["input_border"]}; border-radius: 7px;
    padding: 6px 10px; background: {pal["input_bg"]}; color: {pal["fg"]};
}}
QSpinBox:hover, QComboBox:hover {{ border-color: {pal["btn_hover_border"]}; }}
QSpinBox:focus, QComboBox:focus, QLineEdit:focus, QPlainTextEdit:focus {{
    border-color: {ACCENT};
}}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{
    background: {pal["card_bg"]}; color: {pal["fg"]};
    border: 1px solid {pal["card_border"]};
    selection-background-color: {pal["sel_bg"]}; selection-color: {pal["sel_fg"]};
    padding: 4px; outline: none;
}}
QSpinBox::up-button, QSpinBox::down-button {{ width: 0; border: none; }}

/* Kryssrutor/radioknappar — extra vertikal luft */
QCheckBox, QRadioButton {{ spacing: 9px; padding: 2px 0; color: {pal["fg"]}; }}
QCheckBox::indicator, QRadioButton::indicator {{ width: 16px; height: 16px; }}
QCheckBox::indicator {{
    border: 1.5px solid {pal["check_border"]}; border-radius: 4px;
    background: {pal["input_bg"]};
}}
QRadioButton::indicator {{
    border: 1.5px solid {pal["check_border"]}; border-radius: 8px;
    background: {pal["input_bg"]};
}}
QCheckBox::indicator:hover, QRadioButton::indicator:hover {{
    border-color: {pal["btn_hover_border"]};
}}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
    background: {ACCENT}; border-color: {ACCENT};
}}

/* Tabell */
QTableWidget {{
    gridline-color: {pal["table_grid"]}; border: 1px solid {pal["card_border"]};
    background: {pal["card_bg"]}; border-radius: 8px;
    alternate-background-color: {pal["table_alt"]}; color: {pal["fg"]};
}}
QHeaderView::section {{
    background: {pal["hdr_bg"]}; color: {pal["hdr_fg"]}; padding: 8px 10px;
    border: 0; border-right: 1px solid {pal["card_border"]}; font-weight: 600;
}}

/* Menyer */
QMenuBar {{ background: {pal["menu_bg"]}; color: {pal["fg"]}; padding: 2px 6px; }}
QMenuBar::item {{ padding: 6px 12px; border-radius: 6px; }}
QMenuBar::item:selected {{ background: {pal["menu_hover"]}; }}
QMenu {{
    background: {pal["menu_bg"]}; color: {pal["fg"]};
    border: 1px solid {pal["card_border"]}; padding: 6px;
}}
QMenu::item {{ padding: 7px 26px; border-radius: 6px; }}
QMenu::item:selected {{ background: {pal["menu_hover"]}; color: {pal["heading"]}; }}
QMenu::separator {{ height: 1px; background: {pal["menu_sep"]}; margin: 5px 8px; }}

/* Scrollbar — smal, modern */
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
QScrollBar::handle:vertical {{
    background: {pal["scroll_handle"]}; border-radius: 4px; min-height: 32px;
}}
QScrollBar::handle:vertical:hover {{ background: {PRIMARY_LIGHT}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 8px; margin: 2px; }}
QScrollBar::handle:horizontal {{
    background: {pal["scroll_handle"]}; border-radius: 4px; min-width: 32px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}

QSplitter::handle {{ background: {pal["splitter"]}; border-radius: 3px; }}
QSplitter::handle:hover {{ background: {ACCENT}; }}
QStatusBar {{
    background: {pal["status_bg"]}; border-top: 1px solid {pal["card_border"]};
    color: {pal["muted"]}; font-size: 8.5pt;
}}
QToolTip {{
    background: {PRIMARY}; color: white; border: none;
    padding: 6px 10px; border-radius: 6px; font-size: 9pt;
}}

/* Listor/träd (v1.15.0 §11 tydlighet): högre rader, tydlig markering */
QListWidget, QTreeWidget {{
    background: {pal["card_bg"]}; border: 1px solid {pal["card_border"]};
    border-radius: 6px; outline: none; color: {pal["fg"]};
}}
QListWidget::item, QTreeWidget::item {{
    min-height: 26px; padding: 2px 6px; border-radius: 4px;
}}
QListWidget::item:hover, QTreeWidget::item:hover {{ background: {pal["btn_hover_bg"]}; }}
QListWidget::item:selected, QTreeWidget::item:selected {{
    background: {pal["sel_bg"]}; color: {pal["sel_fg"]};
}}
"""


# ──────────────────────────────────────────────────────────
# HUVUDFÖNSTER — samma layout som tkinter-versionen
# ──────────────────────────────────────────────────────────

class MainWindow(QMainWindow):
    def __init__(self, saved: Optional[dict] = None):
        super().__init__()
        self.saved = dict(saved) if saved is not None else (
            SettingsModule.load_settings()
        )
        self.setWindowTitle("Pärmetikett Generator")
        app_qicon = _build_app_qicon()
        if not app_qicon.isNull():
            self.setWindowIcon(app_qicon)
        self.setMinimumSize(880, 620)

        # ── Lästa inställningar → widgetvärden sätts i panelerna ──
        self._label_type = self.saved.get("label_type", "rygg_tjock")
        if self._label_type not in VALID_LABEL_TYPES:
            self._label_type = "rygg_tjock"
        self.logo_path: Optional[str] = self.saved.get("last_logo_path") or None
        self.prepared_logo = None
        self.vector_logo = None
        self.logo_kind = ""
        if self.logo_path and Path(self.logo_path).is_file():
            self.prepared_logo = LabelModule.load_and_resize_logo(self.logo_path)
            if self.prepared_logo:
                sharp_init = LogoModule.load_sharp_print_logo(self.logo_path)
                if sharp_init is not None:
                    self.prepared_logo = sharp_init
                self.vector_logo = LogoModule.load_vector_logo(self.logo_path)
                self.logo_kind = (
                    "vektor" if Path(self.logo_path).suffix.lower()
                    in LogoModule.VECTOR_FORMATS else "bild"
                )
            else:
                # v1.16.1 (HÅRD: fel aldrig tysta): sparad logotyp som
                # inte kan läsas vid start LOGGAS med orsak — annars
                # "försvinner" logotypen tyst efter uppdatering.
                LoggModule.logg.log_error(
                    "LOGO_LOAD",
                    f"Sparad logotyp {Path(self.logo_path).name} kunde "
                    "inte läsas vid start: "
                    + (LogoModule.last_logo_error() or "okänd orsak"),
                )
                self.logo_path = None

        self.label_rows: List[tuple] = []   # (QCheckBox, QPlainTextEdit)
        self.label_back_editors: List[QPlainTextEdit] = []
        self._undo_rows_snapshot: Optional[List[tuple]] = None
        self._upd_thread: Optional[threading.Thread] = None
        # v1.15.0 (§11 energi): avstaggerad sparning av panel-bredder —
        # ingen disk-skrivning vid VARJE pixeldrag, bara 400 ms efter sista.
        self._splitter_save_timer = QTimer(self)
        self._splitter_save_timer.setSingleShot(True)
        self._splitter_save_timer.setInterval(400)
        self._splitter_save_timer.timeout.connect(
            self._persist_splitter_sizes
        )
        self._auto_upd_queue: "queue.Queue[dict]" = queue.Queue()
        self.tray = None                    # QSystemTrayIcon (om tillgänglig)
        self._tray_notice_shown = False
        self._is_restarting = False
        global CURRENT_LANGUAGE, CURRENT_THEME
        CURRENT_LANGUAGE = str(self.saved.get("gui_language", "sv")) or "sv"
        saved_theme = str(self.saved.get("ui_theme", "light")) or "light"
        CURRENT_THEME = (
            saved_theme if saved_theme in VALID_THEMES else "light"
        )

        # ── Flikar ───────────────────────────────────────
        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)
        self.generator_tab = QWidget()
        self.settings_tab = QWidget()
        self.help_tab = QWidget()
        self.logg_tab = QWidget()
        self.tabs.addTab(self.generator_tab, "Generator")
        self.tabs.addTab(self.settings_tab, "Inställningar")
        self.tabs.addTab(self.help_tab, "Hjälp")
        self.tabs.addTab(self.logg_tab, "Loggar")
        self.tabs.currentChanged.connect(self._on_tab_changed)

        self._build_generator_tab()
        self._build_settings_tab()
        self._build_help_tab()
        self._build_logg_tab()
        self._build_menus()
        self._build_context_menu()
        # P0-fix (v1.14.3): etikettrader skapas FÖRST här — efter ATT
        # antal_spin (Inställningar-fliken) finns. Tidigare stod anropet
        # i slutet av _build_generator_tab → AttributeError vid start.
        self.update_label_fields(False)
        self._refresh_logo_combo()
        # v1.16.2: Inkscape-koppling från settings + UI-status
        LogoModule.set_preferred_inkscape(
            str(self.saved.get("inkscape_path", "") or "")
        )
        self._update_inkscape_status()

        # Statusrad (med installerad version + systemhälsa)
        health = SjalvlakningModule.build_health_summary(
            APP_ROOT, log=LoggModule.logg
        )
        ver_txt = UpdaterModule.read_installed_version()
        health_txt = "✓ System OK" if health.get("ok") else "⚠ Självläkning rekommenderas"
        status = QLabel(
            f"v{ver_txt}   ·   {health_txt}   ·   "
            f"{LabelModule.get_export_folder()}   ·   {get_copyright_notice()}"
        )
        status.setContentsMargins(10, 2, 10, 2)
        self.status_health_label = status
        status_bar = QStatusBar()
        status_bar.addWidget(status)
        self.setStatusBar(status_bar)

        # ── Systemfältsikon (tray) + språk (#1, #7) ──────
        self._setup_tray()
        apply_language(self)

        # ── Startgeometri: MAX HÖJD-läge + anpassad bredd (§11) ──
        screen = self.screen().availableGeometry()
        geo_str = SkarmModule.compute_start_geometry(
            screen.width(), screen.height(),
            self.saved.get("window_geometry", ""),
        )
        match = re.match(r"(\d+)x(\d+)\+(-?\d+)\+(-?\d+)", geo_str)
        if match:
            w, h, x, y = map(int, match.groups())
            self.setGeometry(x, y, w, h)

        # ── §8: loggning + daglig städning ───────────────
        housekeeping = LoggModule.logg.daily_housekeeping(
            int(self.saved.get("log_retention_days", 90))
        )
        LoggModule.logg.log_app(
            f"App startad (Qt6) (städning: {housekeeping['arkiverade']} "
            f"arkiverade, {len(housekeeping['raderade'])} arkiv raderade)",
            kategori="START",
        )

        # ── REQ-K4: tyst kontroll vid start + 00:00-schema ──
        threading.Thread(
            target=self._auto_check_updates, daemon=True
        ).start()
        if self.auto_update_checkbox.isChecked():
            self._schedule_auto_update()

    # ──────────────────────────────────────────────────────
    # MENYER — Uppdatera + Hjälp & Stöd (TaskBord-mönstret)
    # ──────────────────────────────────────────────────────

    def _build_menus(self) -> None:
        """Menybar: Uppdatera + Hjälp & Stöd (donationer m.m.)."""
        menu_bar = self.menuBar()

        # ── Uppdatera ────────────────────────────────────
        upd_menu = menu_bar.addMenu("&Uppdatera")
        act_check = QAction("⬇️ Sök uppdatering nu", self)
        act_check.triggered.connect(self.check_updates_clicked)
        upd_menu.addAction(act_check)

        act_heal = QAction("🩺 Självläkning & kontrollera filer", self)
        act_heal.triggered.connect(self.run_self_healing_clicked)
        upd_menu.addAction(act_heal)

        # Toggle-action dubbelbinds till checkboxen (ensam sanningskälla
        # är checkboxen — Qt emitterar toggled endast vid ändring, så
        # dubbelbindningen avslutar sig själv).
        self.act_auto_update = QAction(
            "🕒 Auto-uppdatering 00:00 varje dag", self
        )
        self.act_auto_update.setCheckable(True)
        self.act_auto_update.setChecked(self.auto_update_checkbox.isChecked())
        upd_menu.addAction(self.act_auto_update)
        self.act_auto_update.toggled.connect(
            self.auto_update_checkbox.setChecked
        )
        self.auto_update_checkbox.toggled.connect(
            self.act_auto_update.setChecked
        )

        act_autostart_menu = upd_menu.addAction("📂 Öppna Export-mappen")
        act_autostart_menu.triggered.connect(self.open_export_folder)
        upd_menu.addSeparator()
        act_backup_zip = upd_menu.addAction("📦 Säkerhetskopiera lokal data (ZIP)")
        act_backup_zip.triggered.connect(self.backup_local_data_clicked)
        act_restore_zip = upd_menu.addAction("📥 Återställ lokal backup (ZIP)…")
        act_restore_zip.triggered.connect(self.restore_local_backup_clicked)

        # ── Donera / Stöd (egen toppmeny i menyraden) ────
        donate_menu = menu_bar.addMenu("💖 &Donera / Stöd")
        self._fill_support_menu(donate_menu)

        # ── Hjälp & Stöd ─────────────────────────────────
        help_menu = menu_bar.addMenu("&Hjälp & Stöd")

        self.act_autostart = QAction(
            "🚀 Autostart vid inloggning", self
        )
        self.act_autostart.setCheckable(True)
        self.act_autostart.setChecked(self.autostart_checkbox.isChecked())
        help_menu.addAction(self.act_autostart)
        self.act_autostart.toggled.connect(
            self.autostart_checkbox.setChecked
        )
        self.autostart_checkbox.toggled.connect(
            self.act_autostart.setChecked
        )

        act_shortcut = help_menu.addAction(
            "📎 Skapa skrivbordsgenväg"
        )
        act_shortcut.triggered.connect(self._create_desktop_shortcut)

        act_copy_logs = help_menu.addAction("📋 Kopiera dagens loggar")
        act_copy_logs.setShortcut("Ctrl+Shift+C")
        act_copy_logs.triggered.connect(self.copy_all_logs_clicked)

        act_vec_print = help_menu.addAction(
            "🎨 Exportera tryckvektor (SVG + CMYK-PDF)"
        )
        act_vec_print.triggered.connect(self.export_print_vector_logo)

        # GUI-språk (#7) — live-översättning, ingen omstart behövs
        lang_menu = help_menu.addMenu("🌍 Språk / Language")
        self.act_lang_sv = QAction("Svenska", self)
        self.act_lang_sv.setCheckable(True)
        self.act_lang_sv.setChecked(CURRENT_LANGUAGE == "sv")
        self.act_lang_en = QAction("English", self)
        self.act_lang_en.setCheckable(True)
        self.act_lang_en.setChecked(CURRENT_LANGUAGE == "en")
        lang_menu.addAction(self.act_lang_sv)
        lang_menu.addAction(self.act_lang_en)
        self.act_lang_sv.triggered.connect(
            lambda: self._switch_language("sv")
        )
        self.act_lang_en.triggered.connect(
            lambda: self._switch_language("en")
        )

        # Tema (v1.21.0) — Ljust / Mjukt kontorstema / Mörkt tema (live)
        theme_menu = help_menu.addMenu("🌓 Tema / Theme")
        self.theme_actions: dict = {}
        for t_code, t_label_sv in THEME_LABELS_SV.items():
            t_act = QAction(t_label_sv, self)
            t_act.setCheckable(True)
            t_act.setChecked(CURRENT_THEME == t_code)
            t_act.triggered.connect(
                lambda _checked=False, tc=t_code: self._switch_theme(tc)
            )
            theme_menu.addAction(t_act)
            self.theme_actions[t_code] = t_act

        help_menu.addSeparator()
        support_menu = help_menu.addMenu("💖 Stöd Pärmetikett Generator…")
        self._fill_support_menu(support_menu)

        act_project = help_menu.addAction("🌐 GitHub-projektet")
        act_project.triggered.connect(
            lambda: self._open_link(GITHUB_PROJECT)
        )
        act_issues = help_menu.addAction("🐞 Rapportera fel / förslag")
        act_issues.triggered.connect(lambda: self._open_link(GITHUB_ISSUES))
        help_menu.addSeparator()
        act_about = help_menu.addAction("ℹ️ Om Pärmetikett Generator")
        act_about.triggered.connect(self._show_about)

    def _fill_support_menu(self, menu: QMenu) -> None:
        """Donations-/stödval med uppgifter & ikoner — öppnas i webbläsaren."""
        for text, url in SUPPORT_LINKS:
            action = menu.addAction(text)
            action.setToolTip(url)
            action.triggered.connect(
                lambda _checked=False, u=url: self._open_link(u)
            )
            _decorate_action_icon(action)
        details_act = menu.addAction("💖 Visa donationsuppgifter…")
        details_act.triggered.connect(self._show_support_dialog)
        _decorate_action_icon(details_act)
        menu.addSeparator()
        star = menu.addAction("⭐ Ge en stjärna på GitHub")
        star.triggered.connect(
            lambda: self._open_link(GITHUB_PROJECT)
        )
        _decorate_action_icon(star)

    def _build_context_menu(self) -> None:
        """Högerklick på fönstret → Stöd + uppdatering (TaskBord-mönstret)."""
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)

    def _show_context_menu(self, pos) -> None:
        menu = QMenu(self)
        support = menu.addMenu("💖 Stöd Pärmetikett Generator…")
        self._fill_support_menu(support)
        theme_ctx = menu.addMenu("🌓 Tema / Theme")
        for t_code, t_label_sv in THEME_LABELS_SV.items():
            c_act = theme_ctx.addAction(tr_text(t_label_sv))
            c_act.setCheckable(True)
            c_act.setChecked(CURRENT_THEME == t_code)
            c_act.triggered.connect(
                lambda _checked=False, tc=t_code: self._switch_theme(tc)
            )
        menu.addSeparator()
        copy_logs_ctx = menu.addAction("📋 Kopiera dagens loggar")
        copy_logs_ctx.triggered.connect(self.copy_all_logs_clicked)
        vec_act = menu.addAction("🎨 Exportera tryckvektor (SVG + CMYK-PDF)")
        vec_act.triggered.connect(self.export_print_vector_logo)
        heal_act = menu.addAction("🩺 Självläkning & kontrollera filer")
        heal_act.triggered.connect(self.run_self_healing_clicked)
        check = menu.addAction("⬇️ Sök uppdatering nu")
        check.triggered.connect(self.check_updates_clicked)
        about = menu.addAction("ℹ️ Om Pärmetikett Generator")
        about.triggered.connect(self._show_about)
        for act in menu.actions():
            _decorate_action_icon(act)
            if act.menu() is not None:
                for sub in act.menu().actions():
                    _decorate_action_icon(sub)
        menu.exec(self.mapToGlobal(pos))

    # ──────────────────────────────────────────────────────
    # TRAY — systemfältsikon + minimera + toast
    # ──────────────────────────────────────────────────────

    def _setup_tray(self) -> None:
        """Skapar tray-ikon med snabbmeny (om systemfältet finns)."""
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(self.windowIcon())
        menu = QMenu()
        show_act = menu.addAction("Visa Pärmetikett Generator")
        show_act.triggered.connect(self._show_from_tray)
        menu.addSeparator()
        upd_act = menu.addAction("⬇️ Sök uppdatering nu")
        upd_act.triggered.connect(self.check_updates_clicked)
        heal_tray_act = menu.addAction("🩺 Självläkning & kontrollera filer")
        heal_tray_act.triggered.connect(self.run_self_healing_clicked)
        if getattr(self, "act_auto_update", None) is not None:
            menu.addAction(self.act_auto_update)  # samma action = synkad
        menu.addSeparator()
        support = menu.addMenu("💖 Stöd Pärmetikett Generator…")
        self._fill_support_menu(support)
        menu.addSeparator()
        quit_act = menu.addAction("Avsluta")
        quit_act.triggered.connect(QApplication.quit)
        self.tray.setContextMenu(menu)
        self.tray.setToolTip("Pärmetikett Generator")
        # v1.15.1: vänsterklick/dubbelklick på ikonen öppnar appen
        # (tidigare gjorde klick ingenting — endast snabbmenyn funkade)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _on_tray_activated(self, reason) -> None:
        """Klick på tray-ikonen (v1.15.1): vänsterklick eller dubbelklick
        öppnar fönstret; högerklick visar snabbmenyn (Qt-default)."""
        if reason in (
            QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick,
        ):
            self._show_from_tray()

    def _show_from_tray(self) -> None:
        """Öppnar fönstret från tray — rensar minimerat-tillstånd och
        visar NORMALT (show() kan återställa som minimerat = osynligt)."""
        state = self.windowState() & ~Qt.WindowState.WindowMinimized
        self.setWindowState(state | Qt.WindowState.WindowActive)
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _tray_notify(self, title: str, message: str) -> None:
        if self.tray is not None:
            self.tray.showMessage(
                title, message, QSystemTrayIcon.Information, 6000
            )

    # ──────────────────────────────────────────────────────
    # SPRÅK (#7) — sv/en live
    # ──────────────────────────────────────────────────────

    def _switch_language(self, lang: str) -> None:
        global CURRENT_LANGUAGE
        if lang not in ("sv", "en") or lang == CURRENT_LANGUAGE:
            return
        CURRENT_LANGUAGE = lang
        self.saved["gui_language"] = lang
        self.save_settings()
        apply_language(self)
        self.act_lang_sv.setChecked(lang == "sv")
        self.act_lang_en.setChecked(lang == "en")
        self._update_verifikat_info()
        LoggModule.logg.log_app(f"GUI-språk ändrat: {lang}")

    def _switch_theme(self, theme: str) -> None:
        """Byter gränssnittstema live ('light' | 'office' | 'dark')."""
        global CURRENT_THEME
        if theme not in VALID_THEMES:
            return
        CURRENT_THEME = theme
        self.saved["ui_theme"] = theme
        app_inst = QApplication.instance()
        if app_inst is not None:
            app_inst.setStyleSheet(build_qss(theme))
        for code, act in getattr(self, "theme_actions", {}).items():
            act.blockSignals(True)
            act.setChecked(code == theme)
            act.blockSignals(False)
        combo = getattr(self, "theme_combo", None)
        if combo is not None:
            idx = combo.findData(theme)
            if idx >= 0 and combo.currentIndex() != idx:
                combo.blockSignals(True)
                combo.setCurrentIndex(idx)
                combo.blockSignals(False)
        _apply_vector_icons(self)
        self.save_settings()
        LoggModule.logg.log_app(f"Tema ändrat: {theme}")

    def cycle_theme_clicked(self) -> None:
        """Växlar snabbt mellan Ljust -> Mjukt kontorstema -> Mörkt tema."""
        order = list(VALID_THEMES)
        cur_idx = order.index(CURRENT_THEME) if CURRENT_THEME in order else 0
        next_theme = order[(cur_idx + 1) % len(order)]
        self._switch_theme(next_theme)

    # ──────────────────────────────────────────────────────
    # SKRIVBORDSGENVÄG (§9) — starta utan terminal
    # ──────────────────────────────────────────────────────

    def _create_desktop_shortcut(self) -> None:
        """Skapar .lnk på skrivbordet → pythonw folder.py (inget terminal)."""
        if not sys.platform.startswith("win"):
            QMessageBox.information(
                self, "Windows", "Genvägar skapas bara på Windows."
            )
            return
        esc = SjalvlakningModule.escape_powershell_single_quoted
        pythonw = esc(AutostartModule.resolve_pythonw())
        script = esc(str(Path(__file__).resolve()))
        root_str = esc(str(APP_ROOT))
        shortcut_name = esc(DESKTOP_SHORTCUT_NAME)
        ico_str = esc(str(APP_LOGOTYP_ICO.resolve()))
        icon_clause = (
            f"$lnk.IconLocation = '{ico_str},0'; "
            if APP_LOGOTYP_ICO.is_file() else ""
        )
        ps_command = (
            "$ws = New-Object -ComObject WScript.Shell; "
            "$desktop = [Environment]::GetFolderPath('Desktop'); "
            f"$lnk = $ws.CreateShortcut((Join-Path $desktop "
            f"'{shortcut_name}')); "
            f"$lnk.TargetPath = '{pythonw}'; "
            f"$lnk.Arguments = '\"{script}\"'; "
            f"$lnk.WorkingDirectory = '{root_str}'; "
            f"{icon_clause}"
            "$lnk.Save()"
        )
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        try:
            subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_command],
                check=True, capture_output=True, creationflags=flags,
            )
            LoggModule.logg.log_app(
                f"Skrivbordsgenväg skapad: {pythonw} \"{script}\""
            )
            QMessageBox.information(
                self, "Genväg skapad ✅",
                f"'{DESKTOP_SHORTCUT_NAME}' ligger nu på skrivbordet och "
                "startar appen UTAN terminal (pythonw).\n\n"
                "Tips: Starta_Parmetikett.vbs i programmappen gör "
                "samma sak — dubbelklicka bara.",
            )
        except Exception as exc:
            LoggModule.logg.log_error("SHORTCUT", str(exc))
            QMessageBox.warning(
                self, "Misslyckades",
                f"Kunde inte skapa genvägen:\n{exc}\n\n"
                "Använd Starta_Parmetikett.vbs i programmappen i stället "
                "(dubbelklicka — startar utan terminal).",
            )

    def _open_link(self, url: str) -> None:
        """Öppnar en länk i standardwebbläsaren (loggas i apploggen)."""
        QDesktopServices.openUrl(QUrl(url))
        LoggModule.logg.log_app(f"Länk öppnad: {url}")

    def _show_support_dialog(self) -> None:
        """Visar donationsdialog med alla donationsuppgifter & direktknappar."""
        box = QMessageBox(self)
        box.setWindowTitle(tr_text("💖 Stöd Pärmetikett Generator…"))
        brand_pix = _brand_pixmap_hidpi(64)
        if brand_pix is not None:
            box.setIconPixmap(brand_pix)
        links_txt = "\n".join(
            f"  • {tr_text(text)}: {url}" for text, url in SUPPORT_LINKS
        )
        box.setText(
            "Pärmetikett Generator är helt gratis och reklamfri.\n"
            "Donationer är frivilliga och låser inte upp några funktioner.\n\n"
            f"Donationsuppgifter:\n{links_txt}\n\n"
            f"GitHub: {GITHUB_PROJECT}"
        )
        paypal_btn = box.addButton(
            tr_text("Donera via PayPal"), QMessageBox.ActionRole
        )
        kofi_btn = box.addButton(
            tr_text("Bjud på en kaffe via Ko-fi"), QMessageBox.ActionRole
        )
        box.addButton(QMessageBox.Close)
        box.exec()
        clicked = box.clickedButton()
        if clicked == paypal_btn:
            self._open_link(SUPPORT_LINKS[0][1])
        elif clicked == kofi_btn:
            self._open_link(SUPPORT_LINKS[1][1])

    def _show_about(self) -> None:
        version = UpdaterModule.read_installed_version()
        links = "\n".join(
            f"{text}: {url}" for text, url in SUPPORT_LINKS
        )
        box = QMessageBox(self)
        box.setWindowTitle("Om Pärmetikett Generator")
        brand_pix = _brand_pixmap_hidpi(64)
        if brand_pix is not None:
            box.setIconPixmap(brand_pix)
        box.setText(
            f"Pärmetikett Generator {version}\n"
            f"Qt6 (PySide6) · {get_copyright_notice()}\n\n"
            "• Skarp vektorlogotyp (SVG + äkta CMYK-PDF för tryck)\n"
            "• Appen är gratis och reklamfri — inga konton eller krav.\n"
            "• Donationer är frivilliga och låser inte upp funktioner.\n\n"
            f"{links}\n\n"
            f"Projekt: {GITHUB_PROJECT}"
        )
        box.exec()

    # ──────────────────────────────────────────────────────
    # GENERATOR-FLIK (samma layout: vänsterpanel + etiketter)
    # ──────────────────────────────────────────────────────

    def _build_generator_tab(self) -> None:
        layout = QHBoxLayout(self.generator_tab)
        layout.setContentsMargins(14, 14, 14, 14)

        # ── VÄNSTER PANEL (luftiga kort, minimalt med scroll) ──
        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setMinimumWidth(330)
        left_scroll.setFrameShape(QFrame.NoFrame)
        left = QWidget()
        left_v = QVBoxLayout(left)
        left_v.setContentsMargins(6, 6, 12, 10)
        left_v.setSpacing(10)

        # ── Logotyp-header + snabb temaväxlare ──────────
        header_row = QHBoxLayout()
        header_row.setSpacing(10)
        header_pix = _brand_pixmap_hidpi(44)
        if header_pix is not None:
            brand = QLabel()
            brand.setPixmap(header_pix)
            brand.setFixedSize(44, 44)
            header_row.addWidget(brand)
        name = QLabel("Pärmetikett Generator")
        name.setObjectName("h1")
        header_row.addWidget(name)
        header_row.addStretch(1)
        theme_quick_btn = QPushButton("🌓 Tema")
        theme_quick_btn.setObjectName("compactTool")
        theme_quick_btn.setToolTip(
            "Växla mellan Ljust tema, Mjukt kontorstema och Mörkt tema"
        )
        theme_quick_btn.clicked.connect(self.cycle_theme_clicked)
        header_row.addWidget(theme_quick_btn)
        left_v.addLayout(header_row)

        left_scroll.setWidget(left)
        layout.addWidget(left_scroll)

        # Etikettyp — luftigt 2-kolumnsval för ryggetiketter + Index under
        type_box = QGroupBox("Etikettyp")
        type_v = QVBoxLayout(type_box)
        type_v.setSpacing(6)
        self.type_buttons = {}
        spine_type_row = QHBoxLayout()
        spine_type_row.setSpacing(14)
        for text, value in (
            ("Smal (41×64 mm)", "rygg_smal"),
            ("Tjock (57×64 mm)", "rygg_tjock"),
        ):
            radio = QRadioButton(text)
            radio.setChecked(value == self._label_type)
            radio.toggled.connect(
                lambda _checked: self.update_label_fields(True)
            )
            self.type_buttons[value] = radio
            spine_type_row.addWidget(radio)
        spine_type_row.addStretch(1)
        type_v.addLayout(spine_type_row)
        index_radio = QRadioButton("Index (A4)")
        index_radio.setChecked(self._label_type == "index")
        index_radio.toggled.connect(
            lambda _checked: self.update_label_fields(True)
        )
        self.type_buttons["index"] = index_radio
        type_v.addWidget(index_radio)
        left_v.addWidget(type_box)

        # Logotyp — tydlig gruppering med parvisa sekundärknappar
        logo_box = QGroupBox("Logotyp")
        logo_v = QVBoxLayout(logo_box)
        logo_v.setSpacing(8)
        hint = QLabel("PDF, SVG, EPS, AI, PNG, JPG …")
        hint.setObjectName("muted")
        logo_v.addWidget(hint)
        combo_row = QHBoxLayout()
        combo_row.setSpacing(6)
        self.logo_combo = ParmComboBox()
        self.logo_combo.setToolTip("Välj logotyp ur Logotyp-mappen")
        self.logo_combo.currentIndexChanged.connect(
            self._on_logo_combo_selected
        )
        combo_row.addWidget(self.logo_combo, 1)
        logo_refresh = QPushButton("↻")
        logo_refresh.setFixedWidth(38)
        logo_refresh.setToolTip("Uppdatera listan från Logotyp-mappen")
        logo_refresh.clicked.connect(self._refresh_logo_combo)
        combo_row.addWidget(logo_refresh)
        logo_v.addLayout(combo_row)

        choose = QPushButton("📁 Välj logotyp (PDF/SVG/EPS…)")
        choose.clicked.connect(self.choose_logo)
        logo_v.addWidget(choose)
        use_app = QPushButton("⭐ Använd appens logotyp (vektor)")
        use_app.clicked.connect(self.use_app_logo)
        logo_v.addWidget(use_app)

        folder_clear_row = QHBoxLayout()
        folder_clear_row.setSpacing(8)
        open_folder = QPushButton("📂 Öppna Logotyp-mappen")
        open_folder.clicked.connect(self.open_logo_folder)
        folder_clear_row.addWidget(open_folder, 1)
        clear = QPushButton("✕ Ta bort logotyp")
        clear.clicked.connect(self.clear_logo)
        folder_clear_row.addWidget(clear)
        logo_v.addLayout(folder_clear_row)

        self.logo_label = QLabel("Ingen logotyp vald")
        self.logo_label.setObjectName("muted")
        self.logo_label.setWordWrap(True)
        logo_v.addWidget(self.logo_label)

        top_row = QHBoxLayout()
        top_row.setSpacing(8)
        top_row.addWidget(QLabel("Logga från topp (px):"))
        self.logo_top_spin = ParmSpinBox()
        self.logo_top_spin.setRange(0, 100)
        self.logo_top_spin.setValue(int(self.saved.get("logo_top_px", 5)))
        self.logo_top_spin.valueChanged.connect(self.on_logo_top_changed)
        top_row.addWidget(self.logo_top_spin)
        top_row.addStretch(1)
        logo_v.addLayout(top_row)

        # #2 (v1.21.0): Hopfällbar Avancerat-del i Logotyp-kortet
        adv_open = bool(self.saved.get("logo_advanced_open", False))
        self.logo_adv_toggle_btn = QPushButton(
            "▾ Avancerade vektorverktyg"
            if adv_open else "▸ Avancerade vektorverktyg"
        )
        self.logo_adv_toggle_btn.setObjectName("subtleToggle")
        self.logo_adv_toggle_btn.setToolTip(
            "Fäll ut/in verktyg för tryckvektor-export (SVG + CMYK-PDF) "
            "och valfri Inkscape-koppling."
        )
        self.logo_adv_toggle_btn.clicked.connect(self._toggle_logo_advanced)
        logo_v.addWidget(self.logo_adv_toggle_btn)

        self.logo_advanced_container = QWidget()
        adv_v = QVBoxLayout(self.logo_advanced_container)
        adv_v.setContentsMargins(0, 4, 0, 0)
        adv_v.setSpacing(6)
        export_vec = QPushButton("🎨 Exportera tryckvektor (SVG + CMYK-PDF)")
        export_vec.setToolTip(
            "Sparar redigerbara vektororiginal för tryck (SVG med lager + "
            "äkta CMYK-PDF med skärmärken) i export-mappen."
        )
        export_vec.clicked.connect(self.export_print_vector_logo)
        adv_v.addWidget(export_vec)

        self.inkscape_btn = QPushButton("🔗 Koppla Inkscape")
        self.inkscape_btn.setToolTip(
            "Koppla din Inkscape-installation (valfri). Hittas ej: välj "
            "inkscape.exe manuellt. Kopplad Inkscape används FÖRST vid "
            "SVG/EPS-konvertering."
        )
        self.inkscape_btn.clicked.connect(self.toggle_inkscape_link)
        adv_v.addWidget(self.inkscape_btn)
        self.inkscape_label = QLabel()
        self.inkscape_label.setObjectName("muted")
        self.inkscape_label.setWordWrap(True)
        adv_v.addWidget(self.inkscape_label)
        self.logo_advanced_container.setVisible(adv_open)
        logo_v.addWidget(self.logo_advanced_container)
        left_v.addWidget(logo_box)
        self._refresh_logo_label()

        # Åtgärder — luftigt 2×2-rutnät för alla huvudknappar
        create_row = QHBoxLayout()
        create_row.setSpacing(8)
        create = QPushButton("📄 SKAPA PDF")
        create.setObjectName("accent")
        create.clicked.connect(lambda _checked=False: self.create_pdf())
        create_row.addWidget(create, 1)
        print_btn = QPushButton("🖨 Skriv ut direkt")
        print_btn.clicked.connect(lambda: self.create_pdf(print_after=True))
        create_row.addWidget(print_btn, 1)
        left_v.addLayout(create_row)

        extra_actions_row = QHBoxLayout()
        extra_actions_row.setSpacing(8)
        arkivindex_btn = QPushButton("🗂 Skapa arkivindex (A4)")
        arkivindex_btn.setToolTip(
            "A4-ark med platskoder A1-01, A1-02 … för dina pärmar"
        )
        arkivindex_btn.clicked.connect(self.create_arkivindex_pdf)
        extra_actions_row.addWidget(arkivindex_btn, 1)
        export_btn = QPushButton("📤 Öppna Export-mappen")
        export_btn.clicked.connect(self.open_export_folder)
        extra_actions_row.addWidget(export_btn, 1)
        left_v.addLayout(extra_actions_row)

        # Verifikat
        verifikat_box = QGroupBox("Verifikat (hela året)")
        verifikat_v = QVBoxLayout(verifikat_box)
        verifikat_v.setSpacing(8)
        period_row = QHBoxLayout()
        period_row.setSpacing(8)
        period_row.addWidget(QLabel("Period:"))
        self.period_combo = ParmComboBox()
        self.period_combo.addItems(["manad", "kvartal", "halvar"])
        saved_period = str(self.saved.get("verifikat_period", "manad"))
        if saved_period in VerifikatModule.PERIOD_MODES:
            self.period_combo.setCurrentText(saved_period)
        period_row.addWidget(self.period_combo, 1)
        period_row.addWidget(QLabel("Språk:"))
        self.language_combo = ParmComboBox()
        self.language_combo.addItems(["se", "en", "no"])
        saved_language = str(self.saved.get("verifikat_language", "se"))
        if saved_language in VerifikatModule.MONTHS_BY_LANGUAGE:
            self.language_combo.setCurrentText(saved_language)
        period_row.addWidget(self.language_combo)
        verifikat_v.addLayout(period_row)
        self.period_combo.currentTextChanged.connect(
            lambda _t: self._update_verifikat_info()
        )
        self.language_combo.currentTextChanged.connect(
            lambda _t: self._update_verifikat_info()
        )

        year_row = QHBoxLayout()
        year_row.setSpacing(8)
        year_row.addWidget(QLabel("År:"))
        self.year_spin = ParmSpinBox()
        self.year_spin.setRange(
            VerifikatModule.MIN_YEAR, VerifikatModule.MAX_YEAR
        )
        saved_year = int(self.saved.get("verifikat_year", 0)) or (
            get_copyright_year()
        )
        self.year_spin.setValue(saved_year)
        year_row.addWidget(self.year_spin, 1)
        year_row.addWidget(QLabel("Lappar/mån:"))
        self.per_month_spin = ParmSpinBox()
        self.per_month_spin.setRange(
            VerifikatModule.MIN_PER_MONTH, VerifikatModule.MAX_PER_MONTH
        )
        self.per_month_spin.setValue(
            int(self.saved.get("verifikat_per_month", 2))
        )
        self.per_month_spin.valueChanged.connect(
            lambda _v: self._update_verifikat_info()
        )
        year_row.addWidget(self.per_month_spin)
        verifikat_v.addLayout(year_row)

        self.verifikat_info = QLabel()
        self.verifikat_info.setObjectName("muted")
        self.verifikat_info.setWordWrap(True)
        verifikat_v.addWidget(self.verifikat_info)
        self._update_verifikat_info()

        verifikat_std = QPushButton("🧾 Skapa STANDARD (2 / månad)")
        verifikat_std.setObjectName("accent")
        verifikat_std.clicked.connect(
            lambda _checked=False: self.create_verifikat_pdf(2)
        )
        verifikat_v.addWidget(verifikat_std)
        verifikat_one = QPushButton("🧾 Skapa valt antal / månad")
        verifikat_one.clicked.connect(
            lambda _checked=False: self.create_verifikat_pdf()
        )
        verifikat_v.addWidget(verifikat_one)
        verifikat_both = QPushButton("🧾 Skapa BÅDA (1 & 2 per månad)")
        verifikat_both.clicked.connect(self.create_verifikat_both)
        verifikat_v.addWidget(verifikat_both)
        left_v.addWidget(verifikat_box)
        left_v.addStretch(1)

        # ── HÖGER PANEL — etikettexter i luftigt eget kort ──
        right = QWidget()
        right_v = QVBoxLayout(right)
        right_v.setContentsMargins(10, 6, 4, 4)
        right_v.setSpacing(10)
        right_hdr_row = QHBoxLayout()
        right_hdr_row.setSpacing(12)
        right_header = QLabel("Etiketttext")
        right_header.setObjectName("h1")
        right_hdr_row.addWidget(right_header)
        right_hdr_row.addStretch(1)

        antal_quick_lbl = QLabel("Antal:")
        right_hdr_row.addWidget(antal_quick_lbl)
        self.antal_gen_spin = ParmSpinBox()
        self.antal_gen_spin.setRange(1, 50)
        self.antal_gen_spin.setMinimumWidth(68)
        self.antal_gen_spin.setToolTip(
            "Antal etikettrader (Ctrl+N lägger till en rad)"
        )
        self.antal_gen_spin.setValue(int(self.saved.get("label_count", 1)))
        self.antal_gen_spin.valueChanged.connect(
            lambda val: self._sync_antal_spins(val)
        )
        right_hdr_row.addWidget(self.antal_gen_spin)

        self.duplex_gen_check = QCheckBox(
            "🔄 Dubbelsidig rygglapp (innehåll på baksidan)"
        )
        self.duplex_gen_check.setToolTip(
            "Skapar speglad baksida (Sida 2, 4 …) med pärmens innehållslista "
            "som syns genom plastfickans insida vid dubbelsidig utskrift."
        )
        self.duplex_gen_check.setChecked(
            bool(self.saved.get("duplex_backside", False))
        )
        self.duplex_gen_check.toggled.connect(
            lambda checked: self._on_duplex_toggled(checked)
        )
        right_hdr_row.addWidget(self.duplex_gen_check)
        right_v.addLayout(right_hdr_row)

        rows_card = QFrame()
        rows_card.setObjectName("rowsCard")
        rows_card_v = QVBoxLayout(rows_card)
        rows_card_v.setContentsMargins(14, 12, 14, 12)
        rows_card_v.setSpacing(10)

        # #3 (v1.21.0): Snabbverktyg ovanför etikettradrna
        rows_toolbar = QHBoxLayout()
        rows_toolbar.setSpacing(8)
        sel_all_btn = QPushButton("☑ Markera alla")
        sel_all_btn.setObjectName("compactTool")
        sel_all_btn.setToolTip("Kryssar för alla etikettrader")
        sel_all_btn.clicked.connect(self.select_all_label_rows)
        rows_toolbar.addWidget(sel_all_btn)

        desel_all_btn = QPushButton("☐ Avmarkera alla")
        desel_all_btn.setObjectName("compactTool")
        desel_all_btn.setToolTip("Avmarkerar alla etikettrader")
        desel_all_btn.clicked.connect(self.deselect_all_label_rows)
        rows_toolbar.addWidget(desel_all_btn)

        paste_list_btn = QPushButton("📋 Klistra in lista")
        paste_list_btn.setObjectName("compactTool")
        paste_list_btn.setToolTip(
            "Klistrar in flerradig lista ur urklipp och fördelar raderna "
            "automatiskt till Etikett 1..N (2 tabb-kolumner fyller även baksidan)."
        )
        paste_list_btn.clicked.connect(self.paste_multiline_into_rows)
        rows_toolbar.addWidget(paste_list_btn)

        rows_toolbar.addStretch(1)

        clear_rows_btn = QPushButton("🗑 Rensa rader")
        clear_rows_btn.setObjectName("compactTool")
        clear_rows_btn.setToolTip("Tömmer alla etikettrader (kan ångras)")
        clear_rows_btn.clicked.connect(self.clear_all_label_rows_text)
        rows_toolbar.addWidget(clear_rows_btn)

        self.undo_rows_btn = QPushButton("↩ Ångra")
        self.undo_rows_btn.setObjectName("compactTool")
        self.undo_rows_btn.setEnabled(False)
        self.undo_rows_btn.setToolTip(
            "Återställer etikettradrna före senaste rensning eller inklistring"
        )
        self.undo_rows_btn.clicked.connect(self.undo_label_rows_change)
        rows_toolbar.addWidget(self.undo_rows_btn)
        rows_card_v.addLayout(rows_toolbar)

        rows_scroll = QScrollArea()
        rows_scroll.setWidgetResizable(True)
        rows_scroll.setFrameShape(QFrame.NoFrame)
        self.rows_container = QWidget()
        self.rows_container.setObjectName("rowsContainer")
        self.rows_layout = QVBoxLayout(self.rows_container)
        self.rows_layout.setContentsMargins(2, 2, 6, 2)
        self.rows_layout.setSpacing(10)
        rows_scroll.setWidget(self.rows_container)
        rows_card_v.addWidget(rows_scroll)
        right_v.addWidget(rows_card, 1)

        # QSplitter (v1.12.0): dra mellan panelerna — högerpanel växer
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left_scroll)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(8)
        applied_saved_sizes = False
        saved_sizes = str(self.saved.get("splitter_sizes", "") or "")
        if "," in saved_sizes:
            try:
                sizes = [int(x) for x in saved_sizes.split(",") if x.strip()]
                if len(sizes) == 2 and all(s >= 200 for s in sizes):
                    splitter.setSizes(sizes)
                    applied_saved_sizes = True
            except ValueError:
                pass
        if not applied_saved_sizes:
            splitter.setSizes([415, 735])
        splitter.splitterMoved.connect(self._on_splitter_moved)
        layout.addWidget(splitter)

    # ──────────────────────────────────────────────────────
    # INSTÄLLNINGAR-FLIK — här ställs allt in (v1.10.0)
    # ──────────────────────────────────────────────────────

    def _build_settings_tab(self) -> None:
        layout = QVBoxLayout(self.settings_tab)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)
        settings_hdr = QHBoxLayout()
        settings_hdr.setSpacing(10)
        settings_pix = _brand_pixmap_hidpi(32)
        if settings_pix is not None:
            settings_brand = QLabel()
            settings_brand.setPixmap(settings_pix)
            settings_brand.setFixedSize(32, 32)
            settings_hdr.addWidget(settings_brand)
        settings_title = QLabel("Inställningar")
        settings_title.setObjectName("rubrik")
        settings_hdr.addWidget(settings_title)
        settings_hdr.addStretch(1)
        layout.addLayout(settings_hdr)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        inner = QWidget()
        inner_v = QVBoxLayout(inner)
        inner_v.setContentsMargins(2, 2, 6, 6)
        inner_v.setSpacing(14)

        # Övre 2-kolumnsrad: Etiketter & utskrift  |  App & system
        top_cards_row = QHBoxLayout()
        top_cards_row.setSpacing(16)

        etikett_box = QGroupBox("Etiketter & utskrift")
        etikett_v = QVBoxLayout(etikett_box)
        etikett_v.setSpacing(8)
        self.multi_label_check = QCheckBox("Flera etiketter")
        self.multi_label_check.setChecked(
            bool(self.saved.get("multi_label", False))
        )
        etikett_v.addWidget(self.multi_label_check)
        self.cut_lines_check = QCheckBox("Klipplinjer (kant till kant)")
        self.cut_lines_check.setChecked(
            bool(self.saved.get("cut_lines", True))
        )
        etikett_v.addWidget(self.cut_lines_check)
        self.corner_marks_check = QCheckBox("Förstärkta hörnmarkeringar")
        self.corner_marks_check.setChecked(
            bool(self.saved.get("corner_marks", False))
        )
        etikett_v.addWidget(self.corner_marks_check)
        self.barcode_check = QCheckBox("Streckkod (Code 128) på etiketten")
        self.barcode_check.setChecked(
            bool(self.saved.get("barcode_labels", False))
        )
        etikett_v.addWidget(self.barcode_check)
        self.logo_contrast_check = QCheckBox("Automatisk logotypkontrast")
        self.logo_contrast_check.setChecked(
            bool(self.saved.get("logo_contrast", False))
        )
        etikett_v.addWidget(self.logo_contrast_check)
        self.duplex_check = QCheckBox(
            "🔄 Dubbelsidig rygglapp (innehåll på baksidan)"
        )
        self.duplex_check.setToolTip(
            "Ritar speglad baksida på nästa A4-sida så innehållslistan syns "
            "genom plastfickans insida vid dubbelsidig utskrift."
        )
        self.duplex_check.setChecked(
            bool(self.saved.get("duplex_backside", False))
        )
        self.duplex_check.toggled.connect(
            lambda checked: self._on_duplex_toggled(checked)
        )
        etikett_v.addWidget(self.duplex_check)
        self.separate_rows_check = QCheckBox(
            "📄 Skapa även en PDF per rad"
        )
        self.separate_rows_check.setChecked(
            bool(self.saved.get("separate_row_pdfs", False))
        )
        self.separate_rows_check.toggled.connect(
            lambda _c: self.save_settings()
        )
        etikett_v.addWidget(self.separate_rows_check)
        antal_row = QHBoxLayout()
        antal_row.setSpacing(8)
        antal_row.addWidget(QLabel("Antal etiketter:"))
        self.antal_spin = ParmSpinBox()
        self.antal_spin.setRange(1, 50)
        self.antal_spin.setMinimumWidth(72)
        self.antal_spin.setValue(int(self.saved.get("label_count", 1)))
        self.antal_spin.valueChanged.connect(
            lambda val: self._sync_antal_spins(val)
        )
        antal_row.addWidget(self.antal_spin)
        antal_row.addStretch(1)
        etikett_v.addLayout(antal_row)
        etikett_v.addStretch(1)
        top_cards_row.addWidget(etikett_box, 1)

        app_box = QGroupBox("App & system")
        app_v = QVBoxLayout(app_box)
        app_v.setSpacing(8)
        self.auto_update_checkbox = QCheckBox(
            "🕒 Auto-uppdatering 00:00 varje dag"
        )
        self.auto_update_checkbox.setChecked(
            bool(self.saved.get("auto_update_daily", True))
        )
        self.auto_update_checkbox.toggled.connect(
            self._on_auto_update_toggled
        )
        app_v.addWidget(self.auto_update_checkbox)
        self.autostart_checkbox = QCheckBox("🚀 Autostart vid inloggning")
        self.autostart_checkbox.setChecked(
            AutostartModule.is_autostart_enabled()
        )
        self.autostart_checkbox.toggled.connect(
            self._on_autostart_toggled
        )
        app_v.addWidget(self.autostart_checkbox)
        self.tray_checkbox = QCheckBox(
            "📁 Minimera till systemfältet vid stängning"
        )
        self.tray_checkbox.setChecked(
            bool(self.saved.get("minimize_to_tray", False))
        )
        self.tray_checkbox.toggled.connect(lambda _c: self.save_settings())
        app_v.addWidget(self.tray_checkbox)
        self.start_minimized_check = QCheckBox(
            "🔽 Starta minimerad i systemfältet (tray)"
        )
        self.start_minimized_check.setChecked(
            bool(self.saved.get("start_minimized", False))
        )
        self.start_minimized_check.toggled.connect(
            lambda _c: self.save_settings()
        )
        app_v.addWidget(self.start_minimized_check)

        theme_row = QHBoxLayout()
        theme_row.setSpacing(8)
        theme_row.addWidget(QLabel("Tema:"))
        self.theme_combo = ParmComboBox()
        for t_code, t_label_sv in THEME_LABELS_SV.items():
            self.theme_combo.addItem(tr_text(t_label_sv), t_code)
        init_t_idx = self.theme_combo.findData(CURRENT_THEME)
        if init_t_idx >= 0:
            self.theme_combo.setCurrentIndex(init_t_idx)
        self.theme_combo.currentIndexChanged.connect(
            lambda _idx: self._switch_theme(
                str(self.theme_combo.currentData() or "light")
            )
        )
        theme_row.addWidget(self.theme_combo)
        theme_row.addStretch(1)
        app_v.addLayout(theme_row)

        logg_row = QHBoxLayout()
        logg_row.setSpacing(8)
        logg_row.addWidget(QLabel("Spara dagliga loggar (dagar):"))
        self.log_retention_spin = ParmSpinBox()
        self.log_retention_spin.setRange(7, 365)
        self.log_retention_spin.setMinimumWidth(72)
        self.log_retention_spin.setValue(
            int(self.saved.get("log_retention_days", 90))
        )
        self.log_retention_spin.valueChanged.connect(
            lambda _v: self.save_settings()
        )
        logg_row.addWidget(self.log_retention_spin)
        logg_row.addStretch(1)
        app_v.addLayout(logg_row)

        info = QLabel(
            "Texten anpassas alltid automatiskt: den fyller etiketten "
            "med 5 px marginal från kanterna och delas aldrig upp på "
            "flera rader."
        )
        info.setObjectName("muted")
        info.setWordWrap(True)
        app_v.addWidget(info)
        app_v.addStretch(1)
        top_cards_row.addWidget(app_box, 1)
        inner_v.addLayout(top_cards_row)

        # Nedre admin-/verktygskort i full bredd med 2 luftiga knapprader
        maint_box = QGroupBox("Underhåll, säkerhetskopia & felsökning")
        maint_v = QVBoxLayout(maint_box)
        maint_v.setSpacing(10)

        upd_row = QHBoxLayout()
        upd_row.setSpacing(10)
        upd_btn = QPushButton("⬇️ Sök uppdatering")
        upd_btn.clicked.connect(self.check_updates_clicked)
        upd_row.addWidget(upd_btn)
        heal_settings_btn = QPushButton("🩺 Självläkning & kontrollera filer")
        heal_settings_btn.setToolTip(
            "Kontrollerar och reparerar lokala mappar, inställningar, "
            "loggar, vektorresurser och samtliga programfiler mot "
            "RELEASE_MANIFEST.json / GitHub Latest."
        )
        heal_settings_btn.clicked.connect(self.run_self_healing_clicked)
        upd_row.addWidget(heal_settings_btn)
        copy_logs_admin_btn = QPushButton("📋 Kopiera dagens loggar")
        copy_logs_admin_btn.setObjectName("accent")
        copy_logs_admin_btn.setToolTip(
            "Kopierar alla kvarvarande ej åtgärdade fel samt alla dagens "
            "loggar (endast idag) till urklipp (Ctrl+Shift+C)."
        )
        copy_logs_admin_btn.clicked.connect(self.copy_all_logs_clicked)
        upd_row.addWidget(copy_logs_admin_btn)
        upd_row.addStretch(1)
        maint_v.addLayout(upd_row)

        backup_row = QHBoxLayout()
        backup_row.setSpacing(10)
        backup_btn = QPushButton("📦 Säkerhetskopiera lokal data (ZIP)")
        backup_btn.setToolTip(
            "Sparar alla lokala inställningar, profiler och logotyper i ett "
            ".zip-paket i export-mappen (ett klick inför datorbyte)."
        )
        backup_btn.clicked.connect(self.backup_local_data_clicked)
        backup_row.addWidget(backup_btn)
        restore_btn = QPushButton("📥 Återställ lokal backup (ZIP)…")
        restore_btn.setToolTip(
            "Återställer inställningar, profiler och logotyper från ett "
            "tidigare sparat .zip-paket."
        )
        restore_btn.clicked.connect(self.restore_local_backup_clicked)
        backup_row.addWidget(restore_btn)
        backup_row.addStretch(1)
        maint_v.addLayout(backup_row)

        inner_v.addWidget(maint_box)
        inner_v.addStretch(1)
        scroll.setWidget(inner)
        layout.addWidget(scroll)

    # ──────────────────────────────────────────────────────
    # HJÄLP-FLIK — luftig 2-rads verktygspanel + läsyta
    # ──────────────────────────────────────────────────────

    def _build_help_tab(self) -> None:
        layout = QVBoxLayout(self.help_tab)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        tools_box = QGroupBox("Snabbverktyg & support")
        tools_v = QVBoxLayout(tools_box)
        tools_v.setSpacing(10)

        row1 = QHBoxLayout()
        row1.setSpacing(10)
        help_pix = _brand_pixmap_hidpi(36)
        if help_pix is not None:
            help_brand = QLabel()
            help_brand.setPixmap(help_pix)
            help_brand.setFixedSize(36, 36)
            row1.addWidget(help_brand)
        copy_logs_help_btn = QPushButton("📋 Kopiera dagens loggar")
        copy_logs_help_btn.setObjectName("accent")
        copy_logs_help_btn.setToolTip(
            "Kopierar alla kvarvarande ej åtgärdade fel + alla dagens loggar "
            "(endast idag) till urklipp (Ctrl+Shift+C)."
        )
        copy_logs_help_btn.clicked.connect(self.copy_all_logs_clicked)
        row1.addWidget(copy_logs_help_btn)
        diag_btn = QPushButton("📋 Skapa diagnostikrapport")
        diag_btn.setToolTip(
            "Samlar version, bibliotek, inställningar (utan känsliga "
            "vägar), aktiva fel och senaste loggrader i en textfil i "
            "Loggar\\diagnostik\\ — skicka den vid supportärenden."
        )
        diag_btn.clicked.connect(self.create_diagnostic_report)
        row1.addWidget(diag_btn)
        heal_help_btn = QPushButton("🩺 Självläkning & kontrollera filer")
        heal_help_btn.setToolTip(
            "Självläker lokala resurser/inställningar/loggar och verifierar "
            "alla programfiler (sha256) — kan även reparera direkt från "
            "GitHub Latest."
        )
        heal_help_btn.clicked.connect(self.run_self_healing_clicked)
        row1.addWidget(heal_help_btn)
        row1.addStretch(1)
        tools_v.addLayout(row1)

        row2 = QHBoxLayout()
        row2.setSpacing(10)
        backup_help_btn = QPushButton("📦 Säkerhetskopiera lokal data (ZIP)")
        backup_help_btn.setToolTip(
            "Skapar ett .zip-paket med alla lokala inställningar, profiler "
            "och logotyper."
        )
        backup_help_btn.clicked.connect(self.backup_local_data_clicked)
        row2.addWidget(backup_help_btn)
        vec_help_btn = QPushButton("🎨 Exportera tryckvektor (SVG + CMYK-PDF)")
        vec_help_btn.setToolTip(
            "Exporterar redigerbara tryckvektorfiler (SVG + CMYK-PDF) "
            "till export-mappen."
        )
        vec_help_btn.clicked.connect(self.export_print_vector_logo)
        row2.addWidget(vec_help_btn)
        donate_help_btn = QPushButton("💖 Stöd / Donera")
        donate_help_btn.setToolTip(
            "Visar donationsuppgifter (PayPal & Ko-fi) och öppnar i webbläsaren."
        )
        donate_help_btn.clicked.connect(self._show_support_dialog)
        row2.addWidget(donate_help_btn)
        row2.addStretch(1)
        tools_v.addLayout(row2)
        layout.addWidget(tools_box)

        help_view = QPlainTextEdit()
        help_view.setReadOnly(True)
        help_view.setObjectName("helpView")
        self.help_view = help_view   # språkbyte uppdaterar via apply_language
        help_view.setPlainText(build_help_text())
        layout.addWidget(help_view, 1)

    def create_diagnostic_report(self) -> None:
        """Skapar diagnostikrapport (v1.16.4) i Loggar/diagnostik/.

        Känsliga vägar tas BORT (last_logo_path/window_geometry ur
        settings; endast filNAMN för logotyp/inkscape) — rapporten är
        säker att skicka.
        """
        settings = dict(self.current_settings())
        settings.pop("last_logo_path", None)
        settings.pop("window_geometry", None)
        logo_namn = (
            Path(self.logo_path).name if self.logo_path else ""
        )
        typfiler: List[str] = []
        try:
            for fil in sorted(DEFAULT_LOGO_FOLDER.iterdir()):
                if fil.is_file():
                    typfiler.append(
                        f"{fil.name} ({fil.stat().st_size // 1024} kB)"
                    )
        except OSError:
            pass
        version_fil = Path(__file__).resolve().parent / "VERSION.txt"
        try:
            installerad = version_fil.read_text(encoding="utf-8").strip()
        except OSError:
            installerad = "?"
        text = DiagnostikModule.build_diagnostic_report(
            installed_version=installerad,
            settings=settings,
            logg=LoggModule.logg,
            logo_name=logo_namn,
            inkscape_path=LogoModule.get_preferred_inkscape(),
            export_folder=LabelModule.get_export_folder(),
            logotyp_files=typfiler,
        )
        path = DiagnostikModule.write_report(
            text, Path(__file__).resolve().parent / "Loggar"
        )
        LoggModule.logg.log_app(
            f"Diagnostikrapport skapad: {path.name}", kategori="LOGG"
        )
        self.open_file(path)
        QMessageBox.information(
            self, "Diagnostikrapport",
            f"✓ {path.name}\n\n"
            f"Sparad i:\n{path.parent}\n\n"
            "Skicka denna fil vid supportärenden — den innehåller "
            "inga känsliga vägar.",
        )

    # ──────────────────────────────────────────────────────
    # LOGGAR-FLIK (§8) — sortera + flytta kolumner (§10, inbyggt i Qt)
    # ──────────────────────────────────────────────────────

    def _build_logg_tab(self) -> None:
        layout = QVBoxLayout(self.logg_tab)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        # ── Övre filter- & verktygsrad ──────────────────
        dag_row = QHBoxLayout()
        dag_row.setSpacing(8)
        logg_pix = _brand_pixmap_hidpi(28)
        if logg_pix is not None:
            logg_brand = QLabel()
            logg_brand.setPixmap(logg_pix)
            logg_brand.setFixedSize(28, 28)
            dag_row.addWidget(logg_brand)
        dag_row.addWidget(QLabel("Dag:"))
        self.logg_dag_combo = ParmComboBox()
        dag_row.addWidget(self.logg_dag_combo)
        dag_row.addWidget(QLabel("Nivå:"))
        self.logg_niva_combo = ParmComboBox()
        self.logg_niva_combo.addItems(["Alla", "INFO", "VARNING", "FEL"])
        dag_row.addWidget(self.logg_niva_combo)
        self.logg_sok = QLineEdit()
        self.logg_sok.setPlaceholderText("Sök i loggen…")
        dag_row.addWidget(self.logg_sok, 1)
        copy_logs_btn = QPushButton("📋 Kopiera dagens loggar")
        copy_logs_btn.setObjectName("accent")
        copy_logs_btn.setToolTip(
            "Kopierar alla kvarvarande ej åtgärdade fel + alla dagens loggar "
            "(endast idag, helt ofiltrerat) till urklipp (Ctrl+Shift+C)."
        )
        copy_logs_btn.clicked.connect(self.copy_all_logs_clicked)
        dag_row.addWidget(copy_logs_btn)
        export_btn = QPushButton("💾 Exportera")
        export_btn.clicked.connect(self._export_logg_day)
        dag_row.addWidget(export_btn)
        refresh_btn = QPushButton("🔄 Uppdatera")
        refresh_btn.clicked.connect(self._refresh_loggar)
        dag_row.addWidget(refresh_btn)
        layout.addLayout(dag_row)

        self.logg_sammanfattning = QLabel("")
        self.logg_sammanfattning.setObjectName("muted")
        layout.addWidget(self.logg_sammanfattning)

        # Vertikal splitter så Daglogg, Fellogg och nedre paneler får luft
        logg_splitter = QSplitter(Qt.Orientation.Vertical)
        logg_splitter.setChildrenCollapsible(False)
        logg_splitter.setHandleWidth(8)

        self.logg_dag_view = QPlainTextEdit()
        self.logg_dag_view.setReadOnly(True)
        self.logg_dag_view.setMaximumBlockCount(5000)
        logg_splitter.addWidget(self.logg_dag_view)

        self.logg_dag_combo.currentTextChanged.connect(
            lambda _t: self._render_logg_day()
        )
        self.logg_niva_combo.currentTextChanged.connect(
            lambda _t: self._render_logg_day()
        )
        self.logg_sok.textChanged.connect(lambda _t: self._render_logg_day())

        fel_group = QGroupBox(
            "Fellogg — aktiva fel (åtgärdade fel försvinner automatiskt)"
        )
        fel_v = QVBoxLayout(fel_group)
        fel_v.setSpacing(8)
        self.fel_table = QTableWidget(0, 4)
        self.fel_table.setHorizontalHeaderLabels(
            ["Tid", "Kod", "Meddelande", "Antal"]
        )
        header = self.fel_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        header.setSectionsMovable(True)     # §10: flytta kolumner (dra)
        self.fel_table.setSortingEnabled(True)  # §10: sortera (klick)
        self.fel_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.fel_table.setAlternatingRowColors(True)
        self.fel_table.verticalHeader().setVisible(False)
        fel_v.addWidget(self.fel_table)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        clear_selected = QPushButton("✕ Rensa valda fel")
        clear_selected.clicked.connect(self._clear_selected_errors)
        buttons.addWidget(clear_selected)
        clear_all = QPushButton("🗑 Rensa alla")
        clear_all.clicked.connect(self._clear_all_errors)
        buttons.addWidget(clear_all)
        buttons.addStretch(1)
        copy_fel_btn = QPushButton("📋 Kopiera dagens loggar")
        copy_fel_btn.setToolTip(
            "Kopierar alla kvarvarande ej åtgärdade fel och alla dagens loggrader till urklipp."
        )
        copy_fel_btn.clicked.connect(self.copy_all_logs_clicked)
        buttons.addWidget(copy_fel_btn)
        refresh = QPushButton("🔄 Uppdatera")
        refresh.clicked.connect(self._refresh_loggar)
        buttons.addWidget(refresh)
        fel_v.addLayout(buttons)
        logg_splitter.addWidget(fel_group)

        # Nedre 2-kolumnsrad: Utskriftshistorik  |  Live-applogg sida vid sida
        bottom_row_widget = QWidget()
        bottom_row = QHBoxLayout(bottom_row_widget)
        bottom_row.setContentsMargins(0, 0, 0, 0)
        bottom_row.setSpacing(14)

        ut_group = QGroupBox("🖨 Utskriftshistorik (senaste 10)")
        ut_v = QHBoxLayout(ut_group)
        ut_v.setSpacing(8)
        self.utskrift_list = QListWidget()
        ut_v.addWidget(self.utskrift_list, 1)
        ut_again = QPushButton("🖨 Skriv ut igen")
        ut_again.setToolTip(
            "Skriver ut den markerade PDF:en till standardskrivaren"
        )
        ut_again.clicked.connect(self._print_selected_again)
        ut_v.addWidget(ut_again)
        bottom_row.addWidget(ut_group, 1)

        app_group = QGroupBox("Live-applogg (senaste 25 — full historik ovan)")
        app_v = QVBoxLayout(app_group)
        self.applog_view = QPlainTextEdit()
        self.applog_view.setReadOnly(True)
        app_v.addWidget(self.applog_view)
        bottom_row.addWidget(app_group, 1)

        logg_splitter.addWidget(bottom_row_widget)
        logg_splitter.setStretchFactor(0, 3)
        logg_splitter.setStretchFactor(1, 2)
        logg_splitter.setStretchFactor(2, 2)
        layout.addWidget(logg_splitter, 1)

        self._refresh_loggar()

    # ──────────────────────────────────────────────────────
    # ETIKETTFÄLT (samma logik som tkinter-versionen)
    # ──────────────────────────────────────────────────────

    def _label_type_value(self) -> str:
        for value, radio in self.type_buttons.items():
            if radio.isChecked():
                return value
        return "rygg_tjock"

    def _sync_antal_spins(self, val: int) -> None:
        """Synkar Antal-fältet mellan Generator och Inställningar."""
        for sp in (
            getattr(self, "antal_spin", None),
            getattr(self, "antal_gen_spin", None),
        ):
            if sp is not None and sp.value() != val:
                sp.blockSignals(True)
                sp.setValue(val)
                sp.blockSignals(False)
        if getattr(self, "antal_spin", None) is not None:
            self.update_label_fields(True)
            self.save_settings()

    def _on_duplex_toggled(self, checked: bool) -> None:
        """Synkar dubbelsidig-kryssrutan mellan Generator och Inställningar."""
        for cb in (
            getattr(self, "duplex_check", None),
            getattr(self, "duplex_gen_check", None),
        ):
            if cb is not None and cb.isChecked() != checked:
                cb.blockSignals(True)
                cb.setChecked(checked)
                cb.blockSignals(False)
        if getattr(self, "antal_spin", None) is not None:
            self.update_label_fields(True)
            self.save_settings()

    def update_label_fields(self, preserve: bool = False) -> None:
        """Skapar/uppdaterar textfälten (med checkruta + ev. baksidesfält)."""
        previous = (
            [editor.toPlainText().strip() for _cb, editor in self.label_rows]
            if preserve else []
        )
        previous_back = (
            [ed.toPlainText().strip() for ed in self.label_back_editors]
            if preserve else []
        )
        previous_include = (
            [cb.isChecked() for cb, _e in self.label_rows]
            if preserve else []
        )
        while self.rows_layout.count():
            item = self.rows_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self.label_rows.clear()
        self.label_back_editors.clear()

        is_index = self._label_type_value() == "index"
        show_back = bool(
            not is_index
            and getattr(self, "duplex_gen_check", None) is not None
            and self.duplex_gen_check.isChecked()
        )
        if getattr(self, "duplex_gen_check", None) is not None:
            self.duplex_gen_check.setEnabled(not is_index)
        if getattr(self, "antal_gen_spin", None) is not None:
            self.antal_gen_spin.setEnabled(not is_index)

        count = 12 if is_index else self.antal_spin.value()
        for index in range(count):
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(2, 2, 2, 2)
            row_layout.setSpacing(10)
            include = QCheckBox()
            include.setChecked(
                previous_include[index] if index < len(previous_include)
                else True
            )
            row_layout.addWidget(include)
            name = QLabel(f"Etikett {index + 1}:")
            name.setMinimumWidth(94)
            row_layout.addWidget(name)
            editor = QPlainTextEdit()
            editor.setPlaceholderText(
                tr_text("Framsida (ryggtext)…") if show_back else ""
            )
            editor.setFixedHeight(54 if show_back else 50)
            if index < len(previous):
                editor.setPlainText(previous[index])
            row_layout.addWidget(editor, 1)

            back_editor = QPlainTextEdit()
            back_editor.setPlaceholderText(
                tr_text("Baksida / innehåll (valfri — tomt = skrivlinjer)")
            )
            back_editor.setFixedHeight(54)
            if index < len(previous_back):
                back_editor.setPlainText(previous_back[index])
            back_editor.setVisible(show_back)
            row_layout.addWidget(back_editor, 1)

            self.rows_layout.addWidget(row)
            self.label_rows.append((include, editor))
            self.label_back_editors.append(back_editor)
        self.rows_layout.addStretch(1)

    def _included_texts(self) -> List[str]:
        """Texterna från ikryssade rader (i ordning)."""
        return [
            editor.toPlainText().strip()
            for include, editor in self.label_rows
            if include.isChecked()
        ]

    def _included_label_pairs(self) -> List[tuple]:
        """(framsida, baksida) för ikryssade rader med icke-tom framsida."""
        pairs: List[tuple] = []
        for idx, (include, editor) in enumerate(self.label_rows):
            if not include.isChecked():
                continue
            front = editor.toPlainText().strip()
            back = (
                self.label_back_editors[idx].toPlainText().strip()
                if idx < len(self.label_back_editors) else ""
            )
            if front:
                pairs.append((front, back))
        return pairs

    def _toggle_logo_advanced(self) -> None:
        """Fäller ut/in den avancerade delen i Logotyp-kortet (#2, v1.21.0)."""
        container = getattr(self, "logo_advanced_container", None)
        btn = getattr(self, "logo_adv_toggle_btn", None)
        if container is None or btn is None:
            return
        new_open = container.isHidden()
        container.setVisible(new_open)
        sv_label = (
            "▾ Avancerade vektorverktyg"
            if new_open else "▸ Avancerade vektorverktyg"
        )
        btn.setProperty("i18n_sv", sv_label)
        btn.setText(tr_text(sv_label))
        self.saved["logo_advanced_open"] = new_open
        self.save_settings()

    def _capture_rows_snapshot(self) -> None:
        """Sparar nuvarande etikettrader för 1-klicks Ångra."""
        snap: List[tuple] = []
        for idx, (cb, ed) in enumerate(self.label_rows):
            back_txt = (
                self.label_back_editors[idx].toPlainText()
                if idx < len(self.label_back_editors) else ""
            )
            snap.append((cb.isChecked(), ed.toPlainText(), back_txt))
        self._undo_rows_snapshot = snap
        undo_btn = getattr(self, "undo_rows_btn", None)
        if undo_btn is not None:
            undo_btn.setEnabled(bool(snap))

    def select_all_label_rows(self) -> None:
        """Kryssar för alla etikettrader (#3, v1.21.0)."""
        for cb, _ed in self.label_rows:
            cb.setChecked(True)

    def deselect_all_label_rows(self) -> None:
        """Avmarkerar alla etikettrader (#3, v1.21.0)."""
        for cb, _ed in self.label_rows:
            cb.setChecked(False)

    def clear_all_label_rows_text(self) -> None:
        """Tömmer alla etikettrader med Ångra-stöd (#3, v1.21.0)."""
        has_any = any(
            ed.toPlainText().strip() for _cb, ed in self.label_rows
        ) or any(
            bed.toPlainText().strip() for bed in self.label_back_editors
        )
        if not has_any:
            return
        self._capture_rows_snapshot()
        for _cb, ed in self.label_rows:
            ed.clear()
        for bed in self.label_back_editors:
            bed.clear()

    def undo_label_rows_change(self) -> None:
        """Återställer etikettradrna före senaste rensning/inklistring."""
        snap = self._undo_rows_snapshot
        if not snap:
            return
        is_index = self._label_type_value() == "index"
        if not is_index and len(snap) != self.antal_spin.value():
            self._sync_antal_spins(max(1, min(50, len(snap))))
        for idx, (checked, front_txt, back_txt) in enumerate(snap):
            if idx < len(self.label_rows):
                cb, ed = self.label_rows[idx]
                cb.setChecked(checked)
                ed.setPlainText(front_txt)
            if idx < len(self.label_back_editors):
                self.label_back_editors[idx].setPlainText(back_txt)
        self._undo_rows_snapshot = None
        if getattr(self, "undo_rows_btn", None) is not None:
            self.undo_rows_btn.setEnabled(False)

    def paste_multiline_into_rows(self) -> None:
        """Klistrar in flerradig lista ur urklipp direkt i Etikett 1..N (#3)."""
        clip = QApplication.clipboard()
        raw = clip.text() if clip is not None else ""
        is_index = self._label_type_value() == "index"
        cap = 12 if is_index else 50
        pairs = GuiHelpersModule.split_clipboard_into_label_rows(
            raw, max_rows=cap
        )
        if not pairs:
            QMessageBox.information(
                self,
                "Urklipp är tomt",
                "Kopiera först en eller flera rader text (t.ex. från Excel "
                "eller Anteckningar) och klicka sedan på '📋 Klistra in lista'.",
            )
            return

        self._capture_rows_snapshot()
        if not is_index and len(pairs) > self.antal_spin.value():
            self._sync_antal_spins(len(pairs))
        if not is_index and len(pairs) >= 2:
            self.multi_label_check.setChecked(True)
        if not is_index and any(back for _front, back in pairs):
            self._on_duplex_toggled(True)

        for idx, (front_txt, back_txt) in enumerate(pairs):
            if idx < len(self.label_rows):
                cb, ed = self.label_rows[idx]
                cb.setChecked(True)
                ed.setPlainText(front_txt)
            if back_txt and idx < len(self.label_back_editors):
                self.label_back_editors[idx].setPlainText(back_txt)

        LoggModule.logg.log_app(
            f"Klistrade in {len(pairs)} etikettrad(er) från urklipp",
            kategori="PDF",
        )

    def add_label_hotkey(self) -> None:
        """Ctrl+N lägger till ett etikettfält (max 50)."""
        if self._label_type_value() == "index":
            QMessageBox.information(self, "Info", "Index har alltid exakt 12 fält.")
            return
        if self.antal_spin.value() < 50:
            self.antal_spin.setValue(self.antal_spin.value() + 1)
            self.update_label_fields(True)

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt-API)
        if (event.modifiers() & Qt.ControlModifier) and event.key() == Qt.Key_N:
            self.add_label_hotkey()
        super().keyPressEvent(event)

    # ──────────────────────────────────────────────────────
    # INSTÄLLNINGAR (samma nycklar som tkinter-versionen)
    # ──────────────────────────────────────────────────────

    def current_settings(self) -> dict:
        settings = dict(self.saved)
        settings.update({
            "label_type": self._label_type_value(),
            "multi_label": self.multi_label_check.isChecked(),
            "cut_lines": self.cut_lines_check.isChecked(),
            "logo_top_px": self.logo_top_spin.value(),
            "verifikat_year": self.year_spin.value(),
            "verifikat_per_month": self.per_month_spin.value(),
            "verifikat_period": self.period_combo.currentText(),
            "verifikat_language": self.language_combo.currentText(),
            "barcode_labels": self.barcode_check.isChecked(),
            "corner_marks": self.corner_marks_check.isChecked(),
            "logo_contrast": self.logo_contrast_check.isChecked(),
            "auto_update_daily": self.auto_update_checkbox.isChecked(),
            "autostart_enabled": self.autostart_checkbox.isChecked(),
            "minimize_to_tray": self.tray_checkbox.isChecked(),
            "separate_row_pdfs": self.separate_rows_check.isChecked(),
            "duplex_backside": self.duplex_check.isChecked(),
            "logo_advanced_open": (
                not self.logo_advanced_container.isHidden()
                if getattr(self, "logo_advanced_container", None) is not None
                else bool(self.saved.get("logo_advanced_open", False))
            ),
            "ui_theme": CURRENT_THEME,
            "start_minimized": self.start_minimized_check.isChecked(),
            "log_retention_days": self.log_retention_spin.value(),
            "inkscape_path": LogoModule.get_preferred_inkscape(),
            "label_count": self.antal_spin.value(),
            "last_logo_path": self.logo_path or "",
            "window_geometry": (
                f"{self.width()}x{self.height()}+{self.x()}+{self.y()}"
            ),
        })
        return settings

    def save_settings(self) -> None:
        SettingsModule.save_settings(
            self.current_settings(), SettingsModule.SETTINGS_PATH
        )

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt-API)
        self.on_logo_top_changed(save=False)
        self.save_settings()
        # #1: stäng = minimera till tray om kryssrutan är på — MEN aldrig
        # under automatisk omstart (_is_restarting), då måste gamla
        # instansen alltid avslutas helt.
        if (
            not getattr(self, "_is_restarting", False)
            and getattr(self, "tray_checkbox", None) is not None
            and self.tray_checkbox.isChecked()
            and self.tray is not None
        ):
            event.ignore()
            self.hide()
            if not self._tray_notice_shown:
                self._tray_notify(
                    "Pärmetikett Generator",
                    "Appen körs kvar i systemfältet — klicka på ikonen "
                    "för att öppna, högerklicka → Avsluta",
                )
                self._tray_notice_shown = True
            LoggModule.logg.log_app("Minimerad till systemfältet (tray)")
            return
        LoggModule.logg.log_app("App stängd", kategori="START")
        if self.tray is not None:
            self.tray.hide()
        super().closeEvent(event)

    def on_logo_top_changed(self, save: bool = True) -> None:
        try:
            settings = LabelModule.get_current_settings()
            settings.logo_min_top_margin = float(self.logo_top_spin.value())
            settings.logo_top_margin = float(self.logo_top_spin.value())
            LabelModule.set_current_settings(settings)
            LoggModule.logg.resolve_error("LOGO_MARGIN")
        except Exception as exc:
            LoggModule.logg.log_error(
                "LOGO_MARGIN", f"Kunde inte uppdatera logotypmarginal: {exc}"
            )
        if save:
            self.save_settings()

    # ──────────────────────────────────────────────────────
    # VERIFIKAT-INFO
    # ──────────────────────────────────────────────────────

    def _update_verifikat_info(self) -> None:
        try:
            period = VerifikatModule.validate_period_mode(
                self.period_combo.currentText()
            )
            language = VerifikatModule.validate_language(
                self.language_combo.currentText()
            )
            count = VerifikatModule.validate_per_month(
                self.per_month_spin.value()
            )
            periods = VerifikatModule.period_labels(period, language)
            word = VerifikatModule.PERIOD_MODES[period]["sv"]
            self.verifikat_info.setText(
                f"→ {len(periods) * count} lappar "
                f"({len(periods)} {word} × {count})"
            )
        except (ValueError, TypeError):
            self.verifikat_info.setText("→ Ange 1–12 lappar per månad")

    # ──────────────────────────────────────────────────────
    # LOGOTYP
    # ──────────────────────────────────────────────────────

    def _refresh_logo_label(self) -> None:
        if self.logo_path and self.prepared_logo:
            name = Path(self.logo_path).name
            if self.vector_logo is not None:
                mode_info = "äkta redigerbar vektor för tryck"
            else:
                size = f"{self.prepared_logo.width}×{self.prepared_logo.height}"
                mode_info = f"{size} px, {self.logo_kind or '600 dpi bild'}"
            self.logo_label.setText(f"✓ {name}\n({mode_info})")
            self.logo_label.setStyleSheet("color: green;")
        else:
            self.logo_label.setText("Ingen logotyp vald")
            self.logo_label.setStyleSheet("color: #7A8797;")

    def _update_inkscape_status(self) -> None:
        """Uppdaterar koppla-knappen + statusraden för Inkscape."""
        kopplad = LogoModule.get_preferred_inkscape()
        if kopplad:
            raw_sv = "🔌 Koppla bort Inkscape"
            self.inkscape_btn.setProperty("i18n_sv", raw_sv)
            self.inkscape_btn.setText(raw_sv)
            self.inkscape_label.setText(f"✓ Inkscape kopplad: {kopplad}")
            self.inkscape_label.setStyleSheet("color: green;")
        else:
            raw_sv = "🔗 Koppla Inkscape"
            self.inkscape_btn.setProperty("i18n_sv", raw_sv)
            self.inkscape_btn.setText(raw_sv)
            self.inkscape_label.setText(
                "Inkscape ej kopplad (valfri — PyMuPDF används)"
            )
            self.inkscape_label.setStyleSheet("color: #7A8797;")
        _apply_vector_icons(self)

    def toggle_inkscape_link(self) -> None:
        """Koppla ihop med Inkscape: auto-detektering först (PATH +
        vanliga platser), annars filväljare; validera --version; koppla
        bort om redan kopplad."""
        if LogoModule.get_preferred_inkscape():
            LogoModule.set_preferred_inkscape("")
            self.saved["inkscape_path"] = ""
            LoggModule.logg.log_app("Inkscape kopplades bort", kategori="LOGO")
            self._update_inkscape_status()
            self.save_settings()
            return
        # auto-detektering
        auto = LogoModule.find_inkscape()
        if auto:
            version = LogoModule.validate_inkscape(auto)
            if version:
                self._connect_inkscape(auto, version)
                return
        # manuell val — vanliga installationsmappar först
        start = r"C:\Program Files\Inkscape\bin"
        if not Path(start).is_dir():
            start = r"C:\Program Files"
        filepath, _filter = QFileDialog.getOpenFileName(
            self, "Välj inkscape.exe", start,
            "Inkscape (inkscape.exe);;Program (*.exe);;Alla filer (*)",
        )
        if not filepath:
            return
        version = LogoModule.validate_inkscape(filepath)
        if not version:
            QMessageBox.warning(
                self, "Inkscape ej giltig",
                f"{Path(filepath).name} svarade inte som Inkscape "
                "(--version misslyckades).\n\nVälj inkscape.exe i "
                "Inkscape-mappen (t.ex. C:\\Program Files\\Inkscape\\bin).",
            )
            return
        self._connect_inkscape(filepath, version)

    def _connect_inkscape(self, path: str, version: str) -> None:
        """Sparar kopplingen + loggar + uppdaterar UI."""
        LogoModule.set_preferred_inkscape(path)
        self.saved["inkscape_path"] = path
        LoggModule.logg.log_app(
            f"Inkscape kopplad: {path} ({version})", kategori="LOGO"
        )
        self._update_inkscape_status()
        self.save_settings()

    def _load_logo_from_path(self, filepath: str) -> bool:
        """Läser in vald logotypfil (v1.16.0: gemensam för rullgardin +
        bläddra; v1.17.0: 600 dpi + äkta VectorLogo för tryck)."""
        prepared = LabelModule.load_and_resize_logo(filepath)
        if not prepared:
            orsak = LogoModule.last_logo_error() or (
                "Kontrollera filen och att ett konverteringsverktyg "
                "finns installerat (se Hjälp-fliken)."
            )
            LoggModule.logg.log_error(
                "LOGO_LOAD",
                f"Kunde inte läsa {Path(filepath).name}: {orsak}",
            )
            QMessageBox.critical(
                self, "Logotypen kunde inte läsas",
                f"Kunde inte läsa {Path(filepath).name}.\n\n"
                f"ORSAK: {orsak}",
            )
            return False
        sharp = LogoModule.load_sharp_print_logo(filepath)
        if sharp is not None:
            prepared = sharp
        self.logo_path = filepath
        self.prepared_logo = prepared
        self.vector_logo = LogoModule.load_vector_logo(filepath)
        self.logo_kind = (
            "vektor" if Path(filepath).suffix.lower()
            in LogoModule.VECTOR_FORMATS else "bild"
        )
        LoggModule.logg.resolve_error("LOGO_LOAD")
        LoggModule.logg.log_app(f"Logotyp vald: {Path(filepath).name}", kategori="LOGO")
        return True

    LOGO_COMBO_EXTENSIONS = (
        ".svg", ".png", ".pdf", ".eps", ".ai", ".jpg", ".jpeg", ".webp",
    )

    def _refresh_logo_combo(self) -> None:
        """Fyller logotyp-rullgardinen med appens vektorlogotyp + filerna
        i Logotyp-mappen (alfabetisk). Vald logotyp hålls markerad."""
        self.logo_combo.blockSignals(True)
        self.logo_combo.clear()
        self.logo_combo.addItem("— välj logotyp —", "")
        if APP_LOGOTYP_SVG.is_file():
            self.logo_combo.addItem(
                tr_text("⭐ Appens logotyp (vektor)"), str(APP_LOGOTYP_SVG)
            )
        entries: List[Tuple[str, str]] = []
        try:
            DEFAULT_LOGO_FOLDER.mkdir(parents=True, exist_ok=True)
            for fil in sorted(DEFAULT_LOGO_FOLDER.iterdir()):
                if fil.is_file() and fil.suffix.lower() in (
                    self.LOGO_COMBO_EXTENSIONS
                ):
                    entries.append((fil.name.lower(), str(fil)))
        except OSError:
            pass
        if (
            self.logo_path
            and self.logo_path != str(APP_LOGOTYP_SVG)
            and not any(path == self.logo_path for _n, path in entries)
        ):
            entries.append(("★ vald logotyp", self.logo_path))
        for _sortnamn, path in sorted(entries):
            self.logo_combo.addItem(Path(path).name, path)
        if self.logo_path:
            index = self.logo_combo.findData(self.logo_path)
            if index >= 0:
                self.logo_combo.setCurrentIndex(index)
        self.logo_combo.blockSignals(False)

    def _on_logo_combo_selected(self, index: int) -> None:
        """Val i rullgardinen → laddar logotypen direkt."""
        path = self.logo_combo.itemData(index)
        if not path or path == self.logo_path:
            return
        if self._load_logo_from_path(path):
            self._refresh_logo_label()
            self.save_settings()

    def choose_logo(self) -> None:
        start = str(DEFAULT_LOGO_FOLDER)
        filepath, _filter = QFileDialog.getOpenFileName(
            self, "Välj logotyp", start, LOGO_FILE_FILTER
        )
        if not filepath:
            return
        if self._load_logo_from_path(filepath):
            self._refresh_logo_label()
            self._refresh_logo_combo()
            self.save_settings()
        self._refresh_logo_label()
        self.save_settings()

    def use_app_logo(self) -> None:
        BrandModule.ensure_local_brand(ASSETS_FOLDER)
        if not APP_LOGOTYP_SVG.is_file():
            QMessageBox.critical(
                self, "Saknas", f"Appens logotyp finns inte: {APP_LOGOTYP_SVG}"
            )
            return
        if not self._load_logo_from_path(str(APP_LOGOTYP_SVG)):
            return
        LoggModule.logg.log_app("Appens vektorlogotyp vald", kategori="LOGO")
        self._refresh_logo_label()
        self._refresh_logo_combo()
        self.save_settings()

    def export_print_vector_logo(self) -> None:
        """Exporterar redigerbara vektororiginal för tryck (SVG + CMYK-PDF)."""
        export_dir = LabelModule.get_export_folder()
        files = BrandModule.export_print_vector_package(
            export_dir, ASSETS_FOLDER
        )
        if not files:
            LoggModule.logg.log_error(
                "LOGO_EXPORT", "Kunde inte exportera tryckvektorfiler."
            )
            QMessageBox.warning(
                self, "Export misslyckades",
                "Tryckvektorfilerna kunde inte skapas — se Loggar-fliken.",
            )
            return
        LoggModule.logg.resolve_error("LOGO_EXPORT")
        names = "\n".join(f"• {f.name}" for f in files)
        LoggModule.logg.log_app(
            "Tryckvektor exporterad: " + ", ".join(f.name for f in files),
            kategori="LOGO",
        )
        self._open_folder_in_os(export_dir)
        QMessageBox.information(
            self, "Tryckvektor exporterad ✅",
            "Redigerbara vektorfiler för tryck sparades i Export-mappen:\n\n"
            f"{names}\n\n"
            "• SVG-filerna har separata lager (symbol, ordmärke, skärmärken)\n"
            "• PDF-filen är i äkta CMYK med redigerbara vektorbanor\n"
            "Öppna direkt i Inkscape, Adobe Illustrator eller Affinity!",
        )

    def clear_logo(self) -> None:
        self.logo_path = None
        self.prepared_logo = None
        self.vector_logo = None
        self.logo_kind = ""
        self._refresh_logo_label()
        self._refresh_logo_combo()
        self.save_settings()

    def open_logo_folder(self) -> None:
        DEFAULT_LOGO_FOLDER.mkdir(parents=True, exist_ok=True)
        self._open_folder_in_os(DEFAULT_LOGO_FOLDER)

    def open_export_folder(self) -> None:
        self._open_folder_in_os(LabelModule.get_export_folder())

    def _open_folder_in_os(self, folder: Path) -> None:
        try:
            if sys.platform.startswith("win"):
                os.startfile(folder)  # type: ignore[attr-defined]
            elif sys.platform.startswith("darwin"):
                import subprocess
                subprocess.run(["open", str(folder)], check=False)
            else:
                import subprocess
                subprocess.run(["xdg-open", str(folder)], check=False)
        except Exception as exc:
            LoggModule.logg.log_error("MAPPOPEN", str(exc))
            QMessageBox.critical(self, "Fel", f"Kunde inte öppna mappen:\n{exc}")

    def open_file(self, path: Path) -> None:
        try:
            if sys.platform.startswith("win"):
                os.startfile(path)  # type: ignore[attr-defined]
            elif sys.platform.startswith("darwin"):
                import subprocess
                subprocess.run(["open", str(path)], check=False)
            else:
                import subprocess
                subprocess.run(["xdg-open", str(path)], check=False)
        except Exception as exc:
            LoggModule.logg.log_error("OPPNA_PDF", str(exc))
            QMessageBox.critical(self, "Öppningsfel", str(exc))

    # ──────────────────────────────────────────────────────
    # KLIPPLINJER
    # ──────────────────────────────────────────────────────

    def _draw_cut_lines(
        self, c, width, height, cols, rows, *, mirrored: bool = False
    ) -> None:
        if not self.cut_lines_check.isChecked():
            return
        from reportlab.lib import colors as rl_colors

        c.saveState()
        c.setStrokeColor(rl_colors.HexColor(CUT_LINE_COLOR))
        c.setLineWidth(0.3)
        c.setDash(2, 2)
        x_positions = set()
        for col in range(cols):
            x_front = PDF_SIDE_MARGIN + col * (width + PDF_SPACING)
            x_left = (
                LabelModule.mirror_x_for_duplex(x_front, width, A4_WIDTH)
                if mirrored else x_front
            )
            x_positions.add(round(x_left, 3))
            x_positions.add(round(x_left + width, 3))
        for x in sorted(x_positions):
            c.line(x, 0, x, A4_HEIGHT)
        y_positions = set()
        for row in range(rows):
            y_top = A4_HEIGHT - PDF_TOP_MARGIN - row * (height + PDF_SPACING)
            y_positions.add(round(y_top, 3))
            y_positions.add(round(y_top - height, 3))
        for y in sorted(y_positions):
            c.line(0, y, A4_WIDTH, y)
        c.restoreState()

    def _grid_size(self, width: float, height: float) -> tuple:
        return VerifikatModule.grid_size(
            width, height, A4, PDF_SIDE_MARGIN, PDF_TOP_MARGIN, PDF_SPACING
        )

    # ──────────────────────────────────────────────────────
    # SKAPA PDF (rygg/index) — samma flöde som tkinter
    # ──────────────────────────────────────────────────────

    def _barcode_text_for(self, label_text: str) -> Optional[str]:
        rows = [
            row.strip() for row in (label_text or "").split("\n") if row.strip()
        ]
        if not rows:
            return None
        candidate = rows[0] if rows[0].upper() != "VERIFIKAT" else (
            " ".join(rows[1:4]) if len(rows) >= 4 else rows[-1]
        )
        cleaned = "".join(
            char for char in candidate if 32 <= ord(char) <= 126
        ).strip()
        if not cleaned:
            return None
        return cleaned[:24]

    def create_pdf(self, print_after: bool = False) -> None:
        self.on_logo_top_changed(save=False)
        label_type = self._label_type_value()
        all_texts = self._included_texts()
        all_pairs = self._included_label_pairs()
        duplex_active = bool(
            label_type != "index"
            and getattr(self, "duplex_check", None) is not None
            and self.duplex_check.isChecked()
        )

        if label_type == "index":
            if len(self.label_rows) != 12:
                QMessageBox.critical(
                    self, "Fel", "Index kräver exakt 12 etikettfält."
                )
                return
            texts = [t for t in all_texts if t] or [
                editor.toPlainText().strip() for _cb, editor in self.label_rows
            ]
            back_texts: List[str] = []
        else:
            selected_pairs = (
                all_pairs
                if self.multi_label_check.isChecked()
                else (all_pairs[:1] if all_pairs else [])
            )
            texts = [front for front, _back in selected_pairs]
            back_texts = [back for _front, back in selected_pairs]
            if not texts:
                QMessageBox.critical(
                    self, "Fel",
                    "Inga giltiga etiketter ifyllda.\n"
                    "Kryssa för de rader som ska skrivas ut.",
                )
                return

        title = SjalvlakningModule.sanitize_filename(
            texts[0], fallback="etikett", max_len=40
        )
        out_path = LabelModule.get_export_path(f"{label_type}_{title}.pdf")

        def _build_main_pdf(target_pdf: Path) -> None:
            c = canvas.Canvas(str(target_pdf), pagesize=A4, pageCompression=1)
            if label_type == "index":
                self._draw_index_labels(c, texts)
            else:
                self._draw_spine_labels(
                    c, texts, back_texts=back_texts, duplex=duplex_active
                )
            c.save()
            LogoModule.finalize_vector_canvas(c, target_pdf)

        try:
            SjalvlakningModule.atomic_pdf_write(out_path, _build_main_pdf)
        except SjalvlakningModule.LockedPdfError as locked_exc:
            LoggModule.logg.log_error("PDF_LOCKED", str(locked_exc))
            QMessageBox.warning(
                self, "Filen är öppen", str(locked_exc)
            )
            return
        except Exception as exc:
            LoggModule.logg.log_error("PDF_CREATE", str(exc))
            QMessageBox.critical(
                self, "Fel", f"PDF kunde inte skapas:\n{exc}\n\nSe Loggar-fliken."
            )
            return

        LoggModule.logg.resolve_error("PDF_LOCKED")
        LoggModule.logg.resolve_error("PDF_CREATE")
        duplex_note = " · dubbelsidig" if duplex_active else ""
        LoggModule.logg.log_app(
            f"PDF skapad: {out_path.name} ({len(texts)} etiketter{duplex_note})",
            kategori="PDF",
        )
        # #5: separata PDF:er per rad utöver den samlade filen
        if self.separate_rows_check.isChecked() and len(texts) > 1:
            created_rows = 0
            for idx_row, row_text in enumerate(texts):
                row_back = back_texts[idx_row] if idx_row < len(back_texts) else ""
                row_title = SjalvlakningModule.sanitize_filename(
                    row_text, fallback="etikett", max_len=40
                )
                row_path = LabelModule.get_export_path(
                    f"{label_type}_{row_title}.pdf"
                )
                try:
                    def _build_row_pdf(
                        target_pdf: Path,
                        _rt: str = row_text,
                        _rb: str = row_back,
                    ) -> None:
                        row_canvas = canvas.Canvas(
                            str(target_pdf), pagesize=A4, pageCompression=1
                        )
                        if label_type == "index":
                            self._draw_index_labels(row_canvas, [_rt])
                        else:
                            self._draw_spine_labels(
                                row_canvas, [_rt],
                                back_texts=[_rb], duplex=duplex_active,
                            )
                        row_canvas.save()
                        LogoModule.finalize_vector_canvas(row_canvas, target_pdf)

                    SjalvlakningModule.atomic_pdf_write(row_path, _build_row_pdf)
                    created_rows += 1
                except Exception as row_exc:
                    LoggModule.logg.log_error(
                        "PDF_CREATE",
                        f"Separat PDF '{row_text[:20]}': {row_exc}",
                    )
            if created_rows:
                LoggModule.logg.log_app(
                    f"Separata PDF:er skapade: {created_rows} st "
                    "(utöver samlad fil)"
                )
        self.save_settings()
        if print_after:
            # #2: skicka direkt till standardskrivaren (Windows print-verb)
            if sys.platform.startswith("win") and hasattr(os, "startfile"):
                try:
                    os.startfile(str(out_path), "print")  # noqa: S606
                    LoggModule.logg.log_app(
                        f"Utskrift skickad till standardskrivaren: "
                        f"{out_path.name}",
                        kategori="UTSKRIFT",
                    )
                    QMessageBox.information(
                        self, "Skickad till skrivaren",
                        f"✓ {out_path.name} skickad till standardskrivaren."
                        f"\n\n{get_copyright_notice()}",
                    )
                except Exception as print_exc:
                    LoggModule.logg.log_error("PRINT", str(print_exc))
                    QMessageBox.warning(
                        self, "Utskrift misslyckades",
                        f"Kunde inte skicka till skrivaren:\n{print_exc}"
                        "\n\nPDF:en är sparad och kan skrivas ut manuellt.",
                    )
            else:
                QMessageBox.information(
                    self, "Utskrift", "Direktutskrift kräver Windows."
                )
            return
        QMessageBox.information(
            self, "PDF skapad",
            f"✓ {out_path.name}\n\nSparad i:\n{out_path.parent}\n\n"
            f"{get_copyright_notice()}",
        )
        self.open_file(out_path)

    def _draw_spine_labels(
        self,
        c,
        texts: List[str],
        *,
        back_texts: Optional[List[str]] = None,
        duplex: bool = False,
    ) -> None:
        if not texts:
            return
        width = (
            BINDER_SMALL_WIDTH if self._label_type_value() == "rygg_smal"
            else BINDER_THICK_WIDTH
        )
        height = BINDER_HEIGHT
        cols, rows = self._grid_size(width, height)
        per_page = cols * rows
        font_name = LabelModule.get_bold_font()
        backs = list(back_texts) if back_texts is not None else []
        heading_txt = (
            "CONTENTS" if CURRENT_LANGUAGE == "en" else "INNEHÅLL"
        )

        for page_start in range(0, len(texts), per_page):
            if page_start > 0:
                c.showPage()
            chunk_front = texts[page_start: page_start + per_page]
            chunk_back = [
                backs[page_start + idx] if (page_start + idx) < len(backs) else ""
                for idx in range(len(chunk_front))
            ]

            # 1) Framsida
            self._draw_cut_lines(c, width, height, cols, rows, mirrored=False)
            for slot, text in enumerate(chunk_front):
                col, row = divmod(slot, rows)
                x = PDF_SIDE_MARGIN + col * (width + PDF_SPACING)
                y = (A4_HEIGHT - PDF_TOP_MARGIN - (row + 1) * height
                     - row * PDF_SPACING)
                LabelModule.draw_single_label(
                    c, x, y, width, height, text,
                    prepared_logo_image=self.prepared_logo,
                    base_font_name=font_name,
                    fill_text=True,
                    barcode_text=(
                        self._barcode_text_for(text)
                        if self.barcode_check.isChecked() else None
                    ),
                    corner_marks=self.corner_marks_check.isChecked(),
                    logo_contrast=self.logo_contrast_check.isChecked(),
                    vector_logo=self.vector_logo,
                )

            # 2) Baksida / insida (speglad X-koordinat för dubbelsidig A4-utskrift)
            if duplex:
                c.showPage()
                self._draw_cut_lines(
                    c, width, height, cols, rows, mirrored=True
                )
                for slot, text in enumerate(chunk_front):
                    col, row = divmod(slot, rows)
                    x_front = PDF_SIDE_MARGIN + col * (width + PDF_SPACING)
                    x_back = LabelModule.mirror_x_for_duplex(
                        x_front, width, A4_WIDTH
                    )
                    y = (A4_HEIGHT - PDF_TOP_MARGIN - (row + 1) * height
                         - row * PDF_SPACING)
                    LabelModule.draw_label_backside(
                        c, x_back, y, width, height,
                        text, chunk_back[slot],
                        base_font_name=font_name,
                        corner_marks=self.corner_marks_check.isChecked(),
                        heading_label=heading_txt,
                    )

    # ──────────────────────────────────────────────────────
    # LOKAL SÄKERHETSKOPIERING & ÅTERSTÄLLNING (ZIP, Batch #5 #3)
    # ──────────────────────────────────────────────────────

    def backup_local_data_clicked(self) -> None:
        """Skapar lokal ZIP-backup i ett klick av inställningar, profiler & logotyper."""
        self.save_settings()
        res = LokalBackupModule.create_local_backup(app_root=APP_ROOT)
        if not res.get("ok"):
            err = str(res.get("fel") or "Okänt fel vid säkerhetskopiering")
            LoggModule.logg.log_error("BACKUP_ZIP", err)
            QMessageBox.critical(
                self, "Säkerhetskopiering misslyckades", err
            )
            return
        zpath = Path(res["zip_path"])
        fcount = int(res.get("file_count", 0))
        LoggModule.logg.resolve_error("BACKUP_ZIP")
        LoggModule.logg.log_app(
            f"Lokal säkerhetskopia skapad: {zpath.name} ({fcount} filer)",
            kategori="BACKUP",
        )
        QMessageBox.information(
            self,
            "Lokal säkerhetskopia skapad",
            f"✓ {zpath.name}\n\n"
            f"Antal sparade filer: {fcount} st\n"
            f"Sparad i:\n{zpath.parent}\n\n"
            "Ta med denna .zip-fil vid datorbyte och välj "
            "'📥 Återställ lokal backup (ZIP)…' på den nya datorn.",
        )
        self._open_folder_in_os(zpath.parent)

    def restore_local_backup_clicked(self) -> None:
        """Väljer en lokal .zip-backup och återställer inställningar & logotyper."""
        start_dir = str(LabelModule.get_export_folder())
        chosen, _flt = QFileDialog.getOpenFileName(
            self,
            tr_text("📥 Återställ lokal backup (ZIP)…"),
            start_dir,
            "ZIP-säkerhetskopia (*.zip)",
        )
        if not chosen:
            return
        res = LokalBackupModule.restore_local_backup(Path(chosen), app_root=APP_ROOT)
        if not res.get("ok"):
            err = str(res.get("fel") or "Kunde inte återställa säkerhetskopian.")
            LoggModule.logg.log_error("BACKUP_RESTORE", err)
            QMessageBox.critical(
                self, "Återställning misslyckades", err
            )
            return

        # Ladda om återställda inställningar och logotyper direkt i GUI:t
        self.saved = SettingsModule.load_settings()
        self.duplex_check.setChecked(
            bool(self.saved.get("duplex_backside", False))
        )
        self.multi_label_check.setChecked(
            bool(self.saved.get("multi_label", False))
        )
        self.cut_lines_check.setChecked(
            bool(self.saved.get("cut_lines", True))
        )
        self.corner_marks_check.setChecked(
            bool(self.saved.get("corner_marks", False))
        )
        self.barcode_check.setChecked(
            bool(self.saved.get("barcode_labels", False))
        )
        self.logo_contrast_check.setChecked(
            bool(self.saved.get("logo_contrast", True))
        )
        self.antal_spin.setValue(int(self.saved.get("label_count", 1)))
        LogoModule.set_preferred_inkscape(
            str(self.saved.get("inkscape_path", "") or "")
        )
        self._update_inkscape_status()
        self._refresh_logo_combo()
        restored_theme = str(self.saved.get("ui_theme", "light") or "light")
        if restored_theme in VALID_THEMES:
            self._switch_theme(restored_theme)
        adv_open = bool(self.saved.get("logo_advanced_open", False))
        if (
            getattr(self, "logo_advanced_container", None) is not None
            and (not self.logo_advanced_container.isHidden()) != adv_open
        ):
            self._toggle_logo_advanced()
        restored_logo = str(self.saved.get("last_logo_path", "") or "")
        if restored_logo and Path(restored_logo).is_file():
            self._load_logo_from_path(Path(restored_logo), show_errors=False)

        rcount = int(res.get("restored_count", 0))
        LoggModule.logg.resolve_error("BACKUP_RESTORE")
        LoggModule.logg.log_app(
            f"Lokal backup återställd ur {Path(chosen).name} ({rcount} filer)",
            kategori="BACKUP",
        )
        QMessageBox.information(
            self,
            "Lokal backup återställd",
            f"✓ Återställde {rcount} filer från {Path(chosen).name}.\n\n"
            "Inställningar, profiler och logotyper är inlästa.",
        )

    def _draw_index_labels(self, c, texts: List[str]) -> None:
        from reportlab.lib import colors as rl_colors

        margin_top = PDF_TOP_MARGIN
        spacing = 2 * mm
        height = 18 * mm
        label_width = A4_WIDTH - 2 * PDF_SIDE_MARGIN
        if self.prepared_logo or self.vector_logo:
            margin_top += LabelModule.draw_logo_on_page(
                c, self.prepared_logo, "index",
                vector_logo=self.vector_logo,
            ) + 5 * mm
        if self.cut_lines_check.isChecked():
            c.saveState()
            c.setStrokeColor(rl_colors.HexColor(CUT_LINE_COLOR))
            c.setLineWidth(0.3)
            c.setDash(2, 2)
            x_left = PDF_SIDE_MARGIN
            x_right = PDF_SIDE_MARGIN + label_width
            c.line(x_left, 0, x_left, A4_HEIGHT)
            c.line(x_right, 0, x_right, A4_HEIGHT)
            for index in range(len(texts)):
                y_top = A4_HEIGHT - margin_top - index * (height + spacing)
                c.line(0, y_top, A4_WIDTH, y_top)
                c.line(0, y_top - height, A4_WIDTH, y_top - height)
            c.restoreState()
        font_name = LabelModule.get_bold_font()
        for index, text in enumerate(texts):
            y = A4_HEIGHT - margin_top - index * (height + spacing)
            display_text = (
                f"{index + 1}. {text.strip()}" if text.strip() else f"{index + 1}."
            )
            LabelModule.draw_single_label(
                c, PDF_SIDE_MARGIN, y - height, label_width, height,
                display_text,
                prepared_logo_image=None,
                base_font_name=font_name,
                fill_text=True,
                corner_marks=self.corner_marks_check.isChecked(),
            )

    # ──────────────────────────────────────────────────────
    # ARKIVINDEX
    # ──────────────────────────────────────────────────────

    def create_arkivindex_pdf(self) -> Optional[Path]:
        texts = [t for t in self._included_texts() if t]
        if not texts:
            QMessageBox.critical(
                self, "Fel",
                "Inga etiketter valda.\nKryssa för de rader som ska "
                "ingå i arkivindexet.",
            )
            return None
        entries = ArkivindexModule.build_index_entries(texts)
        out_path = LabelModule.get_export_path(
            ArkivindexModule.arkivindex_filename()
        )
        try:
            ArkivindexModule.draw_arkivindex_pdf(
                out_path, entries,
                subtitle=f"Pärmetikett Generator {get_copyright_year()}",
                logo_image=self.prepared_logo,
                vector_logo=self.vector_logo,
            )
        except SjalvlakningModule.LockedPdfError as locked_exc:
            LoggModule.logg.log_error("PDF_LOCKED", str(locked_exc))
            QMessageBox.warning(self, "Filen är öppen", str(locked_exc))
            return None
        except Exception as exc:
            LoggModule.logg.log_error("ARKIVINDEX_CREATE", str(exc))
            QMessageBox.critical(
                self, "Fel",
                f"Arkivindex kunde inte skapas:\n{exc}\n\nSe Loggar-fliken."
            )
            return None
        LoggModule.logg.resolve_error("PDF_LOCKED")
        LoggModule.logg.resolve_error("ARKIVINDEX_CREATE")
        LoggModule.logg.log_app(
            f"Arkivindex skapat: {out_path.name} ({len(entries)} pärmar)"
        )
        self.save_settings()
        QMessageBox.information(
            self, "Arkivindex skapat",
            f"✓ {out_path.name}\n\n{len(entries)} pärmar med platskoder "
            f"({entries[0].platskod}–{entries[-1].platskod})\n\n"
            f"Sparad i:\n{out_path.parent}\n\n{get_copyright_notice()}",
        )
        self.open_file(out_path)
        return out_path

    # ──────────────────────────────────────────────────────
    # VERIFIKAT — hela året (samma flöde som tkinter)
    # ──────────────────────────────────────────────────────

    def build_verifikat_texts(self, year: int, per_month: int) -> List[str]:
        return VerifikatModule.build_verifikat_texts(
            year, per_month,
            language=self.language_combo.currentText(),
            period=self.period_combo.currentText(),
        )

    def create_verifikat_pdf(
        self, per_month: Optional[int] = None, show_message: bool = True,
        warn_missing_logo: bool = True,
    ) -> Optional[Path]:
        self.on_logo_top_changed(save=False)
        try:
            year = VerifikatModule.validate_year(self.year_spin.value())
            # v1.15.3: bool (Qt checked) är ALDRIG ett antal — använd
            # fältet (default 2 per månad) i så fall.
            count = VerifikatModule.validate_per_month(
                self.per_month_spin.value()
                if per_month is None or isinstance(per_month, bool)
                else per_month
            )
            period = VerifikatModule.validate_period_mode(
                self.period_combo.currentText()
            )
            language = VerifikatModule.validate_language(
                self.language_combo.currentText()
            )
        except (ValueError, TypeError) as exc:
            if show_message:
                QMessageBox.critical(self, "Fel", str(exc))
            return None
        label_type = self._label_type_value()
        if label_type == "index":
            label_type = "rygg_smal"
        width = (
            BINDER_SMALL_WIDTH if label_type == "rygg_smal"
            else BINDER_THICK_WIDTH
        )
        height = BINDER_HEIGHT
        texts = self.build_verifikat_texts(year, count)
        out_path = LabelModule.get_export_path(
            VerifikatModule.verifikat_filename(year, count, period=period)
        )
        def _build_verifikat_pdf(target_pdf: Path) -> None:
            c = canvas.Canvas(str(target_pdf), pagesize=A4, pageCompression=1)
            self._draw_verifikat_labels(c, texts, width, height)
            c.save()
            LogoModule.finalize_vector_canvas(c, target_pdf)

        try:
            SjalvlakningModule.atomic_pdf_write(out_path, _build_verifikat_pdf)
        except SjalvlakningModule.LockedPdfError as locked_exc:
            LoggModule.logg.log_error("PDF_LOCKED", str(locked_exc))
            if show_message:
                QMessageBox.warning(self, "Filen är öppen", str(locked_exc))
            return None
        except Exception as exc:
            LoggModule.logg.log_error("VERIFIKAT_CREATE", str(exc))
            if show_message:
                QMessageBox.critical(
                    self, "Fel",
                    f"Verifikat kunde inte skapas:\n{exc}\n\nSe Loggar-fliken."
                )
            return None
        LoggModule.logg.resolve_error("PDF_LOCKED")
        # v1.16.0 / v1.17.0: skapar-verifiering — vald logotyp MÅSTE synas i
        # PDF:en (antingen som rasterbild ELLER som äkta vektorbanor/Form).
        logo_ok = (
            LogoModule.pdf_has_embedded_images(out_path)
            or LogoModule.pdf_has_vector_logo(out_path)
        )
        if self.prepared_logo is not None and not logo_ok:
            LoggModule.logg.log_error(
                "LOGO_DRAW",
                f"Logotyp saknas i skapad {out_path.name} trots vald "
                "logotyp — se Loggar/Hjälp.",
            )
            # v1.16.1: varningen visas även när show_message=False
            # (BÅDA-läget) — HÅRD: fel aldrig tysta. BÅDA skickar
            # warn_missing_logo=False och sammanställer EN dialog.
            if warn_missing_logo:
                QMessageBox.warning(
                    self, "Logotyp saknas i PDF",
                    f"Vald logotyp kunde inte ritas in i {out_path.name}.\n\n"
                    "PDF:en skapades, men UTAN logotyp. Testa välja "
                    "logotypen på nytt eller använd PNG/PDF — se "
                    "Loggar-fliken (LOGO_DRAW).",
                )
        LoggModule.logg.resolve_error("VERIFIKAT_CREATE")
        LoggModule.logg.log_app(
            f"Verifikat skapad: {out_path.name} ({len(texts)} lappar)"
        )
        self.save_settings()
        if show_message:
            word = VerifikatModule.PERIOD_MODES[period]["sv"]
            QMessageBox.information(
                self, "Verifikat skapade",
                f"✓ {out_path.name}\n\nÅr: {year}\n"
                f"Lappar per period ({word}): {count}\n"
                f"Språk: {language.upper()}\n"
                f"Totalt antal lappar: {len(texts)}\n\n"
                f"Sparad i:\n{out_path.parent}\n\n"
                f"Etikettyp: {'Smal' if width == BINDER_SMALL_WIDTH else 'Tjock'}\n"
                f"{get_copyright_notice()}",
            )
            self.open_file(out_path)
        return out_path

    def create_verifikat_both(self) -> None:
        self.on_logo_top_changed(save=False)
        try:
            year = VerifikatModule.validate_year(self.year_spin.value())
        except (ValueError, TypeError) as exc:
            QMessageBox.critical(self, "Fel", str(exc))
            return
        created = []
        for count in (1, 2):
            path = self.create_verifikat_pdf(
                count, show_message=False, warn_missing_logo=False
            )
            if path:
                created.append((count, path))
        if not created:
            return
        # v1.16.1: EN sammanställd logotyp-varning för BÅDA (HÅRD: fel
        # aldrig tysta — även när show_message=False).
        if self.prepared_logo is not None:
            saknar = [
                p.name for _c, p in created
                if not (
                    LogoModule.pdf_has_embedded_images(p)
                    or LogoModule.pdf_has_vector_logo(p)
                )
            ]
            if saknar:
                LoggModule.logg.log_error(
                    "LOGO_DRAW",
                    "Logotyp saknas i: " + ", ".join(saknar),
                )
                QMessageBox.warning(
                    self, "Logotyp saknas i PDF",
                    "Vald logotyp kunde inte ritas in i:\n"
                    + "\n".join(saknar)
                    + "\n\nPDF:erna skapades, men UTAN logotyp. Testa "
                    "välja logotypen på nytt eller använd PNG/PDF — se "
                    "Loggar-fliken (LOGO_DRAW).",
                )
        try:
            period = VerifikatModule.validate_period_mode(
                self.period_combo.currentText()
            )
            language = VerifikatModule.validate_language(
                self.language_combo.currentText()
            )
        except (ValueError, TypeError):
            period = VerifikatModule.DEFAULT_PERIOD
            language = VerifikatModule.DEFAULT_LANGUAGE
        periods = VerifikatModule.period_labels(period, language)
        word = VerifikatModule.PERIOD_MODES[period]["sv"]
        details = "\n".join(
            f"• {path.name} — {len(periods) * count} lappar ({count}/{word})"
            for count, path in created
        )
        QMessageBox.information(
            self, "Verifikat för hela året skapade",
            f"✓ {len(created)} PDF:er för {year}\n\n{details}\n\n"
            f"Sparade i:\n{created[0][1].parent}\n\n"
            f"Varje PDF innehåller alla perioder i ordning.\n"
            f"{get_copyright_notice()}",
        )
        self._open_folder_in_os(created[0][1].parent)

    def _draw_verifikat_labels(self, c, texts, width, height) -> None:
        font_name = LabelModule.get_bold_font()
        corner_marks = self.corner_marks_check.isChecked()
        logo_contrast = self.logo_contrast_check.isChecked()
        use_barcode = self.barcode_check.isChecked()

        def draw_label(pdf, x, y, label_width, label_height, text) -> None:
            LabelModule.draw_single_label(
                pdf, x, y, label_width, label_height, text,
                prepared_logo_image=self.prepared_logo,
                base_font_name=font_name,
                fill_text=True,
                barcode_text=(
                    self._barcode_text_for(text) if use_barcode else None
                ),
                corner_marks=corner_marks,
                logo_contrast=logo_contrast,
                vector_logo=self.vector_logo,
            )

        def cut_lines(cols, rows) -> None:
            self._draw_cut_lines(c, width, height, cols, rows)

        VerifikatModule.draw_verifikat_labels(
            c, texts, width, height, draw_label, cut_lines,
            page_size=A4, side_margin=PDF_SIDE_MARGIN,
            top_margin=PDF_TOP_MARGIN, spacing=PDF_SPACING,
        )

    # ──────────────────────────────────────────────────────
    # LOGGAR-FLIK (§8)
    # ──────────────────────────────────────────────────────

    def _on_splitter_moved(self) -> None:
        """Uppdaterar panel-bredderna i minnet + startar avstaggerad
        disk-sparning (400 ms efter sista draget — energi/§11)."""
        try:
            splitter = self.centralWidget().layout().itemAt(0).widget()
            sizes = splitter.sizes()
            if len(sizes) == 2:
                self.saved["splitter_sizes"] = f"{sizes[0]},{sizes[1]}"
                self._splitter_save_timer.start()
        except Exception:
            pass

    def _persist_splitter_sizes(self) -> None:
        """Sparar panel-bredderna på disk (avstaggerad av timern)."""
        self.save_settings()

    def _on_tab_changed(self, index: int) -> None:
        if self.tabs.tabText(index) == "Loggar":
            self._refresh_loggar()

    def _populate_logg_days(self) -> None:
        """Fyller dag-väljaren (idag först + alla historiska dagar)."""
        days = LoggModule.logg.list_days()
        today = datetime.now().strftime("%Y-%m-%d")
        if today not in days:
            days.insert(0, today)
        selected = self.logg_dag_combo.currentText() or today
        self.logg_dag_combo.blockSignals(True)
        self.logg_dag_combo.clear()
        self.logg_dag_combo.addItems(days[:200])
        if selected in days:
            self.logg_dag_combo.setCurrentText(selected)
        self.logg_dag_combo.blockSignals(False)

    def _render_logg_day(self) -> None:
        """Ritar dagens logg enligt dag-/nivå-/sökval + sammanfattning."""
        day = self.logg_dag_combo.currentText()
        if not day:
            return
        nivå = self.logg_niva_combo.currentText()
        query = self.logg_sok.text().strip() or None
        entries = LoggModule.logg.load_day(day, nivå=nivå, query=query)
        lines = []
        for entry in entries:
            ts = str(entry.get("ts", ""))[11:19] or str(entry.get("ts", ""))
            level = str(entry.get("nivå", "INFO"))
            kategori = str(entry.get("kategori", ""))
            prefix = f" ({kategori})" if kategori else ""
            lines.append(f"{ts}  [{level}]{prefix}  {entry.get('meddelande', '')}")
        self.logg_dag_view.setPlainText("\n".join(lines[-5000:]))

        summary = LoggModule.logg.day_summary(day)
        self.logg_sammanfattning.setText(
            f"{summary['poster']} poster · {summary['start']} start · "
            f"{summary['pdf']} PDF · {summary['utskrift']} utskrift · "
            f"{summary['uppdatering']} uppdatering · "
            f"{summary['varning']} varningar · {summary['fel']} fel"
        )

    def copy_all_logs_clicked(self) -> None:
        """Kopierar ALLA dagens loggar (och endast dagens) direkt till urklipp."""
        today_str = datetime.now().strftime("%Y-%m-%d")
        ver_txt = UpdaterModule.read_installed_version()
        text = LoggModule.logg.format_todays_logs_text(
            today=today_str,
            app_version=ver_txt,
            redact_paths=True,
        )
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(text)
        line_count = text.count("\n")
        LoggModule.logg.log_app(
            f"Dagens loggar ({today_str}) kopierade till urklipp ({line_count} rader)",
            kategori="LOGG",
        )
        self._refresh_loggar()
        QMessageBox.information(
            self,
            "Dagens loggar kopierade",
            f"✓ Kopierat till urklipp ({line_count} rader).\n\n"
            f"• Alla kvarvarande ej åtgärdade fel (ur felloggen)\n"
            f"• Alla dagens loggar ({today_str}, endast idag)\n\n"
            "Klistra in direkt med Ctrl+V vid felsökning\n"
            "(känsliga hemkataloger är automatiskt maskerade).",
        )

    def _export_logg_day(self) -> None:
        """Exporterar vald dags logg som läsbar textfil."""
        day = self.logg_dag_combo.currentText()
        if not day:
            return
        default_name = str(
            LabelModule.get_export_path(f"daglogg_{day}.txt")
        )
        path, _filter = QFileDialog.getSaveFileName(
            self, "Exportera daglogg", default_name, "Textfiler (*.txt)"
        )
        if not path:
            return
        try:
            Path(path).write_text(
                LoggModule.logg.export_day_text(day), encoding="utf-8"
            )
        except OSError as exc:
            LoggModule.logg.log_error("LOGG_EXPORT", str(exc))
            QMessageBox.critical(
                self, "Fel", f"Kunde inte exportera:\n{exc}"
            )
            return
        LoggModule.logg.log_app(
            f"Daglogg exporterad: {Path(path).name}", kategori="LOGG"
        )
        self.open_file(Path(path))

    def _populate_utskrift(self) -> None:
        """Fyller utskriftshistoriken (senaste 10 ur dagloggarna)."""
        self.utskrift_list.clear()
        for entry in LoggModule.logg.print_history(days=3, limit=10):
            tid = entry["ts"][11:16] or entry["ts"]
            self.utskrift_list.addItem(f"{tid} — {entry['fil']}")

    def _print_selected_again(self) -> None:
        """Skriver ut markerade PDF:en igen (till standardskrivaren)."""
        item = self.utskrift_list.currentItem()
        if item is None:
            QMessageBox.information(
                self, "Utskrift", "Välj först en utskrift i listan."
            )
            return
        fil = item.text().split("—")[-1].strip()
        path = LabelModule.get_export_path(fil)
        if not path.is_file():
            QMessageBox.warning(
                self, "Saknar fil",
                f"{fil} finns inte i Export-mappen längre.",
            )
            return
        if sys.platform.startswith("win") and hasattr(os, "startfile"):
            try:
                os.startfile(str(path), "print")  # noqa: S606
                LoggModule.logg.log_app(
                    f"Utskrift skickad till standardskrivaren: {fil}",
                    kategori="UTSKRIFT",
                )
            except Exception as exc:
                LoggModule.logg.log_error("PRINT", str(exc))
                QMessageBox.warning(
                    self, "Utskrift misslyckades", str(exc)
                )
        else:
            QMessageBox.information(
                self, "Utskrift", "Direktutskrift kräver Windows."
            )

    def _refresh_loggar(self) -> None:
        """Fyller felloggen (aktiva fel), apploggen och dagsvyn."""
        self._populate_utskrift()
        self._populate_logg_days()
        self._render_logg_day()
        self.fel_table.setSortingEnabled(False)  # korrekt ordning vid fyllning
        self.fel_table.setRowCount(0)
        for entry in LoggModule.logg.active_errors():
            row = self.fel_table.rowCount()
            self.fel_table.insertRow(row)
            for column, value in enumerate((
                entry.get("ts", ""), entry.get("kod", ""),
                entry.get("meddelande", ""), str(entry.get("antal", 1)),
            )):
                self.fel_table.setItem(row, column, QTableWidgetItem(value))
        self.fel_table.setSortingEnabled(True)
        self.applog_view.setPlainText("\n".join(
            f"{entry.get('ts', '')}  [{entry.get('nivå', 'INFO')}]  "
            f"{entry.get('meddelande', '')}"
            for entry in LoggModule.logg.recent_app(25)
        ))

    def _clear_selected_errors(self) -> None:
        rows = sorted(
            {index.row() for index in self.fel_table.selectedIndexes()},
            reverse=True,
        )
        if not rows:
            QMessageBox.information(self, "Rensa fel", "Välj först fel att rensa.")
            return
        koder = [self.fel_table.item(row, 1).text() for row in rows]
        removed = LoggModule.logg.clear_errors(koder)
        LoggModule.logg.log_app(f"{removed} fel rensade manuellt", "INFO")
        self._refresh_loggar()

    def _clear_all_errors(self) -> None:
        removed = LoggModule.logg.clear_errors(None)
        LoggModule.logg.log_app(f"Alla fel rensade ({removed} st)", "INFO")
        self._refresh_loggar()

    # ──────────────────────────────────────────────────────
    # UPDATER + AUTO-UPPDATERING 00:00
    # ──────────────────────────────────────────────────────

    def _auto_check_updates(self) -> None:
        try:
            result = UpdaterModule.check_for_new_release()
            if result.get("ny_release"):
                LoggModule.logg.log_app(
                    f"Ny release {result['tag']} finns "
                    f"(installerad: {result['installed']}) — "
                    "välj 'Sök uppdatering'", "VARNING"
                )
            else:
                LoggModule.logg.log_app(
                    f"Uppdateringskontroll: senaste version redan installerad "
                    f"({result.get('installed')})"
                )
        except Exception as exc:
            LoggModule.logg.log_error(
                "UPD_CHECK", f"Startkontroll misslyckades: {exc}"
            )

    def check_updates_clicked(self) -> None:
        self._start_updater_background(force_repair=False)

    def run_self_healing_clicked(self) -> None:
        """Kör komplett lokal självläkning + filverifiering och erbjuder
        eller startar automatiskt online-reparation mot GitHub Latest."""
        report = SjalvlakningModule.heal_startup(
            APP_ROOT, log=LoggModule.logg
        )
        self._refresh_loggar()
        health = SjalvlakningModule.build_health_summary(
            APP_ROOT, log=LoggModule.logg
        )
        ver_txt = UpdaterModule.read_installed_version()
        if getattr(self, "status_health_label", None) is not None:
            health_txt = (
                "✓ System OK" if health.get("ok")
                else "⚠ Självläkning rekommenderas"
            )
            self.status_health_label.setText(
                f"v{ver_txt}   ·   {health_txt}   ·   "
                f"{LabelModule.get_export_folder()}   ·   "
                f"{get_copyright_notice()}"
            )

        healed_lines = (
            "\n".join(f"• {step}" for step in report.get("lakta_steg", []))
            or "• Inga lokala skador behövde åtgärdas."
        )
        if not report.get("ok"):
            issues = (
                list(report.get("manifest_avvikelser", []))
                + list(report.get("syntax_fel", []))
            )
            issue_preview = "\n".join(f"• {it}" for it in issues[:8])
            QMessageBox.information(
                self,
                "Självläkning reparerar filer",
                f"Lokala filavvikelser upptäcktes ({len(issues)} st):\n"
                f"{issue_preview}\n\n"
                "Lokal självläkning klar:\n"
                f"{healed_lines}\n\n"
                "Hämtar nu verifierade originalfiler från GitHub Latest "
                "och återställer automatiskt…",
            )
            self._start_updater_background(force_repair=True)
            return

        answer = QMessageBox.question(
            self,
            "Självläkning & Hälsokontroll ✅",
            f"✓ Lokal hälsokontroll klar (v{ver_txt})!\n\n"
            f"• Alla {health.get('manifest_antal', 0)} spårade projektfiler "
            "matchar RELEASE_MANIFEST.json (SHA-256 OK)\n"
            "• Alla Python-moduler, inställningar, loggar och vektorresurser "
            "är 100 % hela\n\n"
            f"Lokal självläkning:\n{healed_lines}\n\n"
            "Vill du även verifiera samtliga filer online mot senaste "
            "GitHub-releasen?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._start_updater_background(force_repair=True)

    def _start_updater_background(self, force_repair: bool = False) -> None:
        if self._upd_thread is not None and self._upd_thread.is_alive():
            QMessageBox.information(
                self, "Pågår", "En kontroll/reparation körs redan — vänta lite."
            )
            return
        if force_repair:
            LoggModule.logg.log_app(
                "Självläkning & online-filverifiering startad manuellt",
                kategori="LÄKNING",
            )
        else:
            LoggModule.logg.log_app(
                "Uppdatering startad manuellt (filjämförelse mot Latest-release)"
            )
        result_queue: "queue.Queue[dict]" = queue.Queue()
        self._upd_thread = threading.Thread(
            target=lambda: result_queue.put(
                UpdaterModule.run_update(force_repair=force_repair)
            ),
            daemon=True,
        )
        self._upd_thread.start()

        def poll() -> None:
            if result_queue.empty():
                QTimer.singleShot(150, poll)
                return
            self._show_update_result(result_queue.get_nowait())

        QTimer.singleShot(150, poll)

    def _show_update_result(self, result: dict) -> None:
        if result.get("ok") and result.get("uppdaterad"):
            was_repair = bool(result.get("reparerad"))
            heading = (
                "Självläkning klar ✅" if was_repair
                else "Uppdatering klar ✅"
            )
            action_line = (
                f"Återställda/reparerade mot {result.get('tag')}!"
                if was_repair
                else f"Uppdaterad till {result.get('tag')}!"
            )
            QMessageBox.information(
                self, heading,
                f"{action_line}\n\n"
                f"Återställda/uppdaterade filer: {result.get('copied')}\n"
                f"Raderade gamla filer: {result.get('removed')}\n"
                f"Oförändrade: {result.get('unchanged')}\n\n"
                f"SHA-256-verifiering: OK\n"
                f"Backup: borttagen efter lyckad verifiering\n\n"
                f"Appen startas om automatiskt så att alla ändringar "
                f"gäller.\n{get_copyright_notice()}",
            )
            self._restart_app()
        elif result.get("ok"):
            title = (
                "Självläkning verifierad ✅"
                if result.get("verifierad_mot_release")
                else "Ingen uppdatering behövs"
            )
            QMessageBox.information(
                self, title,
                result.get("meddelande", "Du har redan senaste versionen."),
            )
        else:
            LoggModule.logg.log_error(
                "UPD_APPLY", result.get("fel", "Okänt uppdateringsfel")
            )
            QMessageBox.critical(
                self, "Uppdatering misslyckades",
                f"{result.get('fel', 'Okänt fel')}\n\n"
                f"Se Loggar-fliken för detaljer.",
            )

    def _restart_app(self, *, keep_visible: Optional[bool] = None) -> None:
        """Startar om appen (efter lyckad uppdatering) — HÅRD regel:
        automatisk omstart och start efter alla uppdateringar.

        Använder AutostartModule.restart_application med fristående
        processflaggor (pythonw, ingen konsol, inga ärvda handtag) och
        3-stegs-fallback på Windows. Om fönstret var synligt skickas
        --restarted-visible så den nya instansen öppnas synligt även när
        start_minimized=True; vid tyst 00:00-uppdatering i tray förblir
        den nya instansen i tray.
        """
        was_visible = (
            bool(self.isVisible())
            if keep_visible is None else bool(keep_visible)
        )
        self.save_settings()
        LoggModule.logg.log_app(
            "Omstart efter uppdatering", kategori="UPPDATERING"
        )
        script = Path(__file__).resolve()
        extra_args = ["--restarted-visible"] if was_visible else []
        self._is_restarting = True
        res = AutostartModule.restart_application(
            script,
            extra_args=extra_args,
            popen_fn=lambda cmd, **kw: subprocess.Popen(cmd, **kw),
        )
        if not res.get("ok"):
            self._is_restarting = False
            err_msg = str(res.get("fel") or "Kunde inte starta ny appinstans.")
            LoggModule.logg.log_error("RESTART", err_msg)
            QMessageBox.warning(
                self,
                "Omstart krävde manuell åtgärd",
                f"Uppdateringen är installerad men omstarten misslyckades:\n"
                f"{err_msg}\n\nStarta om appen manuellt.",
            )
            return
        LoggModule.logg.resolve_error("RESTART")
        if self.tray is not None:
            self.tray.hide()
        self.close()
        QApplication.quit()

    def _on_auto_update_toggled(self) -> None:
        self.save_settings()
        if self.auto_update_checkbox.isChecked():
            LoggModule.logg.log_app("Auto-uppdatering 00:00 påslagen")
            self._schedule_auto_update()
        else:
            LoggModule.logg.log_app("Auto-uppdatering 00:00 avslagen")

    def _schedule_auto_update(self) -> None:
        """Schemalägger nästa 00:00-auto-uppdatering (uppcatchning = nu)."""
        if not self.auto_update_checkbox.isChecked():
            return
        delay_ms = UpdaterModule.next_midnight_delay()
        QTimer.singleShot(max(1000, delay_ms), self._trigger_auto_update)

    def _trigger_auto_update(self) -> None:
        if not self.auto_update_checkbox.isChecked():
            return
        threading.Thread(
            target=lambda: self._auto_upd_queue.put(
                UpdaterModule.auto_update()
            ),
            daemon=True,
        ).start()
        QTimer.singleShot(300, self._poll_auto_update)

    def _poll_auto_update(self) -> None:
        if self._auto_upd_queue.empty():
            QTimer.singleShot(300, self._poll_auto_update)
            return
        result = self._auto_upd_queue.get_nowait()
        if result.get("uppdaterad"):
            status = f"uppdaterad till {result.get('tag')}"
            # #1: tray-notis när auto-uppdatering installerat något
            self._tray_notify(
                "Auto-uppdatering klar",
                f"Appen uppdaterad till {result.get('tag')} — "
                "startar om automatiskt.",
            )
            LoggModule.logg.log_app(f"AUTO-UPD klar: {status}")
            # HÅRD regel: automatisk omstart efter alla uppdateringar —
            # nya instansen schemalägger själv nästa midnatt vid start.
            QTimer.singleShot(3000, self._restart_app)
            return
        elif result.get("ok"):
            status = "ingen uppdatering behövs"
        else:
            status = f"misslyckades ({result.get('fel', 'okänt')})"
        LoggModule.logg.log_app(f"AUTO-UPD klar: {status}")
        self._schedule_auto_update()  # nästa midnatt

    # ──────────────────────────────────────────────────────
    # AUTOSTART (§9) — startar vid inloggning, utan terminal
    # ──────────────────────────────────────────────────────

    def _on_autostart_toggled(self) -> None:
        if self.autostart_checkbox.isChecked():
            ok = AutostartModule.enable_autostart(
                script_path=str(Path(__file__).resolve())
            )
            if ok:
                LoggModule.logg.resolve_error("AUTOSTART")
                self.save_settings()
                LoggModule.logg.log_app(
                    "Autostart påslagen och verifierad: "
                    f"{AutostartModule.get_autostart_command()}"
                )
            else:
                # Återställ kryssruta + meny så UI aldrig visar falskt PÅ-läge
                self.autostart_checkbox.blockSignals(True)
                self.autostart_checkbox.setChecked(False)
                self.autostart_checkbox.blockSignals(False)
                if getattr(self, "act_autostart", None) is not None:
                    self.act_autostart.blockSignals(True)
                    self.act_autostart.setChecked(False)
                    self.act_autostart.blockSignals(False)
                self.save_settings()
                LoggModule.logg.log_error(
                    "AUTOSTART",
                    "Autostart kunde inte slås på (kräver Windows).",
                )
                QMessageBox.warning(
                    self,
                    "Autostart ej tillgänglig",
                    "Autostart vid inloggning kunde inte aktiveras på detta "
                    "system (kräver Windows).",
                )
        else:
            ok = AutostartModule.disable_autostart()
            if ok:
                LoggModule.logg.resolve_error("AUTOSTART")
            self.save_settings()
            LoggModule.logg.log_app(
                f"Autostart {'avslagen' if ok else 'avstängd i inställningar'}"
            )


# ──────────────────────────────────────────────────────────
# STARTFUNKTION
# ──────────────────────────────────────────────────────────

def main() -> None:
    """Startar Pärmetikett Generator (Qt6)."""
    global CURRENT_LANGUAGE, CURRENT_THEME
    # v1.18.0: global kraschsköld + komplett lokal självläkning vid start
    SjalvlakningModule.install_crash_shield(log=LoggModule.logg)
    SjalvlakningModule.heal_startup(APP_ROOT, log=LoggModule.logg)
    # RENT REPO (v1.10.2 / v1.17.0): brandfiler (SVG + tryck-CMYK + ikoner +
    # .ico) samt UI-vektorikoner skapas lokalt om de saknas — skriver
    # ALDRIG över användarredigerade filer.
    BrandModule.ensure_local_brand(ASSETS_FOLDER)
    IkonerModule.ensure_local_icons(ICONS_FOLDER)
    LabelModule.register_preferred_bold_font()
    # HÅRD regel (fel aldrig tysta): logotypfel vid PDF-ritning →
    # Loggar-fliken (kategori LOGO_DRAW) i stället för bara konsolen.
    LabelModule.set_logo_error_sink(
        lambda message: LoggModule.logg.log_error("LOGO_DRAW", message)
    )
    # #9: självdiagnos — reparerar korrupt settings.json från intern backup
    SettingsModule.diagnose_settings()
    saved = SettingsModule.load_settings()
    CURRENT_LANGUAGE = str(saved.get("gui_language", "sv")) or "sv"
    init_theme = str(saved.get("ui_theme", "light")) or "light"
    CURRENT_THEME = init_theme if init_theme in VALID_THEMES else "light"
    # Windows aktivitetsfält: visa appens egen skarpa ikon (ej pythonw)
    SkarmModule.set_windows_app_id()
    # §11 skärpa (v1.15.0): skala 1:1 mot skärmens DPI (ingen avrundning
    # till heltal) — skarpare text/kolumner på 125/150 %-skärmar.
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("Pärmetikett Generator")
    app.setStyleSheet(build_qss(CURRENT_THEME))
    app_qicon = _build_app_qicon()
    if not app_qicon.isNull():
        app.setWindowIcon(app_qicon)
    if sys.platform.startswith("win"):
        app.setFont(QFont("Segoe UI", 10))
    window = MainWindow(saved)
    force_visible = "--restarted-visible" in sys.argv
    if (
        not force_visible
        and saved.get("start_minimized")
        and getattr(window, "tray", None) is not None
    ):
        # Starta minimerad i tray — ingen ruta, bara tray-ikonen + notis.
        window._tray_notify(
            "Pärmetikett Generator",
            "Appen startade minimerad — öppna via tray-ikonen.",
        )
        LoggModule.logg.log_app(
            "App startad minimerad i tray", kategori="START"
        )
    else:
        window.show()
        if force_visible:
            window.raise_()
            window.activateWindow()
            LoggModule.logg.log_app(
                "App startad synligt efter automatisk omstart",
                kategori="START",
            )
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
