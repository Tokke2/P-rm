# Fil: Script/updater.py — Filjämförande uppdaterare (REQ-K4, AGENTS.md §3)
#
# Så fungerar uppdateraren:
#   1. Hämtar senaste Latest-release från api.github.com.
#   2. Vägrar releaser som pekar på 'main' (§1: jobba aldrig emot main).
#   3. Jämför filer (relativ sökväg + sha256) mot appens filer.
#   4. Backar upp varje fil som ska ändras/raderas till Uppdatering_backup/.
#   5. Applicera ENDAST skillnaden (ändra/lägg till/radera).
#   6. Verifierar: filuppsättningen + hasharna ska exakt matcha releasen.
#   7. Verifiering OK → backup raderas. Verifiering FEL → full rollback.
#
# Driftnotis (§2): asset-uppladdning är blockad i sandlådan →
# jämförelsekällan är releasens auto-genererade källarkiv via
# codeload.github.com. Inga externa beroenden (urllib + tarfile).
#
# BOOTSTRAP: modulen importerar INTE tkinter och kan köras fristående —
#   python Script/updater.py
# (används om själva appen inte kan starta, t.ex. vid GUI-bugg.)

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import tarfile
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

REPO = "Tokke2/P-rm"
API_BASE = "https://api.github.com"
CODELOAD_BASE = "https://codeload.github.com"
ALLOWED_HOSTS = frozenset({"api.github.com", "codeload.github.com"})
USER_AGENT = "Parmetikett-Updater (REQ-K4; filjämförelse mot Latest-release)"

APP_ROOT = Path(__file__).resolve().parent.parent
VERSION_PATH = APP_ROOT / "VERSION.txt"
BACKUP_DIR = APP_ROOT / "Uppdatering_backup"

# Kataloger/filer som ALDRIG rörs av uppdateraren (användardata/runtime).
SKIP_DIRS = {
    "__pycache__", ".git", ".venv", "venv",
    "Loggar", "Logotyp", "Profiler", "export", "assets",
    "data", "egna", "local",
    "Uppdatering_backup",
}
SKIP_FILES = {"settings.json", "settings.json.bak", "settings.json.tmp"}
PROTECTED_LOCAL_EXTS = frozenset({
    ".json", ".jsonl", ".bak", ".ini", ".cfg", ".toml",
    ".db", ".sqlite", ".sqlite3",
    ".csv", ".tsv", ".xlsx", ".xls",
    ".lnk", ".log",
    ".pdf", ".svg", ".png", ".jpg", ".jpeg", ".ico",
    ".eps", ".ai", ".bmp", ".tif", ".tiff", ".webp",
})

INFO_TIMEOUT = 15
DOWNLOAD_TIMEOUT = 120
HTTP_MAX_RETRIES = 3
MAX_ARCHIVE_BYTES = 50 * 1024 * 1024       # 50 MB skydd mot arkivbomb
MAX_EXTRACTED_BYTES = 100 * 1024 * 1024    # 100 MB max uppackad storlek
MAX_ARCHIVE_FILES = 5000

_TAG_RE = re.compile(r"^v?\d+\.\d+\.\d+(?:[-+][0-9A-Za-z._-]+)?$")

# Auto-uppdatering 00:00 varje dag: missad midnatt catchas upp om appen
# startar inom denna fönstertid efter midnatt.
CATCHUP_WINDOW_MIN = 5

_UPDATE_LOCK = threading.Lock()  # serialiserar auto + manuell uppdatering


class UpdaterError(Exception):
    """Uppdateringen avbröts (loggas som UPD_* fel i loggsystemet)."""


# ──────────────────────────────────────────────────────────
# VERSION
# ──────────────────────────────────────────────────────────

def read_installed_version(version_path: Path = VERSION_PATH) -> str:
    """Läser installerad version ('1.2.0'); saknas filen → '0.0.0'."""
    try:
        text = version_path.read_text(encoding="utf-8").strip()
        return text or "0.0.0"
    except OSError:
        return "0.0.0"


def parse_version(version: str) -> Tuple[int, ...]:
    """'v1.2.0' / '1.2.0' → (1, 2, 0). Ogiltigt → (0, 0, 0)."""
    cleaned = str(version or "").strip().lower().lstrip("v")
    parts = cleaned.split(".")
    numbers: List[int] = []
    for part in parts[:3]:
        digits = "".join(char for char in part if char.isdigit())
        numbers.append(int(digits) if digits else 0)
    while len(numbers) < 3:
        numbers.append(0)
    return tuple(numbers)


def is_newer_release(release_tag: str, installed: str) -> bool:
    """True om release-taggen är nyare än installerad version."""
    return parse_version(release_tag) > parse_version(installed)


# ──────────────────────────────────────────────────────────
# SÄKERHETSVAKTER (HTTPS, host-allowlist, tagg & path traversal)
# ──────────────────────────────────────────────────────────

def _validate_https_url(url: str) -> str:
    """Tillåter ENDAST HTTPS mot betrodda GitHub-värdar."""
    parsed = urllib.parse.urlparse(str(url or ""))
    if parsed.scheme != "https":
        raise UpdaterError(
            f"Osäker URL nekad (kräver https): {parsed.scheme!r}"
        )
    if (parsed.hostname or "").lower() not in ALLOWED_HOSTS:
        raise UpdaterError(
            f"Otillåten värd nekad: {parsed.hostname!r}"
        )
    return url


def _validate_release_tag(tag: str) -> str:
    """Säkrar att en releasetagg ej innehåller path traversal eller konstiga tecken."""
    cleaned = str(tag or "").strip()
    if not cleaned or not _TAG_RE.fullmatch(cleaned):
        raise UpdaterError(f"Ogiltigt releasetagg-format: {tag!r}")
    return cleaned


def _is_safe_relpath(rel: str, root: Path) -> bool:
    """True om *rel* är en ren relativ sökväg som stannar inuti *root*."""
    if not rel or "\x00" in rel:
        return False
    norm = rel.replace("\\", "/")
    if norm.startswith("/") or re.match(r"^[A-Za-z]:", norm):
        return False
    parts = [p for p in norm.split("/") if p]
    if not parts or any(part in (".", "..") for part in parts):
        return False
    try:
        base_resolved = Path(root).resolve()
        target_resolved = (base_resolved / Path(*parts)).resolve()
        target_resolved.relative_to(base_resolved)
        return True
    except (OSError, ValueError):
        return False


# ──────────────────────────────────────────────────────────
# NÄTVERK (injectable för tester — testerna använder aldrig nätet)
# ──────────────────────────────────────────────────────────

def _is_transient_net_error(exc: BaseException) -> bool:
    if isinstance(exc, urllib.error.HTTPError):
        return exc.code in (408, 429, 500, 502, 503, 504)
    return isinstance(exc, (urllib.error.URLError, TimeoutError, ConnectionError))


def _http_get_bytes(url: str, timeout: int) -> bytes:
    _validate_https_url(url)
    last_exc: Optional[BaseException] = None
    for attempt in range(HTTP_MAX_RETRIES):
        try:
            request = urllib.request.Request(url, headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/vnd.github+json",
            })
            with urllib.request.urlopen(request, timeout=timeout) as response:
                data = response.read(MAX_ARCHIVE_BYTES + 1)
                if len(data) > MAX_ARCHIVE_BYTES:
                    raise UpdaterError("Svaret överskrider tillåten maxstorlek.")
                return data
        except Exception as exc:
            last_exc = exc
            if attempt + 1 < HTTP_MAX_RETRIES and _is_transient_net_error(exc):
                time.sleep(0.4 * (attempt + 1))
                continue
            raise
    raise UpdaterError(f"Nätverksanrop misslyckades: {last_exc}")


def get_latest_release_info(repo: str = REPO) -> Dict[str, str]:
    """Hämtar senaste Latest-release: {tag, name, target_commitish}."""
    raw = _http_get_bytes(
        f"{API_BASE}/repos/{repo}/releases/latest", INFO_TIMEOUT
    )
    data = json.loads(raw.decode("utf-8"))
    return {
        "tag": str(data.get("tag_name", "")),
        "name": str(data.get("name", "")),
        "target_commitish": str(data.get("target_commitish", "")),
    }


def download_release_archive(
    tag: str, dest_dir: Path, repo: str = REPO
) -> Path:
    """Laddar ner release-källarkivet (tar.gz) säkert & atomiskt."""
    safe_tag = _validate_release_tag(tag)
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    url = _validate_https_url(
        f"{CODELOAD_BASE}/{repo}/tar.gz/refs/tags/{safe_tag}"
    )
    dest = dest_dir / f"release_{safe_tag.lstrip('v')}.tar.gz"
    part = dest.with_name(f"{dest.name}.part")

    last_exc: Optional[BaseException] = None
    for attempt in range(HTTP_MAX_RETRIES):
        try:
            part.unlink(missing_ok=True)
            request = urllib.request.Request(
                url, headers={"User-Agent": USER_AGENT}
            )
            total = 0
            with urllib.request.urlopen(
                request, timeout=DOWNLOAD_TIMEOUT
            ) as response:
                with part.open("wb") as handle:
                    while True:
                        chunk = response.read(64 * 1024)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > MAX_ARCHIVE_BYTES:
                            raise UpdaterError(
                                "Arkivet överskrider 50 MB säkerhetsgräns."
                            )
                        handle.write(chunk)
            if total == 0 or not part.is_file():
                raise UpdaterError(f"Nedladdat arkiv är tomt: {dest}")
            os.replace(part, dest)
            return dest
        except Exception as exc:
            part.unlink(missing_ok=True)
            last_exc = exc
            if attempt + 1 < HTTP_MAX_RETRIES and _is_transient_net_error(exc):
                time.sleep(0.5 * (attempt + 1))
                continue
            raise
    raise UpdaterError(f"Nedladdning misslyckades: {last_exc}")


# ──────────────────────────────────────────────────────────
# ARKIV & HASH
# ──────────────────────────────────────────────────────────

def extract_archive(tar_gz: Path, dest_dir: Path) -> Path:
    """Extraherar tar.gz med strikt skydd mot path traversal, symlänkar
    och dekompressionsbomber, och returnerar arkivets innerrot-mapp."""
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_gz, "r:gz") as tar:
        members = tar.getmembers()
        if len(members) > MAX_ARCHIVE_FILES:
            raise UpdaterError(
                f"Arkivet innehåller för många poster ({len(members)})."
            )
        total_bytes = 0
        for member in members:
            if member.issym() or member.islnk():
                raise UpdaterError(
                    f"Arkivet innehåller otillåten länk: {member.name!r}"
                )
            if member.isdev() or member.isfifo():
                raise UpdaterError(
                    f"Arkivet innehåller otillåten specialfil: {member.name!r}"
                )
            if not _is_safe_relpath(member.name, dest_dir):
                raise UpdaterError(
                    f"Osäker sökväg i arkiv nekad: {member.name!r}"
                )
            if member.size < 0:
                raise UpdaterError(f"Ogiltig filstorlek i arkiv: {member.name!r}")
            total_bytes += member.size
            if total_bytes > MAX_EXTRACTED_BYTES:
                raise UpdaterError(
                    "Arkivets uppackade storlek överskrider 100 MB-gränsen."
                )
        try:
            tar.extractall(dest_dir, members=members, filter="data")
        except TypeError:  # äldre Python utan filter-parameter (redan validerat)
            tar.extractall(dest_dir, members=members)
    subdirs = [item for item in dest_dir.iterdir() if item.is_dir()]
    if len(subdirs) == 1:
        return subdirs[0]
    return dest_dir


MANIFEST_NAME = "RELEASE_MANIFEST.json"


def verify_manifest(release_root: Path) -> Tuple[bool, str]:
    """Verifierar extraherat arkiv mot dess manifest (v1.16.4 / v1.18.0).

    RELEASE_MANIFEST.json i arkivroten (committad i repot → följer med
    i release-arkivet) listar sha256 för varje fil. Alla poster måste
    ha säkra sökvägar och matcha de extraherade filerna — annars är
    arkivet skadat och uppdateringen AVBRYTER utan att röra något.
    Saknas manifest (äldre release) → godtas (bakåtkompabilitet).
    """
    manifest_path = Path(release_root) / MANIFEST_NAME
    if not manifest_path.is_file():
        return True, "ingen manifest (äldre release) — hoppades över"
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        sha = data.get("sha256", {})
        version = data.get("version", "?")
        if not isinstance(sha, dict):
            return False, "manifest ogiltigt: sha256 är ej ett objekt"
    except Exception as exc:
        return False, f"manifest oläsligt: {exc}"
    for rel, expected in sorted(sha.items()):
        if not _is_safe_relpath(rel, Path(release_root)):
            return False, f"osäker sökväg i manifest: {rel}"
        fil = Path(release_root) / rel
        if not fil.is_file():
            return False, f"fil saknas i arkivet: {rel}"
        if _hash_file(fil) != expected:
            return False, f"fil skadad i arkivet: {rel}"
    return True, f"{len(sha)} filer OK (v{version})"


def verify_local_manifest(
    current_root: Path = APP_ROOT,
) -> Tuple[bool, List[str]]:
    """Kontrollerar lokal installation mot RELEASE_MANIFEST.json (v1.18.0).

    Returnerar ``(ok, avvikelser)`` där *avvikelser* listar varje fil i
    manifestet som saknas eller vars sha256 avviker på disk. Om inget
    manifest finns på disk returneras ``(True, [])`` (bakåtkompatibilitet
    och syntetiska testkataloger).
    """
    root = Path(current_root)
    manifest_path = root / MANIFEST_NAME
    if not manifest_path.is_file():
        return True, []
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        sha = data.get("sha256", {})
        if not isinstance(sha, dict) or not sha:
            return False, ["manifest korrupt eller tomt: RELEASE_MANIFEST.json"]
    except Exception as exc:
        return False, [f"manifest oläsligt: {exc}"]

    issues: List[str] = []
    for rel, expected in sorted(sha.items()):
        if not _is_safe_relpath(rel, root):
            issues.append(f"osäker sökväg: {rel}")
            continue
        fil = root / rel
        if not fil.is_file():
            issues.append(f"saknas: {rel}")
            continue
        try:
            actual = _hash_file(fil)
        except OSError as exc:
            issues.append(f"oläsbar: {rel} ({exc})")
            continue
        if actual != expected:
            issues.append(f"skadad/ändrad: {rel}")
    return len(issues) == 0, issues


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(128 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def is_protected_local_path(rel_posix: str) -> bool:
    """True om sökvägen tillhör lokalt sparade app-/användaruppgifter som
    ALDRIG får skrivas över eller raderas vid uppdatering."""
    norm = str(rel_posix or "").replace("\\", "/").strip("/")
    if not norm:
        return True
    parts = [p for p in norm.split("/") if p]
    if any(part in SKIP_DIRS for part in parts):
        return True
    name = parts[-1]
    if name in SKIP_FILES:
        return True
    if norm == MANIFEST_NAME:
        return False
    suffix = Path(name).suffix.lower()
    if suffix in PROTECTED_LOCAL_EXTS:
        return True
    return False


def build_file_hashes(root: Path) -> Dict[str, str]:
    """sha256 för alla hanterade filer (relativ posix-sökväg → hash).

    Lokalt sparade användaruppgifter (SKIP_DIRS, SKIP_FILES och
    PROTECTED_LOCAL_EXTS) inkluderas aldrig.
    """
    root = Path(root)
    hashes: Dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        rel_posix = rel.as_posix()
        if is_protected_local_path(rel_posix):
            continue
        hashes[rel_posix] = _hash_file(path)
    return hashes


def _read_manifest_tracked_set(root: Path) -> Optional[set]:
    manifest_path = Path(root) / MANIFEST_NAME
    if not manifest_path.is_file():
        return None
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        sha = data.get("sha256", {})
        if isinstance(sha, dict) and sha:
            return set(sha.keys()) | {MANIFEST_NAME}
    except Exception:
        pass
    return None


def compare_files(
    current_root: Path, release_root: Path
) -> Dict[str, List[str]]:
    """Skillnaden mellan appen och releasen (REQ-K4: filnamn + innehåll).

    Returnerar {to_update, to_add, to_remove, unchanged} — endast
    hanterade programfiler. Lokala filer som användaren själv skapat
    (och som inte ingick i föregående RELEASE_MANIFEST.json) raderas ALDRIG.
    """
    current = build_file_hashes(current_root)
    release = build_file_hashes(release_root)
    previously_tracked = _read_manifest_tracked_set(current_root)

    to_update = sorted(
        rel for rel, sha in release.items()
        if rel in current and current[rel] != sha
        and not is_protected_local_path(rel)
    )
    to_add = sorted(
        rel for rel in release
        if rel not in current and not is_protected_local_path(rel)
    )
    to_remove = sorted(
        rel for rel in current
        if rel not in release
        and not is_protected_local_path(rel)
        and (previously_tracked is None or rel in previously_tracked)
    )
    unchanged = sorted(
        rel for rel, sha in release.items()
        if rel in current and current[rel] == sha
    )
    return {
        "to_update": to_update,
        "to_add": to_add,
        "to_remove": to_remove,
        "unchanged": unchanged,
    }


# ──────────────────────────────────────────────────────────
# APPLICERA + VERIFIERA + BACKUP
# ──────────────────────────────────────────────────────────

def _backup_files(current_root: Path, relpaths: List[str]) -> int:
    """Kopierar filer som ska ändras/raderas till backupmappen."""
    count = 0
    for rel in relpaths:
        source = current_root / rel
        if not source.is_file():
            continue
        dest = BACKUP_DIR / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest)
        count += 1
    return count


def _remove_backup_dir() -> None:
    """Tar bort backupmappen (anropas ENDAST efter lyckad verifiering)."""
    if BACKUP_DIR.exists():
        shutil.rmtree(BACKUP_DIR, ignore_errors=True)


def _cleanup_inactive_files(root: Path) -> List[str]:
    """Rensar INAKTIVA filer/rester efter en uppdatering (användarönskemål).

    • __pycache__-mappar och *.pyc/*.pyo (bytecode — regenereras alltid)
    • överblivna *.tmp (t.ex. halvskriven settings.json.tmp)
    • tomma mappar (t.ex. en mapp som blev tom när alla dess filer
      raderades som to_remove) — men ALDRIG skyddade mappar (SKIP_DIRS:
      Loggar/Logotyp/Profiler/export/Uppdatering_backup/.git/venv …)

    Användardata pekas aldrig på: rensningen går bara åt filtyper som
    inte ingår i hash-jämförelsen, och tomma-mapp-städningen hoppar över
    SKIP_DIRS. Returnerar lista med relativta sökvägar som togs bort.
    """
    removed: List[str] = []
    root = Path(root)
    if not root.is_dir():
        return removed

    def _protected(path: Path) -> bool:
        # __pycache__ är skippat i HASH-jämförelsen men ska ändå STÄDAS
        # (inaktiv bytecode) — det är därför det inte skyddas här.
        rel = path.relative_to(root)
        return any(
            part in SKIP_DIRS and part != "__pycache__"
            for part in rel.parts
        )

    # 1) __pycache__ + bytecode
    for cache_dir in sorted(root.rglob("__pycache__")):
        if _protected(cache_dir):
            continue
        shutil.rmtree(cache_dir, ignore_errors=True)
        removed.append(cache_dir.relative_to(root).as_posix())
    for pattern in ("*.pyc", "*.pyo", "*.tmp"):
        for stray in root.rglob(pattern):
            if _protected(stray) or not stray.is_file():
                continue
            try:
                stray.unlink()
                removed.append(stray.relative_to(root).as_posix())
            except OSError:
                pass

    # 2) tomma mappar (innerst först) — skippar skyddade + roten själv
    for dirpath in sorted(
        (p for p in root.rglob("*") if p.is_dir()), reverse=True
    ):
        if dirpath == root or _protected(dirpath):
            continue
        try:
            next(dirpath.iterdir())          # har innehåll → ok
        except StopIteration:
            try:
                dirpath.rmdir()
                removed.append(dirpath.relative_to(root).as_posix())
            except OSError:
                pass
        except OSError:
            pass
    return removed


# Publikt alias (API) — se _cleanup_inactive_files för dokumentationen.
cleanup_inactive_files = _cleanup_inactive_files


def _atomic_copy2(source: Path, dest: Path) -> None:
    """Kopierar *source* till *dest* atomiskt via .tmp + os.replace."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(f"{dest.name}.{os.getpid()}.tmp")
    try:
        shutil.copy2(source, tmp)
        try:
            os.replace(tmp, dest)
        except PermissionError:
            shutil.copy2(source, dest)
            tmp.unlink(missing_ok=True)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def _rollback_from_backup(
    current_root: Path, diff: Dict[str, List[str]]
) -> None:
    """Återställer ändrade/raderade filer från BACKUP_DIR och tar bort nya."""
    for rel in list(diff["to_update"]) + list(diff["to_remove"]):
        backup_file = BACKUP_DIR / rel
        target = current_root / rel
        try:
            if backup_file.is_file():
                _atomic_copy2(backup_file, target)
            elif rel in diff["to_remove"] and target.is_file():
                target.unlink()
        except OSError:
            pass
    for rel in diff["to_add"]:
        target = current_root / rel
        try:
            if target.is_file():
                target.unlink()
        except OSError:
            pass
    _remove_backup_dir()


def apply_update(
    current_root: Path,
    release_root: Path,
    diff: Dict[str, List[str]],
) -> Dict[str, Any]:
    """Applicera skillnaden med backup → verifiera → ta bort backup vid OK.

    Följer REQ-K4: backup tas bort FÖRST när uppdateringen verifierats
    som lyckad. Vid kopierings- eller verifieringsfel rullas allt tillbaka.
    """
    current_root = Path(current_root)
    release_root = Path(release_root)

    safe_to_update = [
        rel for rel in diff["to_update"] if not is_protected_local_path(rel)
    ]
    safe_to_add = [
        rel for rel in diff["to_add"] if not is_protected_local_path(rel)
    ]
    safe_to_remove = [
        rel for rel in diff["to_remove"] if not is_protected_local_path(rel)
    ]
    safe_diff = {
        "to_update": safe_to_update,
        "to_add": safe_to_add,
        "to_remove": safe_to_remove,
        "unchanged": list(diff.get("unchanged", [])),
    }

    for rel in safe_to_update + safe_to_add + safe_to_remove:
        if not _is_safe_relpath(rel, current_root):
            return {
                "ok": False, "verified": False,
                "fel": f"Osäker sökväg i diff nekad: {rel!r}",
                "backed_up": 0, "copied": 0, "removed": 0,
            }

    changed = safe_to_update + safe_to_remove
    backed_up = _backup_files(current_root, changed)

    copied = 0
    removed = 0
    try:
        # 1) Applicera: ändra/lägg till (atomiskt per fil).
        for rel in safe_to_update + safe_to_add:
            source = release_root / rel
            dest = current_root / rel
            _atomic_copy2(source, dest)
            copied += 1
        # 2) Applicera: radera utgångna programfiler.
        for rel in safe_to_remove:
            target = current_root / rel
            if target.is_file():
                target.unlink()
                removed += 1
    except OSError as exc:
        _rollback_from_backup(current_root, safe_diff)
        return {
            "ok": False, "verified": False,
            "fel": f"Skrivfel under uppdatering ({exc}) — rollback genomförd.",
            "backed_up": backed_up, "copied": copied, "removed": removed,
        }

    # 3) Verifiera — alla release-filer ska matcha exakt och utgångna vara borta,
    # samtidigt som eventuella lokala användarfiler i current_root tillåts vara kvar.
    current_hashes = build_file_hashes(current_root)
    release_hashes = build_file_hashes(release_root)
    verified = (
        all(current_hashes.get(rel) == sha for rel, sha in release_hashes.items())
        and all(rel not in current_hashes for rel in safe_to_remove)
    )
    if not verified:
        _rollback_from_backup(current_root, safe_diff)
        return {
            "ok": False, "verified": False,
            "fel": "Verifiering misslyckades — rollback genomförd.",
            "backed_up": backed_up, "copied": copied, "removed": removed,
        }

    # 4) Lyckad verifiering → nu (och först nu) tas backupen bort.
    _remove_backup_dir()
    cleaned = _cleanup_inactive_files(current_root)
    return {
        "ok": True, "verified": True,
        "copied": copied, "removed": removed,
        "unchanged": len(diff["unchanged"]),
        "städade": len(cleaned),
        "backup_removed": True,
    }


# ──────────────────────────────────────────────────────────
# ORKESTRERING
# ──────────────────────────────────────────────────────────

def next_midnight_delay(
    now: Optional[datetime] = None,
    catchup_minutes: int = CATCHUP_WINDOW_MIN,
) -> int:
    """Millisekunder till nästa 00:00 (för auto-uppdateringsschemat).

    Startar appen inom *catchup_minutes* efter midnatt returneras 0 —
    den missade körningen utförs då direkt (uppcatchning). Pure funktion
    (injicera `now`) så den kan testas utan verklig klocka.
    """
    now = now or datetime.now()
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    since_midnight = (now - midnight).total_seconds()
    if since_midnight <= catchup_minutes * 60:
        return 0
    next_midnight = midnight + timedelta(days=1)
    return int((next_midnight - now).total_seconds() * 1000)


def auto_update(
    current_root: Path = APP_ROOT,
    log: Any = None,
    fetch_info: Optional[Callable[[], Dict[str, str]]] = None,
    download_archive: Optional[Callable[[str, Path], Path]] = None,
) -> Dict[str, Any]:
    """Tyst auto-uppdatering (00:00-schemaläggarens anrop).

    Samma flöde som run_update men ALDRIG några dialoger — allting
    loggas i loggsystemet (applog vid lyckat/ingenting, fellog vid fel).
    """
    if log is None:
        try:
            from Script import loggar as _loggar
        except ImportError:
            import loggar as _loggar  # type: ignore[no-redef]
        log = _loggar.logg
    log.log_app("AUTO-UPD: schemalagd uppdatering (00:00) startar")
    try:
        result = run_update(
            current_root,
            fetch_info=fetch_info,
            download_archive=download_archive,
            log=log,
        )
    except Exception as exc:
        log.log_error("UPD_AUTO", f"Auto-uppdatering kraschade: {exc}")
        return {"ok": False, "steg": "auto", "fel": str(exc)}
    if result.get("ok") and result.get("uppdaterad"):
        log.log_app(
            f"AUTO-UPD: uppdaterade till {result.get('tag')} — "
            "starta om appen för att ändringarna ska gälla"
        )
    elif result.get("ok"):
        log.log_app("AUTO-UPD: ingen uppdatering behövs")
    else:
        log.log_error(
            "UPD_AUTO", f"Auto-uppdatering misslyckades: {result.get('fel')}"
        )
    return result

def check_for_new_release(
    fetch_info: Optional[Callable[[], Dict[str, str]]] = None,
    version_path: Path = VERSION_PATH,
) -> Dict[str, Any]:
    """Lättviktig kontroll: finns en nyare Latest-release? (ingen nedladdning)"""
    fetch = fetch_info or get_latest_release_info
    info = fetch()
    target = info.get("target_commitish", "")
    if target == "main":
        raise UpdaterError(
            "Latest-releasen pekar på 'main' — förbjudet enligt §1. Avbryter."
        )
    installed = read_installed_version(version_path)
    tag = info.get("tag", "")
    return {
        "ny_release": is_newer_release(tag, installed),
        "tag": tag,
        "installed": installed,
        "target_commitish": target,
    }


def run_update(
    current_root: Path = APP_ROOT,
    *,
    fetch_info: Optional[Callable[[], Dict[str, str]]] = None,
    download_archive: Optional[Callable[[str, Path], Path]] = None,
    log: Any = None,
    force_repair: bool = False,
) -> Dict[str, Any]:
    """Full uppdatering & självläkning: jämför → backup → applicera → verifiera.

    * ``force_repair=True`` tvingar nedladdning och sha256-jämförelse mot
      Latest-releasen även när versionsnumret redan är det senaste.
    * Även utan ``force_repair`` triggas automatisk självläkning om
      ``verify_local_manifest(current_root)`` upptäcker saknade eller
      skadade programfiler på disk!
    """
    with _UPDATE_LOCK:  # auto + manuell + självläkning serialiseras säkert
        return _run_update_locked(
            current_root,
            fetch_info=fetch_info,
            download_archive=download_archive,
            log=log,
            force_repair=force_repair,
        )


def _run_update_locked(
    current_root: Path,
    *,
    fetch_info: Optional[Callable[[], Dict[str, str]]] = None,
    download_archive: Optional[Callable[[str, Path], Path]] = None,
    log: Any = None,
    force_repair: bool = False,
) -> Dict[str, Any]:
    if log is None:
        try:
            from Script import loggar as _loggar
        except ImportError:
            import loggar as _loggar  # type: ignore[no-redef]
        log = _loggar.logg

    def _fel(kod: str, meddelande: str) -> None:
        try:
            log.log_error(kod, meddelande)
        except Exception:
            print(f"[Updater] {kod}: {meddelande}")

    current_root = Path(current_root)
    log.log_app("Uppdatering startad (REQ-K4: filjämförelse mot Latest)")

    try:
        info = (fetch_info or get_latest_release_info)()
    except Exception as exc:
        _fel("UPD_CHECK", f"Kunde inte hämta Latest-release: {exc}")
        return {"ok": False, "steg": "check", "fel": str(exc)}

    tag = info.get("tag", "")
    target = info.get("target_commitish", "")
    if target == "main" or not target:
        _fel(
            "UPD_CHECK",
            f"Release {tag} pekar på {target!r} (main/okänt) — avbryter (§1).",
        )
        return {
            "ok": False, "steg": "check",
            "fel": f"Releasen pekar på {target!r} — main är förbjudet (§1).",
        }

    try:
        log.resolve_error("UPD_CHECK")
    except Exception:
        pass

    installed = read_installed_version(current_root / "VERSION.txt")
    newer = is_newer_release(tag, installed)
    local_ok, local_issues = verify_local_manifest(current_root)
    needs_repair = bool(force_repair) or (not local_ok)

    if not local_ok:
        log.log_app(
            f"Självläkning aktiverad: {len(local_issues)} lokal(a) "
            f"filavvikelse(r) upptäcktes ({', '.join(local_issues[:3])}) — "
            f"reparerar från {tag}",
            "VARNING",
            kategori="LÄKNING",
        )

    if not newer and not needs_repair:
        log.log_app(f"Redan senaste version ({installed} = {tag})")
        return {
            "ok": True, "steg": "check", "uppdaterad": False,
            "reparerad": False,
            "tag": tag, "installed": installed,
            "meddelande": f"Redan senaste versionen ({installed}).",
        }

    temp_dir = Path(tempfile.mkdtemp(prefix="parm_upd_"))
    try:
        try:
            archive = (download_archive or download_release_archive)(tag, temp_dir)
            release_root = extract_archive(archive, temp_dir / "ut")
        except Exception as exc:
            _fel("UPD_DOWNLOAD", f"Nedladdning/utpackning misslyckades: {exc}")
            return {"ok": False, "steg": "download", "fel": str(exc), "tag": tag}

        # v1.16.4: arkiv-integritet — extraherade filer måste matcha
        # RELEASE_MANIFEST.json (sha256) FÖRE någon jämförelse/ändring.
        ok_manifest, manifest_medd = verify_manifest(release_root)
        if not ok_manifest:
            _fel("UPD_MANIFEST", f"Arkivet skadat: {manifest_medd}")
            return {
                "ok": False, "steg": "manifest", "fel": manifest_medd,
                "tag": tag,
                "meddelande": (
                    "Arkivet skadades troligen under nedladdning — "
                    "kör uppdateringen igen. (Ingenting ändrades.)"
                ),
            }

        diff = compare_files(current_root, release_root)
        log.log_app(
            f"Jämförelse mot {tag}: {len(diff['to_update'])} ändrade, "
            f"{len(diff['to_add'])} nya, {len(diff['to_remove'])} borttagna, "
            f"{len(diff['unchanged'])} oförändrade"
        )

        has_changes = bool(
            diff["to_update"] or diff["to_add"] or diff["to_remove"]
        )
        if not newer and not has_changes:
            cleaned = _cleanup_inactive_files(current_root)
            for code in ("UPD_DOWNLOAD", "UPD_APPLY", "UPD_VERIFY",
                         "UPD_MANIFEST", "SELF_HEAL"):
                try:
                    log.resolve_error(code)
                except Exception:
                    pass
            log.log_app(
                f"Självläkning verifierad mot {tag}: alla "
                f"{len(diff['unchanged'])} programfiler är 100 % hela",
                kategori="LÄKNING",
            )
            return {
                "ok": True,
                "steg": "klar",
                "uppdaterad": False,
                "reparerad": False,
                "verifierad_mot_release": True,
                "copied": 0,
                "removed": 0,
                "unchanged": len(diff["unchanged"]),
                "städade": len(cleaned),
                "tag": tag,
                "installed": installed,
                "meddelande": (
                    f"Alla {len(diff['unchanged'])} programfiler verifierades "
                    f"mot {tag} — installationen är 100 % hel."
                ),
            }

        result = apply_update(current_root, release_root, diff)
        if result.get("ok"):
            for code in ("UPD_DOWNLOAD", "UPD_APPLY", "UPD_VERIFY",
                         "UPD_MANIFEST", "SELF_HEAL"):
                try:
                    log.resolve_error(code)
                except Exception:
                    pass
            was_repair = (not newer) and has_changes
            if was_repair:
                log.log_app(
                    f"Självläkning mot {tag} klar: {result.get('copied')} "
                    f"skadade/saknade filer återställda, "
                    f"{result.get('removed')} raderade, verifierad OK",
                    kategori="LÄKNING",
                )
            else:
                log.log_app(
                    f"Uppdatering till {tag} klar: {result.get('copied')} filer "
                    f"uppdaterade, {result.get('removed')} raderade, "
                    f"{result.get('städade', 0)} inaktiva städade, "
                    f"verifierad OK, backup borttagen"
                )
            result.update({
                "tag": tag,
                "steg": "klar",
                "uppdaterad": True,
                "reparerad": was_repair,
            })
        else:
            _fel("UPD_VERIFY", str(result.get("fel", "Verifiering misslyckades")))
            result.update({"tag": tag, "steg": "verify"})
        return result
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


__all__ = [
    "REPO", "API_BASE", "CODELOAD_BASE", "ALLOWED_HOSTS",
    "APP_ROOT", "VERSION_PATH", "MANIFEST_NAME",
    "BACKUP_DIR", "SKIP_DIRS", "SKIP_FILES", "PROTECTED_LOCAL_EXTS",
    "UpdaterError",
    "read_installed_version", "parse_version", "is_newer_release",
    "get_latest_release_info", "download_release_archive",
    "extract_archive", "verify_manifest", "verify_local_manifest",
    "is_protected_local_path", "build_file_hashes", "compare_files",
    "apply_update", "check_for_new_release", "run_update",
    "cleanup_inactive_files",
    "next_midnight_delay", "auto_update", "CATCHUP_WINDOW_MIN",
]


if __name__ == "__main__":  # BOOTSTRAP: kör uppdateraren/självläkning utan GUI
    _force = any(arg in ("--heal", "--repair") for arg in sys.argv[1:])
    _result = run_update(force_repair=_force)
    if _result.get("ok"):
        try:
            try:
                from Script import tillagg as _TillaggModule
            except ImportError:
                sys.path.insert(0, str(APP_ROOT))
                from Script import tillagg as _TillaggModule
            _dep_res = _TillaggModule.ensure_system_dependencies(
                APP_ROOT, echo_console=False
            )
            _result["dependencies_ok"] = bool(_dep_res.get("ok"))
        except Exception as _dep_exc:
            _result["dependencies_ok"] = False
            _result["dependencies_error"] = str(_dep_exc)
    print(json.dumps(_result, ensure_ascii=False, indent=2))
    sys.exit(0 if _result.get("ok") else 1)
