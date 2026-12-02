# Fil: Script/appbrand.py — Appens brandfiler & redigerbara tryckvektorer
# © Copyright Rickard Längkvist {get_copyright_year()} - All rights reserved
#
# RENT REPO/RELEASE (v1.10.2, §5b): git och release innehåller INGA
# logotyper eller annan lokal data. Appen skapar själv sina brandfiler
# lokalt vid start — OCH SKRIVER ALDRIG ÖVER användarredigerade filer:
#   • app_logotyp.svg         (skarp vektorsymbol v2, namngivna lager)
#   • app_logotyp_tryck.svg   (redigerbart horisontellt tryckoriginal + skärmärken)
#   • app_logotyp_tryck.pdf   (äkta CMYK-vektor-PDF för tryckeri, redigerbar)
#   • app_logotyp_512..16.png (3x-supersamplade skarpa ikoner för alla DPI)
#   • app_logotyp.ico         (multi-size Windows-ikon: 16–256 px)
#
# Om en oförändrad äldre inbyggd v1-logotyp (med känd SHA-256 där
# MuPDF ritade <linearGradient> svart) ligger kvar på disk uppgraderas
# den automatiskt till v2 — men alla egna/redigerade filer lämnas orörda.

from __future__ import annotations

import hashlib
import shutil
import tempfile
from pathlib import Path
from typing import Dict, List

try:
    from Script import logotyp as _LogoModule
except ImportError:  # kör filen direkt ur Script-mappen
    import logotyp as _LogoModule  # type: ignore[no-redef]

APP_LOGOTYP_SVG_NAME = "app_logotyp.svg"
APP_LOGOTYP_PRINT_SVG_NAME = "app_logotyp_tryck.svg"
APP_LOGOTYP_PRINT_PDF_NAME = "app_logotyp_tryck.pdf"
APP_LOGOTYP_ICO_NAME = "app_logotyp.ico"

ICON_SIZES: Dict[int, str] = {
    512: "app_logotyp_512.png",
    256: "app_logotyp_256.png",
    128: "app_logotyp_128.png",
    64: "app_logotyp_64.png",
    48: "app_logotyp_48.png",
    32: "app_logotyp_32.png",
    24: "app_logotyp_24.png",
    16: "app_logotyp_16.png",
}
ICO_EMBED_SIZES = (16, 24, 32, 48, 64, 128, 256)

# Exakta SHA-256 (LF resp. Windows CRLF) för den äldre inbyggda v1-SVG:n
# (v1.10.2–v1.16.4) som använde <linearGradient> och därför blev svart i
# MuPDF. Endast om filen på disk exakt matchar denna oförändrade v1-mall
# uppgraderas den till v2 — användarens egna filer rörs ALDRIG (§5b).
_LEGACY_V1_SVG_HASHES = frozenset({
    "056ebd503671cc1f38cd040183bc643173ede078d99b7fa7bcd645708d295f40",
    "36c011a01dae54cb5af7d9e2952fd0151da77ed0f105fe7299f4e4a3ad5802bc",
})

# ── Skarp vektorsymbol v2 (100 % solida vektorlager, pixel-grid-anpassad) ──
# Färgspecifikation (Hex + CMYK för tryck):
#   Djupblå primär : #1E3A5F  (CMYK 85 / 60 / 20 / 45)
#   Marinblå fas   : #2C5282  (CMYK 78 / 48 / 12 / 22)
#   Mörk ryggfals  : #142842  (CMYK 90 / 68 / 25 / 58)
#   Accentorange   : #F6A03C  (CMYK  0 / 42 / 82 /  0)
#   Varm bärnsten  : #D9822B  (CMYK  8 / 55 / 88 /  4)
#   Etikettvit     : #FFFFFF  (CMYK  0 /  0 /  0 /  0)
#   Metallgrå ring : #CBD5E1  (CMYK 18 / 10 /  7 /  0)
APP_LOGOTYP_SVG_CONTENT = """<?xml version="1.0" encoding="UTF-8"?>
<!--
  Pärmetikett Generator — Vektorlogotyp v2 (redigerbar för skärm & tryck)
  Uppdelad i namngivna <g id="..."> lager för direkt redigering i
  Inkscape, Adobe Illustrator, Affinity Designer och CorelDRAW.
  Tryckfärger (CMYK):
    • Djupblå primär  #1E3A5F = C85 M60 Y20 K45
    • Marinblå fas    #2C5282 = C78 M48 Y12 K22
    • Ryggfals mörk   #142842 = C90 M68 Y25 K58
    • Accentorange    #F6A03C = C0  M42 Y82 K0
    • Etikettvit      #FFFFFF = C0  M0  Y0  K0
-->
<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512"
     viewBox="0 0 512 512">
  <title>Pärmetikett Generator</title>
  <desc>Redigerbar vektorlogotyp för Pärmetikett Generator (skärm, ikon och tryck).</desc>

  <!-- Lager 1: Utstickande register-/verifikatflikar på höger sida -->
  <g id="lager-verifikat-flikar">
    <rect x="384" y="120" width="48" height="84" rx="12" fill="#F6A03C"/>
    <rect x="384" y="180" width="48" height="24" rx="8" fill="#D9822B"/>
    <rect x="384" y="224" width="40" height="72" rx="10" fill="#2C5282"/>
  </g>

  <!-- Lager 2: Pärmryggens stomme, fasning, klot-fals och metallsko -->
  <g id="lager-parm-stomme">
    <!-- Yttre pärmrygg (högre än bred = klassisk gaffelpärm) -->
    <rect x="88" y="32" width="316" height="448" rx="28" fill="#1E3A5F"/>
    <!-- Övre ljuskant / fasning -->
    <path d="M 116 40 H 376 C 388 40 396 48 396 60 V 72 H 96 V 60 C 96 48 104 40 116 40 Z"
          fill="#2C5282"/>
    <!-- Vänster ryggfals (klotförstärkning) -->
    <path d="M 116 32 H 132 V 480 H 116 C 100.5 480 88 467.5 88 452 V 60 C 88 44.5 100.5 32 116 32 Z"
          fill="#142842"/>
    <rect x="132" y="40" width="4" height="432" fill="#2C5282"/>
    <!-- Nedre metallförstärkt kantsko -->
    <path d="M 96 456 H 396 C 394 468 386 474 374 474 H 118 C 106 474 98 468 96 456 Z"
          fill="#94A3B8"/>
  </g>

  <!-- Lager 3: Skarp vit etikettficka med klippmärken, typografi & streckkod -->
  <g id="lager-etikett-ficka">
    <!-- Fickans skuggram + vita etikettkort -->
    <rect x="152" y="72" width="224" height="268" rx="16" fill="#142842"/>
    <rect x="152" y="68" width="224" height="268" rx="16" fill="#FFFFFF"/>
    <rect x="158" y="74" width="212" height="256" rx="12" fill="none"
          stroke="#CBD5E1" stroke-width="3"/>

    <!-- Orange toppband i etiketten -->
    <rect x="172" y="88" width="184" height="36" rx="8" fill="#F6A03C"/>
    <rect x="188" y="101" width="96" height="10" rx="5" fill="#1E3A5F"/>

    <!-- 4 L-formade skär-/hörnmarkeringar (symboliserar exakt etikettklipp) -->
    <g id="lager-klippmarken" fill="#1E3A5F">
      <!-- Övre vänster -->
      <rect x="172" y="140" width="18" height="4" rx="1.5"/>
      <rect x="172" y="140" width="4" height="18" rx="1.5"/>
      <!-- Övre höger -->
      <rect x="338" y="140" width="18" height="4" rx="1.5"/>
      <rect x="352" y="140" width="4" height="18" rx="1.5"/>
      <!-- Nedre vänster -->
      <rect x="172" y="308" width="18" height="4" rx="1.5"/>
      <rect x="172" y="294" width="4" height="18" rx="1.5"/>
      <!-- Nedre höger -->
      <rect x="338" y="308" width="18" height="4" rx="1.5"/>
      <rect x="352" y="294" width="4" height="18" rx="1.5"/>
    </g>

    <!-- Centrerade ryggetikettrader (rena vektorgeometrier, inga fontkrav) -->
    <g id="lager-etikett-typografi">
      <rect x="188" y="164" width="152" height="18" rx="6" fill="#1E3A5F"/>
      <rect x="204" y="194" width="120" height="12" rx="5" fill="#2C5282"/>
      <rect x="216" y="218" width="96" height="10" rx="5" fill="#64748B"/>
      <rect x="224" y="242" width="80" height="14" rx="5" fill="#F6A03C"/>
    </g>

    <!-- Stiliserad Code-128 streckkod i etikettens underkant -->
    <g id="lager-streckkod" fill="#1E3A5F">
      <rect x="196" y="274" width="5" height="24" rx="1"/>
      <rect x="205" y="274" width="3" height="24" rx="1"/>
      <rect x="213" y="274" width="7" height="24" rx="1"/>
      <rect x="225" y="274" width="3" height="24" rx="1"/>
      <rect x="233" y="274" width="6" height="24" rx="1"/>
      <rect x="244" y="274" width="4" height="24" rx="1"/>
      <rect x="253" y="274" width="8" height="24" rx="1"/>
      <rect x="266" y="274" width="3" height="24" rx="1"/>
      <rect x="274" y="274" width="5" height="24" rx="1"/>
      <rect x="284" y="274" width="7" height="24" rx="1"/>
      <rect x="296" y="274" width="3" height="24" rx="1"/>
      <rect x="304" y="274" width="6" height="24" rx="1"/>
      <rect x="315" y="274" width="4" height="24" rx="1"/>
      <rect x="324" y="274" width="6" height="24" rx="1"/>
    </g>
  </g>

  <!-- Lager 4: Klassisk metallskodd greppöppning (pärmhål) nedtill -->
  <g id="lager-grepp-ring">
    <circle cx="264" cy="404" r="38" fill="#142842"/>
    <circle cx="264" cy="402" r="35" fill="#CBD5E1"/>
    <circle cx="264" cy="402" r="29" fill="#F1F5F9"/>
    <circle cx="264" cy="402" r="22" fill="#0F1E33"/>
  </g>
</svg>
"""

# ── Horisontellt tryckoriginal (SVG, 120×45 mm) med redigerbara lager ──
APP_LOGOTYP_PRINT_SVG_CONTENT = """<?xml version="1.0" encoding="UTF-8"?>
<!--
  Pärmetikett Generator — Redigerbart Tryckoriginal (SVG, 120 × 45 mm)
  Öppna i Inkscape, Adobe Illustrator, Affinity Designer eller CorelDRAW:
    • id="lager-skarmarken" : skärmärken i hörnen (kan döljas före export)
    • id="lager-symbol"     : vektorsymbol i solida tryckytor
    • id="lager-ordmarke"   : redigerbar rubrik & underrubrik
  CMYK-referens:
    • Djupblå  #1E3A5F  →  C 85 %  M 60 %  Y 20 %  K 45 %
    • Orange   #F6A03C  →  C  0 %  M 42 %  Y 82 %  K  0 %
    • Mörkblå  #142842  →  C 90 %  M 68 %  Y 25 %  K 58 %
-->
<svg xmlns="http://www.w3.org/2000/svg" width="120mm" height="45mm"
     viewBox="0 0 1200 450">
  <title>Pärmetikett Generator — Tryckoriginal (Vektor)</title>
  <desc>Redigerbar vektorlogotyp med skärmärken och ordmärke för tryck.</desc>

  <!-- Lager 1: Skärmärken (trim/crop marks, kan släckas i vektorprogram) -->
  <g id="lager-skarmarken" stroke="#64748B" stroke-width="2" fill="none">
    <path d="M 24 60 V 24 H 60"/>
    <path d="M 1140 24 H 1176 V 60"/>
    <path d="M 24 390 V 426 H 60"/>
    <path d="M 1140 426 H 1176 V 390"/>
  </g>

  <!-- Lager 2: Vektorsymbol (skalad exakt ur 512-originalet) -->
  <g id="lager-symbol" transform="translate(52, 18) scale(0.81)">
    <g id="tryck-flikar">
      <rect x="384" y="120" width="48" height="84" rx="12" fill="#F6A03C"/>
      <rect x="384" y="180" width="48" height="24" rx="8" fill="#D9822B"/>
      <rect x="384" y="224" width="40" height="72" rx="10" fill="#2C5282"/>
    </g>
    <g id="tryck-parm-stomme">
      <rect x="88" y="32" width="316" height="448" rx="28" fill="#1E3A5F"/>
      <path d="M 116 40 H 376 C 388 40 396 48 396 60 V 72 H 96 V 60 C 96 48 104 40 116 40 Z"
            fill="#2C5282"/>
      <path d="M 116 32 H 132 V 480 H 116 C 100.5 480 88 467.5 88 452 V 60 C 88 44.5 100.5 32 116 32 Z"
            fill="#142842"/>
      <rect x="132" y="40" width="4" height="432" fill="#2C5282"/>
      <path d="M 96 456 H 396 C 394 468 386 474 374 474 H 118 C 106 474 98 468 96 456 Z"
            fill="#94A3B8"/>
    </g>
    <g id="tryck-etikett-ficka">
      <rect x="152" y="72" width="224" height="268" rx="16" fill="#142842"/>
      <rect x="152" y="68" width="224" height="268" rx="16" fill="#FFFFFF"/>
      <rect x="158" y="74" width="212" height="256" rx="12" fill="none"
            stroke="#CBD5E1" stroke-width="3"/>
      <rect x="172" y="88" width="184" height="36" rx="8" fill="#F6A03C"/>
      <rect x="188" y="101" width="96" height="10" rx="5" fill="#1E3A5F"/>
      <rect x="188" y="164" width="152" height="18" rx="6" fill="#1E3A5F"/>
      <rect x="204" y="194" width="120" height="12" rx="5" fill="#2C5282"/>
      <rect x="216" y="218" width="96" height="10" rx="5" fill="#64748B"/>
      <rect x="224" y="242" width="80" height="14" rx="5" fill="#F6A03C"/>
      <g fill="#1E3A5F">
        <rect x="196" y="274" width="5" height="24" rx="1"/>
        <rect x="206" y="274" width="4" height="24" rx="1"/>
        <rect x="215" y="274" width="7" height="24" rx="1"/>
        <rect x="227" y="274" width="3" height="24" rx="1"/>
        <rect x="236" y="274" width="6" height="24" rx="1"/>
        <rect x="248" y="274" width="8" height="24" rx="1"/>
        <rect x="262" y="274" width="4" height="24" rx="1"/>
        <rect x="272" y="274" width="6" height="24" rx="1"/>
        <rect x="284" y="274" width="7" height="24" rx="1"/>
        <rect x="297" y="274" width="4" height="24" rx="1"/>
        <rect x="307" y="274" width="6" height="24" rx="1"/>
        <rect x="319" y="274" width="7" height="24" rx="1"/>
      </g>
    </g>
    <g id="tryck-grepp-ring">
      <circle cx="264" cy="404" r="38" fill="#142842"/>
      <circle cx="264" cy="402" r="35" fill="#CBD5E1"/>
      <circle cx="264" cy="402" r="29" fill="#F1F5F9"/>
      <circle cx="264" cy="402" r="22" fill="#0F1E33"/>
    </g>
  </g>

  <!-- Lager 3: Redigerbart ordmärke + accentlinje -->
  <g id="lager-ordmarke">
    <text x="456" y="196" font-family="Arial, Helvetica, DejaVu Sans, sans-serif"
          font-size="84" font-weight="700" letter-spacing="1.5"
          fill="#1E3A5F">PÄRMETIKETT</text>
    <text x="458" y="270" font-family="Arial, Helvetica, DejaVu Sans, sans-serif"
          font-size="52" font-weight="700" letter-spacing="6"
          fill="#2C5282">GENERATOR</text>
    <rect x="458" y="294" width="168" height="10" rx="5" fill="#F6A03C"/>
    <text x="458" y="344" font-family="Arial, Helvetica, DejaVu Sans, sans-serif"
          font-size="24" font-weight="600" letter-spacing="2"
          fill="#64748B">RYGGETIKETTER · VERIFIKAT · ARKIVINDEX</text>
  </g>
</svg>
"""


def _is_legacy_v1_svg(path: Path) -> bool:
    """True ENDAST om *path* är den oförändrade gamla v1-logotypen."""
    try:
        raw = path.read_bytes()
    except OSError:
        return False
    digest = hashlib.sha256(raw).hexdigest()
    if digest in _LEGACY_V1_SVG_HASHES:
        return True
    normalized = hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
    return normalized in _LEGACY_V1_SVG_HASHES


def _write_if_missing(path: Path, content: str) -> bool:
    """Skriver filen ENDAST om den saknas — skriver ALDRIG över."""
    if path.exists():
        return False
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        return True
    except OSError:
        return False


def write_print_vector_pdf(pdf_path: Path) -> bool:
    """Skapar äkta CMYK-vektor-PDF av logotypen (100 % vektorbanor + text).

    Alla former ritas direkt i ReportLabs CMYK-färgrymd (noll raster-
    bilder!) så filen kan öppnas och redigeras direkt i Adobe Illustrator,
    Inkscape, Affinity Designer eller skickas till tryckeri.
    """
    try:
        from reportlab.lib.colors import CMYKColor
        from reportlab.lib.units import mm
        from reportlab.pdfgen.canvas import Canvas
    except ImportError:
        return False

    try:
        pdf_path = Path(pdf_path)
        pdf_path.parent.mkdir(parents=True, exist_ok=True)

        w_pt, h_pt = 140 * mm, 60 * mm
        c = Canvas(str(pdf_path), pagesize=(w_pt, h_pt), pageCompression=1)
        c.setTitle("Pärmetikett Generator — CMYK Vektorlogotyp för tryck")
        c.setAuthor("Pärmetikett Generator")
        c.setSubject("Redigerbar CMYK-vektorlogotyp (symbol + ordmärke + skärmärken)")

        cmyk_navy = CMYKColor(0.85, 0.60, 0.20, 0.45)      # #1E3A5F
        cmyk_marine = CMYKColor(0.78, 0.48, 0.12, 0.22)    # #2C5282
        cmyk_dark = CMYKColor(0.90, 0.68, 0.25, 0.58)      # #142842
        cmyk_orange = CMYKColor(0.00, 0.42, 0.82, 0.00)    # #F6A03C
        cmyk_amber = CMYKColor(0.08, 0.55, 0.88, 0.04)     # #D9822B
        cmyk_silver = CMYKColor(0.18, 0.10, 0.07, 0.00)    # #CBD5E1
        cmyk_slate = CMYKColor(0.45, 0.30, 0.18, 0.10)     # #64748B
        cmyk_white = CMYKColor(0.00, 0.00, 0.00, 0.00)     # #FFFFFF
        cmyk_hole = CMYKColor(0.92, 0.72, 0.30, 0.72)      # #0F1E33

        # 1. Skärmärken (crop marks) i hörnen
        crop_m = 4 * mm
        crop_len = 4 * mm
        c.saveState()
        c.setStrokeColor(cmyk_slate)
        c.setLineWidth(0.4)
        for cx, dx in ((crop_m, crop_len), (w_pt - crop_m, -crop_len)):
            for cy, dy in ((crop_m, crop_len), (h_pt - crop_m, -crop_len)):
                c.line(cx, cy, cx + dx, cy)
                c.line(cx, cy, cx, cy + dy)
        c.restoreState()

        # 2. Vektorsymbol i äkta CMYK-kurvor (vänster sida)
        c.saveState()
        sym_x, sym_y = 11 * mm, 8 * mm
        scale = (44 * mm) / 512.0
        c.translate(sym_x, sym_y)
        c.scale(scale, scale)

        def _ry(svg_y: float, svg_h: float = 0.0) -> float:
            return 512.0 - svg_y - svg_h

        # Registerflikar
        c.setFillColor(cmyk_orange)
        c.roundRect(384, _ry(120, 84), 48, 84, 12, stroke=0, fill=1)
        c.setFillColor(cmyk_amber)
        c.roundRect(384, _ry(180, 24), 48, 24, 8, stroke=0, fill=1)
        c.setFillColor(cmyk_marine)
        c.roundRect(384, _ry(224, 72), 40, 72, 10, stroke=0, fill=1)

        # Pärmrygg + ryggfals
        c.setFillColor(cmyk_navy)
        c.roundRect(88, _ry(32, 448), 316, 448, 28, stroke=0, fill=1)
        c.setFillColor(cmyk_dark)
        c.roundRect(88, _ry(32, 448), 46, 448, 20, stroke=0, fill=1)
        c.setFillColor(cmyk_marine)
        c.rect(132, _ry(40, 432), 4, 432, stroke=0, fill=1)

        # Etikettficka (vit + ram + orange toppband + klippmärken + streckkod)
        c.setFillColor(cmyk_white)
        c.setStrokeColor(cmyk_silver)
        c.setLineWidth(3.0)
        c.roundRect(152, _ry(68, 268), 224, 268, 16, stroke=1, fill=1)

        c.setFillColor(cmyk_orange)
        c.roundRect(172, _ry(88, 36), 184, 36, 8, stroke=0, fill=1)
        c.setFillColor(cmyk_navy)
        c.roundRect(188, _ry(101, 10), 96, 10, 5, stroke=0, fill=1)

        # Etikettrader i vektor
        c.roundRect(188, _ry(164, 18), 152, 18, 6, stroke=0, fill=1)
        c.setFillColor(cmyk_marine)
        c.roundRect(204, _ry(194, 12), 120, 12, 5, stroke=0, fill=1)
        c.setFillColor(cmyk_slate)
        c.roundRect(216, _ry(218, 10), 96, 10, 5, stroke=0, fill=1)
        c.setFillColor(cmyk_orange)
        c.roundRect(224, _ry(242, 14), 80, 14, 5, stroke=0, fill=1)

        # Streckkodsstavar i vektor
        c.setFillColor(cmyk_navy)
        for bx, bw in (
            (196, 5), (206, 4), (215, 7), (227, 3), (236, 6), (248, 8),
            (262, 4), (272, 6), (284, 7), (297, 4), (307, 6), (319, 7),
        ):
            c.rect(bx, _ry(274, 24), bw, 24, stroke=0, fill=1)

        # Metallskott grepphål
        c.setFillColor(cmyk_dark)
        c.circle(264, 512.0 - 404.0, 38, stroke=0, fill=1)
        c.setFillColor(cmyk_silver)
        c.circle(264, 512.0 - 402.0, 35, stroke=0, fill=1)
        c.setFillColor(cmyk_white)
        c.circle(264, 512.0 - 402.0, 29, stroke=0, fill=1)
        c.setFillColor(cmyk_hole)
        c.circle(264, 512.0 - 402.0, 22, stroke=0, fill=1)
        c.restoreState()

        # 3. Redigerbar vektortypografi + CMYK-färgspecifikation
        tx = 56 * mm
        c.setFillColor(cmyk_navy)
        c.setFont("Helvetica-Bold", 21)
        c.drawString(tx, 36 * mm, "PÄRMETIKETT")
        c.setFillColor(cmyk_marine)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(tx, 29.5 * mm, "GENERATOR")

        c.setFillColor(cmyk_orange)
        c.roundRect(tx, 26.2 * mm, 24 * mm, 1.4 * mm, 0.7 * mm, stroke=0, fill=1)

        c.setFillColor(cmyk_slate)
        c.setFont("Helvetica-Bold", 6.8)
        c.drawString(tx, 22.2 * mm, "RYGGETIKETTER · VERIFIKAT · ARKIVINDEX")

        # CMYK-referensrutor nederst för tryckeri
        sw_y = 11.5 * mm
        for idx, (col, label) in enumerate((
            (cmyk_navy, "C85 M60 Y20 K45"),
            (cmyk_orange, "C0 M42 Y82 K0"),
            (cmyk_marine, "C78 M48 Y12 K22"),
        )):
            sx = tx + idx * 25 * mm
            c.setFillColor(col)
            c.roundRect(sx, sw_y, 3.5 * mm, 3.5 * mm, 0.6 * mm, stroke=0, fill=1)
            c.setFillColor(cmyk_slate)
            c.setFont("Helvetica", 5.4)
            c.drawString(sx + 4.5 * mm, sw_y + 1.0 * mm, label)

        c.save()
        return pdf_path.is_file() and pdf_path.stat().st_size > 0
    except Exception:
        return False


def _render_crisp_png(svg_path: Path, png_path: Path, size_px: int) -> bool:
    """Renderar kvadratisk ikon-PNG med 3× supersampling + Lanczos."""
    oversampled = max(size_px * 3, 256)
    tmp_handle = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
    tmp_handle.close()
    tmp_path = Path(tmp_handle.name)
    try:
        rendered = _LogoModule._render_with_pymupdf(
            svg_path, str(tmp_path), oversampled
        )
        if not rendered or not tmp_path.is_file() or tmp_path.stat().st_size == 0:
            return False
        from PIL import Image
        with Image.open(tmp_path) as src:
            rgba = src.convert("RGBA")
            rgba.load()
        if rgba.size != (size_px, size_px):
            try:
                resample = Image.Resampling.LANCZOS
            except AttributeError:
                resample = Image.LANCZOS
            rgba = rgba.resize((size_px, size_px), resample)
        png_path.parent.mkdir(parents=True, exist_ok=True)
        rgba.save(png_path, format="PNG", optimize=True)
        return png_path.is_file() and png_path.stat().st_size > 0
    except Exception:
        return False
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass


def _build_ico_from_pngs(assets_dir: Path, ico_path: Path) -> bool:
    """Bygger äkta multi-size Windows .ico (16–256 px) ur PNG-ikonerna."""
    try:
        from PIL import Image
        base_png = assets_dir / ICON_SIZES[512]
        if not base_png.is_file():
            return False
        with Image.open(base_png) as src:
            master = src.convert("RGBA")
            master.load()
        sizes = [(s, s) for s in ICO_EMBED_SIZES]
        master.save(ico_path, format="ICO", sizes=sizes)
        return ico_path.is_file() and ico_path.stat().st_size > 0
    except Exception:
        return False


def ensure_local_brand(assets_dir: Path) -> Dict[str, bool]:
    """Ser till att appens brandfiler finns lokalt (skapa om de saknas).

    SKRIVER ALDRIG ÖVER användarens egna/redigerade filer (§5b). Endast
    om den gamla inbyggda v1-mallen (med svart-gradient-bugg) ligger
    oförändrad på disk uppgraderas den automatiskt till skarpa v2.
    """
    assets_dir = Path(assets_dir)
    created: Dict[str, bool] = {}
    svg_path = assets_dir / APP_LOGOTYP_SVG_NAME

    upgraded_legacy = False
    if svg_path.is_file() and _is_legacy_v1_svg(svg_path):
        try:
            svg_path.write_text(
                APP_LOGOTYP_SVG_CONTENT, encoding="utf-8", newline="\n"
            )
            created[APP_LOGOTYP_SVG_NAME] = True
            upgraded_legacy = True
        except OSError:
            created[APP_LOGOTYP_SVG_NAME] = False
    else:
        created[APP_LOGOTYP_SVG_NAME] = _write_if_missing(
            svg_path, APP_LOGOTYP_SVG_CONTENT
        )

    # Redigerbart horisontellt tryckoriginal (SVG + CMYK-PDF)
    print_svg = assets_dir / APP_LOGOTYP_PRINT_SVG_NAME
    created[APP_LOGOTYP_PRINT_SVG_NAME] = _write_if_missing(
        print_svg, APP_LOGOTYP_PRINT_SVG_CONTENT
    )
    print_pdf = assets_dir / APP_LOGOTYP_PRINT_PDF_NAME
    if not print_pdf.exists() or upgraded_legacy:
        created[APP_LOGOTYP_PRINT_PDF_NAME] = write_print_vector_pdf(print_pdf)
    else:
        created[APP_LOGOTYP_PRINT_PDF_NAME] = False

    # PNG-ikoner (512..16 px) renderas ur SVG:n — bara om de saknas
    # (eller om oförändrad v1-SVG nyss uppgraderades till v2).
    if svg_path.is_file():
        for width_px, name in ICON_SIZES.items():
            png_path = assets_dir / name
            if png_path.exists() and not upgraded_legacy:
                created[name] = False
                continue
            rendered = _render_crisp_png(svg_path, png_path, width_px)
            created[name] = bool(rendered)
            if not created[name] and png_path.exists() and not upgraded_legacy:
                try:
                    png_path.unlink()
                except OSError:
                    pass

        ico_path = assets_dir / APP_LOGOTYP_ICO_NAME
        if not ico_path.exists() or upgraded_legacy:
            created[APP_LOGOTYP_ICO_NAME] = _build_ico_from_pngs(
                assets_dir, ico_path
            )
        else:
            created[APP_LOGOTYP_ICO_NAME] = False

    return created


def export_print_vector_package(
    export_dir: Path, assets_dir: Path
) -> List[Path]:
    """Exporterar redigerbara tryckvektorfiler (SVG + CMYK-PDF) till export/.

    Om användaren redigerat assets/app_logotyp.svg följer den redigerade
    versionen med! Returnerar listan av exporterade filer.
    """
    export_dir = Path(export_dir)
    assets_dir = Path(assets_dir)
    export_dir.mkdir(parents=True, exist_ok=True)
    ensure_local_brand(assets_dir)

    exported: List[Path] = []
    pairs = (
        (assets_dir / APP_LOGOTYP_SVG_NAME,
         export_dir / "parm_logotyp_symbol_vektor.svg"),
        (assets_dir / APP_LOGOTYP_PRINT_SVG_NAME,
         export_dir / "parm_logotyp_tryck_redigerbar.svg"),
        (assets_dir / APP_LOGOTYP_PRINT_PDF_NAME,
         export_dir / "parm_logotyp_tryck_cmyk.pdf"),
    )
    for src, dst in pairs:
        if src.is_file():
            shutil.copy2(src, dst)
            exported.append(dst)
    if not (export_dir / "parm_logotyp_tryck_cmyk.pdf").is_file():
        pdf_dst = export_dir / "parm_logotyp_tryck_cmyk.pdf"
        if write_print_vector_pdf(pdf_dst):
            exported.append(pdf_dst)
    return exported


__all__ = [
    "APP_LOGOTYP_SVG_NAME",
    "APP_LOGOTYP_PRINT_SVG_NAME",
    "APP_LOGOTYP_PRINT_PDF_NAME",
    "APP_LOGOTYP_ICO_NAME",
    "APP_LOGOTYP_SVG_CONTENT",
    "APP_LOGOTYP_PRINT_SVG_CONTENT",
    "ICON_SIZES",
    "ICO_EMBED_SIZES",
    "ensure_local_brand",
    "write_print_vector_pdf",
    "export_print_vector_package",
]
