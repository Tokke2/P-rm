# Fil: Script/logotyp.py — Logotyphantering (PDF / SVG / EPS / AI / raster)
# Plats: Script/logotyp.py
# © Copyright Rickard Längkvist {get_copyright_year()} - All rights reserved
#
# Denna modul är "single source of truth" för inläsning av logotyper.
# label.py och folder.py delegerar hit, så konverteringslogiken finns bara
# på ett ställe.
#
# Konverteringar använder, i prioritetsordning:
#   PDF  : PyMuPDF → Ghostscript → Inkscape → pdftoppm (poppler)
#   SVG  : PyMuPDF → cairosvg → Inkscape  (PyMuPDF ingår — inga krav)
#   EPS  : Ghostscript → Inkscape
#   AI   : samma som EPS
#   Övrigt: Pillow (PNG, JPG, BMP, GIF, TIFF, WEBP …)
#
# Inga tkinter-fönster öppnas här: GUI:t visar istället ett meddelande om
# load_and_resize_logo() returnerar None.

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image

# === KONSTANTER ===
LOGO_MAX_WIDTH_MM = 50          # mm
DPI = 300
PRINT_DPI = 600                 # v1.17.0: 600 dpi för knivskarpt tryck
MM_TO_PIXELS = DPI / 25.4
SVG_EXPORT_DPI_FACTOR = 3.0     # 3x överupplösning → skarpare
                                # nersampling/utskrift (v1.15.0 §11)
LOGO_MIN_TOP_MARGIN_PX = 5

RASTER_FORMATS = {
    ".png", ".jpg", ".jpeg", ".bmp", ".gif", ".tiff", ".tif", ".webp",
}
VECTOR_FORMATS = {".pdf", ".svg", ".eps", ".ai"}
ALL_FORMATS = RASTER_FORMATS | VECTOR_FORMATS

PDF_FORMATS = {".pdf"}
SVG_FORMATS = {".svg"}
EPS_FORMATS = {".eps", ".ai"}

DEFAULT_LOGO_FOLDER = Path(__file__).parent.parent / "Logotyp"
DEFAULT_EXPORT_FOLDER = Path(__file__).parent.parent / "export"


# ──────────────────────────────────────────────────────────
# COPYRIGHT / EXPORTMAPP
# ──────────────────────────────────────────────────────────

def get_copyright_year() -> int:
    """Returnerar aktuellt år för dynamisk copyright-text."""
    return datetime.now().year


def get_copyright_notice() -> str:
    """Returnerar komplett copyright-text med dynamiskt år."""
    return (
        f"© Copyright Rickard Längkvist {get_copyright_year()} "
        f"- All rights reserved"
    )


def get_export_folder() -> Path:
    """Returnerar (och skapar vid behov) export-mappen i approten."""
    folder = DEFAULT_EXPORT_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def get_export_path(filename: str) -> Path:
    """Returnerar <approt>/export/<filename>."""
    return get_export_folder() / filename


# ──────────────────────────────────────────────────────────
# HITTA EXTERNA VERKTYG / VALFRIA BIBLIOTEK
# ──────────────────────────────────────────────────────────

def _first_existing(candidates: List[Optional[str]]) -> Optional[str]:
    return next((p for p in candidates if p and os.path.isfile(p)), None)


# Användar-kopplad Inkscape-väg (v1.16.2 — "Koppla Inkscape"-knappen).
# Tom sträng = ingen koppling; auto-detektering + PyMuPDF används då.
_preferred_inkscape = ""


def set_preferred_inkscape(path: str) -> None:
    """Sätter användarens Inkscape-väg ("" = koppla bort)."""
    global _preferred_inkscape
    _preferred_inkscape = str(path or "")


def get_preferred_inkscape() -> str:
    """Aktuell kopplad Inkscape-väg ("" = ej kopplad)."""
    return _preferred_inkscape


def validate_inkscape(path: str) -> Optional[str]:
    """Testar att *path* är en fungerande Inkscape (kör --version).

    Returnerar versionssträngen vid OK, None annars (fil saknas,
    timeout, ogiltigt program). Används av koppla-bort/ koppla-knappen.
    """
    try:
        result = subprocess.run(
            [str(path), "--version"],
            capture_output=True, text=True, timeout=10,
        )
        output = (result.stdout or "") + (result.stderr or "")
        if result.returncode == 0 and "Inkscape" in output:
            version_line = next(
                (line.strip() for line in output.splitlines()
                 if "Inkscape" in line),
                output.strip().splitlines()[0] if output.strip() else "",
            )
            return version_line
        return None
    except Exception:
        return None


def find_inkscape() -> Optional[str]:
    """Letar efter Inkscape: användarens kopplade väg FÖRST, sedan
    PATH + vanliga installationsplatser."""
    if _preferred_inkscape and os.path.isfile(_preferred_inkscape):
        return _preferred_inkscape
    return _first_existing([
        shutil.which("inkscape"),
        r"C:\Program Files\Inkscape\bin\inkscape.exe",
        r"C:\Program Files\Inkscape\inkscape.exe",
        r"C:\Program Files (x86)\Inkscape\bin\inkscape.exe",
        "/usr/bin/inkscape",
        "/usr/local/bin/inkscape",
        "/snap/bin/inkscape",
        "/opt/homebrew/bin/inkscape",
        "/Applications/Inkscape.app/Contents/MacOS/inkscape",
    ])


def find_ghostscript() -> Optional[str]:
    """Letar efter Ghostscript (gs / gswin64c / gswin32c)."""
    candidates = [
        shutil.which("gs"),
        shutil.which("gswin64c"),
        shutil.which("gswin32c"),
    ]
    for base in (r"C:\Program Files\gs", r"C:\Program Files (x86)\gs"):
        if os.path.isdir(base):
            try:
                for folder in os.listdir(base):
                    for exe in ("gswin64c.exe", "gswin32c.exe", "gs.exe"):
                        candidates.append(
                            os.path.join(base, folder, "bin", exe)
                        )
            except OSError:
                pass
    candidates += ["/usr/bin/gs", "/usr/local/bin/gs", "/opt/homebrew/bin/gs"]
    return _first_existing(candidates)


def find_pdftoppm() -> Optional[str]:
    """Letar efter pdftoppm från poppler (extra fallback för PDF)."""
    return _first_existing([
        shutil.which("pdftoppm"),
        shutil.which("pdftoppm.exe"),
        "/usr/bin/pdftoppm",
        "/opt/homebrew/bin/pdftoppm",
    ])


def _pymupdf_module() -> Any:
    """Returnerar PyMuPDF om det är installerat, annars None."""
    try:
        import pymupdf as mod  # PyMuPDF >= 1.24
        return mod
    except ImportError:
        pass
    try:
        import fitz as mod  # äldre namn
        return mod
    except ImportError:
        return None


def _cairosvg_module() -> Any:
    """Returnerar cairosvg om det går att importera, annars None."""
    try:
        import cairosvg
        return cairosvg
    except Exception:  # cairosvg behöver libcairo som kan saknas
        return None


def check_tools() -> dict:
    """Returnerar en översikt över tillgängliga konverteringsverktyg."""
    return {
        "inkscape": bool(find_inkscape()),
        "ghostscript": bool(find_ghostscript()),
        "pdftoppm": bool(find_pdftoppm()),
        "pymupdf": bool(_pymupdf_module()),
        "cairosvg": bool(_cairosvg_module()),
    }


# ──────────────────────────────────────────────────────────
# HJÄLPFUNKTIONER FÖR KONVERTERING
# ──────────────────────────────────────────────────────────

def _new_temp_png() -> str:
    handle = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
    handle.close()
    return handle.name


def _remove(path: Optional[str]) -> None:
    if path and os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass


def _run(command: List[str], timeout: int = 120) -> bool:
    """Kör ett externt kommando och returnerar True vid noll exitkod.

    §9: på Windows med CREATE_NO_WINDOW så att konverteringsverktyg
    (skanning av logotyper m.m.) ALDRIG blinkar ett terminalfönster.
    """
    try:
        popen_kwargs: Dict[str, Any] = {}
        if sys.platform.startswith("win"):
            popen_kwargs["creationflags"] = getattr(
                subprocess, "CREATE_NO_WINDOW", 0x08000000
            )
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=timeout,
            **popen_kwargs,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "").strip()[:400]
            print(f"[Konvertering] Kommando misslyckades: {detail}")
        return result.returncode == 0
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"[Konvertering] Kunde inte köra {command[0]}: {exc}")
        return False


def _trim_whitespace(img: Image.Image) -> Image.Image:
    """Tar bort tomma marginaler runt en konverterad vektorlogotyp.

    Transparens används när den finns, annars vit bakgrund. En liten
    marginal (2 px) lämnas kvar så att tunna linjer inte klipps bort.
    """
    if img.width < 4 or img.height < 4:
        return img

    rgba = img.convert("RGBA")
    alpha = rgba.getchannel("A")
    if alpha.getextrema()[0] < 250:
        # Genomskinlig (eller delvis genomskinlig) bakgrund.
        mask = alpha.point(lambda value: 255 if value > 8 else 0)
    else:
        # Opaque vit bakgrund: allt som inte är nära vitt är innehåll.
        mask = rgba.convert("L").point(lambda value: 255 if value < 250 else 0)

    bbox = mask.getbbox()
    if not bbox:
        return img

    pad = 2
    left = max(0, bbox[0] - pad)
    top = max(0, bbox[1] - pad)
    right = min(img.width, bbox[2] + pad)
    bottom = min(img.height, bbox[3] + pad)

    # Kräpp inte bort en stor del av motivet pga. enstaka pixlar.
    if right - left < img.width * 0.2 or bottom - top < img.height * 0.05:
        return img
    return img.crop((left, top, right, bottom))


def _resize_to_width(img: Image.Image, target_px: int) -> Image.Image:
    """Skalar bilden exakt till target_px bredd, bibehåller proportioner."""
    if target_px <= 0 or img.width == target_px:
        return img
    ratio = target_px / float(img.width)
    size = (max(1, int(round(img.width * ratio))),
            max(1, int(round(img.height * ratio))))
    try:
        resample = Image.Resampling.LANCZOS
    except AttributeError:  # Pillow < 9.1
        resample = Image.LANCZOS
    return img.resize(size, resample)


def _load_converted_png(path: str, target_px: int) -> Optional[Image.Image]:
    """Öppnar en konverterad PNG, beskär tomma marginaler och skalar."""
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return None
    try:
        with Image.open(path) as source:
            img = source.convert("RGBA")
            img.load()
        img = _trim_whitespace(img)
        img = _resize_to_width(img, target_px)
        return img
    except Exception as exc:
        print(f"[Logo] Kunde inte läsa konverterad bild: {exc}")
        return None


def _prepare_svg_bytes_for_mupdf(svg_bytes: bytes) -> Tuple[bytes, bool]:
    """Ersätter url(#gradId) med gradientens stop-color i minnet (v1.17.0).

    MuPDF saknar stöd för SVG <linearGradient>/<radialGradient> och ritar
    annars fill="url(#...)" som kolsvart (#000000). Filen på disk rörs
    ALDRIG — endast minnesströmmen till MuPDF får representativ stop-färg.
    Returnerar (bytes, ändrades).
    """
    if b"url(#" not in svg_bytes.lower():
        return svg_bytes, False
    try:
        root = ET.fromstring(svg_bytes)
        grad_colors: Dict[str, str] = {}
        grad_hrefs: Dict[str, str] = {}
        for elem in root.iter():
            local = elem.tag.split("}")[-1]
            if local not in ("linearGradient", "radialGradient"):
                continue
            gid = elem.attrib.get("id", "").strip()
            if not gid:
                continue
            for attr_k, attr_v in elem.attrib.items():
                if attr_k.endswith("href") and attr_v.startswith("#"):
                    grad_hrefs[gid] = attr_v[1:].strip()
            stops: List[str] = []
            for child in elem:
                if child.tag.split("}")[-1] != "stop":
                    continue
                sc = child.attrib.get("stop-color", "").strip()
                if not sc and "style" in child.attrib:
                    m = re.search(
                        r"stop-color\s*:\s*([^;]+)", child.attrib["style"]
                    )
                    if m:
                        sc = m.group(1).strip()
                if sc and sc.lower() != "none":
                    stops.append(sc)
            if stops:
                grad_colors[gid] = stops[len(stops) // 2]

        for gid, ref in list(grad_hrefs.items()):
            if gid not in grad_colors and ref in grad_colors:
                grad_colors[gid] = grad_colors[ref]

        if not grad_colors:
            return svg_bytes, False

        text = svg_bytes.decode("utf-8", errors="replace")

        def _repl(match: re.Match[str]) -> str:
            ref_id = match.group(1).strip()
            return grad_colors.get(ref_id, match.group(0))

        patched = re.sub(r"url\(\s*#([^)\s'\"]+)\s*\)", _repl, text)
        if patched == text:
            return svg_bytes, False
        return patched.encode("utf-8"), True
    except Exception:
        return svg_bytes, False


def _render_with_pymupdf(
    source: Path,
    output_path: str,
    width_px: int,
    *,
    svg: bool = False,
) -> bool:
    """Renderar första sidan i en PDF (eller en SVG) med PyMuPDF."""
    mod = _pymupdf_module()
    if mod is None:
        return False
    tmp_svg: Optional[str] = None
    try:
        if svg:
            raw_bytes = source.read_bytes()
            patched_bytes, was_patched = _prepare_svg_bytes_for_mupdf(raw_bytes)
            open_target = str(source)
            if was_patched:
                handle = tempfile.NamedTemporaryFile(
                    delete=False, suffix=".svg"
                )
                handle.write(patched_bytes)
                handle.close()
                tmp_svg = handle.name
                open_target = tmp_svg
            try:
                # Öppna via filsökväg — stream-öppning kan ge fel
                # sidhöjd (aspektförvrängning) i vissa MuPDF-versioner.
                doc = mod.open(open_target)
            except Exception:
                doc = mod.open(stream=patched_bytes, filetype="svg")
            pdf_bytes = doc.convert_to_pdf()
            doc.close()
            doc = mod.open(stream=pdf_bytes, filetype="pdf")
        else:
            doc = mod.open(str(source))

        if doc.page_count < 1:
            doc.close()
            return False
        page = doc.load_page(0)
        page_width = page.rect.width or 1.0
        scale = min(max(width_px / page_width, 0.05), 30.0)
        pixmap = page.get_pixmap(
            matrix=mod.Matrix(scale, scale), alpha=True, annots=False
        )
        pixmap.save(output_path)
        doc.close()
        return os.path.getsize(output_path) > 0
    except Exception as exc:
        print(f"[PyMuPDF] Konvertering misslyckades: {exc}")
        return False
    finally:
        _remove(tmp_svg)


def _inkscape_export(
    source: str,
    output_path: str,
    width_px: int,
    *,
    area_drawing: bool = False,
) -> bool:
    """Exporterar PNG med Inkscape (både 0.x och 1.x stöds)."""
    inkscape = find_inkscape()
    if not inkscape:
        return False
    try:
        version = subprocess.run(
            [inkscape, "--version"], capture_output=True, text=True, timeout=10
        )
        legacy = "0." in (version.stdout or "")
    except Exception:
        legacy = False

    if legacy:
        command = [
            inkscape, "--export-png", output_path,
            "--export-width", str(width_px),
            "--export-background-opacity", "0", source,
        ]
    else:
        command = [
            inkscape, source,
            f"--export-filename={output_path}",
            f"--export-width={width_px}",
            "--export-background-opacity=0",
        ]
        if area_drawing:
            command.append("--export-area-drawing")

    return _run(command) and os.path.exists(output_path) and os.path.getsize(output_path) > 0


# ──────────────────────────────────────────────────────────
# KONVERTERINGAR → PNG (temporära filer)
# ──────────────────────────────────────────────────────────

def convert_pdf_to_png(pdf_path: str, width_px: int) -> Optional[str]:
    """Konverterar första PDF-sidan till en temporär PNG-fil.

    Flera fallbackar: PyMuPDF, Ghostscript, Inkscape och pdftoppm.
    Returnerar sökvägen till PNG-filen eller None.
    """
    source = Path(pdf_path)
    if not source.is_file():
        return None

    # 1) PyMuPDF — snabbast och kräver inga externa program.
    out = _new_temp_png()
    if _render_with_pymupdf(source, out, width_px):
        print(f"[PDF] ✓ Konverterad med PyMuPDF ({width_px} px)")
        return out
    _remove(out)

    # 2) Ghostscript — renderar med transparent bakgrund.
    gs = find_ghostscript()
    if gs:
        out = _new_temp_png()
        command = [
            gs, "-dSAFER", "-dBATCH", "-dNOPAUSE", "-dQUIET",
            "-dFirstPage=1", "-dLastPage=1", "-dUseCropBox",
            "-dTextAlphaBits=4", "-dGraphicsAlphaBits=4",
            "-sDEVICE=pngalpha", "-r300",
            f"-sOutputFile={out}", str(source),
        ]
        if _run(command) and os.path.exists(out) and os.path.getsize(out) > 0:
            print("[PDF] ✓ Konverterad med Ghostscript")
            return out
        _remove(out)

    # 3) Inkscape.
    out = _new_temp_png()
    if _inkscape_export(str(source), out, width_px, area_drawing=True):
        print("[PDF] ✓ Konverterad med Inkscape")
        return out
    _remove(out)

    # 4) pdftoppm (poppler). Skriver till <prefix>.png, ej till prefixet.
    pdftoppm = find_pdftoppm()
    if pdftoppm:
        prefix = _new_temp_png()[:-4]
        output_path = prefix + ".png"
        command = [
            pdftoppm, "-png", "-r", "300", "-f", "1", "-l", "1",
            "-singlefile", str(source), prefix,
        ]
        if _run(command) and os.path.exists(output_path):
            print("[PDF] ✓ Konverterad med pdftoppm")
            return output_path
        _remove(output_path)

    print(
        "[PDF] ✗ Kunde inte läsa PDF-logotypen. Installera PyMuPDF "
        "(pip install pymupdf), Ghostscript, Inkscape eller poppler."
    )
    return None


def convert_svg_to_png(svg_path: str, width_px: int) -> Optional[str]:
    """Konverterar SVG till en temporär PNG-fil med transparent bakgrund."""
    source = Path(svg_path)
    if not source.is_file():
        return None

    # 0) Användar-KOPPLAD Inkscape FÖRST (v1.16.2 — användarens val;
    #    koppling är VALFIK — PyMuPDF nedan är alltid fallback).
    if _preferred_inkscape:
        out = _new_temp_png()
        if _inkscape_export(str(source), out, width_px):
            print(f"[SVG] ✓ Konverterad med Inkscape (kopplad, {width_px} px)")
            return out
        _remove(out)
        print("[SVG] kopplad Inkscape misslyckades — försöker PyMuPDF")

    # 1) PyMuPDF — HUVUDVÄG (ingår i requirements; inga externa
    #    verktyg behövs. Inkscape är aldrig ett krav, bara fallback.)
    out = _new_temp_png()
    if _render_with_pymupdf(source, out, width_px, svg=True):
        print(f"[SVG] ✓ Konverterad med PyMuPDF ({width_px} px)")
        return out
    _remove(out)

    # 2) cairosvg (valfritt extra).
    cairosvg = _cairosvg_module()
    if cairosvg:
        out = _new_temp_png()
        try:
            cairosvg.svg2png(
                url=str(source), write_to=out, output_width=width_px
            )
            if os.path.exists(out) and os.path.getsize(out) > 0:
                print(f"[SVG] ✓ Konverterad med cairosvg ({width_px} px)")
                return out
        except Exception as exc:
            print(f"[SVG] cairosvg misslyckades: {exc}")
        _remove(out)

    # 3) Inkscape (valfritt extra — ALDRIG ett krav).
    out = _new_temp_png()
    if _inkscape_export(str(source), out, width_px):
        print(f"[SVG] ✓ Konverterad med Inkscape ({width_px} px)")
        return out
    _remove(out)

    print(
        "[SVG] ✗ Kunde inte läsa SVG-logotypen. Installera PyMuPDF "
        "(python -m pip install pymupdf) — kräver inga externa verktyg."
    )
    return None


def convert_eps_to_png(eps_path: str, width_px: int) -> Optional[str]:
    """Konverterar EPS/AI till en temporär PNG-fil."""
    source = str(eps_path)
    if not os.path.isfile(source):
        return None

    # 1) Ghostscript med EPSCrop så att tomma sidmarginaler försvinner.
    gs = find_ghostscript()
    if gs:
        out = _new_temp_png()
        command = [
            gs, "-dSAFER", "-dBATCH", "-dNOPAUSE", "-dQUIET", "-dEPSCrop",
            "-dTextAlphaBits=4", "-dGraphicsAlphaBits=4",
            "-sDEVICE=pngalpha", f"-r{max(150, width_px // 6)}",
            f"-sOutputFile={out}", source,
        ]
        if _run(command) and os.path.exists(out) and os.path.getsize(out) > 0:
            print("[EPS] ✓ Konverterad med Ghostscript")
            return out
        _remove(out)

    # 2) Inkscape.
    out = _new_temp_png()
    if _inkscape_export(source, out, width_px, area_drawing=True):
        print("[EPS] ✓ Konverterad med Inkscape")
        return out
    _remove(out)

    print(
        "[EPS] ✗ Kunde inte läsa EPS/AI-logotypen. Installera "
        "Ghostscript eller Inkscape."
    )
    return None


# ──────────────────────────────────────────────────────────
# FILVÄLJARE
# ──────────────────────────────────────────────────────────

def select_logo_file(parent: Any = None) -> Tuple[Optional[str], Optional[str]]:
    """Öppnar filväljaren. Returnerar (sökväg, 'vector'|'raster')."""
    from tkinter import filedialog  # importeras sent: modulen är GUI-oberoende

    initial_dir = (
        str(DEFAULT_LOGO_FOLDER) if DEFAULT_LOGO_FOLDER.exists() else None
    )
    filepath = filedialog.askopenfilename(
        parent=parent,
        title="Välj logotyp (PDF, SVG, EPS, PNG …)",
        initialdir=initial_dir,
        filetypes=[
            ("Vektor & bild",
             ("*.pdf", "*.svg", "*.eps", "*.ai", "*.png", "*.jpg",
              "*.jpeg", "*.webp", "*.bmp", "*.gif", "*.tiff", "*.tif")),
            ("PDF-filer", ("*.pdf",)),
            ("SVG-filer", ("*.svg",)),
            ("EPS-filer", ("*.eps", "*.ai")),
            ("Rasterbilder",
             ("*.png", "*.jpg", "*.jpeg", "*.webp", "*.bmp", "*.gif",
              "*.tiff", "*.tif")),
            ("Alla filer", ("*.*",)),
        ],
    )
    if not filepath or not os.path.isfile(filepath):
        return None, None

    ext = os.path.splitext(filepath)[1].lower()
    kind = "vector" if ext in VECTOR_FORMATS else "raster"
    print(f"[Filväljare] Vald: {os.path.basename(filepath)} ({kind})")
    return filepath, kind


# ──────────────────────────────────────────────────────────
# LADDA OCH SKALA LOGOTYP
# ──────────────────────────────────────────────────────────

# Senaste inläsningsfelet (läsbar för GUI:t via last_logo_error())
_last_logo_error = ""


def last_logo_error() -> str:
    """Orsak till senaste misslyckade logotypinläsning ("" = ingen)."""
    return _last_logo_error


def diagnose_logo_file(filepath: str) -> str:
    """Returnerar en TYDLIG orsak varför filen ej kan vara en logotyp,
    eller "" om filen ser läsbar ut (v1.15.5).

    Fångar framför allt filer sparade från webbläsaren: filnamnet säger
    .svg/.png men innehållet är HTML (typkolumnen visar 'Microsoft Edge
    HTML Document') — de kan ALDRIG renderas som logotyp.
    """
    path = Path(filepath)
    try:
        data = path.read_bytes()[:1024]
    except OSError as exc:
        return f"Filen kan inte läsas: {exc}"
    if not data:
        return "Filen är tom (0 byte) — hämta originalfilen igen."
    head = data.decode("latin-1", errors="replace").lower()
    ext = path.suffix.lower()
    if any(tag in head for tag in (
        "<!doctype html", "<html", "<head>", "<body", "<meta ",
    )):
        sorts = "SVG" if ext in SVG_FORMATS else "bild"
        return (
            f"Filen är en WEBBSIDA sparad från webbläsaren (HTML), inte "
            f"en riktig {sorts}. Öppna originalsidan igen och använd "
            f"'Spara bild som' (högerklicka på bilden), eller be om "
            f"originalfilen i SVG/PNG/PDF."
        )
    if ext in SVG_FORMATS and "<svg" not in head:
        return (
            "SVG-filen innehåller inget <svg>-block — troligen HTML/"
            "text sparad med .svg-namn. Hämta en riktig SVG."
        )
    return ""


def load_and_resize_logo(
    filepath: str,
    max_width_mm: float = LOGO_MAX_WIDTH_MM,
    dpi: int = DPI,
) -> Optional[Image.Image]:
    """Läser in en logotyp och skalar den till önskad bredd.

    Stöder PDF (första sidan), SVG, EPS/AI och alla format Pillow klarar
    av. Returnerar en PIL.RGBA-bild eller None om filen inte kunde läsas.
    """
    if not filepath or not os.path.isfile(filepath):
        print(f"[Logo] Filen finns inte: {filepath}")
        return None

    global _last_logo_error
    path = Path(filepath)
    ext = path.suffix.lower()
    oversampled_px = max(1, int(max_width_mm * (dpi / 25.4) * SVG_EXPORT_DPI_FACTOR))
    final_px = max(1, int(max_width_mm * (dpi / 25.4)))
    temp_file: Optional[str] = None

    # v1.15.5: diagnos FÖRST — tydlig orsak istället för bara "kunde
    # inte läsas" (HÅRD: fel aldrig tysta/famliga).
    _last_logo_error = ""
    reason = diagnose_logo_file(filepath)
    if reason:
        print(f"[Logo] ✗ {path.name}: {reason}")
        _last_logo_error = reason
        return None

    try:
        if ext in VECTOR_FORMATS:
            if ext in PDF_FORMATS:
                temp_file = convert_pdf_to_png(str(path), oversampled_px)
            elif ext in SVG_FORMATS:
                temp_file = convert_svg_to_png(str(path), oversampled_px)
            else:
                temp_file = convert_eps_to_png(str(path), oversampled_px)
            if not temp_file:
                return None
            img = _load_converted_png(temp_file, final_px)
        else:
            with Image.open(path) as source:
                img = source.convert("RGBA")
                img.load()
            img = _resize_to_width(img, final_px)

        if img is None or img.width == 0 or img.height == 0:
            return None

        # v1.15.6: helt TRANSPARENT rendering = ingen synlig logotyp
        # (exotiska SVG-funktioner som renderas tomma) — avvisa med
        # tydlig orsak (HÅRD: fel aldrig tysta/famliga). OBS: en VIT
        # logotyp (opak/innehåll) är OK — den får mörk baksida i PDF:en.
        if img.mode == "RGBA":
            _alpha_min, alpha_max = img.getchannel("A").getextrema()
            if alpha_max == 0:
                print(
                    f"[Logo] ✗ {path.name}: renderade helt transparent "
                    "(inget innehåll)"
                )
                _last_logo_error = (
                    "SVG:n renderade helt tomt (transparent) — rendering-"
                    "motorn hanterar ej alla dess funktioner. Exportera i "
                    "stället som PNG (Illustrator: File > Export > PNG) "
                    "eller som PDF — eller konvertera text till konturer "
                    "(Type > Create Outlines) och spara om som SVG."
                )
                return None

        print(
            f"[Logo] ✓ {path.name}: {img.width}×{img.height} px "
            f"({ext or 'okänt format'})"
        )
        return img

    except Exception as exc:
        print(f"[Logo] ✗ Fel vid inläsning av {path.name}: {exc}")
        traceback.print_exc()
        _last_logo_error = f"Renderingsfel: {exc}"
        return None
    finally:
        _remove(temp_file)


# ──────────────────────────────────────────────────────────
# LOGOTYP-SHÄGGA (v1.15.7) — klassificering på ENBART opaka pixlar
# ──────────────────────────────────────────────────────────

def estimate_luminance(img: Optional[Image.Image]) -> Optional[float]:
    """Uppskattar medelluminansen (0.0 = svart, 1.0 = vit) i en logotyp.

    Transparanta pixlar kompositeras mot vitt (som på papper). Returnerar
    None om bilden saknas eller är tom. Används för att automatiskt välja
    kontraståtgärder (t.ex. vit baksida bakom mörka logotyper).
    """
    if img is None:
        return None
    try:
        if img.width == 0 or img.height == 0:
            return None
        if img.mode != "RGBA":
            img = img.convert("RGBA")
        # Komposit mot vitt (alphakanalen avgör genomskinlighet).
        background = Image.new("RGBA", img.size, (255, 255, 255, 255))
        composited = Image.alpha_composite(background, img)
        gray = composited.convert("L")
        histogram = gray.histogram()
        total = sum(histogram)
        if not total:
            return None
        weighted = sum(value * count for value, count in enumerate(histogram))
        return weighted / (total * 255.0)
    except Exception as exc:
        print(f"[Logo] Kunde inte beräkna luminans: {exc}")
        return None


# ──────────────────────────────────────────────────────────
# PLACERING / LISTNING
# ──────────────────────────────────────────────────────────

def compute_centered_logo_position(
    logo_w: float,
    logo_h: float,
    area_x: float,
    area_y: float,
    area_width: float,
    area_height: float,
    min_top_margin: float = LOGO_MIN_TOP_MARGIN_PX,
    align_top: bool = True,
) -> Tuple[float, float]:
    """Returnerar (x, y) för en horisontellt centrerad logotyp.

    PDF-koordinater: origo nere till vänster, y ökar uppåt. `area_y` är
    områdets nedre kant och `area_y + area_height` den övre kanten.
    """
    x = max(area_x, area_x + (area_width - logo_w) / 2.0)
    top_edge = area_y + area_height

    if align_top:
        y = top_edge - min_top_margin - logo_h
    else:
        y = area_y + (area_height - logo_h) / 2.0
        y = min(y, top_edge - min_top_margin - logo_h)
    return x, max(area_y, y)


def list_logos_in_folder(folder: Optional[Path] = None) -> List[Path]:
    """Listar alla logotyper i mappen (inklusive PDF)."""
    target = Path(folder) if folder else DEFAULT_LOGO_FOLDER
    if not target.is_dir():
        return []
    return sorted(
        (p for p in target.iterdir()
         if p.is_file() and p.suffix.lower() in ALL_FORMATS),
        key=lambda p: p.name.lower(),
    )


def estimate_logo_shade(
    img: Optional[Image.Image], sample_width: int = 200,
) -> Optional[str]:
    """Klassificerar logotypens färg utifrån ENBART opaka pixlar (v1.15.7).

    Returnerar:
      * "light"  — nästan ALLA opaka pixlar är ljusa (vit ordmärkes-
                   logotyp) → mörk baksida behövs för synlighet.
      * "dark"   — mestadels mörka opaka pixlar (t.ex. svart text på
                   transparent bakgrund) → vit baksida är NICE-TO-HAVE
                   (kryssrutan), ALDRIG mörk baksida.
      * "mixed"  — både ljusa och mörka (t.ex. vit bg + svart text) →
                   självkontrast, ingen baksida behövs.
      * None     — inga opaka pixlar (render-vakten fångar fallet).

    Skäl: gamla mean-luminans-mot-vitt felklassade tunna svarta
    textlogotyper (täckning < ~7 %) som "vit logotyp" → mörkt band
    bakom → svart text osynlig (användar-rapport v1.15.7). Nedskalad
    analys (max 200 px bred) för hastighet.
    """
    if img is None:
        return None
    try:
        rgba = img.convert("RGBA")
        if rgba.width == 0 or rgba.height == 0:
            return None
        small = rgba
        if rgba.width > sample_width:
            small = rgba.copy()
            small.thumbnail((sample_width, sample_width * 4))
        grå: List[float] = []
        for r, g, b, a in small.getdata():
            if a >= 128:  # endast opaka pixlar räknas
                grå.append(0.299 * r + 0.587 * g + 0.114 * b)
        if not grå:
            return None
        total = len(grå)
        mörka = sum(1 for v in grå if v < 100) / total
        ljusa = sum(1 for v in grå if v >= 200) / total
        if ljusa >= 0.92 and mörka <= 0.02:
            # 'light' kräver INGA mörka pixlar — vit bg + svart text har
            # mörkt innehåll som INTE får gömmas bakom mörk baksida.
            return "light"   # äkta vit logotyp → mörk baksida ALLTID
        if mörka >= 0.55:
            return "dark"    # mörk logotyp → vit baksida om kryssruta
        return "mixed"
    except Exception:
        return None


def pdf_has_embedded_images(pdf_path: str) -> bool:
    """True om PDF:ens första sida innehåller minst en inbäddad bild
    (v1.16.0 — skapar-verifiering: vald logotyp ska synas i PDF:en).
    Tolerant: om PyMuPDF saknas returneras True (misslyckas ej stängt).
    """
    mod = _pymupdf_module()
    if mod is None:
        return True
    try:
        doc = mod.open(str(pdf_path))
        try:
            if doc.page_count < 1:
                return False
            return len(doc.load_page(0).get_images(full=True)) > 0
        finally:
            doc.close()
    except Exception:
        return True


# ──────────────────────────────────────────────────────────
# SKARP TRYCK- & VEKTORLOGOTYP (v1.17.0 — redigerbar i PDF)
# ──────────────────────────────────────────────────────────

@dataclass
class VectorLogo:
    """Äkta vektorlogotyp (SVG/PDF) redo att ritas som vektorbanor i PDF."""

    source_path: str
    pdf_bytes: bytes
    crop_x0: float
    crop_y0: float
    crop_width: float
    crop_height: float
    page_height: float
    drawings: List[Dict[str, Any]]
    can_replay_native_paths: bool
    shade: Optional[str] = None

    @property
    def width(self) -> float:
        return self.crop_width

    @property
    def height(self) -> float:
        return self.crop_height


def load_sharp_print_logo(
    filepath: str,
    max_width_mm: float = 57.0,
    dpi: int = PRINT_DPI,
) -> Optional[Image.Image]:
    """Läser in logotyp i 600 dpi (3× supersamplad) för knivskarpt tryck."""
    return load_and_resize_logo(filepath, max_width_mm=max_width_mm, dpi=dpi)


def _compute_vector_crop_box(page: Any) -> Tuple[float, float, float, float]:
    """Hittar tajt innehålls-bbox på vektorsida (beskär tomma marginaler)."""
    pr = page.rect
    pw, ph = float(pr.width or 1.0), float(pr.height or 1.0)
    xs: List[float] = []
    ys: List[float] = []

    for d in page.get_drawings():
        r = d.get("rect")
        if r is None:
            continue
        # Hoppa över en helsides-vit bakgrundsruta om sidan har fler objekt
        if (
            d.get("fill") == (1.0, 1.0, 1.0)
            and d.get("color") is None
            and abs(r.width - pw) < 1.5
            and abs(r.height - ph) < 1.5
        ):
            continue
        xs.extend((float(r.x0), float(r.x1)))
        ys.extend((float(r.y0), float(r.y1)))

    for blk in page.get_text("blocks"):
        if len(blk) >= 5 and str(blk[4]).strip():
            xs.extend((float(blk[0]), float(blk[2])))
            ys.extend((float(blk[1]), float(blk[3])))

    for img_info in page.get_images(full=True):
        for ir in page.get_image_rects(img_info[0]):
            xs.extend((float(ir.x0), float(ir.x1)))
            ys.extend((float(ir.y0), float(ir.y1)))

    if not xs or not ys:
        return 0.0, 0.0, pw, ph

    x0 = max(0.0, min(xs))
    y0 = max(0.0, min(ys))
    x1 = min(pw, max(xs))
    y1 = min(ph, max(ys))
    cw, ch = x1 - x0, y1 - y0
    if cw < pw * 0.05 or ch < ph * 0.02:
        return 0.0, 0.0, pw, ph

    pad_x = min(cw * 0.015, 2.0)
    pad_y = min(ch * 0.015, 2.0)
    x0 = max(0.0, x0 - pad_x)
    y0 = max(0.0, y0 - pad_y)
    x1 = min(pw, x1 + pad_x)
    y1 = min(ph, y1 + pad_y)
    return x0, y0, max(1.0, x1 - x0), max(1.0, y1 - y0)


def load_vector_logo(filepath: str) -> Optional[VectorLogo]:
    """Laddar SVG/PDF som äkta redigerbar VectorLogo (utan rasterisering).

    Returnerar None för rasterbilder eller om vektorkonvertering ej kan
    ske (då används den 600 dpi supersamplade rasterbilden automatiskt).
    """
    if not filepath or not os.path.isfile(filepath):
        return None
    path = Path(filepath)
    ext = path.suffix.lower()
    if ext not in (SVG_FORMATS | PDF_FORMATS):
        return None
    if diagnose_logo_file(filepath):
        return None

    mod = _pymupdf_module()
    if mod is None:
        return None

    tmp_svg: Optional[str] = None
    try:
        if ext in SVG_FORMATS:
            raw = path.read_bytes()
            patched, changed = _prepare_svg_bytes_for_mupdf(raw)
            target = str(path)
            if changed:
                h = tempfile.NamedTemporaryFile(delete=False, suffix=".svg")
                h.write(patched)
                h.close()
                tmp_svg = h.name
                target = tmp_svg
            try:
                sdoc = mod.open(target)
            except Exception:
                sdoc = mod.open(stream=patched, filetype="svg")
            pdf_bytes = sdoc.convert_to_pdf()
            sdoc.close()
        else:
            src_doc = mod.open(str(path))
            if src_doc.page_count < 1:
                src_doc.close()
                return None
            single = mod.open()
            single.insert_pdf(src_doc, from_page=0, to_page=0)
            pdf_bytes = single.tobytes(deflate=True)
            single.close()
            src_doc.close()

        vdoc = mod.open(stream=pdf_bytes, filetype="pdf")
        if vdoc.page_count < 1:
            vdoc.close()
            return None
        page = vdoc.load_page(0)
        drawings = page.get_drawings()
        has_text = bool(page.get_text().strip())
        has_images = bool(page.get_images(full=True))
        if not drawings and not has_text and not has_images:
            vdoc.close()
            return None

        cx0, cy0, cw, ch = _compute_vector_crop_box(page)
        page_h = float(page.rect.height or ch)

        # Skattar skugga (light/dark/mixed) för automatisk kontrastbaksida
        pix = page.get_pixmap(
            clip=mod.Rect(cx0, cy0, cx0 + cw, cy0 + ch),
            alpha=True, annots=False,
        )
        shade: Optional[str] = None
        if pix.width > 0 and pix.height > 0:
            pil_preview = Image.frombytes(
                "RGBA", (pix.width, pix.height), pix.samples
            )
            shade = estimate_logo_shade(pil_preview)
        vdoc.close()

        has_clips = any(d.get("type") == "clip" for d in drawings)
        can_native = bool(drawings) and not has_text and not has_images and not has_clips

        return VectorLogo(
            source_path=str(path),
            pdf_bytes=pdf_bytes,
            crop_x0=cx0,
            crop_y0=cy0,
            crop_width=cw,
            crop_height=ch,
            page_height=page_h,
            drawings=drawings,
            can_replay_native_paths=can_native,
            shade=shade,
        )
    except Exception as exc:
        print(f"[VektorLogo] Kunde inte förbereda vektor: {exc}")
        return None
    finally:
        _remove(tmp_svg)


def draw_vector_logo_on_canvas(
    canvas: Any,
    vlogo: VectorLogo,
    x: float,
    y: float,
    target_w: float,
    target_h: float,
) -> bool:
    """Ritar *vlogo* som ÄKTA redigerbara vektorbanor på ReportLab-canvas.

    • Rena kurv-/formlogotyper spelas upp direkt som ReportLab-vektorbanor
      (beginPath / curveTo / lineTo / drawPath) — oändlig skärpa och
      direkt redigerbara kurvor i Illustrator/Inkscape/Affinity.
    • Logotyper med inbäddad typsnittstext/urklippsmasker bokförs för
      förlustfri PDF Form XObject-inbäddning via finalize_vector_canvas().
    """
    if vlogo is None or target_w <= 0 or target_h <= 0:
        return False

    if vlogo.can_replay_native_paths:
        sx = target_w / max(vlogo.crop_width, 1e-6)
        sy = target_h / max(vlogo.crop_height, 1e-6)
        cx0 = vlogo.crop_x0
        cy_bottom = vlogo.crop_y0 + vlogo.crop_height

        def _rx(mx: float) -> float:
            return x + (mx - cx0) * sx

        def _ry(my: float) -> float:
            return y + (cy_bottom - my) * sy

        try:
            canvas.saveState()
            clip = canvas.beginPath()
            clip.rect(x - 0.5, y - 0.5, target_w + 1.0, target_h + 1.0)
            canvas.clipPath(clip, stroke=0, fill=0)

            drawn_count = 0
            for d in vlogo.drawings:
                items = d.get("items") or []
                if not items:
                    continue
                path = canvas.beginPath()
                cur: Optional[Tuple[float, float]] = None
                for item in items:
                    op = item[0]
                    if op == "l":
                        p1, p2 = item[1], item[2]
                        x1, y1 = _rx(p1.x), _ry(p1.y)
                        x2, y2 = _rx(p2.x), _ry(p2.y)
                        k1 = (round(x1, 3), round(y1, 3))
                        if cur != k1:
                            path.moveTo(x1, y1)
                        path.lineTo(x2, y2)
                        cur = (round(x2, 3), round(y2, 3))
                    elif op == "c":
                        p1, p2, p3, p4 = item[1], item[2], item[3], item[4]
                        x1, y1 = _rx(p1.x), _ry(p1.y)
                        x2, y2 = _rx(p2.x), _ry(p2.y)
                        x3, y3 = _rx(p3.x), _ry(p3.y)
                        x4, y4 = _rx(p4.x), _ry(p4.y)
                        k1 = (round(x1, 3), round(y1, 3))
                        if cur != k1:
                            path.moveTo(x1, y1)
                        path.curveTo(x2, y2, x3, y3, x4, y4)
                        cur = (round(x4, 3), round(y4, 3))
                    elif op == "re":
                        r = item[1]
                        path.rect(
                            _rx(r.x0), _ry(r.y1),
                            (r.x1 - r.x0) * sx, (r.y1 - r.y0) * sy,
                        )
                        cur = None
                    elif op == "qu":
                        q = item[1]
                        pts = [q.ul, q.ur, q.lr, q.ll]
                        path.moveTo(_rx(pts[0].x), _ry(pts[0].y))
                        for pt in pts[1:]:
                            path.lineTo(_rx(pt.x), _ry(pt.y))
                        path.close()
                        cur = None
                if d.get("closePath"):
                    path.close()

                fill_col = d.get("fill")
                stroke_col = d.get("color")
                stroke_w = d.get("width") or 0.0
                has_fill = fill_col is not None and len(fill_col) >= 3
                has_stroke = (
                    stroke_col is not None
                    and len(stroke_col) >= 3
                    and stroke_w > 0
                )
                if not has_fill and not has_stroke:
                    continue
                if has_fill:
                    f_alpha = d.get("fill_opacity")
                    canvas.setFillColorRGB(
                        float(fill_col[0]), float(fill_col[1]), float(fill_col[2]),
                        alpha=1.0 if f_alpha is None else float(f_alpha),
                    )
                if has_stroke:
                    s_alpha = d.get("stroke_opacity")
                    canvas.setStrokeColorRGB(
                        float(stroke_col[0]), float(stroke_col[1]), float(stroke_col[2]),
                        alpha=1.0 if s_alpha is None else float(s_alpha),
                    )
                    canvas.setLineWidth(float(stroke_w) * min(sx, sy))
                fill_mode = 0 if d.get("even_odd") else 1
                canvas.drawPath(
                    path,
                    stroke=1 if has_stroke else 0,
                    fill=1 if has_fill else 0,
                    fillMode=fill_mode,
                )
                drawn_count += 1

            canvas.restoreState()
            return drawn_count > 0
        except Exception as exc:
            try:
                canvas.restoreState()
            except Exception:
                pass
            print(f"[VektorLogo] Native-ritning föll tillbaka: {exc}")
            return False

    # Vektorlogotyp med typsnittstext/clip-masker → bokför exakt sidplacering
    # för PDF Form XObject-inbäddning om canvas sparar till en fil.
    filename = getattr(canvas, "_filename", "")
    if not isinstance(filename, str) or not filename:
        return False
    try:
        ctm = getattr(canvas, "_currentMatrix", (1, 0, 0, 1, 0, 0))
        page_x = float(ctm[4]) + x
        page_y = float(ctm[5]) + y
        page_w = float(ctm[0]) * target_w
        page_h_box = float(ctm[3]) * target_h
        page_idx = max(0, int(getattr(canvas, "_pageNumber", 1)) - 1)
        pagesize = getattr(canvas, "_pagesize", (595.27, 841.89))
        pending = getattr(canvas, "_pending_vector_logos", None)
        if pending is None:
            pending = []
            setattr(canvas, "_pending_vector_logos", pending)
        pending.append((
            page_idx, page_x, page_y, page_w, page_h_box,
            float(pagesize[1]), vlogo,
        ))
        return True
    except Exception:
        return False


def finalize_vector_canvas(canvas: Any, pdf_path: str | Path) -> bool:
    """Bäddar in bokförda komplexa vektorlogotyper som PDF Form XObjects."""
    pending = getattr(canvas, "_pending_vector_logos", None)
    if not pending:
        return True
    mod = _pymupdf_module()
    if mod is None:
        return False
    try:
        out_doc = mod.open(str(pdf_path))
        src_cache: Dict[int, Any] = {}
        try:
            for (
                page_idx, px, py, pw, ph_box, page_total_h, vlogo
            ) in pending:
                if page_idx >= out_doc.page_count:
                    continue
                vid = id(vlogo)
                if vid not in src_cache:
                    src_cache[vid] = mod.open(
                        stream=vlogo.pdf_bytes, filetype="pdf"
                    )
                src_doc = src_cache[vid]
                top_y = page_total_h - py - ph_box
                bot_y = page_total_h - py
                target_rect = mod.Rect(px, top_y, px + pw, bot_y)
                clip_rect = mod.Rect(
                    vlogo.crop_x0,
                    vlogo.crop_y0,
                    vlogo.crop_x0 + vlogo.crop_width,
                    vlogo.crop_y0 + vlogo.crop_height,
                )
                out_doc[page_idx].show_pdf_page(
                    target_rect, src_doc, 0, clip=clip_rect
                )
            tmp_out = str(pdf_path) + ".vec.tmp"
            out_doc.save(tmp_out, deflate=True)
        finally:
            for sdoc in src_cache.values():
                sdoc.close()
            out_doc.close()
        os.replace(tmp_out, str(pdf_path))
        return True
    except Exception as exc:
        print(f"[VektorLogo] Form XObject-inbäddning misslyckades: {exc}")
        return False


def pdf_has_vector_logo(pdf_path: str | Path) -> bool:
    """True om PDF:ens första sida har vektorinbäddad logotyp (banor/Form)."""
    mod = _pymupdf_module()
    if mod is None:
        return True
    try:
        doc = mod.open(str(pdf_path))
        try:
            if doc.page_count < 1:
                return False
            page = doc.load_page(0)
            # Form XObject från show_pdf_page
            xobjs = doc.xref_get_key(page.xref, "Resources/XObject")
            if xobjs and xobjs[0] == "dict" and "/Fm" in xobjs[1]:
                return True
            # Native vektorbanor: fyllda logotypformer (etikettram/klipplinjer
            # har endast stroke, aldrig fill — så varje fylld vektorbana som
            # inte bara är 1 kontrastplatta bevisar ritad vektorlogotyp).
            filled = [
                d for d in page.get_drawings() if d.get("fill") is not None
            ]
            return len(filled) >= 1 or len(page.get_drawings()) >= 4
        finally:
            doc.close()
    except Exception:
        return True


__all__ = [
    "get_copyright_year",
    "get_copyright_notice",
    "get_export_folder",
    "get_export_path",
    "DEFAULT_EXPORT_FOLDER",
    "DEFAULT_LOGO_FOLDER",
    "find_inkscape",
    "find_ghostscript",
    "find_pdftoppm",
    "check_tools",
    "convert_pdf_to_png",
    "convert_svg_to_png",
    "convert_eps_to_png",
    "select_logo_file",
    "load_and_resize_logo",
    "load_sharp_print_logo",
    "VectorLogo",
    "load_vector_logo",
    "draw_vector_logo_on_canvas",
    "finalize_vector_canvas",
    "estimate_luminance",
    "estimate_logo_shade",
    "pdf_has_embedded_images",
    "pdf_has_vector_logo",
    "set_preferred_inkscape",
    "get_preferred_inkscape",
    "validate_inkscape",
    "compute_centered_logo_position",
    "list_logos_in_folder",
    "RASTER_FORMATS",
    "VECTOR_FORMATS",
    "PDF_FORMATS",
    "ALL_FORMATS",
    "LOGO_MIN_TOP_MARGIN_PX",
    "LOGO_MAX_WIDTH_MM",
    "DPI",
    "PRINT_DPI",
    "MM_TO_PIXELS",
]


if __name__ == "__main__":
    print(f"\n{'=' * 60}")
    print("  Logotyp-modul — stöd för PDF, SVG, EPS, AI och raster")
    print(f"  {get_copyright_notice()}")
    print(f"{'=' * 60}")
    print(f"\nLogotypmapp: {DEFAULT_LOGO_FOLDER}")
    for logo in list_logos_in_folder():
        print(f"  • {logo.name}")
    print("\nTillgängliga konverteringsverktyg:")
    for name, available in check_tools().items():
        print(f"  {'✓' if available else '✗'} {name}")
