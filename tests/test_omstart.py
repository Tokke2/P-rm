"""Tester för v1.14.0: automatisk omstart efter alla uppdateringar (HÅRD
regel) + starta ALLTID minimerad i tray (default True)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Script import settings_store  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
QT_SOURCE = (ROOT / "folder.py").read_text(encoding="utf-8")


class AutoOmstartTests(unittest.TestCase):
    def test_restart_method_exists(self) -> None:
        self.assertIn("def _restart_app", QT_SOURCE)
        # v1.14.1: Popen + quit (robustare på Windows än os.execv)
        self.assertIn("subprocess.Popen(", QT_SOURCE)
        self.assertIn("QApplication.quit()", QT_SOURCE)
        self.assertIn("Omstart efter uppdatering", QT_SOURCE)

    def test_manual_update_restarts(self) -> None:
        """Efter OK-dialog vid lyckad manuell uppdatering → _restart_app."""
        block = QT_SOURCE.split("def _show_update_result")[1].split("\n    def ")[0]
        self.assertIn("self._restart_app()", block)
        self.assertIn("startas om automatiskt", block)

    def test_auto_update_restarts(self) -> None:
        """00:00-auto-uppdatering: notis → omstart (ingen manuell prompt)."""
        block = QT_SOURCE.split("def _poll_auto_update")[1].split("\n    # ")[0]
        self.assertIn("startar om automatiskt", block)
        self.assertIn("QTimer.singleShot(3000, self._restart_app)", block)
        self.assertIn("return", block)  # schemar inte om — nya instansen gör det


class StartMinimeradDefaultTests(unittest.TestCase):
    def test_default_is_true(self) -> None:
        """'starta alltid minimerat' — default True (HÅRD regel)."""
        self.assertIs(
            settings_store.DEFAULT_SETTINGS.get("start_minimized"), True
        )

    def test_graceful_fallback_still_there(self) -> None:
        """Utan tray startar fönstret normalt (window.show() kvar)."""
        self.assertIn("window.show()", QT_SOURCE)
        self.assertIn('getattr(window, "tray", None) is not None', QT_SOURCE)


class BulletproofRestartV1192Tests(unittest.TestCase):
    """v1.19.2: 100 % driftsäker automatisk omstart efter uppdatering."""

    def test_popen_kwargs_detached_without_console(self) -> None:
        import subprocess
        from Script import autostart

        win_kw = autostart.build_restart_popen_kwargs(
            ROOT, platform_name="win32"
        )
        self.assertEqual(win_kw["stdin"], subprocess.DEVNULL)
        self.assertEqual(win_kw["stdout"], subprocess.DEVNULL)
        self.assertEqual(win_kw["stderr"], subprocess.DEVNULL)
        self.assertTrue(win_kw["close_fds"])
        flags = win_kw["creationflags"]
        self.assertTrue(flags & 0x00000008)  # DETACHED_PROCESS
        self.assertTrue(flags & 0x00000200)  # CREATE_NEW_PROCESS_GROUP
        self.assertTrue(flags & 0x08000000)  # CREATE_NO_WINDOW

        posix_kw = autostart.build_restart_popen_kwargs(
            ROOT, platform_name="linux"
        )
        self.assertTrue(posix_kw.get("start_new_session"))

    def test_restart_application_falls_back_when_primary_fails(self) -> None:
        from types import SimpleNamespace
        from Script import autostart

        calls: list[list[str]] = []

        def fake_popen(cmd, **_kw):
            calls.append(list(cmd))
            if len(calls) == 1:
                raise FileNotFoundError("pythonw saknas i PATH")
            if len(calls) == 2:
                # Simulerar MS Store-stub som dör direkt med kod 9009
                return SimpleNamespace(pid=111, poll=lambda: 9009)
            return SimpleNamespace(pid=4242, poll=lambda: None)

        res = autostart.restart_application(
            ROOT / "folder.py",
            extra_args=["--restarted-visible"],
            python_exe=r"C:\Missing\pythonw.exe",
            popen_fn=fake_popen,
            platform_name="win32",
        )
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["pid"], 4242)
        self.assertGreaterEqual(len(calls), 3)

    def test_restart_application_spawns_real_detached_process(self) -> None:
        import tempfile
        import time
        from Script import autostart

        with tempfile.TemporaryDirectory() as td:
            probe = Path(td) / "probe.py"
            marker = Path(td) / "alive.txt"
            probe.write_text(
                "from pathlib import Path\n"
                f"Path({str(marker)!r}).write_text('OK', encoding='utf-8')\n",
                encoding="utf-8",
            )
            res = autostart.restart_application(
                probe, python_exe=sys.executable
            )
            self.assertTrue(res["ok"], res)
            for _ in range(40):
                if marker.is_file():
                    break
                time.sleep(0.05)
            self.assertTrue(marker.is_file())
            self.assertEqual(marker.read_text(encoding="utf-8"), "OK")

    def test_close_event_and_visible_restart_guards_in_folder_py(self) -> None:
        self.assertIn('not getattr(self, "_is_restarting", False)', QT_SOURCE)
        self.assertIn('"--restarted-visible"', QT_SOURCE)
        self.assertIn("AutostartModule.restart_application(", QT_SOURCE)
        self.assertIn("self.tray.hide()", QT_SOURCE)

    def test_starta_vbs_pure_ascii_and_uses_system_python(self) -> None:
        starta = (ROOT / "Starta_Parmetikett.vbs").read_text(encoding="utf-8")
        uppd = (ROOT / "Uppdaterare.vbs").read_text(encoding="utf-8")
        for line in starta.splitlines():
            if line.strip() and not line.strip().startswith("'"):
                line.encode("ascii")  # får aldrig kasta UnicodeEncodeError
        for expected in (
            'procEnv("VIRTUAL_ENV") = ""',
            "pythonw.exe",
            "pyw.exe -3",
            r"\Programs\Python",
        ):
            self.assertIn(expected, starta, expected)
        # v1.22.0 HÅRD REGEL: använd alltid systemets Python — aldrig .venv i VBS-kod
        starta_code = "\n".join(
            l for l in starta.splitlines() if not l.strip().startswith("'")
        )
        uppd_code = "\n".join(
            l for l in uppd.splitlines() if not l.strip().startswith("'")
        )
        self.assertNotIn(r"\.venv\Scripts", starta_code)
        self.assertNotIn(r"\.venv\Scripts", uppd_code)


if __name__ == "__main__":
    unittest.main()
