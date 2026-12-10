"""Tester för v1.19.0 (Batch #5, förslag #2 och #3):
  • #2 Dubbelsidig rygglapp (fram- & insida med speglad A4-position)
  • #3 Lokal säkerhetskopiering i ett klick (ZIP export & återställning)
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import pymupdf
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from Script import (  # noqa: E402
    appbrand as BrandModule,
    ikoner as IkonerModule,
    label as LabelModule,
    lokal_backup as LokalBackupModule,
    settings_store as SettingsModule,
)

QT_SOURCE = (ROOT / "folder.py").read_text(encoding="utf-8")


class DubbelsidigRygglappTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        LabelModule.register_preferred_bold_font()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_mirror_x_for_duplex_aligns_edges_exactly(self) -> None:
        page_w = A4[0]
        w = 57 * mm
        x_front = 10 * mm
        x_back = LabelModule.mirror_x_for_duplex(x_front, w, page_w)
        # Framsidans avstånd från vänsterkant == baksidans avstånd från högerkant
        self.assertAlmostEqual(x_front, page_w - (x_back + w), places=4)
        # Och spegling av baksidan ger tillbaka exakt x_front
        self.assertAlmostEqual(
            LabelModule.mirror_x_for_duplex(x_back, w, page_w),
            x_front,
            places=4,
        )

    def test_duplex_pdf_renders_front_and_mirrored_back_with_content_list(self) -> None:
        assets = Path(self.tmp.name) / "assets"
        BrandModule.ensure_local_brand(assets)
        from Script import logotyp as LogoModule
        vlogo = LogoModule.load_vector_logo(str(assets / "app_logotyp.svg"))

        pdf_path = Path(self.tmp.name) / "dubbelsidig.pdf"
        page_w, page_h = A4
        w, h = 57 * mm, 64 * mm
        x_front = 10 * mm
        y = page_h - 10 * mm - h
        x_back = LabelModule.mirror_x_for_duplex(x_front, w, page_w)

        c = Canvas(str(pdf_path), pagesize=A4)
        LabelModule.draw_single_label(
            c, x_front, y, w, h,
            "BOKFÖRING\n2026",
            vector_logo=vlogo,
            fill_text=True,
            corner_marks=True,
        )
        c.showPage()
        LabelModule.draw_label_backside(
            c, x_back, y, w, h,
            "BOKFÖRING\n2026",
            "Kundfakturor jan–jun\nLeverantörsfakturor\nÅrsredovisning & bokslut",
            corner_marks=True,
        )
        c.save()

        doc = pymupdf.open(str(pdf_path))
        try:
            self.assertEqual(len(doc), 2)
            p_front, p_back = doc[0], doc[1]
            self.assertIn("BOKFÖRING", p_front.get_text())
            back_txt = p_back.get_text()
            self.assertIn("INNEHÅLL", back_txt)
            self.assertIn("Kundfakturor", back_txt)
            self.assertIn("Årsredovisning", back_txt)

            # Kontrollera att baksidestextens X-koordinater ligger på speglad högersida
            words = p_back.get_text("words")
            self.assertTrue(words)
            for x0, _y0, x1, _y1, word, *_rest in words:
                self.assertGreaterEqual(
                    x0, x_back - 1.0, f"{word!r} utanför vänster baksideskant"
                )
                self.assertLessEqual(
                    x1, x_back + w + 1.0, f"{word!r} utanför höger baksideskant"
                )
        finally:
            doc.close()

    def test_duplex_empty_backside_draws_handwriting_lines(self) -> None:
        pdf_path = Path(self.tmp.name) / "tom_baksida.pdf"
        c = Canvas(str(pdf_path), pagesize=A4)
        LabelModule.draw_label_backside(
            c, 100, 500, 57 * mm, 64 * mm,
            "AVTAL", "",
        )
        c.save()
        doc = pymupdf.open(str(pdf_path))
        try:
            p0 = doc[0]
            self.assertIn("INNEHÅLL", p0.get_text())
            self.assertIn("AVTAL", p0.get_text())
            # Minst 2 avdelarsegment + >=4 skrivlinjer = >=6 linje-drawings
            self.assertGreaterEqual(len(p0.get_drawings()), 6)
        finally:
            doc.close()


class LokalBackupZipTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.old_pc = Path(self.tmp.name) / "OldPC"
        self.new_pc = Path(self.tmp.name) / "NewPC"
        self.old_pc.mkdir()
        self.new_pc.mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_local_backup_roundtrip_across_computer_migration(self) -> None:
        (self.old_pc / "VERSION.txt").write_text("1.19.0\n", encoding="utf-8")
        (self.old_pc / "folder.py").write_text("# kod ska EJ med i backup\n", encoding="utf-8")
        old_logo = self.old_pc / "Logotyp" / "Exempel_Logga.svg"
        old_logo.parent.mkdir(parents=True)
        old_logo.write_text("<svg>VEKTOR</svg>", encoding="utf-8")

        prof = self.old_pc / "Profiler" / "Bokforing.json"
        prof.parent.mkdir(parents=True)
        prof.write_text('{"logo_side_margin": 6.0}', encoding="utf-8")

        (self.old_pc / "register.csv").write_text("pärm;kod\nA;A1-01\n", encoding="utf-8")
        (self.old_pc / "settings.json").write_text(
            json.dumps({
                "label_type": "rygg_smal",
                "duplex_backside": True,
                "last_logo_path": str(old_logo),
                "egen_nyckel": "flyttas_med",
            }),
            encoding="utf-8",
        )

        res = LokalBackupModule.create_local_backup(app_root=self.old_pc)
        self.assertTrue(res["ok"], res)
        zpath = Path(res["zip_path"])
        self.assertTrue(zpath.is_file())
        self.assertNotIn("folder.py", res["files"])
        self.assertIn("settings.json", res["files"])
        self.assertIn("Logotyp/Exempel_Logga.svg", res["files"])
        self.assertIn("Profiler/Bokforing.json", res["files"])
        self.assertIn("register.csv", res["files"])

        # Radera gamla datorns logotyp så omlänkningen på NewPC måste hitta den i NewPC!
        old_logo.unlink()

        # Återställ på NewPC
        rest = LokalBackupModule.restore_local_backup(zpath, app_root=self.new_pc)
        self.assertTrue(rest["ok"], rest)
        self.assertEqual(rest["restored_count"], 4)

        loaded = SettingsModule.load_settings(self.new_pc / "settings.json")
        self.assertEqual(loaded["label_type"], "rygg_smal")
        self.assertTrue(loaded["duplex_backside"])
        self.assertEqual(loaded["egen_nyckel"], "flyttas_med")
        # last_logo_path ska automatiskt ha länkats om till NewPC/Logotyp/Exempel_Logga.svg!
        self.assertEqual(
            Path(loaded["last_logo_path"]).resolve(),
            (self.new_pc / "Logotyp" / "Exempel_Logga.svg").resolve(),
        )

    def test_restore_blocks_traversal_code_injection_and_corrupt_hash(self) -> None:
        (self.new_pc / "folder.py").write_text("REN_KOD = True\n", encoding="utf-8")

        # 1) Försök injicera programkod (.py) via ZIP → nekas
        evil_code_zip = Path(self.tmp.name) / "evil_code.zip"
        with zipfile.ZipFile(evil_code_zip, "w") as zf:
            zf.writestr("folder.py", "ONDSKAFULL = True\n")
        r1 = LokalBackupModule.restore_local_backup(evil_code_zip, self.new_pc)
        self.assertFalse(r1["ok"])
        self.assertEqual(
            (self.new_pc / "folder.py").read_text(encoding="utf-8"),
            "REN_KOD = True\n",
        )

        # 2) Path traversal (../utanfor.json) → nekas
        trav_zip = Path(self.tmp.name) / "trav.zip"
        with zipfile.ZipFile(trav_zip, "w") as zf:
            zf.writestr("../utanfor.json", "{}")
        r2 = LokalBackupModule.restore_local_backup(trav_zip, self.new_pc)
        self.assertFalse(r2["ok"])

        # 3) Manipulerad fil som avviker från BACKUP_MANIFEST.json → nekas
        tamper_zip = Path(self.tmp.name) / "tamper.zip"
        with zipfile.ZipFile(tamper_zip, "w") as zf:
            zf.writestr("settings.json", '{"label_type": "rygg_smal"}')
            zf.writestr(
                LokalBackupModule.BACKUP_MANIFEST_NAME,
                json.dumps({"sha256": {"settings.json": "0" * 64}}),
            )
        r3 = LokalBackupModule.restore_local_backup(tamper_zip, self.new_pc)
        self.assertFalse(r3["ok"])
        self.assertFalse((self.new_pc / "settings.json").exists())

    def test_gui_and_settings_wire_duplex_and_backup(self) -> None:
        self.assertIn("duplex_backside", SettingsModule.DEFAULT_SETTINGS)
        self.assertFalse(SettingsModule.DEFAULT_SETTINGS["duplex_backside"])
        for expected in (
            "lokal_backup as LokalBackupModule",
            "duplex_gen_check",
            "duplex_check",
            "_on_duplex_toggled",
            "draw_label_backside",
            "mirror_x_for_duplex",
            "backup_local_data_clicked",
            "restore_local_backup_clicked",
            "Säkerhetskopiera lokal data (ZIP)",
            "Återställ lokal backup (ZIP)…",
        ):
            self.assertIn(expected, QT_SOURCE, expected)
        self.assertIn("backup_zip", IkonerModule.ICON_SVGS)
        self.assertIn("restore_zip", IkonerModule.ICON_SVGS)


if __name__ == "__main__":
    unittest.main()
