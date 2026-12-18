"""Tester för v1.22.0: Systemets Python & autoinstallation/DLL-läkning av tillägg."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from Script import autostart as AutostartModule  # noqa: E402
from Script import tillagg as TillaggModule  # noqa: E402

QT_SOURCE = (ROOT / "folder.py").read_text(encoding="utf-8")


class SystemPythonResolutionTests(unittest.TestCase):
    def test_is_virtualenv_detects_venv_vs_system(self) -> None:
        self.assertTrue(
            TillaggModule.is_virtualenv(
                prefix=r"C:\Proj\.venv", base_prefix=r"C:\Python312"
            )
        )
        self.assertFalse(
            TillaggModule.is_virtualenv(
                prefix=r"C:\Python312", base_prefix=r"C:\Python312"
            )
        )

    def test_clean_system_env_strips_venv_variables_and_paths(self) -> None:
        dirty = {
            "VIRTUAL_ENV": r"C:\Proj\.venv",
            "VIRTUAL_ENV_PROMPT": "(.venv)",
            "PYTHONHOME": r"C:\BadHome",
            "PATH": (
                r"C:\Proj\.venv\Scripts;C:\Python312;C:\Python312\Scripts;"
                r"C:\Windows\System32"
            ),
        }
        cleaned = TillaggModule.clean_system_env(dirty)
        self.assertNotIn("VIRTUAL_ENV", cleaned)
        self.assertNotIn("VIRTUAL_ENV_PROMPT", cleaned)
        self.assertNotIn("PYTHONHOME", cleaned)
        self.assertNotIn(".venv", cleaned["PATH"])
        self.assertIn(r"C:\Python312", cleaned["PATH"])

    def test_resolve_system_python_ignores_active_venv_and_picks_system_exe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sys_dir = Path(tmp) / "SystemPython312"
            sys_dir.mkdir()
            sys_py = sys_dir / "python.exe"
            sys_pyw = sys_dir / "pythonw.exe"
            sys_py.write_bytes(b"MZ_REAL_PY")
            sys_pyw.write_bytes(b"MZ_REAL_PYW")

            venv_dir = Path(tmp) / ".venv" / "Scripts"
            venv_dir.mkdir(parents=True)
            venv_py = venv_dir / "python.exe"
            venv_py.write_bytes(b"MZ_VENV_PY")

            with (
                mock.patch.object(sys, "executable", str(venv_py)),
                mock.patch.object(sys, "_base_executable", str(sys_py), create=True),
                mock.patch.object(sys, "prefix", str(venv_dir.parent)),
                mock.patch.object(sys, "base_prefix", str(sys_dir)),
            ):
                resolved_cli = TillaggModule.resolve_system_python(
                    windowed=False, platform_name="win32"
                )
                resolved_gui = TillaggModule.resolve_system_python(
                    windowed=True, platform_name="win32"
                )
                autostart_pyw = AutostartModule.resolve_pythonw()

            self.assertEqual(resolved_cli, str(sys_py))
            self.assertEqual(resolved_gui, str(sys_pyw))
            self.assertEqual(autostart_pyw, str(sys_pyw))
            self.assertNotIn(".venv", autostart_pyw)

    def test_autostart_marks_venv_command_as_needing_heal_to_system_python(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            venv_pyw = Path(tmp) / ".venv" / "Scripts" / "pythonw.exe"
            venv_pyw.parent.mkdir(parents=True)
            venv_pyw.write_bytes(b"MZ")
            script = Path(tmp) / "folder.py"
            script.write_text("# app\n", encoding="utf-8")
            cmd = f'"{venv_pyw}" "{script}"'
            self.assertFalse(
                AutostartModule.is_command_healthy(cmd, expected_script=str(script))
            )


class DllSearchAndAutoInstallTests(unittest.TestCase):
    def test_prepare_windows_dll_search_paths_retains_handles_and_prepends_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bp = Path(tmp) / "Python312"
            for rel in (
                "Scripts",
                "DLLs",
                "Lib/site-packages/shiboken6",
                "Lib/site-packages/PySide6",
            ):
                (bp / rel).mkdir(parents=True)

            handles_created: list[str] = []

            def fake_add_dll(p: str):
                handles_created.append(p)
                return SimpleNamespace(path=p)

            old_path = os.environ.get("PATH", "")
            try:
                os.environ["PATH"] = r"C:\OldToolWithBadQt;C:\Windows\System32"
                added = TillaggModule.prepare_windows_dll_search_paths(
                    base_prefix=bp,
                    platform_name="win32",
                    add_dll_dir_fn=fake_add_dll,
                )
                self.assertGreaterEqual(len(added), 5)
                self.assertGreaterEqual(len(handles_created), 5)
                # PySide6 & shiboken6 ligger FÖRE gamla verktyg i PATH:
                new_path = os.environ["PATH"]
                self.assertLess(
                    new_path.find("PySide6"),
                    new_path.find("OldToolWithBadQt"),
                )
            finally:
                os.environ["PATH"] = old_path

    def test_probe_imports_distinguishes_missing_vs_dll_load_failed(self) -> None:
        def fake_import(name: str):
            if name == "PySide6.QtCore":
                raise ImportError(
                    "DLL load failed while importing QtCore: "
                    "Det går inte att hitta den angivna modulen."
                )
            if name == "fitz":
                raise ModuleNotFoundError("No module named 'fitz'")
            return object()

        res = TillaggModule.probe_imports_in_current_process(
            import_fn=fake_import
        )
        self.assertFalse(res["ok"])
        self.assertEqual([m for m, _s, _e in res["missing"]], ["fitz"])
        self.assertEqual(
            [m for m, _s, _e in res["dll_failed"]], ["PySide6.QtCore"]
        )

    def test_run_pip_install_falls_back_to_user_on_permission_denied(self) -> None:
        calls: list[list[str]] = []

        def fake_run(cmd, **_kw):
            calls.append(list(cmd))
            if "--version" in cmd:
                return SimpleNamespace(returncode=0, stdout="pip 24.0", stderr="")
            if "--user" not in cmd:
                return SimpleNamespace(
                    returncode=1,
                    stdout="",
                    stderr="ERROR: Could not install packages due to an OSError: [WinError 5] Access is denied",
                )
            return SimpleNamespace(
                returncode=0, stdout="Successfully installed PySide6", stderr=""
            )

        ok, out = TillaggModule.run_pip_install(
            r"C:\Python312\python.exe",
            ["PySide6>=6.6"],
            run_fn=fake_run,
            platform_name="win32",
        )
        self.assertTrue(ok, out)
        self.assertTrue(any("--user" in c for c in calls))

    def test_ensure_system_dependencies_heals_qtcore_dll_load_failed_via_msvc_runtime(self) -> None:
        """Simulerar exakt användarens Windows-fel:
        'DLL load failed while importing QtCore' -> läks av msvc-runtime."""
        with tempfile.TemporaryDirectory() as tmp:
            app_root = Path(tmp)
            pip_installed: list[str] = []
            msvc_installed = {"done": False}

            def fake_run(cmd, **_kw):
                if "-c" in cmd:
                    if not msvc_installed["done"]:
                        return SimpleNamespace(
                            returncode=1,
                            stdout="",
                            stderr=(
                                "ImportError: DLL load failed while importing QtCore: "
                                "Det går inte att hitta den angivna modulen."
                            ),
                        )
                    return SimpleNamespace(
                        returncode=0, stdout="IMPORTS_OK\n", stderr=""
                    )
                if "pip" in cmd and "--version" in cmd:
                    return SimpleNamespace(returncode=0, stdout="pip 25.0", stderr="")
                if "pip" in cmd and "install" in cmd:
                    pip_installed.extend(cmd)
                    if any("msvc-runtime" in arg for arg in cmd):
                        msvc_installed["done"] = True
                    return SimpleNamespace(returncode=0, stdout="OK", stderr="")
                return SimpleNamespace(returncode=0, stdout="", stderr="")

            res = TillaggModule.ensure_system_dependencies(
                app_root,
                python_exe=r"C:\Python312\python.exe",
                run_fn=fake_run,
                platform_name="win32",
                echo_console=False,
            )
            self.assertTrue(res["ok"], res)
            self.assertTrue(res["repaired_dll"])
            self.assertTrue(any("msvc-runtime" in x for x in pip_installed))
            self.assertTrue((app_root / "Loggar" / "tillagg_install.log").is_file())

    def test_ensure_system_dependencies_falls_back_to_compat_pyside6_when_needed(self) -> None:
        """Om även ominstallation av senaste PySide6 nekar DLL-laddning faller
        motorn automatiskt tillbaka till kompatibla PySide6 6.8/6.9 LTS."""
        with tempfile.TemporaryDirectory() as tmp:
            compat_installed = {"done": False}

            def fake_run(cmd, **_kw):
                if "-c" in cmd:
                    if compat_installed["done"]:
                        return SimpleNamespace(
                            returncode=0, stdout="IMPORTS_OK\n", stderr=""
                        )
                    return SimpleNamespace(
                        returncode=1,
                        stdout="",
                        stderr="ImportError: DLL load failed while importing QtCore",
                    )
                if "pip" in cmd and "install" in cmd:
                    if any("<6.10" in arg for arg in cmd):
                        compat_installed["done"] = True
                    return SimpleNamespace(returncode=0, stdout="OK", stderr="")
                return SimpleNamespace(returncode=0, stdout="pip 25.0", stderr="")

            res = TillaggModule.ensure_system_dependencies(
                Path(tmp),
                python_exe=r"C:\Python311\python.exe",
                run_fn=fake_run,
                platform_name="win32",
                echo_console=False,
            )
            self.assertTrue(res["ok"], res)
            self.assertTrue(compat_installed["done"])

    def test_folder_py_bootstraps_tillagg_before_importing_pyside6(self) -> None:
        pos_streams = QT_SOURCE.find("ensure_no_console_streams()")
        pos_boot = QT_SOURCE.find("TillaggModule.bootstrap_runtime(")
        pos_pyside = QT_SOURCE.find("from PySide6.QtCore import")
        self.assertGreater(pos_streams, 0)
        self.assertLess(pos_streams, pos_boot)
        self.assertLess(pos_boot, pos_pyside)


if __name__ == "__main__":
    unittest.main()
