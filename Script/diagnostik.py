# -*- coding: utf-8 -*-
"""Diagnostikrapport (v1.16.4) — all supportinfo i EN textfil.

Samlar version, Python/bibliotek, inställningar (KÄNSLIGA VÄGAR
BORTTAGNA — bara filnamn, inga användarmappar), logotyp-mappens
innehåll, aktiva fel (felloggen) och de senaste loggraderna. Skrivs
till Loggar/diagnostik/ — användaren skickar EN fil vid support.
"""
from __future__ import annotations

import os
import platform
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from Script import sjalvlakning as SjalvlakningModule

__all__ = ["build_diagnostic_report", "write_report"]


def _safe_version(modul: str) -> str:
    """importlib.metadata-version eller '?' (fel aldrig kraschar)."""
    try:
        from importlib.metadata import version
        return version(modul)
    except Exception:
        return "?"


def build_diagnostic_report(
    *,
    installed_version: str,
    settings: Dict[str, Any],
    logg: Any,
    logo_name: str,
    inkscape_path: str,
    export_folder: str,
    logotyp_files: List[str],
    health_summary: Optional[Dict[str, Any]] = None,
) -> str:
    """Bygger rapporttexten (ren funktion — testbar utan Qt).

    `settings` ska redan vara rensad på känsliga nycklar (last_logo_path,
    window_geometry) av anroparen; dessutom saneras hela rapporten mot
    hemkatalogssökvägar (C:\\Users\\…, /home/…).
    """
    linjer: List[str] = []
    linjer.append("=== PÄRMETIKETT-DIAGNOSTIK ===")
    linjer.append(f"Tid: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    linjer.append(f"Version (installerad): {installed_version}")
    linjer.append(
        f"Python: {sys.version.split()[0]} "
        f"({platform.system()} {platform.release()})"
    )
    linjer.append(
        "Bibliotek: PySide6 "
        + _safe_version("PySide6")
        + ", PyMuPDF "
        + _safe_version("PyMuPDF")
        + ", Pillow "
        + _safe_version("Pillow")
        + ", reportlab "
        + _safe_version("reportlab")
    )

    try:
        health = health_summary or SjalvlakningModule.build_health_summary(
            log=logg
        )
    except Exception:
        health = {}
    linjer.append("")
    linjer.append("=== SYSTEMHÄLSA & SJÄLVLÄKNING ===")
    if health:
        m_status = (
            f"OK ({health.get('manifest_antal', 0)} filer verifierade)"
            if health.get("manifest_ok")
            else f"AVVIKELSE ({len(health.get('manifest_avvikelser', []))} st)"
        )
        s_status = "OK" if health.get("syntax_ok") else "FEL"
        linjer.append(f"Filintegritet (manifest): {m_status}")
        linjer.append(f"Python-modulsyntax: {s_status}")
        for avv in list(health.get("manifest_avvikelser", []))[:10]:
            linjer.append(f"  ! {avv}")

    linjer.append("")
    linjer.append("=== INSTÄLLNINGAR (känsliga vägar borttagna) ===")
    for nyckel in sorted(settings):
        linjer.append(f"{nyckel} = {settings[nyckel]}")

    linjer.append("")
    linjer.append("=== LOGOTYP ===")
    linjer.append(f"Vald: {logo_name or 'ingen'}")
    ink_display = (
        Path(inkscape_path).name if inkscape_path else "ej kopplad (valfri)"
    )
    linjer.append("Inkscape: " + ink_display)
    linjer.append(f"Export-mapp: {export_folder}")
    linjer.append(f"Logotyp-mappen: {len(logotyp_files)} fil(er)")
    for rad in logotyp_files:
        linjer.append(f"  {rad}")

    try:
        fel = logg.active_errors()
    except Exception:
        fel = []
    linjer.append("")
    linjer.append(f"=== AKTIVA FEL (felloggen) — {len(fel)} st ===")
    if fel:
        for fel_rad in fel:
            linjer.append(
                f"[{fel_rad.get('kod', '?')}] "
                f"{fel_rad.get('meddelande', '')}"
            )
    else:
        linjer.append("inga aktiva fel")

    try:
        senaste = logg.recent_app(40)
    except Exception:
        senaste = []
    linjer.append("")
    linjer.append(f"=== SENASTE LOGGRADER ({len(senaste)}) ===")
    for rad in senaste:
        linjer.append(
            f"{rad.get('ts', '')} {rad.get('nivå', '')} "
            f"[{rad.get('kategori', '')}] {rad.get('meddelande', '')}"
        )

    try:
        dagar = logg.list_days()
    except Exception:
        dagar = []
    linjer.append("")
    linjer.append(f"=== DAGLOGGAR — {len(dagar)} dag(ar) ===")
    if dagar:
        linjer.append(f"{dagar[0]} … {dagar[-1]}")

    raw_report = "\n".join(linjer) + "\n"
    return SjalvlakningModule.redact_sensitive_text(raw_report)


def write_report(text: str, loggar_root: Path) -> Path:
    """Skriver rapporten atomiskt till Loggar/diagnostik/ och returnerar vägen."""
    mapp = Path(loggar_root) / "diagnostik"
    mapp.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    path = mapp / f"diagnostik_{stamp}.txt"
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    return path
