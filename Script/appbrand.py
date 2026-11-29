# Fil: Script/appbrand.py — Appens brandfiler skapas LOKALT vid behov
# © Copyright Rickard Längkvist {get_copyright_year()} - All rights reserved
#
# RENT REPO/RELEASE (v1.10.2, användarönskemål): git och release innehåller
# INGA logotyper eller annan lokal data. Appen skapar själv sina brandfiler
# lokalt vid start — OCH SKRIVER ALDRIG ÖVER befintliga filer:
#   • app_logotyp.svg       (vektor, inbäddad nedan — redigerbar för tryck)
#   • app_logotyp_512.png   (fönster-/tray-ikon, renderas ur SVG:n)
#   • app_logotyp_128.png   (liten ikonvariant)
# Samma princip som settings.json: filen finns bara om appen skapat den
# lokalt, och en fil som saknas skapas — en som finns röras aldrig.
#
# PyMuPDF (som ingår i requirements.txt) används för PNG-rendering; finns
# den inte skrivs ändå SVG:n (ikoner faller tillbaka graciöst).

from __future__ import annotations

from pathlib import Path
from typing import Dict

try:
    from Script import logotyp as _LogoModule
except ImportError:  # kör filen direkt ur Script-mappen
    import logotyp as _LogoModule  # type: ignore[no-redef]

APP_LOGOTYP_SVG_NAME = "app_logotyp.svg"
ICON_SIZES = {512: "app_logotyp_512.png", 128: "app_logotyp_128.png"}

APP_LOGOTYP_SVG_CONTENT = """<?xml version="1.0" encoding="UTF-8"?>
<!--
  Pärmetikett Generator — appens logotyp (vektor, redigerbar för tryck)
  Design: pärmrygg i djupblått med etikettfickor i vitt och orange
  accentflik. Skarpare/high-DPI: inbyggd som fönsterikon och kan användas
  som etikettlogotyp ("Använd appens logotyp" i GUI:t).
-->
<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512"
     viewBox="0 0 512 512">
  <title>Pärmetikett Generator</title>
  <defs>
    <linearGradient id="rygg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#1E3A5F"/>
      <stop offset="1" stop-color="#2C5282"/>
    </linearGradient>
  </defs>

  <!-- Pärmrygg -->
  <rect x="96" y="40" width="320" height="432" rx="28"
        fill="url(#rygg)"/>
  <!-- Ryggförstärkning -->
  <rect x="112" y="56" width="16" height="400" rx="8" fill="#16283F"/>

  <!-- Etikettfickor (vita, skarpa) -->
  <rect x="160" y="96"  width="216" height="64" rx="10" fill="#FFFFFF"/>
  <rect x="160" y="180" width="216" height="64" rx="10" fill="#FFFFFF"/>
  <rect x="160" y="264" width="216" height="64" rx="10" fill="#FFFFFF"/>

  <!-- Textlinjer i fickorna (ljusgrå, geometriska) -->
  <rect x="184" y="118" width="128" height="8"  rx="4" fill="#C4CFDA"/>
  <rect x="184" y="136" width="88"  height="8"  rx="4" fill="#DDE4EB"/>
  <rect x="184" y="202" width="150" height="8"  rx="4" fill="#C4CFDA"/>
  <rect x="184" y="220" width="96"  height="8"  rx="4" fill="#DDE4EB"/>
  <rect x="184" y="286" width="112" height="8"  rx="4" fill="#C4CFDA"/>
  <rect x="184" y="304" width="72"  height="8"  rx="4" fill="#DDE4EB"/>

  <!-- Orange accentflik (verifikat) -->
  <rect x="388" y="356" width="44" height="96" rx="10" fill="#F6A03C"/>

  <!-- Årtalsplatta längst ned -->
  <rect x="160" y="368" width="176" height="52" rx="10" fill="#F6A03C"/>
  <text x="248" y="406" font-family="DejaVu Sans, sans-serif"
        font-size="34" font-weight="bold" fill="#1E3A5F"
        text-anchor="middle">2026</text>
</svg>
"""


def _write_if_missing(path: Path, content: str) -> bool:
    """Skriver filen ENDAST om den saknas — skriver ALDRIG över."""
    if path.exists():
        return False
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return True
    except OSError:
        return False


def ensure_local_brand(assets_dir: Path) -> Dict[str, bool]:
    """Ser till att appens brandfiler finns lokalt (skapa om de saknas).

    SKRIVER ALDRIG ÖVER: en fil som redan finns (användarens egen
    redigerade logotyp!) lämnas orörd. Returnerar {namn: skapades}.
    """
    assets_dir = Path(assets_dir)
    created: Dict[str, bool] = {}
    svg_path = assets_dir / APP_LOGOTYP_SVG_NAME

    created[APP_LOGOTYP_SVG_NAME] = _write_if_missing(
        svg_path, APP_LOGOTYP_SVG_CONTENT
    )

    # PNG-ikoner renderas ur SVG:n — bara om de saknas och SVG:n finns.
    if svg_path.is_file():
        for width_px, name in ICON_SIZES.items():
            png_path = assets_dir / name
            if png_path.exists():
                created[name] = False
                continue
            try:
                rendered = _LogoModule._render_with_pymupdf(
                    svg_path, str(png_path), width_px
                )
                created[name] = bool(rendered)
                if not created[name] and png_path.exists():
                    png_path.unlink()
            except Exception:
                created[name] = False
    return created


__all__ = [
    "APP_LOGOTYP_SVG_NAME", "APP_LOGOTYP_SVG_CONTENT", "ICON_SIZES",
    "ensure_local_brand",
]
