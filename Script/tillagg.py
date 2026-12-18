# Fil: Script/tillagg.py — Systemets Python & autoinstallation av saknade tillägg
# © Copyright Tokke2 - All rights reserved
#
# Säkerställer två hårda krav (v1.22.0):
#   1. ANVÄND ALLTID SYSTEMETS PYTHON:
#      • Ignorerar lokala virtuella miljöer (.venv / venv / VIRTUAL_ENV) och
#        Microsoft Store 0-byte WindowsApps-stubbar.
#      • Löser upp den riktiga systeminstallationen via sys._base_executable,
#        sys.base_prefix och standardkataloger på Windows (%LOCALAPPDATA% /
#        %ProgramFiles%).
#   2. AUTOINSTALLATION & DLL-SJÄLVLÄKNING AV TILLÄGG VID START:
#      • Förbereder Windows DLL-sökvägar (os.add_dll_directory + PATH) för
#        systemets Python, msvc-runtime, shiboken6 och PySide6 INNAN Qt6
#        importeras (löser "DLL load failed while importing QtCore").
#      • Upptäcker saknade paket (PySide6, reportlab, Pillow, PyMuPDF) ELLER
#        trasig DLL-laddning (t.ex. saknad VC++ 14.x runtime / skadat hjul)
#        och installerar/reparerar automatiskt med systemets python -m pip
#        utan terminalfönster (CREATE_NO_WINDOW under pythonw).
#      • Faller automatiskt tillbaka till --user om Program Files saknar
#        skrivrättighet, samt till kompatibla PySide6 6.8/6.9 LTS om nyaste
#        PySide6 (6.12+) nekar DLL-laddning på en äldre Windows/Python-miljö.

from __future__ import annotations

import importlib
import os
import site
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

APP_ROOT = Path(__file__).resolve().parent.parent

# (import_namn, pip_krav, läsbar beskrivning)
REQUIRED_PACKAGES: Tuple[Tuple[str, str, str], ...] = (
    ("PySide6.QtCore", "PySide6>=6.6", "Qt6 gränssnitt (PySide6)"),
    ("reportlab", "reportlab>=4.0", "PDF-motor (ReportLab)"),
    ("PIL", "Pillow>=10.0", "Bildmotor (Pillow)"),
    ("fitz", "PyMuPDF>=1.24", "Vektor-/SVG-motor (PyMuPDF)"),
)

MSVC_RUNTIME_SPEC = "msvc-runtime>=14.40"
PYSIDE6_REINSTALL_SPECS: Tuple[str, ...] = (
    "PySide6>=6.6",
    "PySide6-Essentials>=6.6",
    "shiboken6>=6.6",
)
PYSIDE6_COMPAT_SPECS: Tuple[str, ...] = (
    "PySide6>=6.8.3,<6.10",
    "PySide6-Essentials>=6.8.3,<6.10",
    "shiboken6>=6.8.3,<6.10",
)

# VIKTIGT på Windows: håll levande referenser till os.add_dll_directory-handtag!
# Om handtagen garbage-collectas avregistrerar CPython katalogen igen.
_DLL_DIR_HANDLES: List[Any] = []
_REGISTERED_DLL_PATHS: set[str] = set()


def _is_windowsapps_stub(path: Path) -> bool:
    """Identifierar Microsoft Store 0-byte reparse-stub i WindowsApps."""
    norm = str(path).replace("/", "\\").lower()
    if "microsoft\\windowsapps" not in norm:
        return False
    try:
        return not path.is_file() or path.stat().st_size == 0
    except OSError:
        return True


def is_virtualenv(
    prefix: Optional[str] = None,
    base_prefix: Optional[str] = None,
) -> bool:
    """Returnerar True om processen körs i en virtuell miljö (.venv / venv)."""
    if getattr(sys, "real_prefix", None) is not None and prefix is None:
        return True
    cur = Path(prefix if prefix is not None else sys.prefix)
    base = Path(
        base_prefix
        if base_prefix is not None
        else getattr(sys, "base_prefix", sys.prefix)
    )
    try:
        cur_s = os.path.normcase(str(cur.resolve()))
        base_s = os.path.normcase(str(base.resolve()))
    except OSError:
        cur_s = os.path.normcase(str(cur))
        base_s = os.path.normcase(str(base))
    return cur_s != base_s


def _is_venv_path_entry(entry: str) -> bool:
    """Identifierar PATH-poster som pekar in i .venv eller venv."""
    low = entry.replace("/", "\\").lower().rstrip("\\")
    for marker in ("\\.venv\\scripts", "\\venv\\scripts", "/.venv/bin", "/venv/bin"):
        if low.endswith(marker.replace("/", "\\")) or marker in entry.lower():
            return True
    venv_env = os.environ.get("VIRTUAL_ENV", "").strip()
    if venv_env:
        try:
            if os.path.normcase(entry).startswith(os.path.normcase(venv_env)):
                return True
        except Exception:
            pass
    return False


def clean_system_env(base_env: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """Bygger en miljödict helt fri från .venv / VIRTUAL_ENV / PYTHONHOME."""
    env = dict(base_env if base_env is not None else os.environ)
    for var in (
        "VIRTUAL_ENV",
        "VIRTUAL_ENV_PROMPT",
        "CONDA_PREFIX",
        "PYTHONHOME",
        "__PYVENV_LAUNCHER__",
    ):
        env.pop(var, None)

    raw_path = env.get("PATH", "")
    if raw_path:
        sep = ";" if os.name == "nt" else os.pathsep
        kept = [p for p in raw_path.split(sep) if p and not _is_venv_path_entry(p)]
        env["PATH"] = sep.join(kept)
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PIP_DISABLE_PIP_VERSION_CHECK", "1")
    return env


def _discover_windows_system_pythons() -> List[Path]:
    """Hittar installerade system-Python på Windows (nyast version först)."""
    roots: List[Path] = []
    for env_key, sub in (
        ("LOCALAPPDATA", r"Programs\Python"),
        ("ProgramFiles", ""),
        ("ProgramFiles(x86)", ""),
    ):
        val = os.environ.get(env_key, "").strip()
        if val:
            candidate_root = Path(val) / sub if sub else Path(val)
            if candidate_root.is_dir():
                roots.append(candidate_root)

    found: List[Tuple[Tuple[int, ...], Path]] = []
    for root in roots:
        try:
            children = list(root.iterdir())
        except OSError:
            continue
        for child in children:
            name_low = child.name.lower()
            if not name_low.startswith("python3"):
                continue
            exe = child / "python.exe"
            if exe.is_file() and not _is_windowsapps_stub(exe):
                digits = "".join(ch for ch in name_low[6:] if ch.isdigit())
                ver_key = (int(digits or "0"),)
                found.append((ver_key, exe))
    found.sort(key=lambda item: item[0], reverse=True)
    return [exe for _ver, exe in found]


def _pick_exe_variant(
    exe_path: Path,
    *,
    windowed: bool,
    platform_name: str,
) -> Optional[Path]:
    """Väljer pythonw.exe (windowed=True) eller python.exe (windowed=False)."""
    if not platform_name.startswith("win"):
        return exe_path if exe_path.is_file() else None

    target_name = "pythonw.exe" if windowed else "python.exe"
    alt_name = "python.exe" if windowed else "pythonw.exe"
    primary = exe_path.with_name(target_name)
    if primary.is_file() and not _is_windowsapps_stub(primary):
        return primary
    if exe_path.is_file() and not _is_windowsapps_stub(exe_path):
        if exe_path.name.lower() == target_name:
            return exe_path
        fallback = exe_path.with_name(alt_name)
        if windowed and fallback.is_file() and not _is_windowsapps_stub(fallback):
            return fallback
        if not windowed:
            return exe_path if exe_path.name.lower() == "python.exe" else None
    return None


def resolve_system_python(
    python_exe: Optional[str] = None,
    *,
    windowed: bool = False,
    platform_name: Optional[str] = None,
) -> str:
    """Returnerar alltid systemets Python-tolk (aldrig .venv/venv vid auto-uppslag).

    • Om ``python_exe`` anges explicit (t.ex. i enhetstester) respekteras den
      och växlas vid behov mellan ``python.exe`` och ``pythonw.exe``.
    • När ``python_exe is None`` används ``sys._base_executable`` och
      ``sys.base_prefix`` så att en eventuell aktiv ``.venv`` alltid kringgås.
    """
    plat = platform_name or sys.platform
    if python_exe is not None:
        explicit = Path(python_exe)
        chosen = _pick_exe_variant(explicit, windowed=windowed, platform_name=plat)
        if chosen is not None:
            return str(chosen)
        if plat.startswith("win") and windowed:
            pw = explicit.with_name("pythonw.exe")
            if pw.is_file() and not _is_windowsapps_stub(pw):
                return str(pw)
        return str(explicit)

    candidates: List[Path] = []
    base_exe = getattr(sys, "_base_executable", "") or ""
    if base_exe:
        candidates.append(Path(base_exe))

    base_prefix = Path(getattr(sys, "base_prefix", sys.prefix))
    if plat.startswith("win"):
        candidates.append(base_prefix / ("pythonw.exe" if windowed else "python.exe"))
        candidates.append(base_prefix / "python.exe")
    else:
        for name in ("python3", "python"):
            candidates.append(base_prefix / "bin" / name)

    if not is_virtualenv():
        candidates.append(Path(sys.executable))

    if plat.startswith("win"):
        candidates.extend(_discover_windows_system_pythons())

    for cand in candidates:
        picked = _pick_exe_variant(cand, windowed=windowed, platform_name=plat)
        if picked is not None:
            return str(picked)

    return str(Path(base_exe) if base_exe else Path(sys.executable))


def collect_windows_dll_dirs(
    base_prefix: Optional[Path] = None,
    *,
    extra_site_dirs: Optional[Sequence[Path]] = None,
) -> List[Path]:
    """Samlar alla relevanta DLL-kataloger för systemets Python, msvc-runtime & Qt6."""
    bp = Path(base_prefix or getattr(sys, "base_prefix", sys.prefix))
    candidates: List[Path] = [
        bp,
        bp / "Scripts",
        bp / "DLLs",
        bp / "Library" / "bin",
    ]
    site_roots: List[Path] = [bp / "Lib" / "site-packages"]
    try:
        user_site = site.getusersitepackages()
        if user_site:
            site_roots.append(Path(user_site))
    except Exception:
        pass
    if extra_site_dirs:
        site_roots.extend(Path(p) for p in extra_site_dirs)

    for sroot in site_roots:
        candidates.append(sroot)
        candidates.append(sroot / "shiboken6")
        candidates.append(sroot / "PySide6")
        candidates.append(sroot / "PySide6" / "plugins" / "platforms")

    unique: List[Path] = []
    seen: set[str] = set()
    for folder in candidates:
        try:
            if not folder.is_dir():
                continue
            norm = os.path.normcase(str(folder.resolve()))
        except OSError:
            continue
        if norm not in seen:
            seen.add(norm)
            unique.append(folder)
    return unique


def prepare_windows_dll_search_paths(
    base_prefix: Optional[Path] = None,
    *,
    platform_name: Optional[str] = None,
    add_dll_dir_fn: Optional[Callable[[str], Any]] = None,
) -> List[str]:
    """Registrerar DLL-kataloger med ``os.add_dll_directory`` + främst i ``PATH``.

    Löser "DLL load failed while importing QtCore" när ``msvcp140*.dll``,
    ``vcruntime140*.dll`` (från ``msvc-runtime``), ``shiboken6.abi3.dll`` eller
    ``Qt6Core.dll`` annars inte hittas eller skuggas av äldre verktyg i PATH.
    """
    plat = platform_name or sys.platform
    if not plat.startswith("win"):
        return []

    adder = add_dll_dir_fn if add_dll_dir_fn is not None else getattr(os, "add_dll_directory", None)
    folders = collect_windows_dll_dirs(base_prefix)
    added: List[str] = []

    for folder in folders:
        folder_str = str(folder)
        norm = os.path.normcase(folder_str)
        if callable(adder) and norm not in _REGISTERED_DLL_PATHS:
            try:
                handle = adder(folder_str)
                _DLL_DIR_HANDLES.append(handle)
                _REGISTERED_DLL_PATHS.add(norm)
            except OSError:
                pass
        added.append(folder_str)

    if added:
        existing = [
            p for p in os.environ.get("PATH", "").split(";")
            if p and not _is_venv_path_entry(p)
        ]
        existing_norm = {os.path.normcase(p) for p in added}
        merged = list(added) + [
            p for p in existing if os.path.normcase(p) not in existing_norm
        ]
        os.environ["PATH"] = ";".join(merged)
    return added


def probe_imports_in_current_process(
    packages: Sequence[Tuple[str, str, str]] = REQUIRED_PACKAGES,
    *,
    import_fn: Callable[[str], Any] = importlib.import_module,
) -> Dict[str, Any]:
    """Provar alla obligatoriska moduler i nuvarande Python-process."""
    missing: List[Tuple[str, str, str]] = []
    dll_failed: List[Tuple[str, str, str]] = []

    for mod_name, pip_spec, _desc in packages:
        try:
            import_fn(mod_name)
        except ModuleNotFoundError as exc:
            missing.append((mod_name, pip_spec, str(exc)))
        except ImportError as exc:
            # Fångar bl.a. "DLL load failed while importing QtCore"
            dll_failed.append((mod_name, pip_spec, str(exc)))
        except Exception as exc:
            dll_failed.append((mod_name, pip_spec, str(exc)))

    return {
        "ok": not missing and not dll_failed,
        "missing": missing,
        "dll_failed": dll_failed,
    }


def _subprocess_Creationflags(platform_name: Optional[str] = None) -> int:
    plat = platform_name or sys.platform
    if plat.startswith("win"):
        return int(getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000))
    return 0


def probe_imports_with_python(
    python_exe: str,
    modules: Optional[Sequence[str]] = None,
    *,
    run_fn: Callable[..., Any] = subprocess.run,
    platform_name: Optional[str] = None,
) -> Tuple[bool, str]:
    """Testar import av alla moduler i en helt ren process av systemets Python."""
    mods = list(modules or [m for m, _s, _d in REQUIRED_PACKAGES])
    probe_code = (
        "import importlib, os, site, sys\n"
        "from pathlib import Path\n"
        "if sys.platform.startswith('win') and hasattr(os, 'add_dll_directory'):\n"
        "    bp = Path(getattr(sys, 'base_prefix', sys.prefix))\n"
        "    roots = [bp, bp / 'Scripts', bp / 'DLLs', bp / 'Lib' / 'site-packages']\n"
        "    try:\n"
        "        us = site.getusersitepackages()\n"
        "        if us: roots.append(Path(us))\n"
        "    except Exception:\n"
        "        pass\n"
        "    keep = []\n"
        "    prepend = []\n"
        "    for r in list(roots):\n"
        "        for d in (r, r / 'shiboken6', r / 'PySide6'):\n"
        "            if d.is_dir():\n"
        "                try: keep.append(os.add_dll_directory(str(d)))\n"
        "                except OSError: pass\n"
        "                prepend.append(str(d))\n"
        "    os.environ['PATH'] = ';'.join(prepend + [os.environ.get('PATH', '')])\n"
        f"for m in {mods!r}:\n"
        "    importlib.import_module(m)\n"
        "print('IMPORTS_OK')\n"
    )
    kwargs: Dict[str, Any] = {
        "capture_output": True,
        "text": True,
        "timeout": 45,
        "env": clean_system_env(),
    }
    flags = _subprocess_Creationflags(platform_name)
    if flags:
        kwargs["creationflags"] = flags

    try:
        proc = run_fn([python_exe, "-c", probe_code], **kwargs)
        out = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
        return proc.returncode == 0 and "IMPORTS_OK" in (proc.stdout or ""), out
    except Exception as exc:
        return False, str(exc)


def _needs_user_site_fallback(output: str) -> bool:
    low = (output or "").lower()
    markers = (
        "access is denied",
        "åtkomst nekad",
        "permissionerror",
        "winerror 5",
        "consider using the `--user` option",
        "is not writeable",
        "defaulting to user installation",
    )
    return any(m in low for m in markers)


def run_pip_install(
    python_exe: str,
    specs: Sequence[str],
    *,
    force_reinstall: bool = False,
    run_fn: Callable[..., Any] = subprocess.run,
    platform_name: Optional[str] = None,
    log_fn: Optional[Callable[[str], None]] = None,
) -> Tuple[bool, str]:
    """Installerar paket med ``<system_python> -m pip`` (utan konsolfönster)."""
    spec_list = [s for s in specs if s]
    if not spec_list:
        return True, ""

    env = clean_system_env()
    flags = _subprocess_Creationflags(platform_name)
    base_kwargs: Dict[str, Any] = {
        "capture_output": True,
        "text": True,
        "env": env,
    }
    if flags:
        base_kwargs["creationflags"] = flags

    # 1) Säkerställ att pip finns (kör ensurepip om nödvändigt)
    try:
        pip_check = run_fn(
            [python_exe, "-m", "pip", "--version"],
            timeout=30,
            **base_kwargs,
        )
        if pip_check.returncode != 0:
            if log_fn:
                log_fn("pip saknas i systemets Python — aktiverar ensurepip...")
            run_fn(
                [python_exe, "-m", "ensurepip", "--upgrade"],
                timeout=120,
                **base_kwargs,
            )
    except Exception as exc:
        return False, f"Kunde inte starta pip med {python_exe}: {exc}"

    extra_flags: List[str] = ["--disable-pip-version-check", "--no-input"]
    if force_reinstall:
        extra_flags.extend(["--upgrade", "--force-reinstall"])
    else:
        extra_flags.append("--upgrade")

    cmd = [python_exe, "-m", "pip", "install", *extra_flags, *spec_list]
    if log_fn:
        log_fn(f"Kör: {' '.join(cmd)}")

    try:
        proc = run_fn(cmd, timeout=300, **base_kwargs)
        combined = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
        if proc.returncode == 0:
            return True, combined

        # Automatisk fallback till --user om Program Files är skrivskyddat
        if _needs_user_site_fallback(combined):
            user_cmd = [
                python_exe, "-m", "pip", "install", "--user",
                *extra_flags, *spec_list,
            ]
            if log_fn:
                log_fn("Ingen skrivrättighet i global mapp — provar med --user...")
            proc_user = run_fn(user_cmd, timeout=300, **base_kwargs)
            combined_user = (
                (proc_user.stdout or "") + "\n" + (proc_user.stderr or "")
            ).strip()
            return proc_user.returncode == 0, combined_user

        return False, combined
    except Exception as exc:
        return False, str(exc)


def _append_install_log(app_root: Path, message: str, *, echo_console: bool = True) -> None:
    """Skriver installationslogg till Loggar/tillagg_install.log (och konsol om aktiv)."""
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{stamp}] {message}"
    if echo_console:
        try:
            if sys.stdout is not None and getattr(sys.stdout, "name", "") != os.devnull:
                print(f"[Tillägg] {message}", flush=True)
        except Exception:
            pass
    try:
        log_dir = Path(app_root) / "Loggar"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / "tillagg_install.log"
        with log_file.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError:
        pass


def ensure_system_dependencies(
    app_root: Optional[Path] = None,
    *,
    python_exe: Optional[str] = None,
    packages: Sequence[Tuple[str, str, str]] = REQUIRED_PACKAGES,
    run_fn: Callable[..., Any] = subprocess.run,
    platform_name: Optional[str] = None,
    echo_console: bool = True,
) -> Dict[str, Any]:
    """Kontrollerar och autoinstallerar/reparerar alla tillägg i systemets Python.

    Hanterar både saknade paket (``ModuleNotFoundError``) och trasig QtCore-DLL
    på Windows (``DLL load failed while importing QtCore``) genom:
      1) ``msvc-runtime`` (Microsofts officiella VC++ 14.x DLL:er utan adminkrav),
      2) ``--force-reinstall`` av ``PySide6`` + ``PySide6-Essentials`` + ``shiboken6``,
      3) Automatisk fallback till kompatibla ``PySide6>=6.8.3,<6.10`` om nyaste
         ``PySide6`` fortfarande nekar DLL-laddning i användarens Windows-miljö.
    """
    plat = platform_name or sys.platform
    root = Path(app_root or APP_ROOT)
    sys_py = resolve_system_python(
        python_exe, windowed=False, platform_name=plat
    )
    mod_names = [m for m, _s, _d in packages]

    def _log(msg: str) -> None:
        _append_install_log(root, msg, echo_console=echo_console)

    # Snabbkontroll i ren system-Python-process
    already_ok, initial_diag = probe_imports_with_python(
        sys_py, mod_names, run_fn=run_fn, platform_name=plat
    )
    if already_ok:
        return {
            "ok": True,
            "changed": False,
            "python_exe": sys_py,
            "installed": [],
            "repaired_dll": False,
            "error": "",
        }

    _log(f"Använder systemets Python: {sys_py}")
    _log(f"Upptäckte saknade/skadade tillägg: {initial_diag.splitlines()[-1] if initial_diag else 'okänt'}")

    installed_specs: List[str] = []
    repaired_dll = False
    is_dll_error = (
        "dll load failed" in initial_diag.lower()
        or "importerror" in initial_diag.lower()
    ) and "modulenotfounderror" not in initial_diag.lower()

    # Steg 1: Om paket saknas helt -> installera alla obligatoriska paket (+ msvc-runtime på Windows)
    if not is_dll_error:
        specs = [spec for _m, spec, _d in packages]
        if plat.startswith("win") and any("PySide6" in s for s in specs):
            specs = [MSVC_RUNTIME_SPEC, *specs]
        _log("Installerar saknade Python-tillägg automatiskt...")
        pip_ok, pip_out = run_pip_install(
            sys_py, specs, run_fn=run_fn, platform_name=plat, log_fn=_log
        )
        if pip_ok:
            installed_specs.extend(specs)
        else:
            _log(f"pip-varning vid standardinstallation: {pip_out[-400:]}")

        now_ok, post_diag = probe_imports_with_python(
            sys_py, mod_names, run_fn=run_fn, platform_name=plat
        )
        if now_ok:
            _log("✓ Alla Python-tillägg installerade och verifierade.")
            return {
                "ok": True,
                "changed": True,
                "python_exe": sys_py,
                "installed": installed_specs,
                "repaired_dll": False,
                "error": "",
            }
        initial_diag = post_diag

    # Steg 2 (Windows DLL-läkning A): installera msvc-runtime (msvcp140*.dll / vcruntime140*.dll)
    if plat.startswith("win"):
        repaired_dll = True
        _log("Reparerar C++/Qt DLL-beroenden (installerar msvc-runtime)...")
        ok_vc, _out_vc = run_pip_install(
            sys_py, [MSVC_RUNTIME_SPEC],
            run_fn=run_fn, platform_name=plat, log_fn=_log,
        )
        if ok_vc:
            installed_specs.append(MSVC_RUNTIME_SPEC)
        # Säkerställ även övriga paket (reportlab, Pillow, PyMuPDF)
        other_specs = [s for _m, s, _d in packages if "PySide6" not in s]
        if other_specs:
            run_pip_install(
                sys_py, other_specs,
                run_fn=run_fn, platform_name=plat, log_fn=_log,
            )
        vc_ok, vc_diag = probe_imports_with_python(
            sys_py, mod_names, run_fn=run_fn, platform_name=plat
        )
        if vc_ok:
            _log("✓ QtCore & alla tillägg laddas nu korrekt efter msvc-runtime.")
            return {
                "ok": True,
                "changed": True,
                "python_exe": sys_py,
                "installed": installed_specs,
                "repaired_dll": True,
                "error": "",
            }
        initial_diag = vc_diag

    # Steg 3 (DLL-läkning B): tvingad ominstallation av PySide6 + shiboken6
    repaired_dll = True
    _log("Ominstallerar PySide6, PySide6-Essentials och shiboken6...")
    all_reinstall = [*PYSIDE6_REINSTALL_SPECS, *[s for _m, s, _d in packages if "PySide6" not in s]]
    run_pip_install(
        sys_py,
        all_reinstall,
        force_reinstall=True,
        run_fn=run_fn,
        platform_name=plat,
        log_fn=_log,
    )
    installed_specs.extend(PYSIDE6_REINSTALL_SPECS)
    re_ok, re_diag = probe_imports_with_python(
        sys_py, mod_names, run_fn=run_fn, platform_name=plat
    )
    if re_ok:
        _log("✓ Ominstallation av PySide6 löste DLL-/importfelet.")
        return {
            "ok": True,
            "changed": True,
            "python_exe": sys_py,
            "installed": installed_specs,
            "repaired_dll": True,
            "error": "",
        }
    initial_diag = re_diag

    # Steg 4 (DLL-läkning C på Windows): fallback till bredkompatibel PySide6 6.8/6.9 LTS
    if plat.startswith("win"):
        _log("Provar kompatibel PySide6 LTS-version (6.8/6.9) för denna Windows-miljö...")
        run_pip_install(
            sys_py,
            list(PYSIDE6_COMPAT_SPECS),
            force_reinstall=True,
            run_fn=run_fn,
            platform_name=plat,
            log_fn=_log,
        )
        installed_specs.extend(PYSIDE6_COMPAT_SPECS)
        lts_ok, lts_diag = probe_imports_with_python(
            sys_py, mod_names, run_fn=run_fn, platform_name=plat
        )
        if lts_ok:
            _log("✓ Kompatibel PySide6 LTS installerad och verifierad.")
            return {
                "ok": True,
                "changed": True,
                "python_exe": sys_py,
                "installed": installed_specs,
                "repaired_dll": True,
                "error": "",
            }
        initial_diag = lts_diag

    _log(f"✗ Autoinstallation kunde inte slutföras: {initial_diag}")
    return {
        "ok": False,
        "changed": bool(installed_specs),
        "python_exe": sys_py,
        "installed": installed_specs,
        "repaired_dll": repaired_dll,
        "error": initial_diag,
    }


def _has_active_console() -> bool:
    """Avgör om processen körs interaktivt i en riktig konsol (t.ex. PowerShell)."""
    try:
        exe_name = Path(sys.executable).name.lower()
        if exe_name == "pythonw.exe":
            return False
        return (
            sys.stdout is not None
            and getattr(sys.stdout, "name", "") != os.devnull
        )
    except Exception:
        return False


def _show_windows_error_dialog(title: str, message: str) -> None:
    """Visar en inbyggd Windows-dialogruta (kräver inga tredjepartspaket)."""
    if not sys.platform.startswith("win"):
        return
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, str(message), str(title), 0x10)
    except Exception:
        pass


def _reexec_with_system_python(
    app_root: Path,
    *,
    script_path: Optional[Path] = None,
    has_console: bool = False,
) -> int:
    """Startar om skriptet i en helt ren process med systemets Python."""
    script = Path(script_path or (app_root / "folder.py")).resolve()
    env = clean_system_env()
    env["PARM_BOOTSTRAPPED"] = "1"
    extra_args = [a for a in sys.argv[1:] if a != "--allow-venv"]

    if has_console or not sys.platform.startswith("win"):
        py_exe = resolve_system_python(windowed=False)
        proc = subprocess.run(
            [py_exe, str(script), *extra_args],
            cwd=str(app_root),
            env=env,
        )
        return int(proc.returncode)

    # Utan konsol (t.ex. Starta_Parmetikett.vbs / pythonw.exe): starta helt dolt
    pyw_exe = resolve_system_python(windowed=True)
    detached = getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
    new_group = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
    no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    subprocess.Popen(
        [pyw_exe, str(script), *extra_args],
        cwd=str(app_root),
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True,
        creationflags=detached | new_group | no_window,
    )
    return 0


def bootstrap_runtime(
    app_root: Optional[Path] = None,
    *,
    script_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Körs allra först i ``folder.py`` före ``import PySide6``:

    1. Förbereder Windows DLL-sökvägar (``os.add_dll_directory`` + ``PATH``).
    2. Om processen startades från en virtuell miljö (``.venv``/``venv``) på
       Windows växlar den automatiskt över till **systemets Python**.
    3. Om något paket saknas eller kastar ``DLL load failed`` installerar och
       läker den paketen automatiskt med **systemets Python** och startar om
       i en ren process.
    """
    root = Path(app_root or APP_ROOT).resolve()
    prepare_windows_dll_search_paths()

    already_bootstrapped = os.environ.get("PARM_BOOTSTRAPPED") == "1"
    allow_venv = (
        os.environ.get("PARM_ALLOW_VENV") == "1"
        or "--allow-venv" in sys.argv[1:]
        or "unittest" in sys.modules
    )
    has_console = _has_active_console()

    # 1) Tvinga systemets Python om någon startade från .venv / venv
    if is_virtualenv() and not allow_venv and not already_bootstrapped:
        _append_install_log(
            root,
            "Virtuell miljö upptäckt — växlar till systemets Python och kontrollerar tillägg...",
            echo_console=has_console,
        )
        dep_res = ensure_system_dependencies(root, echo_console=has_console)
        if dep_res.get("ok"):
            rc = _reexec_with_system_python(
                root, script_path=script_path, has_console=has_console
            )
            raise SystemExit(rc)

    # 2) Snabbkontroll i nuvarande system-Python-process (< 5 ms när allt är helt)
    probe = probe_imports_in_current_process()
    if probe["ok"]:
        importlib.invalidate_caches()
        return {"ok": True, "repaired": False}

    if already_bootstrapped:
        return {"ok": False, "repaired": False, "probe": probe}

    # 3) Saknade tillägg eller trasig DLL (t.ex. QtCore) -> autoinstallera & läk
    problems = [m for m, _s, _e in probe["missing"]] + [
        f"{m} ({e})" for m, _s, e in probe["dll_failed"]
    ]
    _append_install_log(
        root,
        "Saknade eller skadade tillägg upptäcktes: " + ", ".join(problems),
        echo_console=has_console,
    )
    dep_res = ensure_system_dependencies(root, echo_console=has_console)
    if dep_res.get("ok"):
        _append_install_log(
            root,
            "Startar Pärmetikett Generator med systemets Python...",
            echo_console=has_console,
        )
        rc = _reexec_with_system_python(
            root, script_path=script_path, has_console=has_console
        )
        raise SystemExit(rc)

    log_hint = root / "Loggar" / "tillagg_install.log"
    err_msg = (
        "Pärmetikett Generator kunde inte installera eller ladda alla "
        "Python-tillägg automatiskt (kontrollera internetanslutningen).\n\n"
        f"Systemets Python: {dep_res.get('python_exe')}\n"
        f"Loggfil: {log_hint}\n\n"
        f"Detalj: {str(dep_res.get('error', ''))[-350:]}"
    )
    if not has_console:
        _show_windows_error_dialog("Pärmetikett Generator — Tillägg saknas", err_msg)
    return {"ok": False, "repaired": False, "error": err_msg}


__all__ = [
    "REQUIRED_PACKAGES",
    "MSVC_RUNTIME_SPEC",
    "is_virtualenv",
    "clean_system_env",
    "resolve_system_python",
    "collect_windows_dll_dirs",
    "prepare_windows_dll_search_paths",
    "probe_imports_in_current_process",
    "probe_imports_with_python",
    "run_pip_install",
    "ensure_system_dependencies",
    "bootstrap_runtime",
]
