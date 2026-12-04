"""Tester för v1.17.0:
  • Bättre, skarpare logotyp v2 (aldrig svart gradient; namngivna lager;
    multi-size ikoner 16–512 px + äkta Windows .ico; används överallt)
  • Äkta redigerbar vektor för tryck: både tryckpaketet (SVG + CMYK-PDF)
    OCH direkt vektorritning (kurvor / PDF Form XObject) i etikett-,
    index-, verifikat- och arkivindex-PDF:er
  • Nya sammanhållna duotone-vektorikoner (Script/ikoner.py) i hela GUI:t
"""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import pymupdf
from PIL import Image
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from Script import (  # noqa: E402
    appbrand as BrandModule,
    arkivindex as ArkivindexModule,
    ikoner as IkonerModule,
    label as LabelModule,
    logotyp as LogoModule,
    skarm as SkarmModule,
    updater as UpdaterModule,
)

QT_SOURCE = (ROOT / "folder.py").read_text(encoding="utf-8")

# Den gamla v1-SVG:n (v1.10.2) vars SHA-256 ska uppgraderas automatiskt
_OLD_V1_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<!--
  Pärmetikett Generator — appens logotyp (vektor, redigerbar för tryck)
  Design: pärmrygg i djupblått med etikettfickor i vitt och orange
  accentflik. Skarpare/high-DPI: inbyggd som fönsterikon och kan användas
  som etikettlogotyp ("Använd appens logotyp" i GUI:t).
-->
<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512"
     viewBox="0 0 512 512">
  <title>Pärmetikett Generator</title>
  <defs>
    <linearGradient id="rygg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#1E3A5F"/>
      <stop offset="1" stop-color="#2C5282"/>
    </linearGradient>
  </defs>

  <!-- Pärmrygg -->
  <rect x="96" y="40" width="320" height="432" rx="28"
        fill="url(#rygg)"/>
  <!-- Ryggförstärkning -->
  <rect x="112" y="56" width="16" height="400" rx="8" fill="#16283F"/>

  <!-- Etikettfickor (vita, skarpa) -->
  <rect x="160" y="96"  width="216" height="64" rx="10" fill="#FFFFFF"/>
  <rect x="160" y="180" width="216" height="64" rx="10" fill="#FFFFFF"/>
  <rect x="160" y="264" width="216" height="64" rx="10" fill="#FFFFFF"/>

  <!-- Textlinjer i fickorna (ljusgrå, geometriska) -->
  <rect x="184" y="118" width="128" height="8"  rx="4" fill="#C4CFDA"/>
  <rect x="184" y="136" width="88"  height="8"  rx="4" fill="#DDE4EB"/>
  <rect x="184" y="202" width="150" height="8"  rx="4" fill="#C4CFDA"/>
  <rect x="184" y="220" width="96"  height="8"  rx="4" fill="#DDE4EB"/>
  <rect x="184" y="286" width="112" height="8"  rx="4" fill="#C4CFDA"/>
  <rect x="184" y="304" width="72"  height="8"  rx="4" fill="#DDE4EB"/>

  <!-- Orange accentflik (verifikat) -->
  <rect x="388" y="356" width="44" height="96" rx="10" fill="#F6A03C"/>

  <!-- Årtalsplatta längst ned -->
  <rect x="160" y="368" width="176" height="52" rx="10" fill="#F6A03C"/>
  <text x="248" y="406" font-family="DejaVu Sans, sans-serif"
        font-size="34" font-weight="bold" fill="#1E3A5F"
        text-anchor="middle">2026</text>
</svg>
"""


class BrandLogotypV2Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.assets = Path(self.tmp.name) / "assets"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_v2_svg_has_editable_layers_and_true_brand_colors(self) -> None:
        BrandModule.ensure_local_brand(self.assets)
        svg = (self.assets / "app_logotyp.svg").read_text(encoding="utf-8")
        root = ET.fromstring(svg)
        ids = {el.attrib.get("id") for el in root.iter() if "id" in el.attrib}
        for expected in (
            "lager-verifikat-flikar",
            "lager-parm-stomme",
            "lager-etikett-ficka",
            "lager-klippmarken",
            "lager-grepp-ring",
        ):
            self.assertIn(expected, ids)

        # P0-regression: pärmryggen får ALDRIG renderas kolsvart (0,0,0)
        with Image.open(self.assets / "app_logotyp_512.png") as im:
            r, g, b, a = im.getpixel((145, 100))
            self.assertEqual(a, 255)
            self.assertEqual((r, g, b), (30, 58, 95))

    def test_all_multisize_pngs_and_ico_created(self) -> None:
        res = BrandModule.ensure_local_brand(self.assets)
        for px, name in BrandModule.ICON_SIZES.items():
            self.assertTrue(res.get(name), f"{name} skapades ej")
            with Image.open(self.assets / name) as im:
                self.assertEqual(im.size, (px, px))
        ico = self.assets / "app_logotyp.ico"
        self.assertTrue(ico.is_file())
        self.assertEqual(ico.read_bytes()[:4], b"\x00\x00\x01\x00")

    def test_legacy_v1_upgraded_but_custom_svg_never_overwritten(self) -> None:
        self.assets.mkdir(parents=True)
        svg_path = self.assets / "app_logotyp.svg"
        # Windows CRLF-variant av gamla v1 uppgraderas till v2:
        svg_path.write_bytes(_OLD_V1_SVG.replace("\n", "\r\n").encode("utf-8"))
        res = BrandModule.ensure_local_brand(self.assets)
        self.assertTrue(res["app_logotyp.svg"])
        self.assertIn("lager-parm-stomme", svg_path.read_text(encoding="utf-8"))

        # Användarens egen redigerade SVG rörs ALDRIG:
        custom = '<svg xmlns="http://www.w3.org/2000/svg"><rect width="10" height="10"/></svg>'
        svg_path.write_text(custom, encoding="utf-8")
        res2 = BrandModule.ensure_local_brand(self.assets)
        self.assertFalse(res2["app_logotyp.svg"])
        self.assertEqual(svg_path.read_text(encoding="utf-8"), custom)

    def test_export_print_vector_package_creates_pure_cmyk_vector_pdf(self) -> None:
        exp = Path(self.tmp.name) / "export"
        files = BrandModule.export_print_vector_package(exp, self.assets)
        names = {f.name for f in files}
        self.assertEqual(names, {
            "parm_logotyp_symbol_vektor.svg",
            "parm_logotyp_tryck_redigerbar.svg",
            "parm_logotyp_tryck_cmyk.pdf",
        })
        doc = pymupdf.open(str(exp / "parm_logotyp_tryck_cmyk.pdf"))
        try:
            p0 = doc[0]
            self.assertEqual(len(p0.get_images()), 0, "ska vara 100 % vektor, ej raster")
            self.assertGreater(len(p0.get_drawings()), 20)
            txt = p0.get_text()
            self.assertIn("PÄRMETIKETT", txt)
            self.assertIn("GENERATOR", txt)
            self.assertIn("C85 M60 Y20 K45", txt)
        finally:
            doc.close()


class AktaVektorPdfTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.assets = Path(self.tmp.name) / "assets"
        BrandModule.ensure_local_brand(self.assets)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_svg_gradient_resolved_not_black(self) -> None:
        """Användar-SVG med <linearGradient> får riktig färg, ej #000000."""
        grad_svg = Path(self.tmp.name) / "grad.svg"
        grad_svg.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100">'
            '<defs><linearGradient id="g1"><stop offset="0" stop-color="#1E3A5F"/>'
            '<stop offset="1" stop-color="#F6A03C"/></linearGradient></defs>'
            '<rect width="200" height="100" fill="url(#g1)"/></svg>',
            encoding="utf-8",
        )
        img = LogoModule.load_and_resize_logo(str(grad_svg))
        self.assertIsNotNone(img)
        r, g, b, a = img.getpixel((img.width // 2, img.height // 2))
        self.assertEqual(a, 255)
        self.assertGreater(r + g + b, 60, f"gradient blev svart: {(r, g, b)}")

    def test_pure_vector_logo_drawn_as_editable_curves_in_label_pdf(self) -> None:
        vlogo = LogoModule.load_vector_logo(str(self.assets / "app_logotyp.svg"))
        self.assertIsNotNone(vlogo)
        self.assertTrue(vlogo.can_replay_native_paths)

        pdf_path = Path(self.tmp.name) / "etikett_vektor.pdf"
        c = Canvas(str(pdf_path), pagesize=(595.27, 841.89))
        LabelModule.draw_single_label(
            c, 10 * mm, 700, 57 * mm, 64 * mm,
            "VERIFIKAT\nJAN\n1\n2026",
            prepared_logo_image=None,
            vector_logo=vlogo,
            fill_text=True,
        )
        c.save()

        doc = pymupdf.open(str(pdf_path))
        try:
            page = doc[0]
            self.assertEqual(
                len(page.get_images()), 0,
                "vektorlogotyp ska ritas som vektorbanor, inte PNG-bitmap",
            )
            self.assertGreater(len(page.get_drawings()), 25)
            self.assertIn("VERIFIKAT", page.get_text())
        finally:
            doc.close()
        self.assertTrue(LogoModule.pdf_has_vector_logo(pdf_path))

    def test_vector_logo_with_live_text_embedded_as_form_xobject(self) -> None:
        """SVG-logotyp med <text> bäddas in förlustfritt som vektor-XObject."""
        svg_path = Path(self.tmp.name) / "ordmarke.svg"
        svg_path.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 80">'
            '<rect x="4" y="10" width="48" height="60" rx="8" fill="#1E3A5F"/>'
            '<text x="68" y="54" font-family="sans-serif" font-size="38" '
            'font-weight="bold" fill="#1E3A5F">EXEMPEL AB</text></svg>',
            encoding="utf-8",
        )
        vlogo = LogoModule.load_vector_logo(str(svg_path))
        self.assertIsNotNone(vlogo)
        self.assertFalse(vlogo.can_replay_native_paths)

        pdf_path = Path(self.tmp.name) / "xobj_verifikat.pdf"
        c = Canvas(str(pdf_path), pagesize=(595.27, 841.89))
        LabelModule.draw_single_label(
            c, 10 * mm, 620, 57 * mm, 64 * mm,
            "VERIFIKAT\nFEB\n2\n2026",
            prepared_logo_image=LogoModule.load_sharp_print_logo(str(svg_path)),
            vector_logo=vlogo,
            fill_text=True,
        )
        c.save()
        self.assertTrue(LogoModule.finalize_vector_canvas(c, pdf_path))

        doc = pymupdf.open(str(pdf_path))
        try:
            txt = doc[0].get_text()
            self.assertIn("EXEMPEL AB", txt)
            self.assertIn("VERIFIKAT", txt)
            self.assertEqual(len(doc[0].get_images()), 0)
        finally:
            doc.close()
        self.assertTrue(LogoModule.pdf_has_vector_logo(pdf_path))

    def test_arkivindex_pdf_renders_vector_logo_in_header(self) -> None:
        vlogo = LogoModule.load_vector_logo(str(self.assets / "app_logotyp.svg"))
        entries = ArkivindexModule.build_index_entries(["Bokföring 2026", "Avtal"])
        out = Path(self.tmp.name) / "arkivindex.pdf"
        ArkivindexModule.draw_arkivindex_pdf(
            out, entries, vector_logo=vlogo
        )
        doc = pymupdf.open(str(out))
        try:
            self.assertEqual(len(doc[0].get_images()), 0)
            self.assertGreater(len(doc[0].get_drawings()), 25)
            self.assertIn("A1-01", doc[0].get_text())
        finally:
            doc.close()

    def test_sharp_print_logo_600_dpi(self) -> None:
        img = LogoModule.load_sharp_print_logo(
            str(self.assets / "app_logotyp.svg")
        )
        self.assertIsNotNone(img)
        self.assertGreaterEqual(img.width, 1300)


class VektorIkonerGuiTests(unittest.TestCase):
    def test_all_icons_valid_svg_and_render_both_variants(self) -> None:
        self.assertGreaterEqual(len(IkonerModule.ICON_SVGS), 26)
        for name, svg in IkonerModule.ICON_SVGS.items():
            ET.fromstring(svg)
            png_def = IkonerModule.render_icon_png_bytes(name, 24, "default")
            png_acc = IkonerModule.render_icon_png_bytes(name, 24, "on_accent")
            self.assertTrue(png_def and png_def[:4] == b"\x89PNG", name)
            self.assertTrue(png_acc and png_acc[:4] == b"\x89PNG", name)
            with Image.open(io.BytesIO(png_def)) as im:
                self.assertEqual(im.size, (24, 24))

    def test_every_mapped_text_has_existing_icon(self) -> None:
        for ui_text, icon_name in IkonerModule.TEXT_TO_ICON.items():
            self.assertIn(
                icon_name, IkonerModule.ICON_SVGS,
                f"{ui_text!r} pekar på saknad ikon {icon_name!r}",
            )

    def test_ensure_local_icons_never_overwrites_custom_svg(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            idir = Path(tmp) / "ikoner"
            first = IkonerModule.ensure_local_icons(idir)
            self.assertTrue(all(first.values()))
            custom = idir / "printer.svg"
            custom.write_text("<svg/>", encoding="utf-8")
            second = IkonerModule.ensure_local_icons(idir)
            self.assertFalse(second["printer"])
            self.assertEqual(custom.read_text(encoding="utf-8"), "<svg/>")

    def test_strip_leading_symbol(self) -> None:
        self.assertEqual(
            IkonerModule.strip_leading_symbol("📄 SKAPA PDF"), "SKAPA PDF"
        )
        self.assertEqual(
            IkonerModule.strip_leading_symbol("⬇️ Sök uppdatering nu"),
            "Sök uppdatering nu",
        )
        self.assertEqual(IkonerModule.strip_leading_symbol("↻"), "")

    def test_gui_wires_brand_vector_and_icons_everywhere(self) -> None:
        for fragment in (
            "_build_app_qicon()",
            "_brand_pixmap_hidpi(",
            "_apply_vector_icons(",
            "export_print_vector_logo",
            "Exportera tryckvektor (SVG + CMYK-PDF)",
            "set_windows_app_id()",
            "IconLocation",
            "vector_logo=self.vector_logo",
            "finalize_vector_canvas(",
            "pdf_has_vector_logo(",
            "ensure_local_icons(ICONS_FOLDER)",
            "_show_support_dialog",
        ):
            self.assertIn(fragment, QT_SOURCE)
        self.assertIn("paypal_donate", IkonerModule.ICON_SVGS)
        self.assertIn("kofi_coffee", IkonerModule.ICON_SVGS)
        self.assertIn("assets", UpdaterModule.SKIP_DIRS)
        self.assertFalse(SkarmModule.set_windows_app_id())  # Linux/sandbox = False


if __name__ == "__main__":
    unittest.main()
