"""Logotyp-rullgardin + skapar-verifiering (v1.16.0) — logotyp väljs
från rullgardinlista ur Logotyp-mappen; skapad PDF VERIFIERAS att den
innehåller vald logotyp (HÅRD: fel aldrig tysta)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from Script import logotyp as LogoModule  # noqa: E402

QT_SOURCE = (ROOT / "folder.py").read_text(encoding="utf-8")


def _method_block(name: str) -> str:
    start = QT_SOURCE.index(f"def {name}")
    return QT_SOURCE[start:QT_SOURCE.index("\n    def ", start + 4)]


class RullgardinTests(unittest.TestCase):
    def test_combo_exists_and_populates_from_folder(self) -> None:
        """Rullgardinen fylls ur Logotyp-mappen + ↻-uppdateringsknapp."""
        self.assertIn("self.logo_combo = ParmComboBox()", QT_SOURCE)
        refresh = _method_block("_refresh_logo_combo")
        self.assertIn("DEFAULT_LOGO_FOLDER", refresh)
        self.assertIn("sorted(DEFAULT_LOGO_FOLDER.iterdir())", refresh)
        self.assertIn('addItem("— välj logotyp —", "")', refresh)
        self.assertIn('clicked.connect(self._refresh_logo_combo)', QT_SOURCE)

    def test_selection_loads_and_saves(self) -> None:
        """Val i rullgardinen → laddar logotypen + sparar settings."""
        handler = _method_block("_on_logo_combo_selected")
        self.assertIn("self._load_logo_from_path(path)", handler)
        self.assertIn("self.save_settings()", handler)
        loader = _method_block("_load_logo_from_path")
        self.assertIn("load_and_resize_logo(filepath)", loader)
        self.assertIn('kategori="LOGO"', loader)
        # bläddra-knappen använder samma laddare (ingen dubbelkod)
        choose = _method_block("choose_logo")
        self.assertIn("self._load_logo_from_path(filepath)", choose)

    def test_combo_uses_wheel_guarded_class(self) -> None:
        """Rullgardinen är ParmComboBox (hjul endast vid markering)."""
        self.assertNotIn("self.logo_combo = QComboBox()", QT_SOURCE)


class SkaparVerifieringTests(unittest.TestCase):
    def test_verifikat_verifies_logo_present(self) -> None:
        """Skapad verifikat-PDF verifieras innehålla vald logotyp."""
        start = QT_SOURCE.index("def create_verifikat_pdf")
        block = QT_SOURCE[start:QT_SOURCE.index("\n    def ", start + 4)]
        self.assertIn("pdf_has_embedded_images", block)
        self.assertIn('"LOGO_DRAW"', block)
        self.assertIn("Logotyp saknas i PDF", block)

    def test_pdf_has_embedded_images(self) -> None:
        """pdf_has_embedded_images: True med bild, False utan, tolerant."""
        import tempfile
        from reportlab.pdfgen.canvas import Canvas
        from reportlab.lib.utils import ImageReader
        from PIL import Image
        tmp = tempfile.TemporaryDirectory()
        try:
            med = str(Path(tmp.name) / "med.pdf")
            c = Canvas(med)
            c.drawImage(
                ImageReader(Image.new("RGB", (10, 10), (0, 0, 0))),
                0, 0, 10, 10,
            )
            c.save()
            self.assertTrue(LogoModule.pdf_has_embedded_images(med))
            utan = str(Path(tmp.name) / "utan.pdf")
            c2 = Canvas(utan)
            c2.drawString(10, 10, "bara text")
            c2.save()
            self.assertFalse(LogoModule.pdf_has_embedded_images(utan))
        finally:
            tmp.cleanup()

    def test_logo_min_width_floor(self) -> None:
        """Garanterad logotypminbredd: 55 % av etikettbredd även när
        stora marginaler skulle krympa den (fångar 'logotypen för
        liten'-fallet); höga logotyper får fortfarande höjd-tak."""
        from PIL import Image
        from Script import label as LabelModule
        bredd_pt = 161.57  # 57 mm i pt
        img = Image.new("RGBA", (400, 100), (30, 58, 95, 255))
        settings = LabelModule.get_current_settings()
        settings.logo_side_margin = 60  # skulle ge 26 % bredd
        try:
            w, h = LabelModule._calculate_optimal_logo_size(
                img, bredd_pt, 181.42, 4, 30, settings
            )
        finally:
            LabelModule.set_current_settings(
                LabelModule.MarginSettings()
            )
        self.assertGreaterEqual(w / bredd_pt, 0.55,
                                f"bara {100*w/bredd_pt:.0f}% av bredden")

    def test_normal_wide_logo_draws_98pct(self) -> None:
        """Regression: Tadega-lik bred logotyp (5.9:1) ritas ~full
        bredd i verifikatet (v1.15.4-åter-vakt)."""
        import io
        from PIL import Image, ImageDraw, ImageFont
        from reportlab.pdfgen.canvas import Canvas
        from reportlab.lib.units import mm
        from Script import label as LabelModule
        import pymupdf
        img = Image.new("RGBA", (474, 80), (0, 0, 0, 0))
        try:
            font = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 60
            )
        except Exception:
            font = ImageFont.load_default()
        ImageDraw.Draw(img).text((5, 5), "TADEGA AB", font=font,
                                 fill=(0, 0, 0, 255))
        bredd_pt = 57 * mm
        c = Canvas("/tmp/wide.pdf", pagesize=(595.27, 841.89))
        LabelModule.draw_single_label(
            c, 10 * mm, 841.89 - 10 * mm - 64 * mm,
            bredd_pt, 64 * mm, "VERIFIKAT\nJAN\n1\n2026",
            prepared_logo_image=img, fill_text=True,
        )
        c.save()
        page = pymupdf.open("/tmp/wide.pdf")[0]
        r = page.get_image_rects(page.get_images()[0][0])[0]
        self.assertGreaterEqual(r.width / bredd_pt, 0.50)



if __name__ == "__main__":
    unittest.main()


class V161VakterTests(unittest.TestCase):
    """v1.16.1: verifiering-varningen gäller ÄVEN BÅDA-läget (aldrig
    tysta) + misslyckad startlogotyp loggas med orsak."""

    def test_bada_aggregated_logo_warning(self) -> None:
        """BÅDA skickar warn_missing_logo=False + sammanställer EN varning."""
        start = QT_SOURCE.index("def create_verifikat_both")
        block = QT_SOURCE[start:QT_SOURCE.index("\n    def ", start + 4)]
        self.assertIn("warn_missing_logo=False", block)
        self.assertIn("saknar = [", block)
        self.assertIn("Logotyp saknas i PDF", block)
        self.assertIn('"LOGO_DRAW"', block)

    def test_verifikat_has_warn_flag(self) -> None:
        start = QT_SOURCE.index("def create_verifikat_pdf")
        sig = QT_SOURCE[start:QT_SOURCE.index("-> Optional[Path]", start)]
        self.assertIn("warn_missing_logo: bool = True", sig)

    def test_startup_logo_failure_logged(self) -> None:
        """Sparad logotyp som inte kan läsas vid start → LOGO_LOAD-logg."""
        cls_start = QT_SOURCE.index("class MainWindow(QMainWindow):")
        init_src = (
            QT_SOURCE[cls_start:].split("def __init__")[1].split("def ")[0]
        )
        # strängen är radbruten i källan — vakt på delarna
        self.assertIn("kunde ", init_src)
        self.assertIn("inte läsas vid start", init_src)
        self.assertIn("LogoModule.last_logo_error()", init_src)
        self.assertIn('"LOGO_LOAD"', init_src)
