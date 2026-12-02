"""Diagnostikrapport (v1.16.4) — all supportinfo i EN fil, UTAN känsliga
vägar; updater-manifestverifiering (sha256 mot RELEASE_MANIFEST.json)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from Script import diagnostik as DiagnostikModule  # noqa: E402
from Script import loggar as LoggModule  # noqa: E402
from Script import updater as UpdaterModule  # noqa: E402

QT_SOURCE = (ROOT / "folder.py").read_text(encoding="utf-8")


class RapportInnehallTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.logg = LoggModule.LogManager(Path(self.tmp.name))
        self.logg.log_app("App startad", kategori="START")
        self.logg.log_error("LOGO_LOAD", "Kunde inte läsa x.svg: ORSAK")
        self.logg.log_app("Verifikat skapad", kategori="PDF")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _rapport(self) -> str:
        return DiagnostikModule.build_diagnostic_report(
            installed_version="1.16.4",
            settings={
                "label_type": "rygg_tjock",
                "verifikat_per_month": 2,
                "gui_language": "sv",
            },
            logg=self.logg,
            logo_name="Tadega_AB.svg",
            inkscape_path="",
            export_folder="D:/Program/Pärm/export",
            logotyp_files=["Tadega_AB.svg (7 kB)", "Trasig.svg (1 kB)"],
        )

    def test_markers_present(self) -> None:
        text = self._rapport()
        for marker in (
            "PÄRMETIKETT-DIAGNOSTIK",
            "1.16.4",
            "Python:",
            "Bibliotek:",
            "INSTÄLLNINGAR",
            "label_type = rygg_tjock",
            "verifikat_per_month = 2",
            "=== LOGOTYP ===",
            "Tadega_AB.svg",
            "Inkscape: ej kopplad (valfri)",
            "=== AKTIVA FEL (felloggen) — 1 st ===",
            "LOGO_LOAD",
            "=== SENASTE LOGGRADER (",
            "DAGLOGGAR",
        ):
            self.assertIn(marker, text, marker)

    def test_no_sensitive_paths(self) -> None:
        """Känsliga vägar FÅR EJ finnas: bara filNAMN skickas in."""
        text = self._rapport()
        self.assertNotIn("C:\\Users", text)
        self.assertNotIn("last_logo_path", text)
        self.assertNotIn("window_geometry", text)

    def test_write_report_creates_file(self) -> None:
        path = DiagnostikModule.write_report(
            self._rapport(), Path(self.tmp.name) / "Loggar"
        )
        self.assertTrue(path.is_file())
        self.assertIn("diagnostik", path.parent.name)


class GuiVakterTests(unittest.TestCase):
    def test_button_and_method(self) -> None:
        self.assertIn('QPushButton("📋 Skapa diagnostikrapport")', QT_SOURCE)
        self.assertIn("clicked.connect(self.create_diagnostic_report)",
                      QT_SOURCE)
        method_start = QT_SOURCE.index("def create_diagnostic_report")
        block = QT_SOURCE[method_start:
                          QT_SOURCE.index("\n    def ", method_start + 4)]
        self.assertIn("settings.pop(\"last_logo_path\"", block)
        self.assertIn("settings.pop(\"window_geometry\"", block)
        self.assertIn("build_diagnostic_report(", block)
        self.assertIn("write_report(", block)
        self.assertIn("Diagnostikrapport skapad", block)

    def test_i18n_pair(self) -> None:
        self.assertIn('"📋 Skapa diagnostikrapport": "📋 Create diagnostics report"',
                      QT_SOURCE)


class ManifestVakterTests(unittest.TestCase):
    """v1.16.4: RELEASE_MANIFEST.json — updaterarkiv-integritet (sha256)."""

    def test_manifest_exists_and_matches_repo(self) -> None:
        """Manifestet MÅSTE matcha alla git-tracked filer — tvingar
        omgenerering vid varje release (annars failar testet)."""
        manifest = json.loads(
            (ROOT / "RELEASE_MANIFEST.json").read_text(encoding="utf-8")
        )
        tracked = sorted(
            subprocess.run(
                ["git", "ls-files"], cwd=ROOT, capture_output=True,
                text=True, check=True,
            ).stdout.splitlines()
        )
        for fil in tracked:
            if fil == "RELEASE_MANIFEST.json" or not fil.strip():
                continue
            self.assertIn(fil, manifest["sha256"], fil)
            self.assertEqual(
                manifest["sha256"][fil],
                UpdaterModule._hash_file(ROOT / fil),
                fil,
            )

    def test_version_field_matches(self) -> None:
        manifest = json.loads(
            (ROOT / "RELEASE_MANIFEST.json").read_text(encoding="utf-8")
        )
        version = (ROOT / "VERSION.txt").read_text(encoding="utf-8").strip()
        self.assertEqual(manifest["version"], version)

    def test_verify_repo_ok(self) -> None:
        ok, medd = UpdaterModule.verify_manifest(ROOT)
        self.assertTrue(ok, medd)

    def test_verify_detects_corruption(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        try:
            rot = Path(tmp.name)
            (rot / "a.txt").write_text("orig", encoding="utf-8")
            (rot / "b.txt").write_text("b", encoding="utf-8")
            (rot / "RELEASE_MANIFEST.json").write_text(
                json.dumps({"version": "test", "sha256": {
                    "a.txt": UpdaterModule._hash_file(rot / "a.txt"),
                    "b.txt": UpdaterModule._hash_file(rot / "b.txt"),
                }}),
                encoding="utf-8",
            )
            ok, _ = UpdaterModule.verify_manifest(rot)
            self.assertTrue(ok)
            # korrupt fil i arkivet
            (rot / "a.txt").write_text("ÄNDRAD!", encoding="utf-8")
            ok, medd = UpdaterModule.verify_manifest(rot)
            self.assertFalse(ok)
            self.assertIn("skadad", medd)
            # fil som saknas i arkivet
            (rot / "a.txt").write_text("orig", encoding="utf-8")
            (rot / "b.txt").unlink()
            ok, medd = UpdaterModule.verify_manifest(rot)
            self.assertFalse(ok)
            self.assertIn("saknas", medd)
        finally:
            tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
