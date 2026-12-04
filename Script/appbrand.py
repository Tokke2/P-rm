# Fil: Script/appbrand.py — Appens brandfiler v3 & redigerbara tryckvektorer
# © Copyright Tokke2 {get_copyright_year()} - All rights reserved
#
# RENT REPO/RELEASE (v1.10.2, §5b): git och release innehåller INGA
# logotyper eller annan lokal data. Appen skapar själv sina brandfiler
# lokalt vid start — OCH SKRIVER ALDRIG ÖVER användarredigerade filer:
#   • app_logotyp.svg         (skarp vektorsymbol v3, namngivna lager)
#   • app_logotyp_tryck.svg   (redigerbart horisontellt tryckoriginal + skärmärken)
#   • app_logotyp_tryck.pdf   (äkta CMYK-vektor-PDF för tryckeri, redigerbar)
#   • app_logotyp_512..16.png (4x-supersamplade + pixeloptimerade småikoner)
#   • app_logotyp.ico         (multi-size Windows-ikon: 16–256 px)
#
# Endast oförändrade äldre inbyggda v1/v2-mallar (med exakt känd SHA-256)
# uppgraderas automatiskt till v3 — alla egna/redigerade filer lämnas orörda.

from __future__ import annotations

import hashlib
import io
import shutil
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

# Exakta SHA-256 (LF resp. CRLF) för oförändrade tidigare inbyggda v1/v2-SVG:er.
# Egna eller användarredigerade filer har annan hash och skrivs ALDRIG över (§5b).
_LEGACY_V1_SVG_HASHES = frozenset({
    # v1 (v1.10.2–v1.16.4)
    "056ebd503671cc1f38cd040183bc643173ede078d99b7fa7bcd645708d295f40",
    "36c011a01dae54cb5af7d9e2952fd0151da77ed0f105fe7299f4e4a3ad5802bc",
    # v2 (v1.17.0–v1.18.1)
    "2aae8f6a04fd41d557947589b83561de4b8753cefa5772ff01fafa68339cfcf9",
    "b549200c3084ae3baddb1dd3d945223d1f186300e5316b34c5303c545c82ec44",
})

_LEGACY_PRINT_SVG_HASHES = frozenset({
    "25b0b4cb528d502c0815c8bc935d1672fb40a45207b34901828bcfb793638c4d",
    "64186079c59edc37866dce2ec7c5180705c03c51a6e1d46c5603c29a13c7988f",
})

# ── Skarp vektorsymbol v3 (100 % solida vektorlager, maxad kontrast & ytfyllnad) ──
# Färgspecifikation (Hex + CMYK för tryck):
#   Djupblå primär : #1E3A5F  (CMYK 85 / 60 / 20 / 45)
#   Marinblå fas   : #2C5282  (CMYK 78 / 48 / 12 / 22)
#   Mörk ryggfals  : #10233B  (CMYK 92 / 70 / 26 / 62)
#   Accentorange   : #F6A03C  (CMYK  0 / 42 / 82 /  0)
#   Varm bärnsten  : #D97706  (CMYK  6 / 58 / 95 /  2)
#   Kungsblå flik  : #2563EB  (CMYK 82 / 52 /  0 /  0)
#   Etikettvit     : #FFFFFF  (CMYK  0 /  0 /  0 /  0)
APP_LOGOTYP_SVG_CONTENT = """<?xml version="1.0" encoding="UTF-8"?>
<!--
  Pärmetikett Generator — Vektorlogotyp v3 (redigerbar för skärm & tryck)
  Uppdelad i namngivna <g id="..."> lager för direkt redigering i
  Inkscape, Adobe Illustrator, Affinity Designer och CorelDRAW.
  Tryckfärger (CMYK):
    • Djupblå primär  #1E3A5F = C85 M60 Y20 K45
    • Marinblå fas    #2C5282 = C78 M48 Y12 K22
    • Ryggfals mörk   #10233B = C92 M70 Y26 K62
    • Accentorange    #F6A03C = C0  M42 Y82 K0
    • Kungsblå flik   #2563EB = C82 M52 Y0  K0
    • Etikettvit      #FFFFFF = C0  M0  Y0  K0
-->
<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512"
     viewBox="0 0 512 512">
  <title>Pärmetikett Generator</title>
  <desc>Skarp redigerbar vektorlogotyp v3 för Pärmetikett Generator (skärm, ikon och tryck).</desc>

  <!-- Lager 1: Trappade register-/verifikatflikar på höger sida -->
  <g id="lager-verifikat-flikar">
    <rect x="404" y="84" width="60" height="96" rx="16" fill="#F6A03C"/>
    <rect x="404" y="152" width="60" height="28" rx="10" fill="#D97706"/>
    <rect x="404" y="196" width="52" height="84" rx="14" fill="#2563EB"/>
    <rect x="404" y="296" width="44" height="76" rx="12" fill="#2C5282"/>
  </g>

  <!-- Lager 2: Pärmryggens stomme, fasning, klotfals och borstad metallsko -->
  <g id="lager-parm-stomme">
    <!-- Yttre pärmrygg (fyllig gaffelpärm med distinkt silhuett) -->
    <rect x="56" y="20" width="368" height="472" rx="34" fill="#1E3A5F"/>
    <!-- Övre ljuskant / fasning -->
    <path d="M 90 28 H 390 C 406 28 416 38 416 54 V 64 H 64 V 54 C 64 38 74 28 90 28 Z"
          fill="#2C5282"/>
    <!-- Vänster klotförstärkt ryggfals + sömlinje -->
    <path d="M 90 20 H 116 V 492 H 90 C 71.2 492 56 476.8 56 458 V 54 C 56 35.2 71.2 20 90 20 Z"
          fill="#10233B"/>
    <rect x="116" y="28" width="6" height="456" fill="#2C5282"/>
    <!-- Nedre metallförstärkt pärmsko -->
    <path d="M 66 462 H 414 C 411 478 399 486 384 486 H 96 C 81 486 69 478 66 462 Z"
          fill="#CBD5E1"/>
    <rect x="84" y="462" width="312" height="8" rx="4" fill="#94A3B8"/>
  </g>

  <!-- Lager 3: Knivskarp vit etikettficka med klippmärken, rubrik & streckkod -->
  <g id="lager-etikett-ficka">
    <!-- Djup skuggram + kritvit etikettficka -->
    <rect x="150" y="64" width="246" height="292" rx="20" fill="#10233B"/>
    <rect x="150" y="58" width="246" height="292" rx="20" fill="#FFFFFF"/>
    <rect x="158" y="66" width="230" height="276" rx="14" fill="none"
          stroke="#CBD5E1" stroke-width="4"/>

    <!-- Kraftigt orange toppband i etiketten -->
    <rect x="172" y="80" width="202" height="44" rx="10" fill="#F6A03C"/>
    <rect x="190" y="96" width="112" height="12" rx="6" fill="#1E3A5F"/>
    <circle cx="350" cy="102" r="8" fill="#FFFFFF"/>

    <!-- 4 distinkta L-formade skär-/hörnmarkeringar -->
    <g id="lager-klippmarken" fill="#1E3A5F">
      <rect x="172" y="140" width="22" height="6" rx="2"/>
      <rect x="172" y="140" width="6" height="22" rx="2"/>
      <rect x="352" y="140" width="22" height="6" rx="2"/>
      <rect x="368" y="140" width="6" height="22" rx="2"/>
      <rect x="172" y="320" width="22" height="6" rx="2"/>
      <rect x="172" y="304" width="6" height="22" rx="2"/>
      <rect x="352" y="320" width="22" height="6" rx="2"/>
      <rect x="368" y="304" width="6" height="22" rx="2"/>
    </g>

    <!-- Centrerade ryggetikettrader (hög kontrast, pixel-anpassade) -->
    <g id="lager-etikett-typografi">
      <rect x="192" y="164" width="162" height="22" rx="7" fill="#1E3A5F"/>
      <rect x="210" y="198" width="126" height="16" rx="6" fill="#2C5282"/>
      <rect x="225" y="226" width="96" height="16" rx="6" fill="#F6A03C"/>
    </g>

    <!-- Skarp stiliserad Code-128 streckkod (9 kraftiga stavar som tål nedskalning) -->
    <g id="lager-streckkod" fill="#1E3A5F">
      <rect x="194" y="262" width="10" height="36" rx="2"/>
      <rect x="212" y="262" width="6"  height="36" rx="2"/>
      <rect x="226" y="262" width="14" height="36" rx="2"/>
      <rect x="248" y="262" width="8"  height="36" rx="2"/>
      <rect x="264" y="262" width="16" height="36" rx="2"/>
      <rect x="288" y="262" width="8"  height="36" rx="2"/>
      <rect x="304" y="262" width="12" height="36" rx="2"/>
      <rect x="324" y="262" width="10" height="36" rx="2"/>
      <rect x="342" y="262" width="10" height="36" rx="2"/>
    </g>
  </g>

  <!-- Lager 4: Metallskodd greppöppning (pärmhål) med hög kontrast -->
  <g id="lager-grepp-ring">
    <circle cx="266" cy="410" r="42" fill="#10233B"/>
    <circle cx="266" cy="408" r="38" fill="#E2E8F0"/>
    <circle cx="266" cy="408" r="31" fill="#FFFFFF"/>
    <circle cx="266" cy="408" r="22" fill="#0F1E33"/>
  </g>
</svg>
"""

# ── Pixel-snappad småikonsvariant (16 / 24 / 32 px) för knivskarp fönster-/trayikon ──
APP_LOGOTYP_SMALL_SVG_CONTENT = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32">
  <rect x="25" y="5" width="5" height="8" rx="1.8" fill="#F6A03C"/>
  <rect x="25" y="15" width="4" height="7" rx="1.5" fill="#2563EB"/>
  <rect x="3" y="1" width="24" height="30" rx="4" fill="#1E3A5F"/>
  <path d="M 7 1 H 8 V 31 H 7 C 4.8 31 3 29.2 3 27 V 5 C 3 2.8 4.8 1 7 1 Z" fill="#10233B"/>
  <rect x="8" y="4" width="16" height="17" rx="2.2" fill="#FFFFFF"/>
  <rect x="10" y="6" width="12" height="4" rx="1" fill="#F6A03C"/>
  <rect x="10" y="12" width="12" height="2.5" rx="1" fill="#1E3A5F"/>
  <rect x="11" y="16" width="10" height="2.5" rx="1" fill="#2C5282"/>
  <circle cx="16" cy="25.5" r="3.4" fill="#FFFFFF"/>
  <circle cx="16" cy="25.5" r="1.8" fill="#10233B"/>
</svg>
"""

# ── Horisontellt tryckoriginal v3 (SVG, 120×45 mm) med redigerbara lager ──
APP_LOGOTYP_PRINT_SVG_CONTENT = """<?xml version="1.0" encoding="UTF-8"?>
<!--
  Pärmetikett Generator — Redigerbart Tryckoriginal v3 (SVG, 120 × 45 mm)
  Öppna i Inkscape, Adobe Illustrator, Affinity Designer eller CorelDRAW:
    • id="lager-skarmarken" : skärmärken i hörnen (kan döljas före export)
    • id="lager-symbol"     : vektorsymbol v3 i solida tryckytor
    • id="lager-ordmarke"   : redigerbar rubrik & underrubrik
  CMYK-referens:
    • Djupblå   #1E3A5F  →  C 85 %  M 60 %  Y 20 %  K 45 %
    • Orange    #F6A03C  →  C  0 %  M 42 %  Y 82 %  K  0 %
    • Kungsblå  #2563EB  →  C 82 %  M 52 %  Y  0 %  K  0 %
    • Mörkblå   #10233B  →  C 92 %  M 70 %  Y 26 %  K 62 %
-->
<svg xmlns="http://www.w3.org/2000/svg" width="120mm" height="45mm"
     viewBox="0 0 1200 450">
  <title>Pärmetikett Generator — Tryckoriginal v3 (Vektor)</title>
  <desc>Redigerbar vektorlogotyp med skärmärken och ordmärke för tryck.</desc>

  <!-- Lager 1: Skärmärken (trim/crop marks, kan släckas i vektorprogram) -->
  <g id="lager-skarmarken" stroke="#64748B" stroke-width="2" fill="none">
    <path d="M 24 60 V 24 H 60"/>
    <path d="M 1140 24 H 1176 V 60"/>
    <path d="M 24 390 V 426 H 60"/>
    <path d="M 1140 426 H 1176 V 390"/>
  </g>

  <!-- Lager 2: Vektorsymbol v3 (skalad ur 512-originalet) -->
  <g id="lager-symbol" transform="translate(48, 20) scale(0.80)">
    <g id="tryck-flikar">
      <rect x="404" y="84" width="60" height="96" rx="16" fill="#F6A03C"/>
      <rect x="404" y="152" width="60" height="28" rx="10" fill="#D97706"/>
      <rect x="404" y="196" width="52" height="84" rx="14" fill="#2563EB"/>
      <rect x="404" y="296" width="44" height="76" rx="12" fill="#2C5282"/>
    </g>
    <g id="tryck-parm-stomme">
      <rect x="56" y="20" width="368" height="472" rx="34" fill="#1E3A5F"/>
      <path d="M 90 28 H 390 C 406 28 416 38 416 54 V 64 H 64 V 54 C 64 38 74 28 90 28 Z"
            fill="#2C5282"/>
      <path d="M 90 20 H 116 V 492 H 90 C 71.2 492 56 476.8 56 458 V 54 C 56 35.2 71.2 20 90 20 Z"
            fill="#10233B"/>
      <rect x="116" y="28" width="6" height="456" fill="#2C5282"/>
      <path d="M 66 462 H 414 C 411 478 399 486 384 486 H 96 C 81 486 69 478 66 462 Z"
            fill="#CBD5E1"/>
    </g>
    <g id="tryck-etikett-ficka">
      <rect x="136" y="64" width="260" height="292" rx="20" fill="#10233B"/>
      <rect x="136" y="58" width="260" height="292" rx="20" fill="#FFFFFF"/>
      <rect x="144" y="66" width="244" height="276" rx="14" fill="none"
            stroke="#CBD5E1" stroke-width="4"/>
      <rect x="160" y="80" width="212" height="44" rx="10" fill="#F6A03C"/>
      <rect x="180" y="96" width="116" height="12" rx="6" fill="#1E3A5F"/>
      <circle cx="346" cy="102" r="8" fill="#FFFFFF"/>
      <rect x="182" y="164" width="168" height="22" rx="7" fill="#1E3A5F"/>
      <rect x="202" y="198" width="128" height="16" rx="6" fill="#2C5282"/>
      <rect x="218" y="226" width="96" height="16" rx="6" fill="#F6A03C"/>
      <g fill="#1E3A5F">
        <rect x="186" y="262" width="10" height="36" rx="2"/>
        <rect x="204" y="262" width="6"  height="36" rx="2"/>
        <rect x="218" y="262" width="14" height="36" rx="2"/>
        <rect x="240" y="262" width="8"  height="36" rx="2"/>
        <rect x="256" y="262" width="16" height="36" rx="2"/>
        <rect x="280" y="262" width="8"  height="36" rx="2"/>
        <rect x="296" y="262" width="12" height="36" rx="2"/>
        <rect x="316" y="262" width="10" height="36" rx="2"/>
        <rect x="334" y="262" width="12" height="36" rx="2"/>
      </g>
    </g>
    <g id="tryck-grepp-ring">
      <circle cx="266" cy="410" r="42" fill="#10233B"/>
      <circle cx="266" cy="408" r="38" fill="#E2E8F0"/>
      <circle cx="266" cy="408" r="31" fill="#FFFFFF"/>
      <circle cx="266" cy="408" r="22" fill="#0F1E33"/>
    </g>
  </g>

  <!-- Lager 3: Redigerbart ordmärke + accentlinje -->
  <g id="lager-ordmarke">
    <text x="462" y="196" font-family="Arial, Helvetica, DejaVu Sans, sans-serif"
          font-size="84" font-weight="700" letter-spacing="1.5"
          fill="#1E3A5F">PÄRMETIKETT</text>
    <text x="464" y="270" font-family="Arial, Helvetica, DejaVu Sans, sans-serif"
          font-size="52" font-weight="700" letter-spacing="6"
          fill="#2C5282">GENERATOR</text>
    <rect x="464" y="294" width="184" height="10" rx="5" fill="#F6A03C"/>
    <text x="464" y="344" font-family="Arial, Helvetica, DejaVu Sans, sans-serif"
          font-size="24" font-weight="600" letter-spacing="2"
          fill="#64748B">RYGGETIKETTER · VERIFIKAT · ARKIVINDEX</text>
  </g>
</svg>
"""


def _matches_hash_set(path: Path, known_hashes: frozenset) -> bool:
    try:
        raw = path.read_bytes()
    except OSError:
        return False
    digest = hashlib.sha256(raw).hexdigest()
    if digest in known_hashes:
        return True
    normalized = hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
    return normalized in known_hashes


def _is_legacy_v1_svg(path: Path) -> bool:
    """True ENDAST om *path* är en oförändrad tidigare inbyggd v1/v2-logotyp."""
    return _matches_hash_set(path, _LEGACY_V1_SVG_HASHES)


def _is_current_builtin_svg(path: Path) -> bool:
    """True om *path* på disk är identisk med den inbyggda v3-SVG:n."""
    try:
        raw = path.read_bytes().replace(b"\r\n", b"\n")
    except OSError:
        return False
    return raw == APP_LOGOTYP_SVG_CONTENT.encode("utf-8")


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
    """Skapar äkta CMYK-vektor-PDF av logotypen v3 (100 % vektorbanor + text).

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
        c.setTitle("Pärmetikett Generator — CMYK Vektorlogotyp v3 för tryck")
        c.setAuthor("Pärmetikett Generator")
        c.setSubject("Redigerbar CMYK-vektorlogotyp (symbol + ordmärke + skärmärken)")

        cmyk_navy = CMYKColor(0.85, 0.60, 0.20, 0.45)      # #1E3A5F
        cmyk_marine = CMYKColor(0.78, 0.48, 0.12, 0.22)    # #2C5282
        cmyk_royal = CMYKColor(0.82, 0.52, 0.00, 0.00)     # #2563EB
        cmyk_dark = CMYKColor(0.92, 0.70, 0.26, 0.62)      # #10233B
        cmyk_orange = CMYKColor(0.00, 0.42, 0.82, 0.00)    # #F6A03C
        cmyk_amber = CMYKColor(0.06, 0.58, 0.95, 0.02)     # #D97706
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

        # 2. Vektorsymbol v3 i äkta CMYK-kurvor (vänster sida)
        c.saveState()
        sym_x, sym_y = 10 * mm, 7.5 * mm
        scale = (45 * mm) / 512.0
        c.translate(sym_x, sym_y)
        c.scale(scale, scale)

        def _ry(svg_y: float, svg_h: float = 0.0) -> float:
            return 512.0 - svg_y - svg_h

        # Registerflikar (3 trappade nivåer)
        c.setFillColor(cmyk_orange)
        c.roundRect(404, _ry(84, 96), 60, 96, 16, stroke=0, fill=1)
        c.setFillColor(cmyk_amber)
        c.roundRect(404, _ry(152, 28), 60, 28, 10, stroke=0, fill=1)
        c.setFillColor(cmyk_royal)
        c.roundRect(404, _ry(196, 84), 52, 84, 14, stroke=0, fill=1)
        c.setFillColor(cmyk_marine)
        c.roundRect(404, _ry(296, 76), 44, 76, 12, stroke=0, fill=1)

        # Pärmrygg + klotfals + metallsko
        c.setFillColor(cmyk_navy)
        c.roundRect(56, _ry(20, 472), 368, 472, 34, stroke=0, fill=1)
        c.setFillColor(cmyk_dark)
        c.roundRect(56, _ry(20, 472), 62, 472, 24, stroke=0, fill=1)
        c.setFillColor(cmyk_marine)
        c.rect(116, _ry(28, 456), 6, 456, stroke=0, fill=1)
        c.setFillColor(cmyk_silver)
        c.roundRect(68, _ry(462, 24), 344, 24, 10, stroke=0, fill=1)

        # Etikettficka (vit + ram + orange toppband + klippmärken + streckkod)
        c.setFillColor(cmyk_white)
        c.setStrokeColor(cmyk_silver)
        c.setLineWidth(4.0)
        c.roundRect(136, _ry(58, 292), 260, 292, 20, stroke=1, fill=1)

        c.setFillColor(cmyk_orange)
        c.roundRect(160, _ry(80, 44), 212, 44, 10, stroke=0, fill=1)
        c.setFillColor(cmyk_navy)
        c.roundRect(180, _ry(96, 12), 116, 12, 6, stroke=0, fill=1)
        c.setFillColor(cmyk_white)
        c.circle(346, 512.0 - 102.0, 8, stroke=0, fill=1)

        # Klippmärken i vektor
        c.setFillColor(cmyk_navy)
        for rx, ry_top, rw, rh in (
            (160, 140, 22, 6), (160, 140, 6, 22),
            (350, 140, 22, 6), (366, 140, 6, 22),
            (160, 320, 22, 6), (160, 304, 6, 22),
            (350, 320, 22, 6), (366, 304, 6, 22),
        ):
            c.roundRect(rx, _ry(ry_top, rh), rw, rh, 2, stroke=0, fill=1)

        # Etikettrader i vektor
        c.roundRect(182, _ry(164, 22), 168, 22, 7, stroke=0, fill=1)
        c.setFillColor(cmyk_marine)
        c.roundRect(202, _ry(198, 16), 128, 16, 6, stroke=0, fill=1)
        c.setFillColor(cmyk_orange)
        c.roundRect(218, _ry(226, 16), 96, 16, 6, stroke=0, fill=1)

        # Streckkodsstavar i vektor
        c.setFillColor(cmyk_navy)
        for bx, bw in (
            (186, 10), (204, 6), (218, 14), (240, 8),
            (256, 16), (280, 8), (296, 12), (316, 10), (334, 12),
        ):
            c.roundRect(bx, _ry(262, 36), bw, 36, 2, stroke=0, fill=1)

        # Metallskott grepphål
        c.setFillColor(cmyk_dark)
        c.circle(266, 512.0 - 410.0, 42, stroke=0, fill=1)
        c.setFillColor(cmyk_silver)
        c.circle(266, 512.0 - 408.0, 38, stroke=0, fill=1)
        c.setFillColor(cmyk_white)
        c.circle(266, 512.0 - 408.0, 31, stroke=0, fill=1)
        c.setFillColor(cmyk_hole)
        c.circle(266, 512.0 - 408.0, 22, stroke=0, fill=1)
        c.restoreState()

        # 3. Redigerbar vektortypografi + CMYK-färgspecifikation
        tx = 57 * mm
        c.setFillColor(cmyk_navy)
        c.setFont("Helvetica-Bold", 21)
        c.drawString(tx, 36 * mm, "PÄRMETIKETT")
        c.setFillColor(cmyk_marine)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(tx, 29.5 * mm, "GENERATOR")

        c.setFillColor(cmyk_orange)
        c.roundRect(tx, 26.2 * mm, 26 * mm, 1.4 * mm, 0.7 * mm, stroke=0, fill=1)

        c.setFillColor(cmyk_slate)
        c.setFont("Helvetica-Bold", 6.8)
        c.drawString(tx, 22.2 * mm, "RYGGETIKETTER · VERIFIKAT · ARKIVINDEX")

        # CMYK-referensrutor nederst för tryckeri
        sw_y = 11.5 * mm
        for idx, (col, label) in enumerate((
            (cmyk_navy, "C85 M60 Y20 K45"),
            (cmyk_orange, "C0 M42 Y82 K0"),
            (cmyk_royal, "C82 M52 Y0 K0"),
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
    """Renderar kvadratisk ikon-PNG i minnet (4× supersampling + småikons-SVG)."""
    import tempfile
    oversampled = max(size_px * 4, 256)
    use_small_svg = size_px <= 32 and _is_current_builtin_svg(svg_path)

    raw_png: bytes = b""
    mod = getattr(_LogoModule, "_pymupdf_module", lambda: None)()
    if callable(mod):
        mod = None  # mockad modul utan riktig PyMuPDF

    if mod is not None and hasattr(mod, "open") and hasattr(mod, "Matrix"):
        try:
            if use_small_svg:
                doc = mod.open(
                    stream=APP_LOGOTYP_SMALL_SVG_CONTENT.encode("utf-8"),
                    filetype="svg",
                )
            else:
                doc = mod.open(str(svg_path))
            page = doc.load_page(0)
            scale = oversampled / max(page.rect.width or 512.0, 1.0)
            pix = page.get_pixmap(
                matrix=mod.Matrix(scale, scale), alpha=True, annots=False
            )
            raw_png = pix.tobytes("png")
            doc.close()
        except Exception:
            raw_png = b""

    if not raw_png:
        tmp_handle = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
        tmp_handle.close()
        tmp_path = Path(tmp_handle.name)
        try:
            rendered = _LogoModule._render_with_pymupdf(
                svg_path, str(tmp_path), oversampled
            )
            if rendered and tmp_path.is_file() and tmp_path.stat().st_size > 0:
                raw_png = tmp_path.read_bytes()
        except Exception:
            raw_png = b""
        finally:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass

    if not raw_png:
        return False

    try:
        from PIL import Image, ImageFilter
        with Image.open(io.BytesIO(raw_png)) as src:
            rgba = src.convert("RGBA")
            rgba.load()
        if rgba.size != (size_px, size_px):
            try:
                resample = Image.Resampling.LANCZOS
            except AttributeError:
                resample = Image.LANCZOS
            rgba = rgba.resize((size_px, size_px), resample)
            if size_px <= 128:
                rgba = rgba.filter(
                    ImageFilter.UnsharpMask(radius=0.65, percent=70, threshold=3)
                )
        png_path.parent.mkdir(parents=True, exist_ok=True)
        rgba.save(png_path, format="PNG", optimize=True)
        return png_path.is_file() and png_path.stat().st_size > 0
    except Exception:
        return False


def _build_ico_from_pngs(assets_dir: Path, ico_path: Path) -> bool:
    """Bygger äkta multi-size Windows .ico där varje storlek använder sin skarpa PNG."""
    try:
        from PIL import Image
        base_png = assets_dir / ICON_SIZES[256]
        if not base_png.is_file():
            base_png = assets_dir / ICON_SIZES[512]
        if not base_png.is_file():
            return False
        with Image.open(base_png) as src:
            master = src.convert("RGBA")
            master.load()
        append_imgs = []
        for s in ICO_EMBED_SIZES:
            p = assets_dir / ICON_SIZES.get(s, "")
            if p.is_file() and p != base_png:
                with Image.open(p) as sub:
                    im_s = sub.convert("RGBA")
                    im_s.load()
                    append_imgs.append(im_s)
        sizes = [(s, s) for s in ICO_EMBED_SIZES]
        master.save(
            ico_path, format="ICO", sizes=sizes, append_images=append_imgs
        )
        return ico_path.is_file() and ico_path.stat().st_size > 0
    except Exception:
        return False


def ensure_local_brand(assets_dir: Path) -> Dict[str, bool]:
    """Ser till att appens brandfiler v3 finns lokalt (skapa om de saknas).

    SKRIVER ALDRIG ÖVER användarens egna/redigerade filer (§5b). Endast
    om en oförändrad tidigare inbyggd v1/v2-mall ligger kvar på disk
    uppgraderas den automatiskt till skarpa v3.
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
    if print_svg.is_file() and _matches_hash_set(print_svg, _LEGACY_PRINT_SVG_HASHES):
        try:
            print_svg.write_text(
                APP_LOGOTYP_PRINT_SVG_CONTENT, encoding="utf-8", newline="\n"
            )
            created[APP_LOGOTYP_PRINT_SVG_NAME] = True
            upgraded_legacy = True
        except OSError:
            created[APP_LOGOTYP_PRINT_SVG_NAME] = False
    else:
        created[APP_LOGOTYP_PRINT_SVG_NAME] = _write_if_missing(
            print_svg, APP_LOGOTYP_PRINT_SVG_CONTENT
        )

    print_pdf = assets_dir / APP_LOGOTYP_PRINT_PDF_NAME
    if not print_pdf.exists() or upgraded_legacy:
        created[APP_LOGOTYP_PRINT_PDF_NAME] = write_print_vector_pdf(print_pdf)
    else:
        created[APP_LOGOTYP_PRINT_PDF_NAME] = False

    # PNG-ikoner (512..16 px) renderas ur SVG:n — bara om de saknas
    # (eller om oförändrad v1/v2-SVG nyss uppgraderades till v3).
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
    "APP_LOGOTYP_SMALL_SVG_CONTENT",
    "APP_LOGOTYP_PRINT_SVG_CONTENT",
    "ICON_SIZES",
    "ICO_EMBED_SIZES",
    "ensure_local_brand",
    "write_print_vector_pdf",
    "export_print_vector_package",
]
