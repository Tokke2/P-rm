"""Tester för självläkning, stabilisering och säkerhetshärdning (v1.18.0)."""

from __future__ import annotations

import io
import json
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402
from Script import (  # noqa: E402
    appbrand as BrandModule,
    diagnostik as DiagnostikModule,
    ikoner as IkonerModule,
    loggar as LoggModule,
    settings_store as SettingsModule,
    sjalvlakning as SjalvlakningModule,
    updater as UpdaterModule,
)

QT_SOURCE = (ROOT / "folder.py").read_text(encoding="utf-8")
VBS_UPD_SOURCE = (ROOT / "Uppdaterare.vbs").read_text(encoding="utf-8")


class SjalvlakningLokalTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.app = Path(self.tmp.name) / "app"
        self.app.mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_heal_runtime_dirs_creates_all_local_folders(self) -> None:
        actions = SjalvlakningModule.heal_runtime_dirs(self.app)
        self.assertEqual(len(actions), len(SjalvlakningModule.RUNTIME_DIRS))
        for rel in SjalvlakningModule.RUNTIME_DIRS:
            self.assertTrue((self.app / rel).is_dir(), rel)
        # Idempotent vid andra körningen:
        self.assertEqual(SjalvlakningModule.heal_runtime_dirs(self.app), [])

    def test_heal_orphaned_backup_restores_missing_and_corrupt_files(self) -> None:
        (self.app / "Script").mkdir(parents=True)
        good_a = self.app / "folder.py"
        good_b = self.app / "Script" / "label.py"
        good_a.write_text("ORIGINAL_A = 1\n", encoding="utf-8")
        good_b.write_text("ORIGINAL_B = 2\n", encoding="utf-8")
        manifest = {
            "version": "1.18.0",
            "sha256": {
                "folder.py": UpdaterModule._hash_file(good_a),
                "Script/label.py": UpdaterModule._hash_file(good_b),
            },
        }
        (self.app / "RELEASE_MANIFEST.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        # Simulera kraschad uppdatering med backupmapp kvar på disk:
        bdir = self.app / "Uppdatering_backup"
        (bdir / "Script").mkdir(parents=True)
        (bdir / "folder.py").write_text("ORIGINAL_A = 1\n", encoding="utf-8")
        (bdir / "Script" / "label.py").write_text(
            "ORIGINAL_B = 2\n", encoding="utf-8"
        )
        # Skada folder.py och radera Script/label.py:
        good_a.write_text("TRASIG HALVSKRIVEN FIL", encoding="utf-8")
        good_b.unlink()

        actions = SjalvlakningModule.heal_orphaned_backup(self.app)
        self.assertFalse(bdir.exists())
        self.assertEqual(good_a.read_text(encoding="utf-8"), "ORIGINAL_A = 1\n")
        self.assertEqual(good_b.read_text(encoding="utf-8"), "ORIGINAL_B = 2\n")
        ok, issues = UpdaterModule.verify_local_manifest(self.app)
        self.assertTrue(ok, issues)
        self.assertGreaterEqual(len(actions), 2)

    def test_heal_settings_clamps_bad_values_and_relinks_moved_logo(self) -> None:
        logo_dir = self.app / "Logotyp"
        logo_dir.mkdir(parents=True)
        moved_logo = logo_dir / "Exempel_AB.svg"
        moved_logo.write_text("<svg/>", encoding="utf-8")

        saved_inkscape = str(self.app / "extern_disk_inkscape.exe")
        spath = self.app / "settings.json"
        spath.write_text(
            json.dumps({
                "label_type": "ogiltig_typ",
                "verifikat_per_month": 999,
                "label_count": -10,
                "logo_top_px": 500,
                "log_retention_days": 1,
                "verifikat_period": "vecka",
                "verifikat_language": "xx",
                "gui_language": "fr",
                "verifikat_year": 99999,
                "last_logo_path": "C:/GammalPlats/Logotyp/Exempel_AB.svg",
                "inkscape_path": saved_inkscape,
                "egen_lokal_nyckel": "bevaras_alltid",
            }),
            encoding="utf-8",
        )
        actions = SjalvlakningModule.heal_settings_and_paths(
            self.app, settings_path=spath
        )
        self.assertGreaterEqual(len(actions), 8)
        healed = SettingsModule.load_settings(spath)
        self.assertEqual(healed["label_type"], "rygg_tjock")
        self.assertEqual(healed["verifikat_per_month"], 12)
        self.assertEqual(healed["label_count"], 1)
        self.assertEqual(healed["logo_top_px"], 100)
        self.assertEqual(healed["log_retention_days"], 7)
        self.assertEqual(healed["verifikat_period"], "manad")
        self.assertEqual(healed["verifikat_language"], "se")
        self.assertEqual(healed["gui_language"], "sv")
        self.assertEqual(healed["verifikat_year"], 2200)
        self.assertEqual(healed["last_logo_path"], str(moved_logo))
        # Sparad inkscape_path och egna lokala nycklar får ALDRIG rensas:
        self.assertEqual(healed["inkscape_path"], saved_inkscape)
        self.assertEqual(healed["egen_lokal_nyckel"], "bevaras_alltid")

    def test_heal_brand_recreates_corrupt_png_never_overwrites_valid_svg(self) -> None:
        assets = self.app / "assets"
        BrandModule.ensure_local_brand(assets)
        IkonerModule.ensure_local_icons(assets / "ikoner")

        # Användarredigerad giltig SVG får ALDRIG skrivas över (§5b):
        custom_svg = '<svg xmlns="http://www.w3.org/2000/svg"><circle r="5"/></svg>'
        (assets / "app_logotyp.svg").write_text(custom_svg, encoding="utf-8")

        # Skada en PNG (0 byte) och .ico (felaktig header):
        (assets / "app_logotyp_128.png").write_bytes(b"")
        (assets / "app_logotyp.ico").write_bytes(b"TRASIG")

        actions = SjalvlakningModule.heal_brand_and_icons(self.app)
        self.assertTrue(actions)
        # Giltig SVG orörd:
        self.assertEqual(
            (assets / "app_logotyp.svg").read_text(encoding="utf-8"),
            custom_svg,
        )
        # Skadade binärfiler har återskapats friska:
        with Image.open(assets / "app_logotyp_128.png") as im:
            self.assertEqual(im.size, (128, 128))
        self.assertEqual(
            (assets / "app_logotyp.ico").read_bytes()[:4],
            b"\x00\x00\x01\x00",
        )

    def test_heal_logs_removes_corrupt_lines_and_nul_bytes(self) -> None:
        lm = LoggModule.LogManager(self.app / "Loggar")
        lm.log_app("Frisk post 1", kategori="START")
        # Injicera trasig JSON, NUL-byte och icke-dict samt en .tmp-fil:
        with lm.app_path.open("a", encoding="utf-8") as h:
            h.write("{trasig json utan slut\n")
            h.write("[1, 2, 3]\n")
            h.write('\x00{"ts": "2026-11-25 10:00:00", "nivå": "INFO", "meddelande": "Räddad"}\n')
        (lm.base / "app_log.jsonl.9999.tmp").write_text("skräp", encoding="utf-8")

        res = lm.heal_logs()
        self.assertEqual(res["reparerade_filer"], 1)
        self.assertGreaterEqual(res["rensade_rader"], 2)
        self.assertEqual(res["tmp_rensade"], 1)
        msgs = [e["meddelande"] for e in lm.recent_app(10)]
        self.assertEqual(msgs, ["Frisk post 1", "Räddad"])

    def test_check_python_modules_syntax_on_repo_and_corrupt_file(self) -> None:
        ok_repo, errs_repo = SjalvlakningModule.check_python_modules_syntax(ROOT)
        self.assertTrue(ok_repo, errs_repo)

        (self.app / "folder.py").write_text("def trasig(:\n", encoding="utf-8")
        ok_bad, errs_bad = SjalvlakningModule.check_python_modules_syntax(self.app)
        self.assertFalse(ok_bad)
        self.assertTrue(any("folder.py" in e for e in errs_bad))


    def test_heal_startup_repairs_corrupt_settings_and_crash_shield_redacts(self) -> None:
        spath = self.app / "settings.json"
        spath.write_text("{TRASIG_JSON", encoding="utf-8")
        lm = LoggModule.LogManager(self.app / "Loggar")
        report = SjalvlakningModule.heal_startup(
            self.app, log=lm, settings_path=spath
        )
        self.assertTrue(report["ok"], report)
        self.assertTrue(
            any("settings.json" in s for s in report["lakta_steg"])
        )
        # Kraschsköld loggar redigerat fel utan att krascha processen:
        orig_hook = sys.excepthook
        orig_flag = SjalvlakningModule._CRASH_SHIELD_INSTALLED
        try:
            SjalvlakningModule._CRASH_SHIELD_INSTALLED = False
            SjalvlakningModule.install_crash_shield(log=lm)
            sys.excepthook(
                RuntimeError,
                RuntimeError(r"Fel i C:\Users\testkonto1\fil.py"),
                None,
            )
            errs = lm.active_errors()
            codes = {e["kod"]: e["meddelande"] for e in errs}
            self.assertIn("CRASH_GUARD", codes)
            self.assertNotIn("testkonto1", codes["CRASH_GUARD"])
            self.assertIn("<ANVÄNDARMAPP>", codes["CRASH_GUARD"])
        finally:
            sys.excepthook = orig_hook
            SjalvlakningModule._CRASH_SHIELD_INSTALLED = orig_flag


class UpdaterSelfHealingAndSecurityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.app = Path(self.tmp.name) / "app"
        self.app.mkdir()
        self.logg = LoggModule.LogManager(Path(self.tmp.name) / "Loggar")

    def tearDown(self) -> None:
        self.tmp.cleanup()
        if UpdaterModule.BACKUP_DIR.exists():
            import shutil
            shutil.rmtree(UpdaterModule.BACKUP_DIR, ignore_errors=True)

    def _build_verified_release_tar(self, tag: str, dest_dir: Path) -> Path:
        ver = tag.lstrip("v")
        staging = Path(self.tmp.name) / "staging" / f"P-rm-{ver}"
        staging.mkdir(parents=True, exist_ok=True)
        (staging / "VERSION.txt").write_text(f"{ver}\n", encoding="utf-8")
        (staging / "folder.py").write_text("REN_KOD = True\n", encoding="utf-8")
        (staging / "Script").mkdir(exist_ok=True)
        (staging / "Script" / "modul.py").write_text("X = 42\n", encoding="utf-8")
        manifest = {
            "version": ver,
            "sha256": {
                "VERSION.txt": UpdaterModule._hash_file(staging / "VERSION.txt"),
                "folder.py": UpdaterModule._hash_file(staging / "folder.py"),
                "Script/modul.py": UpdaterModule._hash_file(
                    staging / "Script" / "modul.py"
                ),
            },
        }
        (staging / "RELEASE_MANIFEST.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        dest_dir.mkdir(parents=True, exist_ok=True)
        archive = dest_dir / f"release_{ver}.tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(staging, arcname=staging.name)
        return archive

    def test_auto_heals_damaged_and_missing_files_even_on_same_version(self) -> None:
        """Om VERSION.txt == Latest men en fil är skadad/raderad ska
        run_update() självläka installationen automatiskt!"""
        tmp_dl = Path(self.tmp.name) / "init_dl"
        tar_path = self._build_verified_release_tar("v1.18.0", tmp_dl)
        extracted = UpdaterModule.extract_archive(tar_path, tmp_dl / "ut")
        for item in ("VERSION.txt", "folder.py", "RELEASE_MANIFEST.json"):
            (self.app / item).write_bytes((extracted / item).read_bytes())
        (self.app / "Script").mkdir()
        (self.app / "Script" / "modul.py").write_bytes(
            (extracted / "Script" / "modul.py").read_bytes()
        )
        (self.app / "settings.json").write_text('{"custom": 1}', encoding="utf-8")

        # Sabotera lokal installation UTAN att ändra VERSION.txt:
        (self.app / "folder.py").write_text("KORRUPT!", encoding="utf-8")
        (self.app / "Script" / "modul.py").unlink()

        ok_before, issues_before = UpdaterModule.verify_local_manifest(self.app)
        self.assertFalse(ok_before)
        self.assertEqual(len(issues_before), 2)

        info = {
            "tag": "v1.18.0",
            "name": "v1.18.0",
            "target_commitish": "arena/684c29e9-p-rm",
        }
        result = UpdaterModule.run_update(
            self.app,
            fetch_info=lambda: info,
            download_archive=self._build_verified_release_tar,
            log=self.logg,
        )
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["uppdaterad"])
        self.assertTrue(result["reparerad"])
        self.assertEqual(
            (self.app / "folder.py").read_text(encoding="utf-8"),
            "REN_KOD = True\n",
        )
        self.assertEqual(
            (self.app / "Script" / "modul.py").read_text(encoding="utf-8"),
            "X = 42\n",
        )
        # Användardata orörd:
        self.assertEqual(
            (self.app / "settings.json").read_text(encoding="utf-8"),
            '{"custom": 1}',
        )
        ok_after, issues_after = UpdaterModule.verify_local_manifest(self.app)
        self.assertTrue(ok_after, issues_after)

    def test_force_repair_on_healthy_install_verifies_without_false_update(self) -> None:
        tmp_dl = Path(self.tmp.name) / "init_dl2"
        tar_path = self._build_verified_release_tar("v1.18.0", tmp_dl)
        extracted = UpdaterModule.extract_archive(tar_path, tmp_dl / "ut")
        for item in ("VERSION.txt", "folder.py", "RELEASE_MANIFEST.json"):
            (self.app / item).write_bytes((extracted / item).read_bytes())
        (self.app / "Script").mkdir()
        (self.app / "Script" / "modul.py").write_bytes(
            (extracted / "Script" / "modul.py").read_bytes()
        )
        info = {
            "tag": "v1.18.0",
            "name": "v1.18.0",
            "target_commitish": "arena/684c29e9-p-rm",
        }
        result = UpdaterModule.run_update(
            self.app,
            fetch_info=lambda: info,
            download_archive=self._build_verified_release_tar,
            log=self.logg,
            force_repair=True,
        )
        self.assertTrue(result["ok"], result)
        self.assertFalse(result["uppdaterad"])
        self.assertTrue(result.get("verifierad_mot_release"))

    def test_extract_archive_blocks_traversal_and_symlinks(self) -> None:
        # 1) Path traversal (../evil.txt)
        bad_tar = Path(self.tmp.name) / "traversal.tar.gz"
        with tarfile.open(bad_tar, "w:gz") as tar:
            ti = tarfile.TarInfo(name="../../evil.txt")
            payload = b"pwn"
            ti.size = len(payload)
            tar.addfile(ti, io.BytesIO(payload))
        with self.assertRaises(UpdaterModule.UpdaterError):
            UpdaterModule.extract_archive(bad_tar, Path(self.tmp.name) / "out1")
        self.assertFalse((Path(self.tmp.name) / "evil.txt").exists())

        # 2) Symlänk i arkiv
        sym_tar = Path(self.tmp.name) / "symlink.tar.gz"
        with tarfile.open(sym_tar, "w:gz") as tar:
            ti = tarfile.TarInfo(name="P-rm-1.0.0/länk")
            ti.type = tarfile.SYMTYPE
            ti.linkname = "/etc/passwd"
            tar.addfile(ti)
        with self.assertRaises(UpdaterModule.UpdaterError):
            UpdaterModule.extract_archive(sym_tar, Path(self.tmp.name) / "out2")

    def test_https_host_and_tag_validation(self) -> None:
        for bad_url in (
            "http://api.github.com/repos/Tokke2/P-rm/releases/latest",
            "file:///etc/passwd",
            "https://evil.example.com/archive.tar.gz",
        ):
            with self.assertRaises(UpdaterModule.UpdaterError):
                UpdaterModule._validate_https_url(bad_url)

        for bad_tag in ("", "../../etc", "v1.0.0/../../x", "v1.0.0?x=1"):
            with self.assertRaises(UpdaterModule.UpdaterError):
                UpdaterModule._validate_release_tag(bad_tag)

        self.assertEqual(UpdaterModule._validate_release_tag("v1.18.0"), "v1.18.0")


class StabilitetOchSakerhetTests(unittest.TestCase):
    def test_sanitize_filename_blocks_reserved_windows_names_and_ctrl(self) -> None:
        self.assertEqual(SjalvlakningModule.sanitize_filename("CON"), "_CON")
        self.assertEqual(SjalvlakningModule.sanitize_filename("nul.pdf"), "_nul.pdf")
        self.assertEqual(SjalvlakningModule.sanitize_filename("com1"), "_com1")
        self.assertEqual(
            SjalvlakningModule.sanitize_filename("Bokföring: 2026*\nRad 2"),
            "Bokföring_2026",
        )
        self.assertEqual(SjalvlakningModule.sanitize_filename("...   "), "etikett")

    def test_atomic_pdf_write_keeps_existing_pdf_intact_on_lock(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "verifikat_2026.pdf"
            original = b"%PDF-1.4\nORIGINAL INNEHALL SOM MASTE BEVARAS" + b"X" * 60
            out.write_bytes(original)

            def _build_new(target: Path) -> None:
                target.write_bytes(b"%PDF-1.4\nNY VERSION" + b"Y" * 80)

            with mock.patch("os.replace", side_effect=PermissionError("låst i Reader")):
                with self.assertRaises(SjalvlakningModule.LockedPdfError):
                    SjalvlakningModule.atomic_pdf_write(out, _build_new)

            # Gamla filen är 100 % oskadad och inga .tmp-filer ligger kvar:
            self.assertEqual(out.read_bytes(), original)
            self.assertEqual(list(Path(tmp).glob("*.tmp")), [])

    def test_redaction_strips_windows_and_posix_user_dirs(self) -> None:
        raw = (
            r"Export: C:\Users\testkonto1\Desktop\Pärm\export och "
            "/home/testkonto2/P-rm/Logotyp"
        )
        cleaned = SjalvlakningModule.redact_sensitive_text(raw)
        self.assertNotIn("testkonto1", cleaned)
        self.assertNotIn("testkonto2", cleaned)
        self.assertIn("<ANVÄNDARMAPP>", cleaned)

        with tempfile.TemporaryDirectory() as tmp:
            lm = LoggModule.LogManager(Path(tmp))
            lm.log_error("TEST", r"Kunde ej läsa C:\Users\testkonto3\privat.svg")
            rep = DiagnostikModule.build_diagnostic_report(
                installed_version="1.18.1",
                settings={"gui_language": "sv"},
                logg=lm,
                logo_name="logo.svg",
                inkscape_path=r"C:\Users\testkonto3\AppData\inkscape.exe",
                export_folder=r"C:\Users\testkonto3\Documents\export",
                logotyp_files=[],
            )
            self.assertNotIn("testkonto3", rep)
            self.assertIn("SYSTEMHÄLSA & SJÄLVLÄKNING", rep)

    def test_escape_powershell_single_quoted(self) -> None:
        self.assertEqual(
            SjalvlakningModule.escape_powershell_single_quoted(
                r"C:\App'Mapp\Pärm"
            ),
            r"C:\App''Mapp\Pärm",
        )

    def test_gui_and_vbs_wire_self_healing_everywhere(self) -> None:
        for expected in (
            "sjalvlakning as SjalvlakningModule",
            "run_self_healing_clicked",
            "🩺 Självläkning & kontrollera filer",
            "SjalvlakningModule.install_crash_shield(",
            "SjalvlakningModule.heal_startup(",
            "SjalvlakningModule.atomic_pdf_write(",
            "SjalvlakningModule.escape_powershell_single_quoted",
        ):
            self.assertIn(expected, QT_SOURCE, expected)
        self.assertIn("--heal", VBS_UPD_SOURCE)
        self.assertIn("shield_heal", IkonerModule.ICON_SVGS)

    def test_update_never_overwrites_or_deletes_local_saved_data(self) -> None:
        """v1.18.1 HÅRD REGEL: uppdatering får ALDRIG skriva över eller radera
        appens lokalt sparade uppgifter — inte ens om en release av misstag
        skulle innehålla t.ex. settings.json eller Logotyp/."""
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp) / "app"
            app.mkdir()
            (app / "VERSION.txt").write_text("1.18.0\n", encoding="utf-8")
            (app / "folder.py").write_text("X = 1\n", encoding="utf-8")
            (app / "gammal_kodfil.py").write_text("OLD = True\n", encoding="utf-8")
            # Skriv föregående manifest så gammal_kodfil.py spåras men egna filer är ospårade:
            old_hashes = {
                k: v for k, v in UpdaterModule.build_file_hashes(app).items()
                if k != UpdaterModule.MANIFEST_NAME
            }
            (app / UpdaterModule.MANIFEST_NAME).write_text(
                json.dumps({"version": "1.18.0", "sha256": old_hashes}),
                encoding="utf-8",
            )

            # Användarens lokalt sparade uppgifter i appmappen:
            local_files = {
                "settings.json": '{"label_type": "rygg_smal", "egen_nyckel": 42}',
                "settings.json.bak": '{"label_type": "rygg_smal"}',
                "mina_profiler.json": '{"standard": "bokforing"}',
                "Logotyp/egen_logga.svg": "<svg>MIN EGEN LOGGA</svg>",
                "Profiler/kund_a.json": '{"ar": 2026}',
                "Loggar/app_log.jsonl": '{"ts": "idag"}\n',
                "export/sparad_etikett.pdf": "%PDF-1.4 LOKAL",
                "assets/app_logotyp.svg": "<svg>ANPASSAD BRAND</svg>",
                "data/register.db": "SQLITE_LOKAL",
                "kundlista.csv": "namn;orgnr\nExempel;556000-0000\n",
                "Starta_Skrivbord.lnk": "LNK_GENVAG",
                "egna_anteckningar.txt": "Viktig lokal minneslapp!",
            }
            for rel, content in local_files.items():
                p = app / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")

            # Bygg ny release 1.18.1 (inkl. simulerat misstag där settings.json ligger i arkivet):
            rel_src = Path(tmp) / "rel_src"
            rel_src.mkdir()
            (rel_src / "VERSION.txt").write_text("1.18.1\n", encoding="utf-8")
            (rel_src / "folder.py").write_text("X = 2\n", encoding="utf-8")
            rel_hashes = {
                k: v for k, v in UpdaterModule.build_file_hashes(rel_src).items()
                if k != UpdaterModule.MANIFEST_NAME
            }
            (rel_src / UpdaterModule.MANIFEST_NAME).write_text(
                json.dumps({"version": "1.18.1", "sha256": rel_hashes}),
                encoding="utf-8",
            )
            # Lägg med flit in lokala filer i tar-arkivet — uppdateraren MÅSTE ignorera dem:
            (rel_src / "settings.json").write_text('{"ONDSKAFULL": true}', encoding="utf-8")
            (rel_src / "Logotyp").mkdir()
            (rel_src / "Logotyp" / "egen_logga.svg").write_text("RADERAD", encoding="utf-8")

            tar_path = Path(tmp) / "rel_1_18_1.tar.gz"
            with tarfile.open(tar_path, "w:gz") as tf:
                for p in rel_src.rglob("*"):
                    tf.add(p, arcname=f"Tokke2-P-rm-abc/{p.relative_to(rel_src).as_posix()}")

            import shutil
            info = {
                "tag": "v1.18.1",
                "target_commitish": "arena/684c29e9-p-rm",
                "tarball_url": "https://api.github.com/repos/Tokke2/P-rm/tarball/v1.18.1",
                "zipball_url": "",
                "name": "v1.18.1",
                "published_at": "2026-12-04T00:00:00Z",
                "html_url": "",
            }
            res = UpdaterModule.run_update(
                current_root=app,
                fetch_info=lambda: info,
                download_archive=lambda _url, dest_dir: Path(
                    shutil.copy2(tar_path, dest_dir / "r.tar.gz")
                ),
                log=LoggModule.LogManager(Path(tmp) / "tmp_logg"),
                force_repair=False,
            )

            self.assertTrue(res.get("ok"), res)
            self.assertTrue(res.get("uppdaterad"), res)
            self.assertEqual((app / "folder.py").read_text(encoding="utf-8"), "X = 2\n")
            self.assertFalse((app / "gammal_kodfil.py").exists())
            # ALLA lokalt sparade filer ska vara 100 % identiska och orörda:
            for rel, expected_content in local_files.items():
                p = app / rel
                self.assertTrue(p.is_file(), f"Lokal fil raderades: {rel}")
                self.assertEqual(
                    p.read_text(encoding="utf-8"),
                    expected_content,
                    f"Lokal fil skrevs över: {rel}",
                )

    def test_no_personal_data_in_tracked_git_files_and_concise_readme(self) -> None:
        """v1.18.1 HÅRD REGEL: inga personuppgifter/kundnamn i spårade git-filer
        och README.md ska hållas kort och koncis."""
        import subprocess
        out = subprocess.check_output(
            ["git", "ls-files"], cwd=str(ROOT), text=True
        )
        # Bygg förbudslistan utan att lagra råa person-/kundnamn i källkoden:
        forbidden_tokens = (
            "L\u00e4ng" + "kvist",
            "Lang" + "kvist",
            "Tade" + "ga",
            "tade" + "ga",
            "D:\\Program\\P\u00e4rm",
            "D:/Program/P\u00e4rm",
        )
        violations = []
        for rel in out.splitlines():
            rel = rel.strip()
            if not rel:
                continue
            p = ROOT / rel
            if not p.is_file():
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            for tok in forbidden_tokens:
                if tok in txt:
                    violations.append(f"{rel}: innehåller {tok!r}")
        self.assertEqual(violations, [], f"Personuppgifter hittades i git: {violations}")

        readme_lines = (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(
            len(readme_lines), 80,
            f"README.md ska hållas kort (nu {len(readme_lines)} rader)",
        )


if __name__ == "__main__":
    unittest.main()
