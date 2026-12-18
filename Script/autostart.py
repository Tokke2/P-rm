# Fil: Script/autostart.py — 100 % driftsäker autostart & omstart (§9/§11)
#
# Säkerställer:
#   1. Autostart vid Windows-inloggning utan terminalfönster (pythonw.exe):
#      • Skriver till HKCU\Software\Microsoft\Windows\CurrentVersion\Run
#        och verifierar direkt med read-back (QueryValueEx).
#      • Automatisk fallback till Windows Autostart-mapp (%APPDATA%\…\Startup)
#        med dold .vbs-startare om registret blockeras av GPO/Defender.
#      • Undviker Microsoft Store 0-byte WindowsApps-stubbar.
#      • Rensar dubbletter så appen aldrig startar dubbelt vid inloggning.
#      • Självläkning (verify_and_heal_autostart) reparerar trasiga sökvägar
#        vid mappflytt, Python-uppgradering eller rensat register.
#   2. 100 % säker automatisk omstart efter uppdatering (restart_application):
#      • Fristående process (DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP |
#        CREATE_NO_WINDOW på Windows, start_new_session=True på POSIX)
#        utan konsolfönster och utan ärvda filhandtag.
#      • Automatisk 3-stegs-fallback: pythonw -> pyw -3 -> Starta_Parmetikett.vbs.
#
# Injektion: `winreg_module` och `startup_dir` kan skickas in i tester så
# att all logik verifieras offline utan riktig Windows-miljö.

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_VALUE_NAME = "ParmetikettGenerator"
STARTUP_VBS_NAME = "ParmetikettGenerator.vbs"


def _winreg_module() -> Optional[Any]:
    """Returnerar winreg-modulen på Windows, annars None."""
    if not sys.platform.startswith("win"):
        return None
    try:
        import winreg  # noqa: F401
        return winreg
    except ImportError:
        return None


def _is_windowsapps_stub(path: Path) -> bool:
    """Identifierar Microsoft Store 0-byte reparse-stub i WindowsApps."""
    norm = str(path).replace("/", "\\").lower()
    if "microsoft\\windowsapps" not in norm:
        return False
    try:
        return not path.is_file() or path.stat().st_size == 0
    except OSError:
        return True


def _default_windows_startup_dir() -> Optional[Path]:
    """Returnerar användarens Windows Startup-mapp om vi kör på Windows."""
    if not sys.platform.startswith("win"):
        return None
    appdata = os.environ.get("APPDATA", "").strip()
    if not appdata:
        return None
    folder = (
        Path(appdata)
        / "Microsoft"
        / "Windows"
        / "Start Menu"
        / "Programs"
        / "Startup"
    )
    return folder if folder.is_dir() else None


def startup_folder_vbs_path(
    startup_dir: Optional[Path] = None,
) -> Optional[Path]:
    """Sökväg till fallback-startaren i Windows Startup-mapp (eller None)."""
    folder = (
        Path(startup_dir)
        if startup_dir is not None
        else _default_windows_startup_dir()
    )
    if folder is None:
        return None
    return folder / STARTUP_VBS_NAME


def _is_venv_executable(path: Path) -> bool:
    """Identifierar om en tolk ligger inuti en virtuell miljö (.venv / venv)."""
    norm = str(path).replace("/", "\\").lower()
    return "\\.venv\\scripts\\" in norm or "\\venv\\scripts\\" in norm


def resolve_pythonw(python_exe: Optional[str] = None) -> str:
    """Returnerar systemets pythonw.exe (ingen konsol, §9; aldrig .venv vid auto-val).

    • Om ``python_exe`` skickas in explicit (t.ex. i enhetstester) respekteras den.
    • När ``python_exe is None`` används alltid **systemets Python** via
      ``sys._base_executable`` och ``sys.base_prefix`` (och hoppar över
      Microsoft Store 0-byte WindowsApps-stubbar).
    """
    if python_exe is not None:
        exe = Path(python_exe)
    else:
        base_exe = getattr(sys, "_base_executable", "") or ""
        if base_exe and not _is_windowsapps_stub(Path(base_exe)) and not _is_venv_executable(Path(base_exe)):
            exe = Path(base_exe)
        else:
            bp = Path(getattr(sys, "base_prefix", sys.prefix))
            bp_py = bp / "python.exe"
            if sys.platform.startswith("win") and bp_py.is_file() and not _is_windowsapps_stub(bp_py):
                exe = bp_py
            else:
                exe = Path(sys.executable)

    pythonw = exe.with_name("pythonw.exe")
    if pythonw.is_file() and not _is_windowsapps_stub(pythonw):
        return str(pythonw)
    return str(exe)


def build_autostart_command(
    python_exe: Optional[str] = None,
    script_path: Optional[str] = None,
) -> str:
    """Kommandoraden för autostart: '\"pythonw.exe\" \"folder.py\"'."""
    script = Path(
        script_path
        or (Path(__file__).resolve().parent.parent / "folder.py")
    )
    return f'"{resolve_pythonw(python_exe)}" "{script}"'


def split_autostart_command(command: str) -> Tuple[str, str]:
    """Delar upp '\"C:\\Py\\pythonw.exe\" \"D:\\App\\folder.py\"' i (exe, script)."""
    text = (command or "").strip()
    if not text:
        return "", ""
    parts: List[str] = []
    idx = 0
    length = len(text)
    while idx < length and len(parts) < 2:
        while idx < length and text[idx].isspace():
            idx += 1
        if idx >= length:
            break
        if text[idx] == '"':
            end = text.find('"', idx + 1)
            if end == -1:
                parts.append(text[idx + 1:])
                break
            parts.append(text[idx + 1: end])
            idx = end + 1
        else:
            end = idx
            while end < length and not text[end].isspace():
                end += 1
            parts.append(text[idx:end])
            idx = end
    exe_part = parts[0] if len(parts) >= 1 else ""
    script_part = parts[1] if len(parts) >= 2 else ""
    return exe_part, script_part


def is_command_healthy(
    command: Optional[str],
    expected_script: Optional[str] = None,
) -> bool:
    """Kontrollerar att både Python-tolk och skript i autostart-kommandot finns."""
    if not command or not command.strip():
        return False
    exe_str, script_str = split_autostart_command(command)
    if not exe_str or not script_str:
        return False
    exe_path = Path(exe_str)
    script_path = Path(script_str)
    if _is_windowsapps_stub(exe_path) or _is_venv_executable(exe_path) or not exe_path.is_file():
        return False
    if not script_path.is_file():
        return False
    if expected_script:
        try:
            exp_norm = os.path.normcase(str(Path(expected_script).resolve()))
            cur_norm = os.path.normcase(str(script_path.resolve()))
            if exp_norm != cur_norm:
                return False
        except OSError:
            return False
    return True


def _build_startup_vbs_content(pythonw_path: str, script_path: str) -> str:
    """Bygger en ren ASCII .vbs-startare för Windows Startup-mapp."""
    parent_dir = str(Path(script_path).parent)
    py_escaped = pythonw_path.replace('"', "")
    sc_escaped = script_path.replace('"', "")
    dir_escaped = parent_dir.replace('"', "")
    return (
        "' Autostart launcher for Parmetikett Generator (no console)\r\n"
        "Option Explicit\r\n"
        "Dim sh\r\n"
        'Set sh = CreateObject("WScript.Shell")\r\n'
        f'sh.CurrentDirectory = "{dir_escaped}"\r\n'
        f'sh.Run """{py_escaped}"" ""{sc_escaped}""", 0, False\r\n'
        f"' CMD: \"{py_escaped}\" \"{sc_escaped}\"\r\n"
    )


def _read_startup_vbs_command(vbs_file: Path) -> Optional[str]:
    """Läser ut målkommandot ur vår Startup-mapp .vbs-fil."""
    try:
        if not vbs_file.is_file():
            return None
        for line in vbs_file.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("' CMD: "):
                return line[len("' CMD: "):].strip()
        return f'"wscript.exe" "{vbs_file}"'
    except OSError:
        return None


def _remove_startup_folder_artifacts(startup_dir: Optional[Path] = None) -> bool:
    """Tar bort ev. Startup-mapp-filer så inga dubbletter eller rester ligger kvar."""
    vbs_path = startup_folder_vbs_path(startup_dir)
    if vbs_path is None:
        return False
    ok = True
    for suffix in (".vbs", ".cmd", ".bat"):
        candidate = vbs_path.with_suffix(suffix)
        try:
            if candidate.is_file():
                candidate.unlink()
        except OSError:
            ok = False
    return ok


def enable_autostart(
    script_path: Optional[str] = None,
    python_exe: Optional[str] = None,
    winreg_module: Optional[Any] = None,
    startup_dir: Optional[Path] = None,
) -> bool:
    """Slår PÅ autostart vid inloggning och verifierar att posten är läsbar.

    1. Försöker skriva till ``HKCU\\…\\CurrentVersion\\Run`` och verifierar
       med ``QueryValueEx`` att exakt samma kommando kan läsas tillbaka.
       Lyckas det tas ev. Startup-mapp-dubblett bort.
    2. Om registret nekas (GPO/behörighet) och Windows Startup-mapp finns
       skapas i stället en dold ``.vbs``-startare i Startup-mappen.
    """
    winreg = winreg_module if winreg_module is not None else _winreg_module()
    effective_startup = (
        Path(startup_dir)
        if startup_dir is not None
        else (_default_windows_startup_dir() if winreg_module is None else None)
    )
    if winreg is None and effective_startup is None:
        print("[Autostart] Endast Windows stöds — autostart avslagen.")
        return False

    resolved_script = str(
        Path(
            script_path
            or (Path(__file__).resolve().parent.parent / "folder.py")
        )
    )
    resolved_pyw = resolve_pythonw(python_exe)
    command = f'"{resolved_pyw}" "{resolved_script}"'

    # 1) Primärt: Windows-registret (HKCU\…\Run) + read-back-verifiering
    if winreg is not None:
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE
            ) as key:
                winreg.SetValueEx(
                    key, APP_VALUE_NAME, 0, winreg.REG_SZ, command
                )
            # Read-back-verifiering (om QueryValueEx finns på modulen)
            if hasattr(winreg, "QueryValueEx"):
                with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ
                ) as rkey:
                    read_back, _t = winreg.QueryValueEx(rkey, APP_VALUE_NAME)
                if str(read_back) != command:
                    raise OSError("Read-back-verifiering av Run-nyckeln avvek.")
            # Undvik dubbelstart om en äldre fallback låg i Startup-mappen
            if effective_startup is not None:
                _remove_startup_folder_artifacts(effective_startup)
            return True
        except Exception as exc:
            print(f"[Autostart] Register-autostart misslyckades: {exc}")

    # 2) Fallback: Windows Startup-mapp (%APPDATA%\…\Startup\ParmetikettGenerator.vbs)
    if effective_startup is not None:
        vbs_file = startup_folder_vbs_path(effective_startup)
        if vbs_file is not None:
            try:
                vbs_file.parent.mkdir(parents=True, exist_ok=True)
                content = _build_startup_vbs_content(
                    resolved_pyw, resolved_script
                )
                tmp = vbs_file.with_name(f"{vbs_file.name}.{os.getpid()}.tmp")
                tmp.write_text(content, encoding="ascii")
                os.replace(tmp, vbs_file)
                return vbs_file.is_file() and vbs_file.stat().st_size > 0
            except Exception as exc:
                print(f"[Autostart] Startup-mapp-fallback misslyckades: {exc}")

    return False


def disable_autostart(
    winreg_module: Optional[Any] = None,
    startup_dir: Optional[Path] = None,
) -> bool:
    """Slår AV autostart (rensar både Run-registret och ev. Startup-mapp-fil)."""
    winreg = winreg_module if winreg_module is not None else _winreg_module()
    effective_startup = (
        Path(startup_dir)
        if startup_dir is not None
        else (_default_windows_startup_dir() if winreg_module is None else None)
    )
    if winreg is None and effective_startup is None:
        print("[Autostart] Endast Windows stöds.")
        return False

    reg_ok = True
    if winreg is not None:
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE
            ) as key:
                winreg.DeleteValue(key, APP_VALUE_NAME)
        except FileNotFoundError:
            reg_ok = True  # redan borta = mål uppnått
        except Exception as exc:
            print(f"[Autostart] Kunde inte ta bort autostart ur registret: {exc}")
            reg_ok = False

    had_startup_artifact = False
    folder_ok = True
    if effective_startup is not None:
        vbs_check = startup_folder_vbs_path(effective_startup)
        had_startup_artifact = bool(vbs_check is not None and vbs_check.is_file())
        folder_ok = _remove_startup_folder_artifacts(effective_startup)

    if reg_ok and folder_ok:
        return True
    if (
        had_startup_artifact
        and folder_ok
        and not is_autostart_enabled(
            winreg_module=winreg, startup_dir=effective_startup
        )
    ):
        return True
    return False


def is_autostart_enabled(
    winreg_module: Optional[Any] = None,
    startup_dir: Optional[Path] = None,
) -> bool:
    """True om autostart finns i registret eller i Windows Startup-mapp."""
    winreg = winreg_module if winreg_module is not None else _winreg_module()
    if winreg is not None:
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ
            ) as key:
                val, _t = winreg.QueryValueEx(key, APP_VALUE_NAME)
            if str(val or "").strip():
                return True
        except Exception:
            pass

    effective_startup = (
        Path(startup_dir)
        if startup_dir is not None
        else (_default_windows_startup_dir() if winreg_module is None else None)
    )
    if effective_startup is not None:
        vbs_file = startup_folder_vbs_path(effective_startup)
        if vbs_file is not None and vbs_file.is_file():
            return True
    return False


def get_autostart_command(
    winreg_module: Optional[Any] = None,
    startup_dir: Optional[Path] = None,
) -> Optional[str]:
    """Det sparade autostart-kommandot (ur registret eller Startup-mappen)."""
    winreg = winreg_module if winreg_module is not None else _winreg_module()
    if winreg is not None:
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ
            ) as key:
                value, _type = winreg.QueryValueEx(key, APP_VALUE_NAME)
            if str(value or "").strip():
                return str(value)
        except Exception:
            pass

    effective_startup = (
        Path(startup_dir)
        if startup_dir is not None
        else (_default_windows_startup_dir() if winreg_module is None else None)
    )
    if effective_startup is not None:
        vbs_file = startup_folder_vbs_path(effective_startup)
        if vbs_file is not None:
            return _read_startup_vbs_command(vbs_file)
    return None


def verify_and_heal_autostart(
    app_root: Optional[Path] = None,
    *,
    desired_enabled: Optional[bool] = None,
    python_exe: Optional[str] = None,
    winreg_module: Optional[Any] = None,
    startup_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Verifierar och självläker autostart så den alltid fungerar till 100 %.

    Åtgärdar automatiskt:
      • Flyttad programmapp (``folder.py`` på ny sökväg)
      • Uppgraderad/flyttad Python-tolk (gammal ``pythonw.exe`` borta)
      • Rensad Run-nyckel efter Windows-uppdatering eller datorbyte när
        ``desired_enabled=True`` i ``settings.json``
      • Dubblett om både Run-nyckel och Startup-mapp råkar finnas samtidigt
    """
    root = Path(app_root or Path(__file__).resolve().parent.parent)
    expected_script = str((root / "folder.py").resolve())
    winreg = winreg_module if winreg_module is not None else _winreg_module()
    effective_startup = (
        Path(startup_dir)
        if startup_dir is not None
        else (_default_windows_startup_dir() if winreg_module is None else None)
    )
    if winreg is None and effective_startup is None:
        return {
            "ok": True,
            "supported": False,
            "enabled": False,
            "healed": False,
            "reason": "unsupported_platform",
            "command": None,
        }

    # Rensa dubblett om både register och Startup-mapp existerar samtidigt
    healed_steps: List[str] = []
    reg_cmd = (
        get_autostart_command(winreg_module=winreg, startup_dir=None)
        if winreg is not None else None
    )
    vbs_path = (
        startup_folder_vbs_path(effective_startup)
        if effective_startup is not None else None
    )
    if reg_cmd and vbs_path is not None and vbs_path.is_file():
        _remove_startup_folder_artifacts(effective_startup)
        healed_steps.append("rensade dubblett i Autostart-mappen")

    currently_enabled = is_autostart_enabled(
        winreg_module=winreg, startup_dir=effective_startup
    )
    current_cmd = get_autostart_command(
        winreg_module=winreg, startup_dir=effective_startup
    )

    should_be_enabled = (
        bool(desired_enabled) if desired_enabled is not None else currently_enabled
    )

    if not should_be_enabled and not currently_enabled:
        return {
            "ok": True,
            "supported": True,
            "enabled": False,
            "healed": bool(healed_steps),
            "reason": "; ".join(healed_steps) or "disabled",
            "command": None,
        }

    # Om användaren stängt av autostart i settings men post saknas eller ligger kvar:
    # OBS: om currently_enabled är True men desired_enabled är None (eller True)
    # ska vi verifiera hälsan på kommandot!
    if currently_enabled or should_be_enabled:
        if not currently_enabled or not is_command_healthy(
            current_cmd, expected_script=expected_script
        ):
            ok = enable_autostart(
                script_path=expected_script,
                python_exe=python_exe,
                winreg_module=winreg,
                startup_dir=effective_startup,
            )
            new_cmd = get_autostart_command(
                winreg_module=winreg, startup_dir=effective_startup
            )
            if ok:
                healed_steps.append(
                    "återställde/uppdaterade autostart till aktuell Python & programmapp"
                )
            return {
                "ok": ok,
                "supported": True,
                "enabled": is_autostart_enabled(
                    winreg_module=winreg, startup_dir=effective_startup
                ),
                "healed": bool(healed_steps),
                "reason": "; ".join(healed_steps) or ("ok" if ok else "enable_failed"),
                "command": new_cmd,
            }

    return {
        "ok": True,
        "supported": True,
        "enabled": True,
        "healed": bool(healed_steps),
        "reason": "; ".join(healed_steps) or "healthy",
        "command": current_cmd,
    }


# ──────────────────────────────────────────────────────────
# 100 % SÄKER AUTOMATISK OMSTART EFTER UPPDATERING
# ──────────────────────────────────────────────────────────

def build_restart_popen_kwargs(
    cwd: Path,
    platform_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Bygger Popen-argument som gör den nya appinstansen helt fristående
    från den gamla processen och garanterat utan terminalfönster (§9)."""
    plat = platform_name or sys.platform
    clean_env = dict(os.environ)
    for var in ("VIRTUAL_ENV", "VIRTUAL_ENV_PROMPT", "CONDA_PREFIX", "PYTHONHOME"):
        clean_env.pop(var, None)
    clean_env["PARM_BOOTSTRAPPED"] = "1"
    kwargs: Dict[str, Any] = {
        "cwd": str(cwd),
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
        "env": clean_env,
    }
    if plat.startswith("win"):
        detached = getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
        new_group = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
        no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        kwargs["creationflags"] = detached | new_group | no_window
    else:
        kwargs["start_new_session"] = True
    return kwargs


def build_restart_candidates(
    script_path: Path,
    *,
    extra_args: Optional[List[str]] = None,
    python_exe: Optional[str] = None,
    platform_name: Optional[str] = None,
) -> List[List[str]]:
    """Ordnad lista av kommandokandidater för säker omstart."""
    plat = platform_name or sys.platform
    script = Path(script_path).resolve()
    args = list(extra_args or [])
    primary_exe = resolve_pythonw(python_exe)
    candidates: List[List[str]] = [[primary_exe, str(script), *args]]

    if plat.startswith("win"):
        # Fallback 1: systemets python.exe bredvid pythonw.exe (aldrig .venv)
        raw_sys = str(
            python_exe
            or getattr(sys, "_base_executable", "")
            or sys.executable
        )
        if raw_sys and os.path.normcase(raw_sys) != os.path.normcase(primary_exe):
            if not _is_windowsapps_stub(Path(raw_sys)) and not _is_venv_executable(Path(raw_sys)):
                candidates.append([raw_sys, str(script), *args])
        # Fallback 2: Windows Python Launcher utan konsol (C:\Windows\pyw.exe)
        candidates.append(["pyw.exe", "-3", str(script), *args])
        # Fallback 3: Starta_Parmetikett.vbs via wscript //B
        vbs_launcher = script.parent / "Starta_Parmetikett.vbs"
        if vbs_launcher.is_file():
            candidates.append(["wscript.exe", "//B", str(vbs_launcher)])

    return candidates


def restart_application(
    script_path: Optional[Path] = None,
    *,
    extra_args: Optional[List[str]] = None,
    python_exe: Optional[str] = None,
    popen_fn: Callable[..., Any] = subprocess.Popen,
    platform_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Startar en ny, helt fristående instans av appen med automatisk fallback.

    Returnerar ``{"ok": bool, "cmd": list[str], "pid": int | None, "fel": str}``.
    """
    script = Path(
        script_path or (Path(__file__).resolve().parent.parent / "folder.py")
    ).resolve()
    cwd = script.parent
    kwargs = build_restart_popen_kwargs(cwd, platform_name=platform_name)
    candidates = build_restart_candidates(
        script,
        extra_args=extra_args,
        python_exe=python_exe,
        platform_name=platform_name,
    )

    errors: List[str] = []
    for cmd in candidates:
        try:
            proc = popen_fn(cmd, **kwargs)
            poll_fn = getattr(proc, "poll", None)
            exit_code = poll_fn() if callable(poll_fn) else None
            if exit_code is not None and exit_code != 0:
                errors.append(f"{cmd[0]} avslutades direkt med kod {exit_code}")
                continue
            return {
                "ok": True,
                "cmd": cmd,
                "pid": getattr(proc, "pid", None),
                "fel": "",
            }
        except Exception as exc:
            errors.append(f"{cmd[0]}: {exc}")

    return {
        "ok": False,
        "cmd": [],
        "pid": None,
        "fel": "; ".join(errors) or "Kunde inte starta om appen.",
    }


__all__ = [
    "RUN_KEY_PATH",
    "APP_VALUE_NAME",
    "STARTUP_VBS_NAME",
    "startup_folder_vbs_path",
    "resolve_pythonw",
    "build_autostart_command",
    "split_autostart_command",
    "is_command_healthy",
    "enable_autostart",
    "disable_autostart",
    "is_autostart_enabled",
    "get_autostart_command",
    "verify_and_heal_autostart",
    "build_restart_popen_kwargs",
    "build_restart_candidates",
    "restart_application",
]
