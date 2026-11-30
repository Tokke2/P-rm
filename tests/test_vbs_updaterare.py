"""Tester för Uppdaterare.vbs (v1.14.2) — dubbelklicks-updaterare när
appen ej startar: kör updateraren dolt, loggar till Loggar\\, startar
appen vid lyckad uppdatering, visar loggen vid fel."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VBS = ROOT / "Uppdaterare.vbs"


def _code_lines(text: str) -> list[str]:
    """Alla rader UTOM kommentarer (wscript-kommentarer börjar med ')."""
    return [
        line for line in text.splitlines()
        if line.strip() and not line.strip().startswith("'")
    ]


class VbsUpdaterareTests(unittest.TestCase):
    def setUp(self) -> None:
        self.assertTrue(VBS.is_file(), "Uppdaterare.vbs saknas i roten")
        self.text = VBS.read_text(encoding="utf-8")

    def test_string_literals_are_ascii(self) -> None:
        # wscript läser .vbs som ANSI: åäö i strängar blir brutna tecken.
        # Kommentarer får ha åäö (kosmetiskt), KOD-rader måste vara ASCII.
        for line in _code_lines(self.text):
            try:
                line.encode("ascii")
            except UnicodeEncodeError:
                self.fail(f"icke-ASCII i kodrad: {line!r}")

    def test_calls_updater_hidden_and_waits(self) -> None:
        self.assertIn("Script\\updater.py", self.text)
        self.assertIn('sh.Run(cmd, 0, True)', self.text)
        self.assertIn('Array("python", "py -3")', self.text)
        self.assertIn("sh.CurrentDirectory = katalog", self.text)
        self.assertIn("Option Explicit", self.text)

    def test_log_to_loggar_and_notepad_on_failure(self) -> None:
        self.assertIn("Loggar\\vbs_updaterare.log", self.text)
        self.assertIn('sh.Run "notepad.exe', self.text)
        self.assertIn("Python was not found", self.text)
        self.assertIn("ModuleNotFoundError", self.text)
        self.assertIn("python -m pip install -r requirements.txt", self.text)

    def test_starts_app_on_success(self) -> None:
        # HÅRD regel §2b: omstart/start efter uppdatering — pythonw, dolt
        self.assertIn('pythonw.exe """ & katalog & "\\folder.py"""',
                      self.text)
        self.assertIn(", 0, False", self.text)
        self.assertIn("Uppdatering klar!", self.text)

    def test_updater_exit_codes(self) -> None:
        # VBS branches på exitkod — updateraren MÅSTE ge 0 vid ok, 1 vid fel
        src = (ROOT / "Script" / "updater.py").read_text(encoding="utf-8")
        self.assertIn('sys.exit(0 if _result.get("ok") else 1)', src)

    def test_tracked_and_not_ignored(self) -> None:
        tracked = subprocess.run(
            ["git", "ls-files", "Uppdaterare.vbs"], cwd=ROOT,
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        self.assertEqual(tracked, "Uppdaterare.vbs")  # med i release
        ignored = subprocess.run(
            ["git", "check-ignore", "Uppdaterare.vbs"], cwd=ROOT,
            capture_output=True, text=True,
        )
        self.assertNotEqual(ignored.returncode, 0)  # EJ gitignored


if __name__ == "__main__":
    unittest.main()
