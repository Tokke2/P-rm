# Fil: Script/sjalvlakning.py — Självläkande motor, stabilitets- & säkerhetsvakt
# © Copyright Tokke2 - All rights reserved
#
# Tvåskiktad självläkning (v1.18.0):
#   1. LOKAL SJÄLVLÄKNING (millisekunder vid varje appstart + på begäran):
#      • Återställer avbruten uppdatering ur Uppdatering_backup/ vid behov
#        och rensar kvarbliven backupmapp när installationen är hel.
#      • Säkerställer alla lokala datamappar (Loggar, Logotyp, Profiler,
#        export, assets, assets/ikoner).
#      • Självläker korrupta loggrader i JSONL-loggar (LogManager.heal_logs).
#      • Självläker settings.json (diagnose_settings + klampning av alla
#        numeriska intervall/enum-val + automatisk omlänkning av flyttad
#        logotypfil i Logotyp/ samt rensning av död Inkscape-sökväg).
#      • Självläker 0-bytes/trasiga PNG/ICO/PDF-brandfiler utan att NÅGONSIN
#        röra giltiga användarredigerade SVG-filer (§5b).
#      • Självläker Windows-autostart om programmappen har flyttats.
#      • Verifierar alla spårade projektfiler mot RELEASE_MANIFEST.json
#        (sha256) samt Python-syntax (ast.parse) i alla moduler.
#   2. ONLINE-REPARATION (via Script/updater.py):
#      • Hämtar Latest-releasen, verifierar manifestet (sha256) och
#        återställer ENDAST saknade/skadade projektfiler atomiskt — även
#        när installerad version redan matchar senaste releasen!
#
# Innehåller även:
#   • Atomisk PDF-skrivning med tydligt låsningsfel om filen är öppen i
#     t.ex. Adobe Reader (lämnar tidigare PDF helt oskadad).
#   • Säker Windows-filnamnstvätt (inkl. reserverade CON/PRN/NUL/COM1…).
#   • Redigering av känsliga användarsökvägar (C:\Users\<namn>, /home/<namn>).
#   • Global kraschsköld (sys.excepthook + threading.excepthook) som loggar
#     oväntade fel till felloggen i stället för tyst krasch under pythonw.

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import sys
import threading
import traceback
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from Script import (
    appbrand as BrandModule,
    autostart as AutostartModule,
    ikoner as IkonerModule,
    loggar as LoggModule,
    settings_store as SettingsModule,
    updater as UpdaterModule,
)

APP_ROOT = Path(__file__).resolve().parent.parent

RUNTIME_DIRS: Tuple[str, ...] = (
    "Loggar",
    "Loggar/arkiv",
    "Loggar/dagar",
    "Loggar/diagnostik",
    "Logotyp",
    "Profiler",
    "export",
    "assets",
    "assets/ikoner",
)

_WINDOWS_RESERVED_NAMES = frozenset({
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
})

_USER_PATH_PATTERNS = (
    re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s\"'<>|]+", re.IGNORECASE),
    re.compile(r"/home/[^/\s\"'<>|]+"),
    re.compile(r"/Users/[^/\s\"'<>|]+"),
)

_CRASH_SHIELD_INSTALLED = False


class LockedPdfError(OSError):
    """PDF-filen är låst av ett annat program (t.ex. Adobe Reader)."""

    def __init__(self, path: Path, original: Optional[BaseException] = None):
        self.path = Path(path)
        self.original = original
        super().__init__(
            f"Filen '{self.path.name}' är öppen i ett annat program "
            "(t.ex. PDF-läsare). Stäng filen och försök igen — den "
            "tidigare filen behölls oskadad."
        )


# ──────────────────────────────────────────────────────────
# SÄKERHETSHJÄLPARE (redigering, filnamn & atomisk PDF)
# ──────────────────────────────────────────────────────────

def redact_sensitive_text(text: str) -> str:
    """Ersätter personliga hemkataloger med <ANVÄNDARMAPP>."""
    cleaned = str(text or "")
    for pattern in _USER_PATH_PATTERNS:
        cleaned = pattern.sub("<ANVÄNDARMAPP>", cleaned)
    return cleaned


def sanitize_filename(
    raw: str, fallback: str = "etikett", max_len: int = 40
) -> str:
    """Tvättar en titel till ett säkert filnamnsstem på Windows & Linux."""
    first_line = str(raw or "").split("\n")[0]
    cleaned = re.sub(r'[\x00-\x1f\\/*?:"<>|]+', "", first_line)
    cleaned = re.sub(r"\s+", "_", cleaned).strip(" ._")
    cleaned = cleaned[:max(1, int(max_len))].strip(" ._")
    if not cleaned:
        cleaned = fallback
    stem_check = cleaned.split(".")[0].upper()
    if stem_check in _WINDOWS_RESERVED_NAMES:
        cleaned = f"_{cleaned}"
    return cleaned


def escape_powershell_single_quoted(value: str) -> str:
    """Escapar enkla citattecken i PowerShell-enkelsiterade strängar (' → '')."""
    return str(value or "").replace("'", "''")


def atomic_pdf_write(
    out_path: Path, build_fn: Callable[[Path], None]
) -> Path:
    """Bygger en PDF via temporär syskonfil och ersätter målet atomiskt.

    Om målfilen är låst på Windows (t.ex. öppen i Adobe Reader) kastas
    ``LockedPdfError`` och den befintliga PDF-filen lämnas 100 % orörd.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_name(
        f".{out_path.stem}.{os.getpid()}.{threading.get_ident()}.pdf.tmp"
    )
    try:
        build_fn(tmp_path)
        if not tmp_path.is_file() or tmp_path.stat().st_size < 64:
            raise OSError(f"Genererad PDF blev tom eller saknas: {out_path.name}")
        with tmp_path.open("rb") as handle:
            header = handle.read(5)
        if header != b"%PDF-":
            raise OSError(f"Genererad fil saknar giltigt PDF-huvud: {out_path.name}")
        try:
            os.replace(tmp_path, out_path)
        except PermissionError as exc:
            raise LockedPdfError(out_path, exc) from exc
        return out_path
    finally:
        tmp_path.unlink(missing_ok=True)


# ──────────────────────────────────────────────────────────
# LOKALA SJÄLVLÄKNINGSSTEG
# ──────────────────────────────────────────────────────────

def heal_runtime_dirs(app_root: Path = APP_ROOT) -> List[str]:
    """Skapar saknade lokala datamappar."""
    root = Path(app_root)
    actions: List[str] = []
    for rel in RUNTIME_DIRS:
        folder = root / rel
        if not folder.is_dir():
            try:
                folder.mkdir(parents=True, exist_ok=True)
                actions.append(f"skapade mapp: {rel}")
            except OSError:
                pass
    return actions


def heal_orphaned_backup(app_root: Path = APP_ROOT) -> List[str]:
    """Återställer filer ur kvarlämnad Uppdatering_backup/ om en tidigare
    uppdatering avbröts mitt i, och städar sedan bort backupmappen."""
    root = Path(app_root)
    backup_dir = root / "Uppdatering_backup"
    if not backup_dir.is_dir():
        return []

    actions: List[str] = []
    manifest_path = root / UpdaterModule.MANIFEST_NAME
    expected_hashes: Dict[str, str] = {}
    if manifest_path.is_file():
        try:
            raw = json.loads(manifest_path.read_text(encoding="utf-8"))
            if isinstance(raw.get("sha256"), dict):
                expected_hashes = raw["sha256"]
        except Exception:
            expected_hashes = {}

    for bfile in sorted(backup_dir.rglob("*")):
        if not bfile.is_file():
            continue
        rel = bfile.relative_to(backup_dir).as_posix()
        if not UpdaterModule._is_safe_relpath(rel, root):
            continue
        target = root / rel
        need_restore = not target.is_file()
        if not need_restore and rel in expected_hashes:
            try:
                if UpdaterModule._hash_file(target) != expected_hashes[rel]:
                    if UpdaterModule._hash_file(bfile) == expected_hashes[rel]:
                        need_restore = True
            except OSError:
                need_restore = True
        if need_restore:
            try:
                UpdaterModule._atomic_copy2(bfile, target)
                actions.append(f"återställde fil ur kraschbackup: {rel}")
            except OSError:
                pass

    shutil.rmtree(backup_dir, ignore_errors=True)
    actions.append("rensade kvarlämnad Uppdatering_backup")
    return actions


def _clamp_int(val: Any, low: int, high: int, default: int) -> Tuple[int, bool]:
    if isinstance(val, bool):
        return default, True
    try:
        num = int(val)
    except (TypeError, ValueError):
        return default, True
    clamped = max(low, min(high, num))
    return clamped, (clamped != val or not isinstance(val, int))


def heal_settings_and_paths(
    app_root: Path = APP_ROOT,
    settings_path: Optional[Path] = None,
) -> List[str]:
    """Självläker korrupt settings.json, klampar ogiltiga värden och
    omlänkar flyttade logotypsökvägar."""
    root = Path(app_root)
    s_path = Path(settings_path) if settings_path else (root / "settings.json")
    actions: List[str] = []

    was_repaired = SettingsModule.diagnose_settings(s_path)
    if was_repaired:
        actions.append("återställde korrupt settings.json från backup/standard")

    if not s_path.is_file():
        return actions

    data = SettingsModule.load_settings(s_path)
    changed = False

    enum_rules = (
        ("label_type", ("rygg_smal", "rygg_tjock", "index"), "rygg_tjock"),
        ("verifikat_period", ("manad", "kvartal", "halvar"), "manad"),
        ("verifikat_language", ("se", "en", "no"), "se"),
        ("gui_language", ("sv", "en"), "sv"),
    )
    for key, allowed, fallback in enum_rules:
        if data.get(key) not in allowed:
            data[key] = fallback
            changed = True
            actions.append(f"korrigerade ogiltigt inställningsval: {key}={fallback}")

    int_rules = (
        ("verifikat_per_month", 1, 12, 2),
        ("label_count", 1, 50, 10),
        ("logo_top_px", 0, 100, 5),
        ("log_retention_days", 7, 365, 90),
    )
    for key, low, high, fallback in int_rules:
        fixed, was_bad = _clamp_int(data.get(key), low, high, fallback)
        if was_bad:
            data[key] = fixed
            changed = True
            actions.append(f"klampade {key} till giltigt intervall ({fixed})")

    year_val = data.get("verifikat_year", 0)
    if year_val not in (0, "0", None):
        fixed_y, bad_y = _clamp_int(year_val, 1900, 2200, 0)
        if bad_y:
            data["verifikat_year"] = fixed_y
            changed = True
            actions.append(f"korrigerade verifikat_year ({fixed_y})")

    # Smart omlänkning om programmappen flyttats till en ny mapp/enhet
    logo_raw = str(data.get("last_logo_path", "") or "").strip()
    if logo_raw and not Path(logo_raw).is_file():
        fname = Path(logo_raw).name
        relocated: Optional[Path] = None
        for candidate_dir in (root / "Logotyp", root / "assets"):
            cand = candidate_dir / fname
            if cand.is_file():
                relocated = cand
                break
        if relocated is not None:
            data["last_logo_path"] = str(relocated)
            changed = True
            actions.append(f"länkade om flyttad logotyp: {fname}")

    if changed:
        SettingsModule.save_settings(data, s_path)
    return actions


def _is_corrupt_asset_file(path: Path) -> bool:
    """True om en genererad brand-/ikonfil är 0 byte eller oläsligt skadad.

    OBS (§5b): giltiga användarredigerade SVG-filer rapporteras ALDRIG
    som skadade — endast tomma/icke-SVG eller trasiga binära PNG/ICO/PDF.
    """
    try:
        if not path.is_file() or path.stat().st_size == 0:
            return True
        suffix = path.suffix.lower()
        if suffix == ".svg":
            head = path.read_text(encoding="utf-8", errors="ignore")[:2048]
            return "<svg" not in head.lower()
        if suffix == ".pdf":
            with path.open("rb") as h:
                return h.read(5) != b"%PDF-"
        if suffix == ".ico":
            with path.open("rb") as h:
                return h.read(4) != b"\x00\x00\x01\x00"
        if suffix == ".png":
            from PIL import Image
            with Image.open(path) as im:
                im.verify()
            return False
    except Exception:
        return True
    return False


def heal_brand_and_icons(app_root: Path = APP_ROOT) -> List[str]:
    """Kontrollerar och återskapar saknade eller trasiga brand-/ikonfiler
    utan att någonsin skriva över giltiga användarfiler (§5b)."""
    root = Path(app_root)
    assets_dir = root / "assets"
    icons_dir = assets_dir / "ikoner"
    actions: List[str] = []

    if assets_dir.is_dir():
        managed_assets = [
            assets_dir / "app_logotyp.svg",
            assets_dir / "app_logotyp_tryck.svg",
            assets_dir / "app_logotyp_tryck.pdf",
            assets_dir / "app_logotyp.ico",
            *(assets_dir / name for name in BrandModule.ICON_SIZES.values()),
        ]
        for candidate in managed_assets:
            if candidate.exists() and _is_corrupt_asset_file(candidate):
                try:
                    candidate.unlink()
                    actions.append(
                        f"tog bort skadad resursfil för återskapning: {candidate.name}"
                    )
                except OSError:
                    pass

    if icons_dir.is_dir():
        for icon_name in IkonerModule.ICON_SVGS:
            svg_file = icons_dir / f"{icon_name}.svg"
            if svg_file.exists() and _is_corrupt_asset_file(svg_file):
                try:
                    svg_file.unlink()
                    actions.append(
                        f"tog bort skadad UI-ikon för återskapning: {svg_file.name}"
                    )
                except OSError:
                    pass

    brand_created = BrandModule.ensure_local_brand(assets_dir)
    created_brand_count = sum(1 for v in brand_created.values() if v)
    if created_brand_count:
        actions.append(f"säkrade {created_brand_count} brand-/logotypfil(er)")

    icons_created = IkonerModule.ensure_local_icons(icons_dir)
    created_icon_count = sum(1 for v in icons_created.values() if v)
    if created_icon_count:
        actions.append(f"säkrade {created_icon_count} UI-vektorikon(er)")

    return actions


def heal_autostart_if_moved(
    app_root: Path = APP_ROOT,
    settings_path: Optional[Path] = None,
) -> List[str]:
    """Verifierar och självläker Windows-autostart vid appstart.

    Åtgärdar flyttad programmapp, uppgraderad/borttagen Python-tolk,
    dubblett i Autostart-mappen samt saknad registerpost om användaren
    slagit på ``autostart_enabled`` i ``settings.json``.
    """
    if not sys.platform.startswith("win"):
        return []
    try:
        spath = Path(settings_path) if settings_path else (
            Path(app_root) / "settings.json"
        )
        desired: Optional[bool] = None
        if spath.is_file():
            try:
                loaded = SettingsModule.load_settings(spath)
                if "autostart_enabled" in loaded:
                    desired = bool(loaded.get("autostart_enabled"))
            except Exception:
                desired = None
        res = AutostartModule.verify_and_heal_autostart(
            app_root=Path(app_root),
            desired_enabled=desired,
        )
        if res.get("healed") and res.get("reason"):
            return [str(res["reason"])]
    except Exception:
        pass
    return []


def check_python_modules_syntax(
    app_root: Path = APP_ROOT,
) -> Tuple[bool, List[str]]:
    """Kontrollerar att alla Python-moduler i roten och Script/ kan parsas."""
    root = Path(app_root)
    candidates: List[Path] = []
    for top in ("folder.py", "folder_qt.py"):
        p = root / top
        if p.is_file():
            candidates.append(p)
    script_dir = root / "Script"
    if script_dir.is_dir():
        candidates.extend(sorted(script_dir.glob("*.py")))

    errors: List[str] = []
    for py_file in candidates:
        rel = py_file.relative_to(root).as_posix()
        try:
            source = py_file.read_text(encoding="utf-8")
            ast.parse(source, filename=rel)
        except Exception as exc:
            errors.append(f"syntaxfel i {rel}: {exc}")
    return len(errors) == 0, errors


def heal_startup(
    app_root: Path = APP_ROOT,
    log: Optional[LoggModule.LogManager] = None,
    settings_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Kör samtliga lokala självläknings- och hälsokontroller.

    Returnerar en strukturerad hälsorapport:
      ``{ok, lakta_steg, manifest_ok, manifest_avvikelser,
         syntax_ok, syntax_fel, logg_lakning}``
    """
    root = Path(app_root)
    active_log = log or LoggModule.logg
    actions: List[str] = []

    actions.extend(heal_runtime_dirs(root))
    actions.extend(heal_orphaned_backup(root))

    log_healed = active_log.heal_logs()
    if log_healed.get("reparerade_filer", 0) > 0:
        actions.append(
            f"reparerade {log_healed['reparerade_filer']} loggfil(er) "
            f"({log_healed.get('rensade_rader', 0)} trasiga rader borttagna)"
        )
    if log_healed.get("tmp_rensade", 0) > 0:
        actions.append(
            f"rensade {log_healed['tmp_rensade']} överbliven .tmp-loggfil"
        )

    actions.extend(heal_settings_and_paths(root, settings_path=settings_path))
    actions.extend(heal_brand_and_icons(root))
    actions.extend(heal_autostart_if_moved(root, settings_path=settings_path))

    # Städa bort kvarglömda *.pdf.tmp i export/
    export_dir = root / "export"
    if export_dir.is_dir():
        stale_tmp = 0
        for tmp_pdf in export_dir.glob("*.tmp"):
            if tmp_pdf.is_file():
                try:
                    tmp_pdf.unlink()
                    stale_tmp += 1
                except OSError:
                    pass
        if stale_tmp:
            actions.append(f"rensade {stale_tmp} överbliven temporär PDF-fil")

    manifest_ok, manifest_issues = UpdaterModule.verify_local_manifest(root)
    syntax_ok, syntax_issues = check_python_modules_syntax(root)
    overall_ok = manifest_ok and syntax_ok

    if actions:
        active_log.log_app(
            f"Självläkning utförde {len(actions)} åtgärd(er): "
            + "; ".join(actions[:6]),
            kategori="LÄKNING",
        )

    if not overall_ok:
        combined = list(manifest_issues) + list(syntax_issues)
        active_log.log_error(
            "SELF_HEAL",
            f"Lokala filavvikelser upptäckta ({len(combined)} st): "
            + ", ".join(combined[:4])
            + " — kör 'Självläkning & kontrollera filer' eller Uppdaterare.vbs.",
        )
    else:
        active_log.resolve_error("SELF_HEAL")

    return {
        "ok": overall_ok,
        "lakta_steg": actions,
        "manifest_ok": manifest_ok,
        "manifest_avvikelser": manifest_issues,
        "syntax_ok": syntax_ok,
        "syntax_fel": syntax_issues,
        "logg_lakning": log_healed,
    }


def build_health_summary(
    app_root: Path = APP_ROOT,
    log: Optional[LoggModule.LogManager] = None,
) -> Dict[str, Any]:
    """Snabb icke-destruktiv hälsoöversikt för diagnostikrapport och UI."""
    root = Path(app_root)
    active_log = log or LoggModule.logg
    manifest_ok, manifest_issues = UpdaterModule.verify_local_manifest(root)
    syntax_ok, syntax_issues = check_python_modules_syntax(root)
    active_err_count = len(active_log.active_errors())

    manifest_count = 0
    mpath = root / UpdaterModule.MANIFEST_NAME
    if mpath.is_file():
        try:
            import json as _json
            manifest_count = len(
                _json.loads(mpath.read_text(encoding="utf-8")).get("sha256", {})
            )
        except Exception:
            manifest_count = 0

    return {
        "ok": manifest_ok and syntax_ok,
        "manifest_ok": manifest_ok,
        "manifest_antal": manifest_count,
        "manifest_avvikelser": manifest_issues,
        "syntax_ok": syntax_ok,
        "syntax_fel": syntax_issues,
        "aktiva_fel": active_err_count,
    }


# ──────────────────────────────────────────────────────────
# GLOBAL KRASCHSKÖLD (sys.excepthook + threading.excepthook)
# ──────────────────────────────────────────────────────────

def install_crash_shield(
    log: Optional[LoggModule.LogManager] = None,
) -> None:
    """Fångar oväntade undantag i huvudtråd & bakgrundstrådar och loggar
    dem säkert till felloggen (CRASH_GUARD) utan att läcka hemkataloger."""
    global _CRASH_SHIELD_INSTALLED
    if _CRASH_SHIELD_INSTALLED:
        return
    active_log = log or LoggModule.logg
    previous_hook = sys.excepthook

    def _handle_uncaught(exc_type, exc_value, exc_tb) -> None:
        if issubclass(exc_type, (KeyboardInterrupt, SystemExit)):
            previous_hook(exc_type, exc_value, exc_tb)
            return
        short_tb = "".join(
            traceback.format_exception_only(exc_type, exc_value)
        ).strip()
        loc = ""
        if exc_tb is not None:
            frames = traceback.extract_tb(exc_tb)
            if frames:
                last = frames[-1]
                loc = f" ({Path(last.filename).name}:{last.lineno})"
        safe_msg = redact_sensitive_text(f"{short_tb}{loc}")
        try:
            active_log.log_error("CRASH_GUARD", f"Oväntat fel fångat: {safe_msg}")
        except Exception:
            pass

    sys.excepthook = _handle_uncaught

    if hasattr(threading, "excepthook"):
        def _handle_thread_uncaught(args) -> None:
            _handle_uncaught(
                args.exc_type, args.exc_value, args.exc_traceback
            )
        threading.excepthook = _handle_thread_uncaught

    _CRASH_SHIELD_INSTALLED = True


__all__ = [
    "APP_ROOT",
    "RUNTIME_DIRS",
    "LockedPdfError",
    "redact_sensitive_text",
    "sanitize_filename",
    "escape_powershell_single_quoted",
    "atomic_pdf_write",
    "heal_runtime_dirs",
    "heal_orphaned_backup",
    "heal_settings_and_paths",
    "heal_brand_and_icons",
    "heal_autostart_if_moved",
    "check_python_modules_syntax",
    "heal_startup",
    "build_health_summary",
    "install_crash_shield",
]
