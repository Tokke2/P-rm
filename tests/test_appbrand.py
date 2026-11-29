"""Tester för appens brandfiler (v1.10.2): skapas LOKALT om de saknas,
skriver ALDRIG över befintliga filer, och repot/release innehåller inga
logotyper eller json-data (rent repo — användaren lägger in allt lokalt)."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Script import appbrand  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


class AppBrandTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.assets = Path(self.tmp.name) / "assets"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_creates_svg_when_missing(self) -> None:
        result = appbrand.ensure_local_brand(self.assets)
        self.assertTrue(result["app_logotyp.svg"])
        svg = (self.assets / "app_logotyp.svg").read_text(encoding="utf-8")
        self.assertIn("<svg", svg)
        self.assertIn("#1E3A5F", svg)  # brandfärgen

    def test_never_overwrites_existing_svg(self) -> None:
        """SKRIVER ALDRIG ÖVER: befintlig logotyp (användarens!) bevaras."""
        self.assets.mkdir(parents=True)
        svg_path = self.assets / "app_logotyp.svg"
        svg_path.write_text("MIN EGEN LOGOTYP", encoding="utf-8")
        result = appbrand.ensure_local_brand(self.assets)
        self.assertFalse(result["app_logotyp.svg"])
        self.assertEqual(svg_path.read_text(encoding="utf-8"), "MIN EGEN LOGOTYP")

    def test_idempotent(self) -> None:
        first = appbrand.ensure_local_brand(self.assets)
        second = appbrand.ensure_local_brand(self.assets)
        self.assertTrue(first["app_logotyp.svg"])
        self.assertFalse(second["app_logotyp.svg"])

    def test_png_icons_rendered_when_pymupdf_present(self) -> None:
        if __import__("Script.logotyp", fromlist=["_pymupdf_module"]) \
                ._pymupdf_module() is None:
            self.skipTest("PyMuPDF saknas i miljön")
        result = appbrand.ensure_local_brand(self.assets)
        self.assertTrue(result.get("app_logotyp_512.png"))
        self.assertTrue(result.get("app_logotyp_128.png"))
        png = (self.assets / "app_logotyp_512.png")
        self.assertGreater(png.stat().st_size, 500)
        # PNG börjar med PNG-magin (89504E47)
        self.assertEqual(png.read_bytes()[:4], b"\x89PNG")

    def test_svg_still_written_without_pymupdf(self) -> None:
        """SVG:n skrivs även om PNG-rendering inte kan ske (graciöst)."""
        import unittest.mock as mock
        with mock.patch.object(appbrand, "_LogoModule") as fake:
            fake._render_with_pymupdf.return_value = False
            result = appbrand.ensure_local_brand(self.assets)
        self.assertTrue(result["app_logotyp.svg"])
        self.assertFalse((self.assets / "app_logotyp_512.png").exists())


class RentRepoTests(unittest.TestCase):
    """Git/release ska INTE innehålla logotyper, json-data eller .pyc."""

    def _tracked(self) -> set:
        out = subprocess.run(
            ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True,
        )
        return set(out.stdout.splitlines())

    def test_no_logos_or_pyc_tracked(self) -> None:
        tracked = self._tracked()
        for path in tracked:
            self.assertFalse(
                path.startswith("assets/"),
                f"Logotypfil spårad i git: {path}",
            )
            self.assertNotIn("__pycache__", path, f".pyc spårad: {path}")

    def test_no_json_data_tracked(self) -> None:
        tracked = self._tracked()
        for path in tracked:
            if path.endswith(".py") or path == "requirements-dev.txt":
                continue
            self.assertNotIn("settings.json", path)

    def test_gitignore_covers_local_data(self) -> None:
        text = (ROOT / ".gitignore").read_text(encoding="utf-8")
        for pattern in (
            "assets/", "settings.json", "settings.json.bak",
            "settings.json.tmp", "Loggar/", "Logotyp/", "export/",
            "Profiler/", "Uppdatering_backup/",
        ):
            self.assertIn(pattern, text)

    def test_generated_brand_files_are_ignored(self) -> None:
        """Genererade brandfiler i assets/ är git-ignore:ade (check-ignore
        = de kan aldrig hamna i commits/releases)."""
        probe = ROOT / "assets" / "app_logotyp.svg"
        result = subprocess.run(
            ["git", "check-ignore", str(probe)], cwd=ROOT,
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, f"{probe} är inte ignore:ad")
        self.assertIn(str(probe), result.stdout)


if __name__ == "__main__":
    unittest.main()
