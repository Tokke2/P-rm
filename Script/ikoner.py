# Fil: Script/ikoner.py — Skarpa duotone-vektorikoner för hela GUI:t
# © Copyright Rickard Längkvist - All rights reserved
#
# Enhetligt ikonsystem i appens brandpalett (djupblå #1E3A5F + accent
# #F6A03C) på 24×24 pixel-grid. Alla ikoner är rena redigerbara SVG:er:
#   • Skrivs lokalt till assets/ikoner/*.svg vid behov (skriver ALDRIG
#     över användarens egna redigerade ikon-SVG:er, §5b; gitignore:ade).
#   • Renderas med supersampling + minnescache vid exakta pixelstorlekar
#     (1x + 2x HiDPI) — knivskarpt på 100 %, 125 %, 150 % och 4K-skärmar.
#   • Variant "on_accent" byter #F6A03C → #FFFFFF och #1E3A5F → #142842
#     så att ikoner på fyllda orangea #accent-knappar får maximal kontrast.

from __future__ import annotations

import io
import re
from pathlib import Path
from typing import Dict, Optional, Tuple

try:
    from Script import logotyp as _LogoModule
except ImportError:
    import logotyp as _LogoModule  # type: ignore[no-redef]

PRIMARY = "#1E3A5F"
ACCENT = "#F6A03C"

# Alla 29 UI-ikoner på 24×24 viewBox (duotone: PRIMARY + ACCENT)
def _svg(body: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" '
        'viewBox="0 0 24 24" fill="none">\n'
        f"{body}\n"
        "</svg>\n"
    )


ICON_SVGS: Dict[str, str] = {
    # ── Flikar ───────────────────────────────────────────
    "tab_generator": _svg(
        f'  <rect x="4" y="2" width="14" height="20" rx="2.5" fill="{PRIMARY}"/>\n'
        f'  <rect x="18" y="6" width="3" height="5" rx="1" fill="{ACCENT}"/>\n'
        '  <rect x="7.5" y="5" width="8" height="9" rx="1.2" fill="#FFFFFF"/>\n'
        f'  <rect x="8.8" y="6.5" width="5.4" height="1.8" rx="0.8" fill="{ACCENT}"/>\n'
        f'  <rect x="8.8" y="9.5" width="5.4" height="1.4" rx="0.7" fill="{PRIMARY}"/>\n'
        '  <circle cx="11.5" cy="17.8" r="2" fill="#FFFFFF"/>\n'
        f'  <circle cx="11.5" cy="17.8" r="1" fill="{PRIMARY}"/>'
    ),
    "tab_settings": _svg(
        f'  <path d="M4 7H20M4 17H20" stroke="{PRIMARY}" stroke-width="2.2" stroke-linecap="round"/>\n'
        f'  <path d="M4 12H20" stroke="{PRIMARY}" stroke-width="2.2" stroke-linecap="round"/>\n'
        f'  <circle cx="9" cy="7" r="2.7" fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="1.6"/>\n'
        f'  <circle cx="15.5" cy="12" r="2.7" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="1.8"/>\n'
        f'  <circle cx="10.5" cy="17" r="2.7" fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="1.6"/>'
    ),
    "tab_help": _svg(
        f'  <circle cx="12" cy="12" r="9.5" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.1"/>\n'
        f'  <path d="M9.6 9.3C9.9 7.9 11 7.2 12.3 7.2C13.8 7.2 14.8 8.1 14.8 9.4C14.8 10.6 13.9 11.2 12.9 11.8C12.2 12.2 12 12.7 12 13.5" '
        f'stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round"/>\n'
        f'  <circle cx="12" cy="16.8" r="1.4" fill="{ACCENT}"/>'
    ),
    "tab_logs": _svg(
        f'  <rect x="3.5" y="3" width="17" height="18" rx="2.5" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2"/>\n'
        f'  <path d="M7 8H17M7 12H14M7 16H12" stroke="{PRIMARY}" stroke-width="2" stroke-linecap="round"/>\n'
        f'  <circle cx="16.5" cy="15.5" r="2.5" fill="{ACCENT}"/>'
    ),

    # ── Logotyp & vektor ─────────────────────────────────
    "refresh": _svg(
        f'  <path d="M19.5 12A7.5 7.5 0 1 1 17.3 6.7" stroke="{PRIMARY}" stroke-width="2.2" stroke-linecap="round"/>\n'
        f'  <path d="M18 3.5V7.5H14" stroke="{ACCENT}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "inkscape_link": _svg(
        f'  <path d="M10 14L14 10" stroke="{ACCENT}" stroke-width="2.3" stroke-linecap="round"/>\n'
        f'  <path d="M8.5 11.5L6.7 13.3A3.5 3.5 0 0 0 11.7 18.3L13.5 16.5" stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round"/>\n'
        f'  <path d="M15.5 12.5L17.3 10.7A3.5 3.5 0 0 0 12.3 5.7L10.5 7.5" stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round"/>'
    ),
    "inkscape_unlink": _svg(
        f'  <path d="M8.2 11.8L6.5 13.5A3.4 3.4 0 0 0 11.3 18.3L13 16.6" stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round"/>\n'
        f'  <path d="M15.8 12.2L17.5 10.5A3.4 3.4 0 0 0 12.7 5.7L11 7.4" stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round"/>\n'
        f'  <path d="M5 5L19 19" stroke="{ACCENT}" stroke-width="2.2" stroke-linecap="round"/>'
    ),
    "folder_image": _svg(
        f'  <path d="M3 7.5C3 6.4 3.9 5.5 5 5.5H9.2L11.2 7.5H19C20.1 7.5 21 8.4 21 9.5V17.5C21 18.6 20.1 19.5 19 19.5H5C3.9 19.5 3 18.6 3 17.5V7.5Z" '
        f'fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2"/>\n'
        f'  <circle cx="9" cy="12" r="1.8" fill="{ACCENT}"/>\n'
        f'  <path d="M6.5 17L11 13L14 15.8L16.2 14L18.5 17" stroke="{PRIMARY}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "star_logo": _svg(
        f'  <path d="M12 2.8L14.7 8.3L20.8 9.2L16.4 13.5L17.4 19.5L12 16.7L6.6 19.5L7.6 13.5L3.2 9.2L9.3 8.3L12 2.8Z" '
        f'fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="1.8" stroke-linejoin="round"/>'
    ),
    "vector_print": _svg(
        f'  <path d="M5 17C5 11 9 7 17 7" stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round"/>\n'
        f'  <rect x="3" y="15.5" width="4" height="4" rx="1" fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="1.5"/>\n'
        f'  <rect x="15.5" y="5" width="4" height="4" rx="1" fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="1.5"/>\n'
        f'  <path d="M13 15L19 21M19 15L13 21" stroke="{PRIMARY}" stroke-width="1.9" stroke-linecap="round"/>'
    ),
    "folder_open": _svg(
        f'  <path d="M3 7C3 5.9 3.9 5 5 5H9L11 7H19C20.1 7 21 7.9 21 9V10H5.5L3 17.5V7Z" fill="{ACCENT}"/>\n'
        f'  <path d="M3 18L5.6 10.5H21.2L18.8 18C18.5 18.8 17.8 19.3 17 19.3H4.5C3.5 19.3 2.8 18.8 3 18Z" '
        f'fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="1.9" stroke-linejoin="round"/>'
    ),
    "clear_x": _svg(
        f'  <circle cx="12" cy="12" r="9" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2"/>\n'
        f'  <path d="M9 9L15 15M15 9L9 15" stroke="{ACCENT}" stroke-width="2.3" stroke-linecap="round"/>'
    ),

    # ── PDF, utskrift, arkivindex & verifikat ────────────
    "pdf_create": _svg(
        f'  <path d="M6 2.8H14L19 7.8V19.5C19 20.6 18.1 21.5 17 21.5H6C4.9 21.5 4 20.6 4 19.5V4.8C4 3.7 4.9 2.8 6 2.8Z" '
        f'fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2" stroke-linejoin="round"/>\n'
        f'  <path d="M13.8 3V8H18.8" stroke="{PRIMARY}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>\n'
        f'  <rect x="7" y="12" width="9" height="5.5" rx="1.5" fill="{ACCENT}"/>\n'
        f'  <path d="M8.5 9.5H13" stroke="{PRIMARY}" stroke-width="1.8" stroke-linecap="round"/>'
    ),
    "printer": _svg(
        f'  <rect x="6.5" y="3" width="11" height="5" rx="1" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="1.9"/>\n'
        f'  <rect x="3" y="8" width="18" height="8.5" rx="2.2" fill="{PRIMARY}"/>\n'
        f'  <circle cx="17.2" cy="11.2" r="1.3" fill="{ACCENT}"/>\n'
        f'  <rect x="6.5" y="14" width="11" height="7" rx="1.2" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="1.9"/>\n'
        f'  <path d="M9 17.5H15" stroke="{ACCENT}" stroke-width="1.9" stroke-linecap="round"/>'
    ),
    "archive_index": _svg(
        f'  <rect x="3.5" y="3" width="17" height="18" rx="2.4" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2"/>\n'
        f'  <rect x="6.5" y="6.5" width="3.5" height="2.4" rx="0.8" fill="{ACCENT}"/>\n'
        f'  <path d="M12 7.7H17.5" stroke="{PRIMARY}" stroke-width="2" stroke-linecap="round"/>\n'
        f'  <rect x="6.5" y="10.8" width="3.5" height="2.4" rx="0.8" fill="{ACCENT}"/>\n'
        f'  <path d="M12 12H17.5" stroke="{PRIMARY}" stroke-width="2" stroke-linecap="round"/>\n'
        f'  <rect x="6.5" y="15.1" width="3.5" height="2.4" rx="0.8" fill="{ACCENT}"/>\n'
        f'  <path d="M12 16.3H17.5" stroke="{PRIMARY}" stroke-width="2" stroke-linecap="round"/>'
    ),
    "export_box": _svg(
        f'  <path d="M4 13.5V18.5C4 19.6 4.9 20.5 6 20.5H18C19.1 20.5 20 19.6 20 18.5V13.5" '
        f'stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round"/>\n'
        f'  <path d="M12 15V4" stroke="{ACCENT}" stroke-width="2.3" stroke-linecap="round"/>\n'
        f'  <path d="M7.8 8.2L12 4L16.2 8.2" stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "voucher": _svg(
        f'  <path d="M5 3H19V21L16.5 19.2L14.2 21L12 19.2L9.8 21L7.5 19.2L5 21V3Z" '
        f'fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2" stroke-linejoin="round"/>\n'
        f'  <rect x="8" y="6.3" width="8" height="2.6" rx="1" fill="{ACCENT}"/>\n'
        f'  <path d="M8.2 11.8H15.8M8.2 15H13.5" stroke="{PRIMARY}" stroke-width="1.9" stroke-linecap="round"/>'
    ),

    # ── Diagnostik & logghantering ───────────────────────
    "diagnostics": _svg(
        f'  <rect x="5" y="4.5" width="14" height="16.5" rx="2.2" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2"/>\n'
        f'  <rect x="8.5" y="2.5" width="7" height="4" rx="1.4" fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="1.6"/>\n'
        f'  <path d="M8 13H10.2L11.5 10.2L13.1 15.5L14.4 13H16.2" '
        f'stroke="{PRIMARY}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "save_export": _svg(
        f'  <path d="M5 4H16.2L19.5 7.3V19C19.5 20.1 18.6 21 17.5 21H5C3.9 21 3 20.1 3 19V6C3 4.9 3.9 4 5 4Z" '
        f'fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2" stroke-linejoin="round"/>\n'
        f'  <rect x="7" y="4" width="7.5" height="5" rx="1" fill="{ACCENT}"/>\n'
        f'  <rect x="6.8" y="13" width="9.4" height="8" rx="1.2" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="1.7"/>'
    ),
    "trash": _svg(
        f'  <path d="M4.5 6.5H19.5" stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round"/>\n'
        f'  <path d="M9 6.5V4.5C9 3.9 9.4 3.5 10 3.5H14C14.6 3.5 15 3.9 15 4.5V6.5" stroke="{ACCENT}" stroke-width="2" stroke-linecap="round"/>\n'
        f'  <path d="M6.5 6.5L7.4 19.2C7.5 20.1 8.2 20.8 9.1 20.8H14.9C15.8 20.8 16.5 20.1 16.6 19.2L17.5 6.5" '
        f'fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2" stroke-linejoin="round"/>\n'
        f'  <path d="M10.2 10.5V16.8M13.8 10.5V16.8" stroke="{PRIMARY}" stroke-width="1.8" stroke-linecap="round"/>'
    ),
    "search": _svg(
        f'  <circle cx="10.8" cy="10.8" r="6.5" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.1"/>\n'
        f'  <path d="M15.8 15.8L20.2 20.2" stroke="{ACCENT}" stroke-width="2.5" stroke-linecap="round"/>'
    ),

    # ── Menyer, system & tray ────────────────────────────
    "update_download": _svg(
        f'  <circle cx="12" cy="12" r="9.2" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2"/>\n'
        f'  <path d="M12 6.8V14.8" stroke="{ACCENT}" stroke-width="2.3" stroke-linecap="round"/>\n'
        f'  <path d="M8.5 11.8L12 15.3L15.5 11.8" stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>\n'
        f'  <path d="M8.2 17.5H15.8" stroke="{PRIMARY}" stroke-width="1.9" stroke-linecap="round"/>'
    ),
    "clock_auto": _svg(
        f'  <circle cx="12" cy="12" r="9.2" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2"/>\n'
        f'  <path d="M12 7V12L15.5 14" stroke="{ACCENT}" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>\n'
        f'  <circle cx="12" cy="12" r="1.4" fill="{PRIMARY}"/>'
    ),
    "rocket_autostart": _svg(
        f'  <path d="M13.5 4.2C16.8 3.6 19.5 4.2 20 4.8C20.6 5.3 21.2 8 20.6 11.3L14.2 17.7L7.1 10.6L13.5 4.2Z" '
        f'fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2" stroke-linejoin="round"/>\n'
        f'  <circle cx="15.2" cy="9.6" r="2" fill="{ACCENT}"/>\n'
        f'  <path d="M6.8 14.2L4 20L9.8 17.2" fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="1.7" stroke-linejoin="round"/>'
    ),
    "shortcut_pin": _svg(
        f'  <rect x="3.5" y="4" width="17" height="13" rx="2.2" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2"/>\n'
        f'  <path d="M8.5 20.5H15.5M12 17V20.5" stroke="{PRIMARY}" stroke-width="2" stroke-linecap="round"/>\n'
        f'  <path d="M9.5 12.5L14.5 7.5M10.5 7.5H14.5V11.5" stroke="{ACCENT}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "globe_lang": _svg(
        f'  <circle cx="12" cy="12" r="9" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2"/>\n'
        f'  <ellipse cx="12" cy="12" rx="4" ry="9" stroke="{ACCENT}" stroke-width="1.8"/>\n'
        f'  <path d="M3.5 12H20.5" stroke="{PRIMARY}" stroke-width="1.8"/>'
    ),
    "heart_support": _svg(
        f'  <path d="M12 20.2C12 20.2 4 15 4 9.2C4 6.5 6.1 4.5 8.6 4.5C10.2 4.5 11.4 5.3 12 6.5C12.6 5.3 13.8 4.5 15.4 4.5C17.9 4.5 20 6.5 20 9.2C20 15 12 20.2 12 20.2Z" '
        f'fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="1.9" stroke-linejoin="round"/>'
    ),
    "github_code": _svg(
        f'  <rect x="3" y="4" width="18" height="16" rx="3" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2"/>\n'
        f'  <path d="M9.5 9.2L6.5 12L9.5 14.8M14.5 9.2L17.5 12L14.5 14.8" stroke="{PRIMARY}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>\n'
        f'  <path d="M13 8.5L11 15.5" stroke="{ACCENT}" stroke-width="2" stroke-linecap="round"/>'
    ),
    "bug_report": _svg(
        f'  <rect x="7.5" y="7.5" width="9" height="11" rx="4.5" fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="2"/>\n'
        f'  <path d="M9.5 7.5C9.5 5.8 10.6 4.8 12 4.8C13.4 4.8 14.5 5.8 14.5 7.5" stroke="{PRIMARY}" stroke-width="1.9"/>\n'
        f'  <path d="M4 10H7.5M16.5 10H20M3.5 13.5H7.5M16.5 13.5H20.5M4.5 17H8M16 17H19.5" stroke="{PRIMARY}" stroke-width="1.9" stroke-linecap="round"/>'
    ),
    "info_about": _svg(
        f'  <circle cx="12" cy="12" r="9.2" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2"/>\n'
        f'  <path d="M12 11V16.5" stroke="{PRIMARY}" stroke-width="2.2" stroke-linecap="round"/>\n'
        f'  <circle cx="12" cy="7.5" r="1.4" fill="{ACCENT}"/>'
    ),
    "window_show": _svg(
        f'  <rect x="3.5" y="4.5" width="17" height="15" rx="2.4" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2"/>\n'
        f'  <rect x="3.5" y="4.5" width="17" height="4.2" rx="1.8" fill="{ACCENT}"/>\n'
        f'  <path d="M9 14.5L12 11.5L15 14.5" stroke="{PRIMARY}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "power_quit": _svg(
        f'  <path d="M12 3.8V11.5" stroke="{ACCENT}" stroke-width="2.4" stroke-linecap="round"/>\n'
        f'  <path d="M7.2 6.6A7.8 7.8 0 1 0 16.8 6.6" stroke="{PRIMARY}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>'
    ),
    "shield_heal": _svg(
        f'  <path d="M12 2.8L19.5 5.8V11.8C19.5 16.4 16.3 19.9 12 21.4C7.7 19.9 4.5 16.4 4.5 11.8V5.8L12 2.8Z" '
        f'fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2" stroke-linejoin="round"/>\n'
        f'  <path d="M12 8.5V15.5M8.5 12H15.5" stroke="{ACCENT}" stroke-width="2.6" stroke-linecap="round"/>'
    ),
}

# Mappning från kanonisk svensk UI-text → ikonnamn
TEXT_TO_ICON: Dict[str, str] = {
    # Flikar
    "Generator": "tab_generator",
    "Inställningar": "tab_settings",
    "Hjälp": "tab_help",
    "Loggar": "tab_logs",
    # Knappar i Generator / Logotyp
    "↻": "refresh",
    "🔗 Koppla Inkscape": "inkscape_link",
    "🔌 Koppla bort Inkscape": "inkscape_unlink",
    "📁 Välj logotyp (PDF/SVG/EPS…)": "folder_image",
    "⭐ Använd appens logotyp (vektor)": "star_logo",
    "🎨 Exportera tryckvektor (SVG + CMYK-PDF)": "vector_print",
    "📂 Öppna Logotyp-mappen": "folder_open",
    "✕ Ta bort logotyp": "clear_x",
    "📄 SKAPA PDF": "pdf_create",
    "🖨 Skriv ut direkt": "printer",
    "🗂 Skapa arkivindex (A4)": "archive_index",
    "📤 Öppna Export-mappen": "export_box",
    "🧾 Skapa STANDARD (2 / månad)": "voucher",
    "🧾 Skapa valt antal / månad": "voucher",
    "🧾 Skapa BÅDA (1 & 2 per månad)": "voucher",
    # Inställningar / Hjälp / Loggar
    "⬇️ Sök uppdatering": "update_download",
    "🩺 Självläkning & kontrollera filer": "shield_heal",
    "📋 Skapa diagnostikrapport": "diagnostics",
    "💾 Exportera": "save_export",
    "🔄 Uppdatera": "refresh",
    "🖨 Skriv ut igen": "printer",
    "✕ Rensa valda fel": "clear_x",
    "🗑 Rensa alla": "trash",
    # Menyer & Tray
    "⬇️ Sök uppdatering nu": "update_download",
    "🕒 Auto-uppdatering 00:00 varje dag": "clock_auto",
    "📂 Öppna Export-mappen": "folder_open",
    "🚀 Autostart vid inloggning": "rocket_autostart",
    "📎 Skapa skrivbordsgenväg": "shortcut_pin",
    "🌍 Språk / Language": "globe_lang",
    "💖 Stöd Pärmetikett Generator…": "heart_support",
    "⭐ Ge en stjärna på GitHub": "star_logo",
    "🌐 GitHub-projektet": "github_code",
    "🐞 Rapportera fel / förslag": "bug_report",
    "ℹ️ Om Pärmetikett Generator": "info_about",
    "Visa Pärmetikett Generator": "window_show",
    "Avsluta": "power_quit",
}

_LEADING_EMOJI_RE = re.compile(
    r"^(?:[📄🖨🗂📤⬇️🕒🚀📁⭐📂✕🧾📋🔗🔌💾🔄🗑💖🌐🐞ℹ️📎🌍🔽🎨🩺↻]\uFE0F?\s*)+"
)

_ICON_PNG_CACHE: Dict[Tuple[str, int, str], bytes] = {}


def strip_leading_symbol(text: str) -> str:
    """Tar bort inledande emoji när riktig vektorikon visas bredvid.

    För ensam symbolknapp (t.ex. '↻') returneras '' så knappen visar
    enbart den centrerade skarpa vektorikonen.
    """
    cleaned = _LEADING_EMOJI_RE.sub("", text or "").strip()
    return cleaned


def svg_for_variant(name: str, variant: str = "default") -> Optional[str]:
    """Returnerar SVG-källan för *name*, anpassad för knappvariant."""
    svg = ICON_SVGS.get(name)
    if not svg:
        return None
    if variant == "on_accent":
        # Högkontrast på orange (#F6A03C) bakgrund
        svg = svg.replace(ACCENT, "#FFFFFF").replace(PRIMARY, "#142842")
    return svg


def ensure_local_icons(icons_dir: Path) -> Dict[str, bool]:
    """Skriver alla ikon-SVG:er till assets/ikoner/ OM de saknas (§5b).

    Skriver ALDRIG över befintliga filer så användaren kan redigera dem.
    """
    icons_dir = Path(icons_dir)
    created: Dict[str, bool] = {}
    try:
        icons_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        return {name: False for name in ICON_SVGS}

    for name, content in ICON_SVGS.items():
        path = icons_dir / f"{name}.svg"
        if path.exists():
            created[name] = False
            continue
        try:
            path.write_text(content, encoding="utf-8", newline="\n")
            created[name] = True
        except OSError:
            created[name] = False
    return created


def render_icon_png_bytes(
    name: str,
    size_px: int = 24,
    variant: str = "default",
    icons_dir: Optional[Path] = None,
) -> Optional[bytes]:
    """Renderar ikon-SVG till supersamplad RGBA-PNG i minnet (med cache)."""
    key = (name, int(size_px), variant)
    if key in _ICON_PNG_CACHE:
        return _ICON_PNG_CACHE[key]

    mod = _LogoModule._pymupdf_module()
    if mod is None:
        return None

    # Om lokal redigerad SVG finns på disk används den (respekterar
    # användarens lokala ikonanpassningar!).
    svg_text: Optional[str] = None
    if icons_dir is not None:
        disk_svg = Path(icons_dir) / f"{name}.svg"
        if disk_svg.is_file():
            try:
                svg_text = disk_svg.read_text(encoding="utf-8")
                if variant == "on_accent":
                    svg_text = svg_text.replace(ACCENT, "#FFFFFF").replace(
                        PRIMARY, "#142842"
                    )
            except OSError:
                svg_text = None
    if svg_text is None:
        svg_text = svg_for_variant(name, variant)
    if not svg_text:
        return None

    try:
        oversampled = max(size_px * 2, 48)
        doc = mod.open(stream=svg_text.encode("utf-8"), filetype="svg")
        page = doc.load_page(0)
        scale = oversampled / max(page.rect.width or 24.0, 1.0)
        pix = page.get_pixmap(
            matrix=mod.Matrix(scale, scale), alpha=True, annots=False
        )
        raw_png = pix.tobytes("png")
        doc.close()

        from PIL import Image
        with Image.open(io.BytesIO(raw_png)) as src:
            rgba = src.convert("RGBA")
            rgba.load()
        if rgba.size != (size_px, size_px):
            try:
                resample = Image.Resampling.LANCZOS
            except AttributeError:
                resample = Image.LANCZOS
            rgba = rgba.resize((size_px, size_px), resample)
        out = io.BytesIO()
        rgba.save(out, format="PNG")
        data = out.getvalue()
        _ICON_PNG_CACHE[key] = data
        return data
    except Exception:
        return None


__all__ = [
    "ICON_SVGS",
    "TEXT_TO_ICON",
    "ensure_local_icons",
    "render_icon_png_bytes",
    "strip_leading_symbol",
    "svg_for_variant",
]
