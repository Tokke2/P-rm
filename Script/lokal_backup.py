# Fil: Script/lokal_backup.py — Lokal säkerhetskopiering & återställning (ZIP)
# © Copyright Tokke2 - All rights reserved
#
# Batch #5, förslag #3:
#   "Lokal säkerhetskopiering i ett klick (ZIP) — Exportera/återställ alla
#    lokala inställningar, profiler och logotyper som ett lokalt .zip-paket
#    inför datorbyte."
#
# Säkerhetsgarantier:
#   1. Skriver ZIP-arkivet atomiskt (.tmp → os.replace) + BACKUP_MANIFEST.json
#      med SHA-256-kontrollsumma per sparad fil.
#   2. Vid återställning blockeras path traversal (.. / absoluta sökvägar /
#      symlänkar), arkivbomber (>250 MB) och ALL programkod (.py/.vbs/.exe/…):
#      endast skyddade lokala användarfiler får återställas.
#   3. Före återställning backas befintlig settings.json upp till .bak, alla
#      filer verifieras mot BACKUP_MANIFEST.json och efter återställning körs
#      sjalvlakning.heal_settings_and_paths() så flyttad last_logo_path
#      automatiskt pekar på den nya datorns Logotyp/<filnamn>.

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from Script import sjalvlakning as _SjalvlakningModule
    from Script import updater as _UpdaterModule
except ImportError:
    import sjalvlakning as _SjalvlakningModule  # type: ignore[no-redef]
    import updater as _UpdaterModule  # type: ignore[no-redef]

APP_ROOT = Path(__file__).resolve().parent.parent
BACKUP_MANIFEST_NAME = "BACKUP_MANIFEST.json"
MAX_BACKUP_UNPACKED_BYTES = 250 * 1024 * 1024  # 250 MB säkerhetstak

# Undermappar med användardata som tas med i lokal säkerhetskopia
BACKUP_DATA_DIRS = (
    "Logotyp",
    "Profiler",
    "data",
    "egna",
    "local",
)

# Rotfiler (utöver settings.json*) som tas med om användaren har egna datafiler
BACKUP_ROOT_EXTS = frozenset({
    ".json",
    ".csv",
    ".tsv",
    ".xlsx",
    ".xls",
    ".db",
    ".sqlite",
    ".sqlite3",
    ".ini",
    ".cfg",
    ".toml",
    ".yaml",
    ".yml",
})

# Körbara filändelser som ALDRIG får återställas ur ett backup-arkiv
FORBIDDEN_CODE_EXTS = frozenset({
    ".py", ".pyw", ".pyc", ".pyo", ".pyd",
    ".vbs", ".vbe", ".js", ".jse", ".wsf",
    ".bat", ".cmd", ".ps1", ".exe", ".dll", ".com", ".scr", ".msi", ".sh",
})


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_safe_relpath(rel: str, root: Path) -> bool:
    if not rel or "\x00" in rel:
        return False
    norm = rel.replace("\\", "/")
    if norm.startswith("/") or re.match(r"^[A-Za-z]:", norm):
        return False
    parts = [p for p in norm.split("/") if p]
    if not parts or any(p in (".", "..") for p in parts):
        return False
    try:
        base_res = Path(root).resolve()
        target_res = (base_res / Path(*parts)).resolve()
        target_res.relative_to(base_res)
        return True
    except (OSError, ValueError):
        return False


def _is_allowed_restore_relpath(rel_posix: str) -> bool:
    """Tillåter ENDAST lokala användardatafiler — aldrig programkod."""
    parts = [p for p in rel_posix.split("/") if p]
    if not parts:
        return False
    name = parts[-1]
    if name in (_UpdaterModule.MANIFEST_NAME, BACKUP_MANIFEST_NAME):
        return False
    if Path(name).suffix.lower() in FORBIDDEN_CODE_EXTS:
        return False
    top = parts[0]
    if top in (
        "Logotyp", "Profiler", "data", "egna", "local", "assets",
        "Loggar", "export",
    ):
        return True
    if len(parts) == 1 and (
        name in ("settings.json", "settings.json.bak")
        or Path(name).suffix.lower() in BACKUP_ROOT_EXTS
    ):
        return True
    return False


def default_backup_zip_path(
    app_root: Path = APP_ROOT, now: Optional[datetime] = None
) -> Path:
    """Föreslår standardnamn i export/ för ett-klicks säkerhetskopia."""
    ts = (now or datetime.now()).strftime("%Y%m%d_%H%M%S")
    return Path(app_root) / "export" / f"parmetikett_backup_{ts}.zip"


def collect_local_backup_files(
    app_root: Path = APP_ROOT,
    *,
    exclude_path: Optional[Path] = None,
    include_custom_assets: bool = True,
    include_logs: bool = False,
) -> Dict[str, Path]:
    """Samlar alla lokala användarfiler (rel_posix → Path) inför ZIP-export."""
    root = Path(app_root).resolve()
    excl_resolved = exclude_path.resolve() if exclude_path is not None else None
    collected: Dict[str, Path] = {}

    def _maybe_add(p: Path) -> None:
        if not p.is_file() or p.is_symlink():
            return
        try:
            if excl_resolved is not None and p.resolve() == excl_resolved:
                return
        except OSError:
            return
        if p.name.endswith((".tmp", ".part")) or p.name.startswith("."):
            return
        if Path(p.name).suffix.lower() in FORBIDDEN_CODE_EXTS:
            return
        if p.name.startswith("parmetikett_backup_") and p.suffix.lower() == ".zip":
            return
        rel_posix = p.relative_to(root).as_posix()
        collected[rel_posix] = p

    # 1. Rotnivå: settings.json(.bak) + eventuella egna lokala datafiler
    for child in sorted(root.iterdir()):
        if not child.is_file():
            continue
        if child.name in (_UpdaterModule.MANIFEST_NAME, BACKUP_MANIFEST_NAME):
            continue
        if (
            child.name in ("settings.json", "settings.json.bak")
            or child.suffix.lower() in BACKUP_ROOT_EXTS
        ):
            _maybe_add(child)

    # 2. Användarmappar: Logotyp/, Profiler/, data/, egna/, local/ (+ valfritt Loggar/)
    dirs = list(BACKUP_DATA_DIRS) + (["Loggar"] if include_logs else [])
    for dname in dirs:
        folder = root / dname
        if not folder.is_dir():
            continue
        for item in sorted(folder.rglob("*")):
            _maybe_add(item)

    # 3. Egna/anpassade brandfiler i assets/ (t.ex. om användaren lagt dit egen ikon/SVG)
    if include_custom_assets:
        assets_dir = root / "assets"
        if assets_dir.is_dir():
            for item in sorted(assets_dir.rglob("*")):
                if item.is_file() and item.suffix.lower() == ".svg":
                    _maybe_add(item)

    return collected


def create_local_backup(
    dest_zip: Optional[Path] = None,
    app_root: Path = APP_ROOT,
    *,
    include_logs: bool = False,
) -> Dict[str, Any]:
    """Skapar ett verifierat lokalt .zip-paket med inställningar, profiler & logotyper."""
    root = Path(app_root).resolve()
    target = Path(dest_zip) if dest_zip is not None else default_backup_zip_path(root)
    target.parent.mkdir(parents=True, exist_ok=True)

    files = collect_local_backup_files(
        root, exclude_path=target, include_logs=include_logs
    )
    sha_map = {rel: _sha256_file(path) for rel, path in sorted(files.items())}
    manifest = {
        "app": "Pärmetikett Generator",
        "version": _UpdaterModule.read_installed_version(root / "VERSION.txt"),
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "file_count": len(sha_map),
        "sha256": sha_map,
    }
    manifest_bytes = (
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    ).encode("utf-8")

    tmp_zip = target.with_name(f"{target.name}.{os.getpid()}.tmp")
    try:
        with zipfile.ZipFile(
            tmp_zip, mode="w", compression=zipfile.ZIP_DEFLATED
        ) as zf:
            for rel, src_path in sorted(files.items()):
                zf.write(src_path, arcname=rel)
            zf.writestr(BACKUP_MANIFEST_NAME, manifest_bytes)
        os.replace(tmp_zip, target)
    except Exception as exc:
        try:
            tmp_zip.unlink(missing_ok=True)
        except OSError:
            pass
        return {
            "ok": False,
            "fel": f"Kunde inte skapa säkerhetskopia: {exc}",
            "zip_path": target,
            "file_count": 0,
            "files": [],
        }

    return {
        "ok": True,
        "zip_path": target,
        "file_count": len(sha_map),
        "files": sorted(sha_map.keys()),
    }


def restore_local_backup(
    zip_path: Path,
    app_root: Path = APP_ROOT,
) -> Dict[str, Any]:
    """Återställer inställningar, profiler och logotyper ur ett lokalt .zip-paket."""
    zpath = Path(zip_path)
    root = Path(app_root).resolve()
    if not zpath.is_file():
        return {"ok": False, "fel": f"Filen finns inte: {zpath}", "restored_count": 0}
    if not zipfile.is_zipfile(zpath):
        return {
            "ok": False,
            "fel": f"Ogiltig ZIP-fil: {zpath.name}",
            "restored_count": 0,
        }

    try:
        with zipfile.ZipFile(zpath, mode="r") as zf:
            infos = zf.infolist()
            total_unpacked = 0
            manifest_sha: Optional[Dict[str, str]] = None

            if BACKUP_MANIFEST_NAME in zf.namelist():
                raw_m = zf.read(BACKUP_MANIFEST_NAME)
                m_data = json.loads(raw_m.decode("utf-8"))
                if not isinstance(m_data, dict) or not isinstance(
                    m_data.get("sha256"), dict
                ):
                    return {
                        "ok": False,
                        "fel": " Ogiltigt BACKUP_MANIFEST.json i ZIP-filen.".strip(),
                        "restored_count": 0,
                    }
                manifest_sha = m_data["sha256"]

            payloads: Dict[str, bytes] = {}
            for info in infos:
                rel = info.filename.replace("\\", "/")
                if info.is_dir() or rel.endswith("/"):
                    continue
                # Symlink-kontroll (Unix mode i external_attr)
                unix_mode = (info.external_attr >> 16) & 0xFFFF
                if unix_mode and stat.S_ISLNK(unix_mode):
                    return {
                        "ok": False,
                        "fel": f"Symlänk i ZIP nekad: {rel!r}",
                        "restored_count": 0,
                    }
                if not _is_safe_relpath(rel, root):
                    return {
                        "ok": False,
                        "fel": f"Osäker sökväg i ZIP nekad: {rel!r}",
                        "restored_count": 0,
                    }
                total_unpacked += max(0, int(info.file_size))
                if total_unpacked > MAX_BACKUP_UNPACKED_BYTES:
                    return {
                        "ok": False,
                        "fel": "ZIP-arkivet överskrider tillåten maxstorlek (250 MB).",
                        "restored_count": 0,
                    }
                if rel == BACKUP_MANIFEST_NAME:
                    continue
                if not _is_allowed_restore_relpath(rel):
                    return {
                        "ok": False,
                        "fel": f"Otillåten filtyp/sökväg i backup nekad: {rel!r}",
                        "restored_count": 0,
                    }
                data = zf.read(info.filename)
                if manifest_sha is not None:
                    expected = manifest_sha.get(rel)
                    if expected and _sha256_bytes(data) != expected:
                        return {
                            "ok": False,
                            "fel": f"Kontrollsumma stämmer ej (skadad fil): {rel}",
                            "restored_count": 0,
                        }
                payloads[rel] = data

            if manifest_sha is not None:
                for expected_rel in manifest_sha:
                    if expected_rel not in payloads:
                        return {
                            "ok": False,
                            "fel": f"Fil i manifest saknas i ZIP: {expected_rel}",
                            "restored_count": 0,
                        }
    except Exception as exc:
        return {
            "ok": False,
            "fel": f"Kunde inte läsa ZIP-säkerhetskopian: {exc}",
            "restored_count": 0,
        }

    # Säkerhetskopiera befintlig settings.json till .bak före skrivning
    cur_settings = root / "settings.json"
    if cur_settings.is_file():
        try:
            shutil.copy2(cur_settings, root / "settings.json.bak")
        except OSError:
            pass

    restored: List[str] = []
    try:
        for rel, content in sorted(payloads.items()):
            dest = root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            tmp_dest = dest.with_name(f"{dest.name}.{os.getpid()}.tmp")
            tmp_dest.write_bytes(content)
            os.replace(tmp_dest, dest)
            restored.append(rel)
    except OSError as exc:
        return {
            "ok": False,
            "fel": f"Skrivfel vid återställning: {exc}",
            "restored_count": len(restored),
            "files": restored,
        }

    # Länka automatiskt om flyttad last_logo_path på den nya datorn!
    healed = _SjalvlakningModule.heal_settings_and_paths(
        root, settings_path=root / "settings.json"
    )
    return {
        "ok": True,
        "restored_count": len(restored),
        "files": restored,
        "healed": healed,
    }


__all__ = [
    "BACKUP_MANIFEST_NAME",
    "BACKUP_DATA_DIRS",
    "BACKUP_ROOT_EXTS",
    "FORBIDDEN_CODE_EXTS",
    "default_backup_zip_path",
    "collect_local_backup_files",
    "create_local_backup",
    "restore_local_backup",
]
