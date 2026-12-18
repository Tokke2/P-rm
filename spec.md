<!-- APPNAMN: Pärmetikett Generator (Binder Label Generator) -->

# Pärmetikett Generator — SPEC

<!--
═══════════════════════════════════════════════════════════════════════════════
  © Copyright Tokke2 {get_copyright_year()} - All rights reserved
  Specifikation v7.42 — Sammanslagen & uppdaterad
  Senast uppdaterad: 2026-12-04
  Status: AKTIV UTVECKLING
<!--
  v7.42 — ÄNDRINGAR (2026-12-04, v1.22.0 — Autoinstallation av tillägg & systemets Python)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARKRAV: "autoinstallation av saknade tillägg, använda systemets python"
    (samt automatisk reparation av "DLL load failed while importing QtCore"):
    - Ny modul Script/tillagg.py:
      * resolve_system_python() & clean_system_env(): ignorerar lokala virtuella
        miljöer (.venv / venv / VIRTUAL_ENV) och MS Store 0-byte stubbar, samt
        växlar automatiskt över till systemets Python vid appstart.
      * prepare_windows_dll_search_paths(): registrerar system-Python, Scripts,
        DLLs, shiboken6 och PySide6 med os.add_dll_directory (med bevarade
        handtag) och främst i PATH före import av PySide6.
      * ensure_system_dependencies() & bootstrap_runtime(): autoinstallerar
        saknade paket (PySide6, reportlab, Pillow, PyMuPDF) med systemets
        python -m pip (inkl. ensurepip- och --user-fallback, helt utan
        terminalfönster under pythonw) och läker "DLL load failed while
        importing QtCore" i 3 steg: msvc-runtime -> --force-reinstall PySide6
        -> kompatibel PySide6 6.8/6.9 LTS-fallback vid behov.
    - Starta_Parmetikett.vbs, Uppdaterare.vbs & Script/autostart.py:
      * Rensar VIRTUAL_ENV/PYTHONHOME och använder alltid systemets Python
        (aldrig .venv/venv); gamla .venv-poster i Windows Autostart självläks
        automatiskt till systemets pythonw.exe.
    - requirements.txt: inkluderar msvc-runtime>=14.40; sys_platform == "win32".
    - Tester: 10 nya i tests/test_tillagg.py — 365 st totalt.
-->
  v7.41 — ÄNDRINGAR (2026-12-04, v1.21.0 — Hopfällbar Avancerat, rad-snabbverktyg & 3 teman)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARVAL ("2,3,4"):
    - #2 Hopfällbar "Avancerat"-del i Logotyp-kortet (folder.py + settings_store.py):
      * Exportera tryckvektor (SVG + CMYK-PDF) och valfri Inkscape-koppling är
        nu samlade under "▸/▾ Avancerade vektorverktyg" (sparas som
        logo_advanced_open i settings.json, default False) så Logotyp-kortet
        blir avsevärt renare och kortare i vardagsbruk.
    - #3 Snabbverktyg ovanför etikettradrna + flerradig inklistring & Ångra
      (folder.py + Script/gui_helpers.py, täcker även Batch #5 #9):
      * Ny verktygsrad överst i Etiketttext-kortet: ☑ Markera alla,
        ☐ Avmarkera alla, 📋 Klistra in lista, 🗑 Rensa rader och ↩ Ångra.
      * split_clipboard_into_label_rows() fördelar rader ur urklipp direkt till
        Etikett 1..N, utökar Antal vid behov, slår på Flera etiketter vid ≥2
        rader och fyller även baksidan vid tabb-separerade kolumner från Excel.
    - #4 Valbart Ljust / Mjukt kontorstema / Mörkt tema (folder.py + Script/ikoner.py):
      * build_qss(theme) stöder "light", "office" och "dark" live utan omstart
        via 🌓 Tema-knappen i headern, menyn Språk/Language, högerklicksmenyn
        samt Inställningar → App & system (sparas som ui_theme i settings.json).
      * Script/ikoner.py har mörkervariant ("dark") + 5 nya duotone-ikoner
        (check_all, uncheck_all, paste_list, undo_restore, theme_palette).
    - Tester: 5 nya i tests/test_daglogg.py — 355 st totalt.
-->
  v7.40 — ÄNDRINGAR (2026-12-04, v1.20.0 — Luftig, modern kortlayout i alla flikar)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARBEGÄRAN: "kan något göras bättre, bättre luftig layout?":
    - QSS (build_qss i folder.py): rymlig QGroupBox-padding (20px topp så
      korttitlar aldrig krockar med innehåll), ny QLabel#rubrik, QFrame#rowsCard,
      luftigare flikar/kryssrutor/knappar och diskret synligt splitter-handtag.
    - Generator-fliken: 2-kolumns radioval (Smal/Tjock), parvisa knapprader
      (2×2-åtgärdsrutnät + Logotyp-mapp/Ta bort sida vid sida) som sparar
      höjd och undviker scroll, synkad Antal-kontroll direkt i Etiketttext-huvudet
      samt luftigt vitt rowsCard (10 px radavstånd, 50/54 px radhöjd).
    - Inställningar-fliken: 2-kolumns kortlayout (Etiketter & utskrift | App & system)
      + breddkort "Underhåll, säkerhetskopia & felsökning" med balanserade rader.
    - Hjälp-fliken: "Snabbverktyg & support"-kort med 2 balanserade rader (3+3)
      i stället för 6 knappar hopträngda på en rad, samt luftig läsmarginal.
    - Loggar-fliken: vertikal QSplitter + nedre 2-kolumnsrad (Utskriftshistorik |
      Live-applogg sida vid sida) för maximal läsyta i Daglogg och Fellogg.
    - Tester: 3 nya i tests/test_daglogg.py — 350 st totalt.
-->
  v7.39 — ÄNDRINGAR (2026-12-04, v1.19.4 — Alla kvarvarande ej åtgärdade fel + alla dagens loggar)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARPRECISERING: "endast dagens loggar, alla kvarvarande ej åtgärdade
    fel alla dagens":
    - Script/loggar.py: format_todays_logs_text() tar nu med:
      1) ALLA kvarvarande ej åtgärdade fel i felloggen (fel_log.jsonl i sin
         helhet, även om ett olöst fel registrerades tidigare dag; åtgärdade
         fel är redan borttagna ur felloggen), samt
      2) ALLA dagens loggrader — och ENDAST dagens loggar (dagar/<idag>.jsonl +
         dagens rader i app_log.jsonl utan dubbletter, noll arkiv/gårdagsloggar).
-->
  v7.38 — ÄNDRINGAR (2026-12-04, v1.19.3 — Kopiera endast & alla dagens loggar)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARPRECISERING: "knapp i appen/adminpanelen för att kopiera all text i
    loggarna för enkel och snabb felsökning - endast dagens loggar, alla dagens":
    - Script/loggar.py: LogManager.format_todays_logs_text() kopierar ENDAST
      dagens loggar och ALLA dagens loggar (dagens aktiva fel ur fel_log.jsonl
      + samtliga loggrader från idag sammanslagna utan dubletter ur
      dagar/<idag>.jsonl och app_log.jsonl, helt ofiltrerat; noll arkiv/gårdagsdata).
      format_all_logs_text() behålls som bakåtkompatibel wrapper (§4).
    - GUI (folder.py) & ikoner (Script/ikoner.py): knappen heter nu tydligt
      "📋 Kopiera dagens loggar" ("📋 Copy today's logs", Ctrl+Shift+C) på
      Loggar, i adminpanelen (Inställningar → App & system), på Hjälp samt i
      menyn Hjälp & Stöd.
-->
  v7.37 — ÄNDRINGAR (2026-12-04, v1.19.2 — 100 % säker omstart vid uppdatering & autostart)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARBEGÄRAN: "säkerhetsställ 100 % fungerande automatisk omstart vid
    updatering + 100% fungerande autostart":
    - 100 % säker automatisk omstart efter uppdatering:
      * Script/autostart.py: build_restart_popen_kwargs() + restart_application()
        startar ny process med pythonw.exe, fristående processflaggor
        (DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW på
        Windows, start_new_session=True på POSIX), stängda filhandtag samt
        automatisk 3-stegs-fallback (pythonw -> pyw -3 -> Starta_Parmetikett.vbs).
      * folder.py: _is_restarting hindrar closeEvent (minimize_to_tray) från att
        blockera nedstängning; tray.hide() tar bort spök-ikon; --restarted-visible
        öppnar fönstret synligt vid manuell uppdatering trots start_minimized=True
        (medan tyst 00:00-uppdatering i tray förblir minimerad).
      * Starta_Parmetikett.vbs & Uppdaterare.vbs: 4-stegs Python-uppslagning
        (.venv -> pythonw/python -> pyw -3 / py -3 -> %LOCALAPPDATA%\Programs\Python)
        så omstart fungerar även utan Python i PATH.
    - 100 % fungerande autostart vid inloggning:
      * Script/autostart.py: read-back-verifiering av HKCU\…\Run, automatisk
        fallback till Windows Startup-mapp (%APPDATA%\…\Startup\ParmetikettGenerator.vbs)
        om registret blockeras av GPO/Defender, filtrering av 0-byte
        WindowsApps-stubbar, dubblettrensning samt verify_and_heal_autostart().
      * Bakåtkompatibel nyckel (§4): settings_store.DEFAULT_SETTINGS["autostart_enabled"] = False
        + automatisk självläkning i sjalvlakning.heal_autostart_if_moved() och
        korrekt UI-rollback om autostart ej stöds på plattformen.
    - Tester: 10 nya i tests/test_omstart.py & tests/test_autostart.py — 347 st totalt.
-->
  v7.36 — ÄNDRINGAR (2026-12-04, v1.19.1 — Kopiera alla loggar i ett klick)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARBEGÄRAN: "knapp i appen/adminpanelen för att kopiera all text i
    loggarna för enkel och snabb felsökning":
    - Script/loggar.py: LogManager.format_all_logs_text() samlar versionshuvud,
      aktiva fel (fel_log.jsonl), ev. aktivt filter, daglogg, live-applogg
      och 7-dagars arkiv i ett kopieringsklart block med automatisk maskering
      av känsliga hemkataloger.
    - GUI (folder.py) & ikoner (Script/ikoner.py): knappen "📋 Kopiera alla loggar"
      (kortkommando Ctrl+Shift+C + duotone-ikon copy_logs) på Loggar-fliken,
      i adminpanelen (Inställningar → App & system), på Hjälp-fliken och i
      menyn Hjälp & Stöd.
    - Tester: 3 nya i tests/test_daglogg.py — 337 st totalt.
-->
  v7.35 — ÄNDRINGAR (2026-12-04, v1.19.0 — Batch #5 förslag #2 & #3)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARVAL: "2,3" ur Aktiv batch #5:
    - #2 Dubbelsidig rygglapp (fram- & insida):
      * Script/label.py: mirror_x_for_duplex() + draw_label_backside()
        ritar speglad baksida på nästa A4-sida (x_back = A4_WIDTH - x_front - width)
        så fram- och baksida passar på millimetern vid dubbelsidig utskrift.
        Visar pärmens rubrik + innehållslista (eller skrivlinjer om fältet lämnas tomt).
      * Bakåtkompatibel inställningsnyckel (§4): settings_store.DEFAULT_SETTINGS["duplex_backside"] = False.
      * GUI (folder.py): synkad kryssruta "🔄 Dubbelsidig rygglapp (innehåll på baksidan)"
        i Generator & Inställningar + baksidesfält bredvid varje etikettrad.
    - #3 Lokal säkerhetskopiering i ett klick (ZIP):
      * Ny modul Script/lokal_backup.py: create_local_backup() & restore_local_backup()
        packar inställningar, profiler, logotyper och lokala datafiler atomiskt
        med SHA-256 BACKUP_MANIFEST.json; återställning blockerar path traversal,
        symlänkar, arkivbomber och programkod (.py/.vbs/.exe) samt länkar
        automatiskt om flyttad last_logo_path på den nya datorn.
      * GUI & ikoner: "📦 Säkerhetskopiera lokal data (ZIP)" &
        "📥 Återställ lokal backup (ZIP)…" i menyn Uppdatera, Inställningar och Hjälp
        + nya vektorikoner backup_zip och restore_zip.
  · Tester: 6 nya i tests/test_dubbelsidig_och_backup.py — 334 st totalt.
-->
  v7.34 — ÄNDRINGAR (2026-12-04, v1.18.2 — donationsmeny i app+git + skarpare logotyp v3 + vektorikoner v3)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARÖNSKEMÅL: "donationsmenyn i appen med upgifterr ska varaq kvar,
    tänkte mest utöver det — återinför donationsmentn i app + på git" +
    "Bättre logotyp (skarpare) som används överallt, även vector för tryck
    som är redigeringsbar + nya bättre ikoner".
  · DONATIONSMENY I APP & PÅ GIT:
    - Ny egen toppmeny i menyraden: "💖 Donera / Stöd" (utöver undermenyn i
      Hjälp & Stöd, högerklicksmenyn och systemfältsmenyn), direktknapp
      "💖 Stöd / Donera" på Hjälp-fliken samt donationsdialog (_show_support_dialog)
      med skarp logotyp och direktknappar för PayPal & Ko-fi.
    - Återinförda fullständiga donationslänkar i README.md (hålls fortfarande
      kort, ~35 rader) och i Hjälp-fliken + SUPPORT.md.
  · SKARPARE LOGOTYP v3 ÖVERALLT + REDIGERBAR TRYCKVEKTOR:
    - Script/appbrand.py v3: fylligare nordisk gaffelpärm med 3 trappade
      registerflikar, högkontrast etikettficka, pixeloptimerad småikons-SVG
      (16/24/32 px) + 4× supersampling med UnsharpMask (48–512 px) + äkta
      multi-size .ico + redigerbart SVG- & CMYK-PDF-tryckpaket.
    - Används i fönsterikon, tray, .lnk, alla 4 flikar, Om-/Stöddialoger samt
      som äkta vektorbanor på ryggetiketter, index, verifikat och arkivindex.
    - Oförändrade äldre inbyggda v1/v2-brandfiler uppgraderas automatiskt till
      v3 utan att någonsin röra användarens egna redigerade filer (§5b).
  · NYA BÄTTRE VEKTORIKONER v3:
    - Script/ikoner.py v3: 35 skarpa 24×24 duotone-vektorikoner (4× supersampling
      + UnsharpMask), inkl. nya paypal_donate och kofi_coffee för donationsmenyn.
-->
  v7.33 — ÄNDRINGAR (2026-12-04, v1.18.1 — kort README/release + 0 personuppgifter + skyddad lokal data)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARÖNSKEMÅL: "inte alls så mycket textr på relese sidan eller
    readme, ta bort alla personuppgifter från relesen och git, ska ej
    skriva över appens lokalt sparade uppgifter vid updater9ing".
  · KORTFATTAD TEXT: README.md trimmad från ~850 rader till ~42 korta,
    tydliga rader; GitHub Release-noterna nedbantade till 5 korta rader.
  · NOLL PERSONUPPGIFTER: alla personnamn och kund-/företagsnamn samt
    lokala maskinsökvägar borttagna ur hela git-trädet och releasen;
    automatiskt vakttest skannar samtliga git ls-files.
  · SKYDDAD LOKAL DATA VID UPPDATERING (§4 bakåtkomp.):
    updater.PROTECTED_LOCAL_EXTS + updater.is_protected_local_path() +
    manifest-medveten compare_files()/apply_update() garanterar att inga
    lokalt sparade filer (.json, .bak, .lnk, .csv, .db, .ini, bilder/PDF,
    Loggar/, Logotyp/, Profiler/, export/, assets/, data/ eller egna filer
    utanför föregående manifest) någonsin skrivs över eller raderas vid
    uppdatering. settings_store.load_settings/save_settings bevarar alla
    egna nycklar; sjalvlakning raderar aldrig sparad inkscape_path.
  · BATCH #5 (10-meddelanderegeln, AGENTS.md §6) tillagd i PDFSORTER_FORSLAG.md.
-->
  v7.32 — ÄNDRINGAR (2026-12-02, v1.18.0 — release-städning + självläkning + säkerhet & stabilitet)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARÖNSKEMÅL: "rensa uypp i reölese sidan, och gör om relesen med
    alla filer, lägg in självläkande funktion + stabalisera upp allt +
    gör det säkrare + allt bättre".
  · GITHUB RELEASES: samtliga 45 gamla releaser & taggar (v1.0.0–v1.17.0)
    raderade från GitHub Releases; EN ny ren Latest-release v1.18.0 med
    samtliga 55 spårade projektfiler sha256-verifierade i RELEASE_MANIFEST.json.
  · NY Script/sjalvlakning.py (§4 bakåtkompatibla tillägg):
    heal_startup(), heal_runtime_dirs(), heal_orphaned_backup(),
    heal_settings_and_paths() (intervallklampning + automatisk omlänkning
    av flyttad logotyp i Logotyp/ + rensning av död Inkscape-pekare),
    heal_brand_and_icons() (återskapar trasiga binärer utan att röra
    giltiga egna SVG:er, §5b), heal_autostart_if_moved(),
    check_python_modules_syntax(), build_health_summary(),
    atomic_pdf_write() + LockedPdfError, sanitize_filename(),
    escape_powershell_single_quoted(), redact_sensitive_text(),
    install_crash_shield().
  · Script/updater.py (§4 bakåtkomp.): verify_local_manifest(),
    run_update(..., force_repair=False) + "--heal"/"--repair" i CLI &
    Uppdaterare.vbs — självläker saknade/skadade projektfiler mot GitHub
    Latest även vid samma versionsnummer; strikt HTTPS/host-allowlist,
    taggvalidering, nätverks-retry, path-traversal-/symlänk-/bombvakt i
    extract_archive() samt atomisk filkopiering + full I/O-rollback.
  · Script/loggar.py + Script/diagnostik.py + Script/arkivindex.py +
    Script/ikoner.py + folder.py: trådsäker RLock + atomisk _write +
    MAX_APP_LOG_ENTRIES=1000 + heal_logs(); hemkatalogsmaskering +
    systemhälsosektion i diagnostikrapport; atomisk PDF-skrivning i alla
    PDF-flöden; knapp/meny "🩺 Självläkning & kontrollera filer" med ny
    duotone-ikon shield_heal (27 ikoner totalt) + systemhälsa i statusrad.
  · Tester: 16 nya (tests/test_sjalvlakning.py) — 326 totalt.
-->
  v7.31 — ÄNDRINGAR (2026-12-02, v1.17.0 — skarp logotyp v2 + tryckvektor + nya ikoner)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARÖNSKEMÅL: "Bättre logotyp (skarpare) som används överallt,
    även vector för tryck som är redigeringsbar + nya bättre ikoner".
  · Script/appbrand.py v2: ny gaffelpärm-vektorlogotyp i solida namngivna
    <g id="...">-lager (fixar MuPDF-buggen där <linearGradient> blev svart);
    horisontellt tryckoriginal app_logotyp_tryck.svg (med skärmärken &
    ordmärke) + äkta CMYK-vektor-PDF app_logotyp_tryck.pdf (write_print_vector_pdf)
    + export_print_vector_package() → export/; multi-size PNG (512..16 px,
    3× supersampling) + äkta Windows app_logotyp.ico (16–256 px). Smart
    uppgradering av oförändrad v1-hash, skriver ALDRIG över egna filer (§5b).
  · Script/logotyp.py + Script/label.py + Script/arkivindex.py (§4 bakåtkomp.):
    PRINT_DPI=600, load_sharp_print_logo(), _prepare_svg_bytes_for_mupdf()
    (gradient-stop-upplösning i minnet), VectorLogo + load_vector_logo() +
    draw_vector_logo_on_canvas() + finalize_vector_canvas() + pdf_has_vector_logo().
    SVG/PDF-logotyper ritas som ÄKTA redigerbara vektorbanor / PDF Form
    XObjects i rygg-, index-, verifikat- och arkivindex-PDF:er.
  · NY Script/ikoner.py: 26 duotone 24×24 SVG-vektorikoner (#1E3A5F +
    #F6A03C + on_accent-variant), lokalt redigerbara i assets/ikoner/*.svg,
    1x+2x HiDPI-cachad rendering i hela folder.py (flikar, knappar, menyer,
    högerklick, tray, sökfält).
  · Script/skarm.py: set_windows_app_id() för skarp aktivitetsfältsikon;
    folder.py: IconLocation (.ico) på skrivbordsgenväg, HiDPI-header,
    logotyp i rullgardinen + Om-dialog + Hjälp-banner + Arkivindex;
    Script/updater.py: "assets" tillagd i SKIP_DIRS (§5b).
  · Tester: 14 nya (tests/test_vektor_logotyp_ikoner.py) — 310 totalt.
-->
  v7.30 — ÄNDRINGAR (2026-12-02, v1.16.4 — diagnostikrapport + arkiv-checksumma)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARVAL: "2, 3" ur rekommendationslistan (diagnostikrapport +
    updater-checksumma).
  · NY Script/diagnostik.py: build_diagnostic_report (ren funktion —
    version/Python/bibliotek via importlib.metadata, settings rensade
    på last_logo_path/window_geometry av anroparen, bara filNAMN för
    logo/inkscape/export, aktiva fel via active_errors, senaste 40 via
    recent_app, dagloggs-räknare) + write_report → Loggar/diagnostik/.
  · GUI: "📋 Skapa diagnostikrapport" på Hjälp-fliken →
    create_diagnostic_report (poppar känsliga nycklar, samlar, skriver,
    öppnar, i18n).
  · UPDATER: RELEASE_MANIFEST.json i repot (sha256 × alla tracked
    filer, version) följer med arkivet; verify_manifest() efter
    extract FÖRE compare — skadat arkiv → _fel("UPD_MANIFEST") +
    avbrott utan ändringar; saknas manifest (äldre release) → bakåt-
    kompabelt. Vakttest (test_manifest) tvingar omgenerering per
    release (fångade stale-manifest direkt — arbetar som designat).
  · Tester: 9 nya (test_diagnostik.py) — 296 totalt.
-->
  v7.29 — ÄNDRINGAR (2026-12-02, v1.16.3 — verifikat-STANDARD 2 lappar/månad)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARÖNSKEMÅL: "i verifikat ska standarden vara 2 lappar per
    månad" (screenshot bekräftar: logotypen syns nu i PDF:erna —
    företagslogotyp ovanför VERIFIKAT/AUG/2/2026).
  · NYTT: accent-knapp "🧾 Skapa STANDARD (2 / månad)" FÖRST i
    Verifikat-rutan → create_verifikat_pdf(2) (ALLTID exakt 2,
    oavsett fältet); "Skapa valt antal / månad" (fält-styrd) och
    "Skapa BÅDA (1 & 2)" nedan som vanliga knappar (accent bort från
    BÅDA). i18n-pair. DEFAULT verifikat_per_month = 2 oförändrad.
  · Tester: 3 nya (StandardKnapptests) — 287 totalt.
-->
  v7.28 — ÄNDRINGAR (2026-12-02, v1.16.2 — Inkscape-koppling + Semesterlista-koll)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARÖNSKEMÅL: "jag installerar vincscape [Inkscape], knapp för
    att kunna koppla ihop dom" + länk till Tokke2/Semesterlista:
    "kolla i denna hur logotypen läses in".
  · SEMESTERLISTA-KOLL (klonad + sökt): ingen logotyp-inläsning finns
    (0 träffar på QIcon/QPixmap/setWindowIcon/PNG/drawImage/Image) —
    plugins ritar text/tabeller via reportlab. Inget att återanvända.
  · NYTT: inkscape_path-setting (''), set/get_preferred_inkscape,
    validate_inkscape (--version, "Inkscape"-check), find_inkscape
    prioriterar kopplad väg FÖRST (ogiltig → hoppa över), SVG/EPS-
    pipeline steg 0 = kopplad Inkscape, sedan PyMuPDF (huvudväg —
    Inkscape ALDRIG krav, §11), cairosvg, auto-Inkscape.
  · GUI: "🔗 Koppla Inkscape"-knapp + status-muted-label i Logotyp-
    rutan; toggle (auto-detekt → filväljare C:\Program Files\Inkscape\bin),
    _connect_inkscape (spara + logg LOGO), _update_inkscape_status;
    persistens i current_settings (P1-vakt) + återladdning i init.
  · Tester: 8 nya (test_inkscape_koppling.py) — 284 totalt.
-->
  v7.27 — ÄNDRINGAR (2026-12-02, v1.16.1 — BÅDA-varning + startlogotyp-logg)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDAR-RAPPORT (screenshot: VERSION.txt 1.16.0 ✓, konsol visar
    Exempel_AB.svg LÄST 474×80 + "Kunde inte läsa: Exempel AB.svg" — TVÅ
    filer, en fungerar): "varför funkar ej logotyp?" + verifikat utan
    logotyp.
  · KONSOL-KOLL: 8 Illustrator-SVG-funktioner (xlink/use, tspan,
    gradient, clipPath, metadata/DOCTYPE, style, bezier, textLength)
    alla LÄSTA — en fil som faller är sannolikt skadad (dialog visar
    ORSAK).
  · FIX 1 (bugg): verifiering-varningen visades EJ i BÅDA-läget
    (show_message=False) — nu warn_missing_logo-flagga; BÅDA
    sammanställer EN varning efter loopen (HÅRD: fel aldrig tysta).
  · FIX 2: sparad logotyp som inte kan läsas vid START loggas med
    orsak (LOGO_LOAD) — tidigare tyst försvinnande efter omstart.
  · Tester: 3 nya — 276 totalt.
-->
  v7.26 — ÄNDRINGAR (2026-12-01, v1.16.0 — logotyp-rullgardin + verifiering + garantier)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARÖNSKEMÅL: "logotypen finns inte med, är den för liten i svg
    mallen?" + "logotyp ska väljas från en rullgardinlista" + "ta bort
    så endast en branch är kvar … - hård regel" + regler-recap (AGENTS
    redan konsoliderad; JA bekräftat).
  · DIAGNOS: storleksmotorn bevisad OK — alla SVG-varianter (w/h,
    viewBox, liten w/h) ritas ~98 % av etikettbredden; saknad logo i
    användarens PDF kan ej reproduceras → garanti-trippel: floor
    LOGO_MIN_WIDTH_RATIO 0.55 (marginal-fall), skapar-verifiering
    pdf_has_embedded_images → varning + LOGO_DRAW (aldrig tysta),
    98 %-vakttest.
  · NYTT: logotyp-rullgardin (ParmComboBox, StrongFocus/hjul-vakt,
    _refresh_logo_combo ur Logotyp-mappen, ↻, val utanför mappen
    bevarad "★", gemensam _load_logo_from_path för bläddra + combo,
    i18n). Pyflakes vakten fångade saknad Tuple-import (fixad).
  · BRANCHER: main + arena/813a1786-p-rm RADERADE (gh api DELETE);
    arena/5b52c0a6-p-rm = GitHub-default — låst tills användaren byter
    default i GitHub Settings (token saknar admin). AGENTS §1 + §11.
  · BATCH #4 visad (10-meddelanderegeln). Tester: 7 nya — 273 totalt.
-->
  v7.25 — ÄNDRINGAR (2026-12-01, v1.15.8 — mushjul endast vid aktiv markering)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARÖNSKEMÅL: "alla textfält ska ej reragera på musscroll om
    dom inte är aktivt markerad".
  · ÄNDRAD REGEL (ångrar v1.8.0-bekvämligheten WheelFocus):
    ParmComboBox/ParmSpinBox → StrongFocus + wheelEvent-vakt
    (hasFocus → super().wheelEvent, annars event.ignore() → omgivande
    scroll-område rullar). Gäller 5 spinboxar + 4 rullgardiner.
  · VAKTER: test_qt_statik (WheelFocus förbjuden, StrongFocus ×2,
    hasFocus-vakt) — 266 totalt. AGENTS.md §11: hjul-regeln.
  · PROCESSNOT (vaktlära): först splice raderade 14 tester efter
    blocket → git checkout HEAD + exakt per-metod-splice. Räknade
    tester (266) före/efter — alltid jämför Ran-antal efter test-
    fil-ändringar.
-->
  v7.24 — ÄNDRINGAR (2026-12-01, v1.15.7 — skugga-klassificering: svart logotyp-text 100 % svart)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDAR-RAPPORT (screenshot: verifikat med mörkblått band i toppen
    av varje lapp): "varför vill ej loggan funka? storleken är bra men
    färgen på fonten ska vara 100% svart".
  · DIAGNOS (bevisat): bandet = appens MÖRKA BAKSIDA (v1.15.2/4) som
    felaktigt valdes — estimate_luminance komposit mot vitt gör tunn
    svart text på transparent bg (täckning < ~7 %) till luminans ≥ 0.93
    → "vit logotyp" → mörk baksida → svart text osynlig på mörkblått.
  · FIX: estimate_logo_shade(img) i logotyp.py — klassificering på
    ENBART opaka pixlar (nedskalad 200 px): 'light' (ljusa ≥ 92 % AND
    mörka ≤ 2 %) → mörk baksida ALLTID; 'dark' (mörka ≥ 55 %) → vit
    baksida endast vid kryssruta; 'mixed' → ingen baksida. draw_single_
    label byter beslut till skuggan. Spara logotyper (svart text) =
    'dark' → 100 % svart på vit etikett.
  · Tester: 6 nya (SkuggaTests + ende-till-ände: ingen mörkblå fill i
    PDF med tunn svart logotyp) — 266 totalt.
-->
  v7.23 — ÄNDRINGAR (2026-12-01, v1.15.6 — riktiga SVG:er bevisade + transparent-vakt)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDAR-RAPPORT (screenshot: Illustrator med Exempel_AB.svg öppen +
    Utforskare: samtliga filer typ "SVG-fil" 7–12.8 kB): "dessa
    logotyper används — kolla varför dom inte funkar".
  · KORREKTUR: v1.15.5:s HTML-diagnos baserades på feltolkning av
    lågupplöst screenshot — filerna är RIKTIGA SVG:er. Diagnosen
    behålls (den triggas bara på verklig HTML).
  · EXPERIMENT (bevis): MuPDF renderar <text>, CSS-klasser, viewBox
    utan w/h, stroke-utan-fill och use/defs OK (pixelandel mätt).
  · ÄNDE-TILL-ÄNDE: bred företags-SVG → appens laddare (590×78) →
    verifikat-ritning → PDF-pixelanalys: logotyp-zon 23 577 mörka px,
    text-zon 12 476 → BÅDA synliga i v1.15.4/5-kod. Användarens tomma
    PDF:er skapades med äldre versioner (1.15.0–1.15.3).
  · VAKT (v1.15.6): SVG som renderar HELT transparent (alpha max = 0)
    avvisas med Illustratör-tips (PNG/PDF/Create Outlines) — aldrig
    tyst osynlig logo; VITA logotyper laddas fortfarande (inverse).
  · Tester: 3 nya (test_logotyp_diagnos.py) — 261 totalt.
-->
  v7.22 — ÄNDRINGAR (2026-11-30, v1.15.5 — logotyp-diagnos)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDAR-RAPPORT (screenshot av Logotyp-mappen): flera filer med
    typ "Microsoft Edge HTML Document" — "dessa logotyper används,
    kolla varför dom inte funkar".
  · ROTORSAK: filer sparade FEL från webbläsaren har .svg/.png-namn
    men innehåller HTML — de kan ALDRIG renderas som logotyp; gamla
    svaret var bara "Kunde inte läsas" (fagligt).
  · FIX: diagnose_logo_file() (HTML-taggar i första 1 KB; SVG utan
    <svg>; 0 byte) → load_and_resize_logo avvisar FÖRE render med
    tydlig orsak; last_logo_error() → choose_logo/use_app_logo visar
    "ORSAK: …" i dialogen + LOGO_LOAD-loggen (HÅRD: fel aldrig tysta).
  · BEVISAT: HTML-som-SVG/HTML-som-PNG/tom avvisas med orsak; riktig
    SVG laddas oförändrad (regressionstest).
  · Tester: 6 nya (test_logotyp_diagnos.py) — 258 totalt.
-->
  v7.21 — ÄNDRINGAR (2026-11-30, v1.15.4 — verifikat 4 rader + logotyp alltid synlig)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDAR-RAPPORT (screenshots): "VERIFIKAT DEC 1 — ny rad på varje
    och centrerad, logotypen saknas även efter jag valt".
  · ROTORSAK 1: build_verifikat_texts returnerar redan
    "VERIFIKAT\\nDEC\\n1\\nÅR" — men fill-läget ritade \\n som glyfer
    (□) på EN rad. FIX: fill-vägen respekterar explicit \\n som egna
    centrerade rader; NY _fit_lines (gemensam font: breddaste raden
    fyller bredden + alla rader fyller höjden); text_line_count =
    antal \\n-rader (logotypen storlekssätts rätt ovanför blocket).
  · ROTORSAK 2: företagslogotypen nästan VIT → osynlig på vit etikett
    när logo_contrast-kryssrutan av. FIX: inverse-kontrast (vit
    logotyp → mörk baksida #1E3A5F) gäller ALLTID; kryssrutan styr
    endast den vita baksidan för mörka logotyper. logo_contrast
    default true (§4: sparade värden vinner via _coerce).
  · Tester: 5 nya äkta PDF-tester — 252 totalt.
-->
  v7.20 — ÄNDRINGAR (2026-11-30, v1.15.3 — P0: verifikat-knappen + Qt checked)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARFRÅGA: "varför, när det är och alltid ska vara 2 per månad
    vid verifikat" — felet "måste vara 1–12" trots Lappar: 2.
  · ROTORSAK: verifikat_one.clicked.connect(self.create_verifikat_pdf)
    → Qt skickar checked=False in i per_month → int(False)=0 →
    ValueError. Knappen fungerade ALDRIG i Qt-versionen (BÅDA-knappen
    utan parametrar fungerade — därför fungerade 1.8.1-loggens skapande).
  · FIX 1: lambda-koppling (_checked=False) för verifikat_one.
  · FIX 2: bool-vakt i create_verifikat_pdf (isinstance bool → fältet).
  · FIX 3: create_pdf-knappen samma lambda-mönster (fungerade av
    misstag: checked=False == print_after=False).
  · VAKT: test_signal_kopplingar.py — AST-svep förbjuder direkt
    .connect(self.M) där M har positionella parametrar; 2-per-månad
    giltig + default 2 + sparas. 7 nya tester — 247 totalt.
-->
  v7.19 — ÄNDRINGAR (2026-11-30, v1.15.2 — P0: fill-läget ritade aldrig text)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDAR-RAPPORT (screenshots): verifikat-PDF med 12 RAMAR helt
    TOMA ("helt toma även om man val logotyp och verifikat").
  · ROTORSAK (bevisad med repro): draw_single_label-guarden
    "not has_text or not initial_lines" — i fill-läget (v1.10.0) är
    initial_lines ALLTID tom (radbrytning hoppas över) → tidig retur
    FÖRE texten. Alla fill-läge-PDF:er 1.10.0–1.15.1 saknade text
    (ram + logotyp ritades). Statiska tester såg ej renderingen.
  · FIX: guard → "not has_text or (not fill_text and not initial_lines)".
  · INVERSE KONTRAST: luminance >= 0.93 (nästan vit logotyp) → mörk
    baksida #1E3A5F (vit logotyp var osynlig på vit etikett).
  · FEL ALDRIG TYSTA: set_logo_error_sink — logotypfel under PDF-
    ritning → folder.py kopplar till log_error("LOGO_DRAW").
  · TESTER: 8 nya ÄKTA PDF-tester (reportlab→PyMuPDF-extraktion av
    text/bilder/ritobjekt/baksidefärg; sink-utlösning via trasig
    ImageReader) — 240 totalt. AGENTS.md §11 uppdaterad.
-->
  v7.18 — ÄNDRINGAR (2026-11-30, v1.15.1 — tray-klick öppnar appen)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDAR-RAPPORT: "funkar ej att starta från tray" (+ screenshot:
    kraschande 1.13.0-installation — updatera först!).
  · ROTORSAK 1: QSystemTrayIcon hade EJ activated-koppling — klick på
    ikonen gjorde ingenting (endast snabbmenyn). FIX: _on_tray_activated
    (Trigger + DoubleClick) → _show_from_tray.
  · ROTORSAK 2: _show_from_tray använde show() som kan återställa
    fönstret MINIMERAT (osynligt). FIX: rensa WindowMinimized +
    WindowActive + showNormal() + raise_() + activateWindow().
  · Notistext: "klicka på ikonen för att öppna".
  · AGENTS.md §9: klick-öppning + showNormal dokumenterad.
  · Tester: 5 nya (test_tray_aktivering.py) — 232 totalt.
-->
  v7.17 — ÄNDRINGAR (2026-11-30, v1.15.0 — kvalitet & prestanda §11)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARÖNSKEMÅL: "gör allt bättre" → §11-stående kvalitetskraven.
  · SKÄRPA: setHighDpiScaleFactorRoundingPolicy(PassThrough) FÖRE
    QApplication i main() — 1:1-skala mot skärmens DPI (ingen grumlig
    avrundning på 125/150 %).
  · LOGOTYP: SVG_EXPORT_DPI_FACTOR 1.5 → 3.0 (skarpare nersampling,
    300 dpi oförändrad; MM_TO_PIXELS-geometri orörd).
  · ENERGI/DISK: _splitter_save_timer (QTimer singleShot 400 ms) —
    _on_splitter_moved skriver INTE disk per pixeldrag; ny
    _persist_splitter_sizes gör sparningen. Midnatt = en lång
    singleShot (next_midnight_delay), ingen poll.
  · MINNE: daemon-trådar + deleteLater-vakter.
  · QSS: QListWidget/QTreeWidget 26 px-rader + hover + orange markering.
  · Tester: 8 nya (test_kvalitet.py) — 227 totalt.
-->
  v7.16 — ÄNDRINGAR (2026-11-30, v1.14.3 — P0: startkrasch antal_spin)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDAR-RAPPORT: AttributeError 'MainWindow' object has no
    attribute 'antal_spin' vid start (install 1.13.0).
  · ROTORSAK: v1.12.0-layouten lät update_label_fields(False) stå i
    slutet av _build_generator_tab medan antal_spin flyttats till
    _build_settings_tab (körs efter) → krasch vid VARJE start i
    release 1.12.0–1.14.2 (statiska tester såg ej ordningen).
  · FIX: anropet flyttat till __init__ efter alla _build_* (rad ~633).
  · VAKTER: tests/test_p0_startup_order.py (3 AST-test: init-anrop
    efter alla byggen; ingen _build_* anropar metod som läser widget
    skapad i senare bygge; update_label_fields widgets finns före).
    Lambda-medveten traversal (klick-callbacks ej byggtid) + __init__-
    initieringar före första bygget räknas som tidiga.
  · Tester: 219 totalt.
-->
  v7.15 — ÄNDRINGAR (2026-11-30, v1.14.2 — Uppdaterare.vbs)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARÖNSKEMÅL: "gör en vbs fil för updatering om appen ej startar".
  · NYTT: Uppdaterare.vbs i approten (dubbelklick): updateraren körs
    dolt (stil 0, väntar=True → exitkod), python-detektion (python →
    py -3, MS Store-stubb 9009 → nästa kandidat), logg till
    Loggar\vbs_updaterare.log, lyckad uppdatering → appen startas via
    pythonw (HÅRD §2b), fel → notepad + förklarande MsgBox (Python
    saknas / ModuleNotFoundError → pip-hint). Strängliteraler rena
    ASCII (ANSI-vakttest).
  · Vakttester: 6 nya (test_vbs_updaterare.py: ASCII-strängar, dolt
    anrop+väntan, logg/notepad, pythonw-start, updater-exitkoder,
    git-spårad + ej ignorerad) — 216 totalt.
-->
  v7.14 — ÄNDRINGAR (2026-11-30, v1.14.1 — skriv ut igen + robust omstart)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDAR-RAPPORT: "startar inte efter upd" — användaren låg på
    1.13.0 när auto-omstarten (v1.14.0) inte fanns ännu; dessutom
    förbättrades omstarten: subprocess.Popen([pythonw, script], cwd) +
    QApplication.quit() i stället för os.execv (robustare på Windows,
    tray stängs rent).
  · #5 (batch #3): loggar.print_history(days=3, limit=10) — UTSKRIFT-
    poster ur dagloggarna, senaste först (reversed inom dagen) →
    Loggar-fliken: QListWidget "🖨 Utskriftshistorik (senaste 10)" +
    "🖨 Skriv ut igen" (os.startfile print; varnar om fil saknas; ny
    UTSKRIFT-post loggas → hamnar direkt i listan).
  · Tester: 6 nya (test_utskrift_historik.py) — 210 totalt.
-->
  v7.13 — ÄNDRINGAR (2026-11-30, v1.14.0 — auto-omstart + alltid minimerad + AGENTS-konsolidering)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARÖNSKEMÅL (regel-recap + "ja" till AGENTS.md-konsolidering).
  · NYTT: _restart_app() (os.execv + pythonw) — manuell uppdatering:
    omstart direkt efter OK-dialog; auto-upd 00:00: tray-notis +
    QTimer.singleShot(3000, restart), return (nya instansen schemalägger
    midnatt själv). HÅRD regel → AGENTS.md §2b.
  · start_minimized default True ("starta alltid minimerat") — HÅRD →
    AGENTS.md §9. Graciös fallback utan tray oförändrad.
  · AGENTS.md konsoliderad: §2b + §5b (rent repo — vakttester i
    test_appbrand) + §3 städning + §8 daglogg + §11 logotypmotor/layout.
  · Tester: 5 nya (test_omstart.py) — 204 totalt.
-->
  v7.12 — ÄNDRINGAR (2026-11-30, v1.13.0 — start minimerad i tray + P1-persistens)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARÖNSKEMÅL: "starta alltid minimerad i tray" + fråga om Inkscape
    (SVAR: nej — PyMuPDF ingår sedan v1.10.1; användaren står på 1.8.1 i
    loggen, fyra releaser efter logotyp-fixen).
  · NY kryssruta "🔽 Starta minimerad i systemfältet (tray)"
    (start_minimized_check) på Inställningar-fliken; main() skippar
    window.show() när start_minimized + tray finns → tray-notis + logg
    (kategori START); annars show() som vanligt (graciös fallback).
  · P1-BUGGFIX: minimize_to_tray + separate_row_pdfs sparades ALDRIG —
    de saknades i current_settings (toggle → save_settings skrev gamla
    värden). Nu lästa från widgetarna; vakttest för alla tre.
  · §4: ny additiv nyckel start_minimized (default False).
  · Tester: 5 nya — 199 totalt.
-->
  v7.11 — ÄNDRINGAR (2026-11-30, v1.12.0 — layout: splitter + brand-header)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARÖNSKEMÅL (med screenshot): "anpassa layout, fixa logan,
    bättre överallt". Screenshot visade 1.8.1 (gamla suffix) + klämd
    vänsterpanel (fixed 330) med avhuggna knappar + tom högersida.
  · QSplitter(-horizontal) mellan vänsterpanel/etikettrader: stretch 0/1
    (höger växer), ej collapsible, handle 6px + accent-hover i QSS.
  · splitter_sizes ("vänster,höger") sparad vid splitterMoved →
    settings (ny additiv nyckel), återställd vid start om båda ≥200.
  · Vänsterpanel: setFixedWidth(330) → setMinimumWidth(330).
  · BRAND-HEADER: 40px app_logotyp_128.png + "Pärmetikett Generator"
    överst i vänsterpanelen (logotypen syns i appen; graciös fallback).
  · Tooltip på arkivindex-knappen. QPixmap-import. i18n: app-namn.
  · Sandbox-omstart igen (HEAD rullad till bas) — recovery före commit.
  · Tester: 5 nya layout-vakter — 194 totalt.
-->
  v7.10 — ÄNDRINGAR (2026-11-30, v1.11.0 — avancerat dagligt loggsystem)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARÖNSKEMÅL: "Avancerat dagligt loggsystem".
  · loggar.py: dagliga JSONL-filer Loggar/dagar/YYYY-MM-DD.jsonl —
    log_app(meddelande, nivå, kategori="") + log_error skriver BÅDE
    app_log/fel_log (oförändrat API) OCH dagfilen (kategori = START/PDF/
    UTSKRIFT/LOGO/felkod). Nya metoder: day_file_path, list_days,
    load_day(day, nivå, query), day_summary (poster/info/varning/fel/
    start/pdf/utskrift/uppdatering/kategorier), export_day_text,
    cleanup_days(days=DAG_RETENTION_DAGAR=90). daily_housekeeping
    (+day_retention) rensar dagfiler; arkiv 7 dagar oförändrat.
  · folder.py Loggar-fliken: dag-combo + nivå-combo (Alla/INFO/VARNING/
    FEL) + sök + 💾 Exportera (textfil i Export) + 🔄; dagssammanfattning;
    live-applogg 25 rader under dagsvyn. Kategorier på strategiska
    call-sites (START/PDF/UTSKRIFT/LOGO).
  · settings: log_retention_days (7–365, default 90) + spin på
    Inställningar-fliken; housekeeping använder värdet.
  · Sandbox-startade om MIT I TUR (2:a gången): venv borta + HEAD
    rullad till bas — recovery kördes igen (fetch + mixed reset till
    origin-tip) INNAN commit; worktree-filer överlevde alltid.
  · Tester: 13 nya (test_daglogg.py) — 189 totalt.
-->
  v7.9 — ÄNDRINGAR (2026-11-27, v1.10.2 — rent repo/release)
  ───────────────────────────────────────────────────────────────
  · ANVÄNDARÖNSKEMÅL: "på git och i releasen ska det inte finnas några
    logotyper eller annan info … appen skapar den man lokalt och om den
    saknas … ska aldrig skriva över svg-filer … samma med json-mappar".
  · NY Script/appbrand.py: APP_LOGOTYP_SVG_CONTENT inbäddad (vektor-
    logotypen som kod) + ensure_local_brand(assets_dir) — skriver
    app_logotyp.svg / _512.png / _128.png ENDAST om de saknas
    (PNG via PyMuPDF-rendering av SVG:n; skriver aldrig över).
  · folder.py main(): ensure_local_brand(ASSETS_FOLDER) före QApplication.
  · GIT/RELEASE RENT: assets/ borttaget ur trädet (3 filer) +
    Script/__pycache__ (3 .pyc); .gitignore + assets/, settings.json.bak,
    settings.json.tmp. Vakttester: git ls-files utan assets/pyc/json;
    check-ignore verifierar.
  · updater.py SKIP_FILES += settings.json.bak/.tmp — lokala json rör
    aldrig (blir aldrig to_remove bara för att release saknar dem).
  · ANMÄRKNING: sandbox-reset hade drivit lokal HEAD till bas-commiten
    (b4a7882) — recovery (fetch + mixed reset till origin-tip 5808f09)
    kördes först denna tur; alla föregående releaser påverkas ej (tags
    + arkiv låg på remote och verifierades där).
  · Tester: 15 nya — 176 totalt.
-->
  v7.8 — ÄNDRINGAR (2026-11-27, v1.10.1 — logotyp utan Inkscape-krav)
  ───────────────────────────────────────────────────────────────
  · RAPPORTERAT: "logotypen syns ej / följde inte med" + "ska ej ha
    inkscape som ett krav".
  · ORSAK: PyMuPDF fanns EJ i requirements.txt (updateraren kopierar
    inte pip-paket) och SVG-kedjan ledde med Inkscape/cairosvg först —
    utan externa verktyg blev logotypen tyst borta.
  · FIX: PyMuPDF>=1.24 i requirements.txt; SVG-kedjan = PyMuPDF →
    cairosvg → Inkscape (alla valfria utom PyMuPDF som ingår);
    ritfel → log_error("LOGO_DRAW") på Loggar-fliken; hjälptexten visar
    "Logotypmotor: PyMuPDF ✓ (ingår — inga externa verktyg krävs)".
  · Sandbox-verifierat: SVG → PNG (191 881 synliga pixlar) → logotyp
    syns i genererad PDF (1 548 orangea pixlar) även med fill_text.
  · ANVÄNDARE MÅSTE KÖRA: python -m pip install -r requirements.txt
    (updaterarens file-copy installerar inte paket).
  · Tester: 6 nya (2 riktiga renderings-tester) — 167 totalt.
-->
  v7.7 — ÄNDRINGAR (2026-11-27, v1.10.0 — tjock-rygg + inställningsflik + fill)
  ───────────────────────────────────────────────────────────────
  · STANDARD: label_type = "rygg_tjock" i DEFAULT_SETTINGS + alla
    fallbacks i folder.py (_label_type_value, __init__). Sparade värden
    vinner fortfarande.
  · NY FLIK "Inställningar" (_build_settings_tab): korten "Etiketter &
    utskrift" (multi, cut_lines, corner, barcode, contrast, antal) och
    "App & system" (auto-upd + sök-knapp, autostart, tray, PDF per rad,
    info om fill-läget). Tabordning: Generator|Inställningar|Hjälp|Loggar.
    Vänsterpanelen: Etikettyp + Logotyp + SKAPA/Skriv ut + arkivindex +
    export + Verifikat. text_size_spin + auto_shrink_check BORTTAGNA ur
    GUI + current_settings (DEFAULT-nycklarna finns kvar — kompatibilitet).
  · FILL-LÄGE (användarönskemål "texten ska alltid anpassas … 5px från
    kanterna, dela aldrig upp texten"): label.py FILL_TEXT_MARGIN_PT=5.0
    + FILL_MAX_FONT_PT=400 + _fit_single_line (linjär stringWidth-skalning:
    size = min(avail_w/bredd_vid_1pt, avail_h/line_spacing, cap));
    draw_single_label(fill_text=True) → lines=[text], aldrig radbrytning
    (initial_lines hoppas över), gäller rygg+index+verifikat (3 anrop).
  · Tester: 11 nya (test_fill_lage.py) — 161 totalt.
-->
  v7.6 — ÄNDRINGAR (2026-11-25, v1.9.0 — design: modern/enklare/proffsig)
  ───────────────────────────────────────────────────────────────
  · build_qss() SKRIVEN OM: kort-look (QGroupBox radius 10 + mjuk kant),
    platta understryknings-flikar (accent 3px), tysta sekundära knappar
    (vit/kant) + fyllda accentknappar, hover/pressed/disabled/fokus-
    tillstånd, rundade indikatorer, ränder i Loggar-tabellen (+
    setAlternatingRowColors(True)), ljus tabellheader, stilrena menyer
    (QMenuBar/QMenu), mörk QToolTip, smala 8px scrollbars utan pilar.
    Brand: #1E3A5F + #F6A03C bevarade.
  · ENKLARE UI: ALLA dev-suffix "(#N)"/"(REQ-K4)" borttagna från synliga
    texter (sv + en) — vakttest DesignTests.test_no_dev_suffixes_in_gui
    förbjuder dem i hela källan. Antal etiketter horisontell rad.
    Fönstertitel utan årtal. app.setWindowIcon (taskbar-ikon).
  · Inga funktionsändringar — samma layout/flow; i18n speglar nya texter.
  · Tester: 5 nya design-vakter — 150 totalt.
-->
  v7.5 — ÄNDRINGAR (2026-11-25, v1.8.1 — P0 språk-krasch + inaktiv-städning)
  ───────────────────────────────────────────────────────────────
  · RAPPORTERAD KRASCH: AttributeError: QGroupBox has no attribute
    'text' — apply_language kallade widget.text() på QGroupBox (har
    title()/setTitle()). Fix: separat isinstance-gren QGroupBox med
    title/setTitle. "Inställningar" tillagd i _I18N.
  · UPDATERAREN STÄDAR INAKTIVA FILERT (användarönskemål):
    cleanup_inactive_files(root) — __pycache__ + *.pyc/*.pyo + *.tmp +
    tomma mappar (efter to_remove). SKIP_DIRS skyddas UTOM __pycache__
    (hash-skip ≠ städ-skydd). Körs i apply_update steg 4 (efter
    verifiering); resultat-nyckel "städade" + applogg-rad. Publikt
    alias cleanup_inactive_files i __all__.
  · Tester: 7 nya — 145 totalt.
-->
  v7.4 — ÄNDRINGAR (2026-11-25, v1.8.0 — tray/print/språk/wheel/diagnos)
  ───────────────────────────────────────────────────────────────
  · #1 TRAY: QSystemTrayIcon (Visa/Uppdatering/act_auto_update synkad/
    Stöd/Avsluta); closeEvent → hide+notis när minimize_to_tray på;
    tray-toast vid auto-upd-installation. Kryssruta i Inställningar.
  · #2 SKRIV UT DIREKT: create_pdf(print_after) → os.startfile(path,
    "print") på win32; knapp bredvid SKAPA PDF; PRINT-loggkod.
  · #5 SEPARATA PDF:ER PER RAD: separate_row_pdfs-kryssruta — utöver
    samlad fil skapas en PDF per etikettrad (endast när >1 rad).
  · #7 GUI-SPRÅK sv/en: _I18N (45+ statiska texter) + _I18N_REVERSE +
    apply_language (widget-walk, menyer 2 nivåer, tabellrubriker,
    hjälp-text) + _switch_language (live, ingen omstart);
    build_help_text() med full EN-version. Meny: Hjälp & Stöd → Språk.
  · MUSHJUL: ParmComboBox/ParmSpinBox med Qt.WheelFocus — wheel verkar
    på omarkerade rullgardiner/spinboxar (Qt6-gate). Vakt: count
    QComboBox( == 0 i folder.py.
  · START UTAN TERMINAL: Starta_Parmetikett.vbs (dubbelklick, pythonw,
    stil 0) + menyval "Skapa skrivbordsgenväg" (PowerShell WScript.Shell
    .lnk, CREATE_NO_WINDOW). Autostart-valet oförändrat.
  · #9 SETTINGS-DIAGNOS: diagnose_settings(path, bak_path) — testläs;
    korrupt → reparera från .bak (uppdaterad vid varje sparning) eller
    default; atomisk sparning (tmp+replace). Anropas först i main().
    Nya nycklar: minimize_to_tray, separate_row_pdfs, gui_language.
  · Tester: 15 nya — 138 totalt.
-->
  v7.3 — ÄNDRINGAR (2026-11-25, v1.7.4 — 10-meddelanderegeln)
  ───────────────────────────────────────────────────────────────
  · PDFSORTER_FORSLAG.md: batch #1 → arkiverad; batch #2 visad (10 nya
    förslag: tray-ikon, skriv ut direkt, headless-CLI, dra-och-släpp,
    samlad serie-PDF, filnamnsmall, GUI-språk, "Vad är nytt"-popup,
    settings-självdiagnos, dela-fil). Inga återbrukade (25-listan +
    batch #1 uteslutna). Räknare: nästa batch efter 10 meddelanden.
  · Ingen kodändring — release enligt HÅRD regel (repo == Latest).
-->
  v7.2 — ÄNDRINGAR (2026-11-25, v1.7.3 — P0: QUrl från fel Qt-modul)
  ───────────────────────────────────────────────────────────────
  · RAPPORTERAD KRASCH: ImportError: cannot import name 'QUrl' from
    'PySide6.QtGui' — QUrl bor i CORE (QtCore), QDesktopServices i QtGui.
  · Fix: QtCore(QUrl, QTimer, Qt) + QtGui(QAction, QDesktopServices,
    QFont, QIcon).
  · NY VAKT: test_qt_names_in_correct_modules — validerar varje
    PySide6-import mot PySide6:s .pyi-stubbar (officiell sanningskälla,
    textfiler → körs i sandbox utan libGL). Negativt verifierad.
  · Lärdom (P0-mönster #4): Qt-namnens modulplacering kan validera
    STATISKT via stubbar — ingen riktig Qt-import behövs.
  · Tester: 123 totalt.
-->
  v7.1 — ÄNDRINGAR (2026-11-25, v1.7.2 — P0: NameError QAction i menyer)
  ───────────────────────────────────────────────────────────────
  · RAPPORTERAD KRASCH: NameError: name 'QAction' is not defined
    (folder.py _build_menus). Orsak: v1.7.0-importredigeringen
    rapporterade framgång men applicerades aldrig — QAction, QMenu,
    QDesktopServices, QUrl saknades i import-blocket.
  · Fix: import-blocket nu med QtGui(QAction, QDesktopServices, QFont,
    QIcon, QUrl) + QtWidgets(QMenu …).
  · NY VAKTKLASS QtImportTackningTests (AST, alltid körbar i sandbox):
    (1) varje Qt*-namn som används måste importeras; (2) explicit vakt
    för QAction/QMenu/QDesktopServices/QUrl; (3) pyflakes-vakt mot alla
    undefined names när pyflakes finns (skip annars).
  · pyflakes kördes över hela koden: endast ofarliga unused-imports;
    test_updater-annotation fixad (Dict/List utan import).
  · Lärdom (P0-mönster #3): phantom-success-redigeringar — verifiera
    ALLTID med grep/pyflakes efter edit_file; py_compile hittar inte
    NameError; statiska vakter måste täcka runtime-felklasser.
  · Tester: 122 totalt.
-->

<!--
  v6.9 — ÄNDRINGAR (2026-11-25, v1.7.0 — menyer + stöd à la TaskBord)
  ───────────────────────────────────────────────────────────────
  · folder.py: menybar — "Uppdatera" (sök upd nu, auto-upd 00:00
    toggle synkad med checkbox, export-mapp) och "Hjälp & Stöd"
    (autostart toggle synkad, Stöd-submeny: PayPal/Ko-fi/GitHub-stjärna,
    rapportera fel, GitHub-projekt, Om-dialog med VERSION).
  · Högerklick-kontextmeny på fönstret: Stöd + uppdatering + Om
    (Qt.CustomContextMenu).
  · Länkar öppnas via QDesktopServices (standardwebbläsaren); loggas i
    apploggen. SUPPORT_LINKS/GITHUB_PROJECT/GITHUB_ISSUES-konstanter.
  · SUPPORT.md tillagd (TaskBord-mallen anpassad: Pärmetikett Generator,
    P-rm-repo, samma donationslänkar, ingen MIT-claim — copyright-kod
    oförändrad) + länkad från README + STÖD-sektion i Hjälp-fliken.
  · Tester: 8 nya vakttester (menystruktur, länkar, kontextmeny, synk,
    Om, SUPPORT.md) — 116 totalt.
-->

<!--
  v6.8 — ÄNDRINGAR (2026-11-25, v1.6.0 — Qt ersätter tkinter)
  ───────────────────────────────────────────────────────────────
  · folder.py = Qt6-app (PySide6) — tkinter-GUI:t ERSATT (användarens
    beslut). Samma layout/funktioner; MainWindow ersätter LabelGUI.
  · folder_qt.py = kompatibel startare (from folder import main) —
    gamla genvägar/autostart-poster pekar dit och fortsätter fungera.
  · Script/autostart.py: default-skript folder_qt.py → folder.py.
  · requirements.txt: PySide6>=6.6 krävs; ttkthemes BORTTAGEN (§4 —
    meddelas i release).
  · tests/test_gui_statik.py (ttk-AST-vakt) borttagen — folder.py är Qt;
    test_qt_statik.py pekar nu på folder.py + nya vakter (ingen tkinter
    kvar, launcher, currentTextChanged, requirements).
  · test_nya_funktioner: smoke-tester vakt med PySide6.QtWidgets-import
    (sandbox saknar libGL → skip; Windows kör riktigt).
  · Tester: 108 totalt.
-->

<!--
  v6.7 — ÄNDRINGAR (2026-11-25, v1.5.0 — Qt6-version + autostart)
  ───────────────────────────────────────────────────────────────
  · NY GUI-fil folder_qt.py (PySide6): exakt samma layout/funktioner som
    folder.py (tkinter) — flikar Generator/Hjälp/Loggar, vänsterpanel,
    etikettrader med checkrutor, verifikat/arkivindex/updater. Qt-fördelar:
    automatisk hög-DPI (§11), inbyggd sortering + kolumnflyttning i
    Loggar-tabellen (§10), QSS-design i logotypfärgerna.
  · Script/autostart.py: enable/disable/is/get — HKCU Run-nyckel med
    pythonw.exe (ingen konsol, §9); winreg injicerbart för tester.
  · Script/skarm.ensure_no_console_streams(): sys.stdout/stderr → devnull
    om None (pythonw-skydd) — anropas FÖRST i folder.py main() och
    folder_qt.py-modulstarten.
  · Script/logotyp._run: CREATE_NO_WINDOW på Windows — skanning/konvertering
    blinkar aldrig terminalfönster (§9).
  · requirements.txt: PySide6>=6.6 tillagd (§4 — meddelas i release);
    folder.py (tkinter) fortsätter fungera utan den.
  · Tester: 20 nya — 105 totalt. Qt-GUI instansieras inte i sandbox
    (libGL saknas) → statisk AST/sträng-audit + riktiga offscreen-tester
    kan köras där Qt finns.
-->

<!--
  v6.6 — ÄNDRINGAR (2026-11-25, v1.4.1 — P0-startkrasch på Windows)
  ───────────────────────────────────────────────────────────────
  · RAPPORTERAD KRASCH (Windows, Python 3.15): _tkinter.TclError:
    unknown option "-command" vid ttk.Combobox (period/språk) — ttk har
    ingen command-option. Fix: .bind("<<ComboboxSelected>>", …).
  · Dold krasch fixad: ttk.Checkbutton(width=2) i checkrute-rader
    (width är inte en ttk.Checkbutton-option).
  · Statisk vaktest: tests/test_gui_statik.py — AST-skanning förbjuder
    ogiltiga ttk-options (Combobox command, Checkbutton width, Notebook/
    Progressbar/Entry command). OBS: ttk.Scrollbar/Scale HAR command.
  · updater.py: __main__-bootstrap — "python Script/updater.py" kör
    updateraren utan GUI ( för installationer som inte kan starta).
  · Tester: 3 nya vakttester — 85 totalt.
-->

<!--
  v6.5 — ÄNDRINGAR (2026-11-25, v1.4.0 — auto-uppdatering 00:00)
  ───────────────────────────────────────────────────────────────
  · updater.next_midnight_delay(): ms till nästa 00:00 (pure, tids-
    injektion); uppcatchning → 0 om appen startar inom 5 min efter
    midnatt (CATCHUP_WINDOW_MIN).
  · updater.auto_update(): tyst flöde (ALDRIG dialoger) — loggar i
    applog (start/klar/ingen ändring) och fellog (UPD_AUTO/UPD_CHECK).
  · updater.run_update(): serialiseringslås _UPDATE_LOCK (threading) —
    auto + manuell aldrig samtidigt.
  · folder.py: schemaläggare via root.after(delay, trigger) + tråd +
    queue-poll; reschemalägger efter varje körning; checkbox
    "Auto-uppdatering 00:00 varje dag" (settings: auto_update_daily,
    default True).
  · AGENTS.md §11: auto-uppdatering 00:00 varje dag dokumenterad.
  · Tester: 9 nya (tidslogik + tysta flöden) — 82 totalt.
-->

<!--
  v6.4 — ÄNDRINGAR (2026-11-25, v1.3.0 — uppdaterare REQ-K4)
  ───────────────────────────────────────────────────────────────
  · Script/updater.py — filjämförande uppdaterare (REQ-K4, §3):
      1) get_latest_release_info() via api.github.com (Latest)
      2) vägrar releaser med target_commitish == 'main' (§1)
      3) compare_files(): relativ sökväg + sha256 mot release-källarkivet
         (codeload.github.com tar.gz) — uppdaterar ENDAST skillnaden
      4) backup till Uppdatering_backup/ (ändrade/raderade filer)
      5) apply_update(): kopiera nytt, radera utgånget
      6) verifiering: filuppsättning + hash EXAKT = releasen
      7) backup tas bort FÖRST vid lyckad verifiering; vid fel rollback
  · check_for_new_release(): tyst startkontroll (tråd, loggar i applog)
  · GUI: knapp "⬇️ Sök uppdatering (REQ-K4)" (bakgrundstråd + after-poll,
    ingen frysning), resultatdialog, fel → Loggar-fliken
  · Skydd: SKIP_DIRS (Loggar/Logotyp/Profiler/export/backup/pycache)
    + SKIP_FILES (settings.json) röras aldrig
  · VERSION.txt = installerad version (0.0.0 om saknas); release nyare →
    uppdatera, annars "Redan senaste versionen"
  · .gitignore: Uppdatering_backup/ tillagd
  · Inga externa beroenden (urllib + tarfile + hashlib, stdlib)
  · Tester: tests/test_updater.py (17 st, helt offline via injicerade
    fetch_info/download_archive) — 73 tester totalt
-->
<!--
  v6.3 — ÄNDRINGAR (2026-11-25, v1.2.0 — loggsystem + skärm/DPI)
  ───────────────────────────────────────────────────────────────
  · §8 Loggsystem: Script/loggar.py — LogManager med applog (INFO) och
    fellog (aktiva fel, unika per kod). Åtgärdat fel tas bort automatiskt
    (resolve_error) eller manuellt (clear_errors, Loggar-fliken).
    Gårdagens poster arkiveras till Loggar/arkiv/<logg>_<datum>.jsonl;
    arkiv raderas efter 7 dagar (daily_housekeeping vid start).
  · Ny flik "Loggar" i GUI:t: fellogg-Treeview (sortera klick + flytta
    drag via Script/gui_helpers.py §10) + applogg-vy.
  · Loggningspunkter: LOGO_LOAD, LOGO_MARGIN, PDF_CREATE,
    VERIFIKAT_CREATE, ARKIVINDEX_CREATE, SETTINGS_READ/SAVE, MAPPOPEN,
    OPPNA_PDF.
  · §11 Skärm/DPI: Script/skarm.py — SetProcessDpiAwarenessContext(-4)
    (Windows, före fönstret), tk-scaling efter DPI, Segoe UI 10pt,
    startgeometri = max höjd (skärm − taskbar-reserv) + anpassad bredd
    (sparminnad) + centrerad. Fönsterikon = assets/app_logotyp_512.png.
  · Appens logotyp: assets/app_logotyp.svg (redigerbar vektor för tryck)
    + 512/128 px ikoner; knapp "Använd appens logotyp".
  · Buggfix: _render_with_pymupdf öppnar SVG via filsökväg (stream gav
    fel aspekt). Loggar/ tillagd i .gitignore.
  · Tester: tests/test_loggar_skarm.py — 56 tester totalt.
-->
<!--
  v6.2 — ÄNDRINGAR (2026-11-25, v1.1.0 — från 25-förslagslistan)
  ───────────────────────────────────────────────────────────────
  · Checkruta per etikettrad: endast ikryssade rader skrivs ut / ingår i
    arkivindex (folder.py: _included_texts()).
  · Förslag #1 Smart arkivindex: Script/arkivindex.py — A4-indexark med
    platskoder A1-01, A1-02 …; knapp "Skapa arkivindex (A4)".
  · Förslag #2 Streckkoder: Script/streckkod.py — Code 128-B (ISO 15417),
    verifierad mönstertabell; valfritt band i etikettens underkant.
  · Förslag #10 Kvartal/halvår: verifikat med period=manad|kvartal|halvar
    (Q1–Q4, H1–H2). Filnamn: verifikat_<år>_kvartal_N_per_kvartal.pdf osv.
  · Förslag #11 Flerspråkighet: månadsförkortningar se/en/no
    (MONTHS_SE/EN/NO + validate_language).
  · Förslag #16 Automatisk logotypkontrast: logotyp.estimate_luminance()
    + vit baksida bakom mörka logotyper (tröskel 0.55).
  · Förslag #22 Hörnmarkeringar: label.corner_mark_lines() — L-formade,
    förstärkta hörnmarkeringar per etikett.
  · Nya settings-nycklar (bakåtkompatibla): verifikat_period,
    verifikat_language, barcode_labels, corner_marks, logo_contrast.
  · Tester: tests/test_nya_funktioner.py (37 tester totalt).
-->

  Python: 3.12+
  UI-ramverk: Tkinter + ttkthemes (BEHÅLLS — se sektion 13)
═══════════════════════════════════════════════════════════════════════════════

  OBS: HELA denna fil är dokumentation. Allt som INTE är kod är bortkommenterat
  enligt önskemål. Ingen körbar kod finns i denna spec.

  Denna spec är skriven för att vara EXTREMT utförlig så att den kan klistras
  in i en ny chatt och ge full kontext om:
    - Vilka filer som finns
    - Vilka importer varje fil har
    - Vilka funktioner varje fil innehåller (och vad de gör)
    - Vad som är gjort och vad som är kvar
    - Kända buggar + åtgärdsplan
    - Framtidsplan
═══════════════════════════════════════════════════════════════════════════════
-->

<!--
  v6.1 — ÄNDRINGAR I DENNA OMHÄVNING (2026-11-24)
  ───────────────────────────────────────────────────────────────────────
  · PDF tillagd som logotypformat (första sidan används). Konvertering:
      PDF  : PyMuPDF → Ghostscript → Inkscape → pdftoppm
      SVG  : Inkscape → cairosvg → PyMuPDF
      EPS  : Ghostscript → Inkscape
  · Script/logotyp.py är nu single source of truth för logotypinläsning;
    de gamla funktionerna i label.py är tunna wrappers.
  · Nya filer: Script/verifikat.py (ren verifikatlogik) och
    Script/settings_store.py (settings.json). Krav: requirements.txt.
  · Knappen "Skapa BÅDA (1 & 2 per månad)" skapar verifikat för hela året
    i två PDF:er: verifikat_<år>_1_per_manad.pdf (12 lappar) och
    verifikat_<år>_2_per_manad.pdf (24 lappar). Filnamnen innehåller nu
    antalet lappar per månad. Det går fortfarande att välja 3–12/månad.
  · Rättat: typsnittsfallback, radbrytning av långa ord, sidbrytning i
    rutnät, tomma etikettlistor och toppmargin för logotyp på A4-sida.
  · Tester: tests/test_etiketter.py (python -m unittest discover -s tests).
-->



<!--
───────────────────────────────────────────────────────────────────────────────
  1. SYFTE / VAD PROGRAMMET SKA GÖRA
───────────────────────────────────────────────────────────────────────────────

  Pärmetikett Generator är ett GUI-program (Python + Tkinter/ttkthemes) som
  genererar utskriftsklara PDF-etiketter för pärmar och arkivering.

  HUVUDFUNKTIONER:
    - Skapa RYGGETIKETTER för pärmar:
        • Smal:  41 × 64 mm
        • Tjock: 57 × 64 mm
    - Skapa INDEX-etiketter (12 rader på A4 med numrering)
    - Skapa VERIFIKAT-etiketter för ett valt år:
        • Knapp för BÅDA varianterna: 1 och 2 lappar per månad
        • Övriga antal 1–12 lappar per månad går också att välja
        • Layout per lapp (fet text, en rad var):
              VERIFIKAT
              MÅN        (t.ex. JAN)
              NR         (t.ex. 1)
              ÅR         (t.ex. 2026)
        • Ordning: JAN 1, JAN 2, FEB 1, FEB 2, ... DEC
    - DYNAMISK logotyphantering:
        • Stöd för PDF, SVG, EPS, AI, PNG, JPG, BMP, GIF, TIFF
        • SVG konverteras via Inkscape
        • EPS/AI konverteras via Ghostscript (fallback Inkscape)
        • Logotyp skalas automatiskt oavsett originalstorlek
        • Logotyp CENTRERAS horisontellt inom marginalen
        • Logotyp placeras minst X px från toppen (justerbart i GUI)
    - DYNAMISK textanpassning:
        • Autoanpassad fontstorlek (krymper tills texten får plats)
        • Automatisk radbrytning
        • Centrerad text
        • Fet text (Helvetica-Bold / Arial-Bold om tillgänglig)
    - KLIPPLINJER (streckade skärmärken):
        • Kant till kant över hela arket (vertikalt + horisontellt)
        • Kan slås av/på med checkbox
        • Färg: grå, dash (2,2), tjocklek 0.3 pt
    - Justerbara marginaler (sida/topp för logotyp och text)
    - Dynamisk copyright som uppdateras med aktuellt år
    - Export: alla PDF:er sparas i undermappen 'export/'
    - Mushjulsscroll i etikettlistan

  NYA ÖNSKEMÅL (v6.0 — se sektion 9 checklista):
    - Endast 3 teman: Mörkt / Ljust / System
    - Knappar/flikar alltid tydliga och lättlästa oavsett tema (fet text)
    - Visa/dölj flikar individuellt via "Visa"-meny + högerklick
    - Mushjulsscroll överallt (✅ IMPLEMENTERAT i etikettlistan)
    - Single-instance-lock
    - Starta minimerat i systray, öppna via enkelklick
    - Ingen terminalruta ens med .py-extension
    - Alla inställningar sparas i JSON
    - Modernt och färgglatt UI, responsivt för alla fönsterstorlekar
    - INGET profil-SKAPANDE (profiler hanteras app-till-app på begäran)
───────────────────────────────────────────────────────────────────────────────
-->


<!--
───────────────────────────────────────────────────────────────────────────────
  2. MAPPSTRUKTUR (Fullständig — Faktisk + Planerad)
───────────────────────────────────────────────────────────────────────────────

  ProjektRot/
  │
  ├── folder.py                  ← HUVUD-GUI (startfil). Kör denna.
  │                                Kopplar ihop Script/label.py +
  │                                Script/logotyp.py
  │
  ├── spec.md                    ← DENNA FIL (dokumentation)
  │
  ├── settings.json              ← (PLANERAD) Alla persisterade inställningar
  │                                (tema, flik-synlighet, fönsterstorlek,
  │                                 senaste etikettyp, textstorlek,
  │                                 cut_lines, logo_top_px, verifikat, etc.)
  │
  ├── Script/                    ← Modulmapp (logik)
  │   ├── __init__.py            ← Gör Script till ett paket (SAKNAS — se bugg)
  │   ├── label.py               ← Etikett-ritlogik + marginaler + export-mapp
  │   ├── logotyp.py             ← Logotyphantering + export-mapp
  │   ├── theme_manager.py       ← (PLANERAD) Tema: dark/light/system
  │   ├── tray_manager.py        ← (PLANERAD) Systray + single-instance
  │   ├── settings_store.py      ← (PLANERAD) Läs/skriv settings.json
  │   └── ui_helpers.py          ← (PLANERAD) Visa/dölj flikar, mushjul
  │
  ├── Logotyp/                   ← Användarens logotypfiler (SVG/PNG/EPS/...)
  │                                Skapas automatiskt om den saknas.
  │
  ├── export/                    ← Genererade PDF:er sparas HÄR
  │                                Skapas automatiskt via get_export_folder().
  │                                Ex: export/rygg_smal_Titel.pdf
  │                                    export/verifikat_2026.pdf
  │
  └── Profiler/                  ← Profildata (oanvänd enl. beslut)
                                   Koden finns i label.py men används ej.

  OBS OM PROFILER:
    label.py innehåller redan kod för profilsparning (MarginSettings + JSON).
    Enligt beslut ska INGET profil-SKAPANDE byggas in i appen just nu.
    Profilkoden får ligga kvar (oanvänd) tills användaren ber om det.

  OBS OM RAMVERK:
    Tkinter + ttkthemes BEHÅLLS (se sektion 13).
    PySide6 är INTE aktuellt för detta projekt.
    Systray hanteras med pystray + Pillow (planerat).

  RADGRÄNSPOLICY:
    - Python-huvudfil:  max 1800 rader -> föreslå uppdelning
    - Hjälpfil:         max 1200 rader -> föreslå uppdelning
    - Om svaret inte ryms: dela i 2 delar med användarkommando emellan
───────────────────────────────────────────────────────────────────────────────
-->


<!--
───────────────────────────────────────────────────────────────────────────────
  3. FILÖVERSIKT — VILKEN FIL GÖR VAD (SNABBREFERENS)
───────────────────────────────────────────────────────────────────────────────

  ┌───────────────────────┬────────────────────────────────────────────────┐
  │ FIL                   │ ANSVAR                                         │
  ├───────────────────────┼────────────────────────────────────────────────┤
  │ folder.py             │ GUI (Tkinter + ttkthemes). Användarinteraktion.│
  │                       │ Bygger PDF-layout (rutnät). Startar ritning    │
  │                       │ via Script-modulerna. Innehåller:              │
  │                       │ etikettyp-val, logotyp-val, textfält           │
  │                       │ (mushjulsscroll), "Logga från topp (px)",      │
  │                       │ klipplinjer (checkbox), verifikat-sektion,     │
  │                       │ export/-mapp-knapp, hjälpflik.                 │
  ├───────────────────────┼────────────────────────────────────────────────┤
  │ Script/label.py       │ KÄRNLOGIK för ritning. Ritar enskild etikett,  │
  │                       │ ram, logotyp (centrerad + min topp-px),        │
  │                       │ autoanpassad text. MarginSettings, verktygs-   │
  │                       │ detektering, SVG/EPS-konvertering,             │
  │                       │ export-mapphantering, (oanvänd) profil-JSON.   │
  ├───────────────────────┼────────────────────────────────────────────────┤
  │ Script/logotyp.py     │ LOGOTYPHANTERING (fristående). Filväljare,     │
  │                       │ ladda/skala logotyp, konvertera SVG/EPS,       │
  │                       │ lista logotyper i mapp, centrerad              │
  │                       │ logotypposition, export-mapphantering.         │
  ├───────────────────────┼────────────────────────────────────────────────┤
  │ Script/theme_manager  │ (PLANERAD) 3 teman (dark/light/system).        │
  │ .py                   │ ttk-stilar, OS-detektering, läsbara            │
  │                       │ knapp/flik-färger (FET text).                  │
  ├───────────────────────┼────────────────────────────────────────────────┤
  │ Script/tray_manager   │ (PLANERAD) Systray-ikon. Single-instance-lock. │
  │ .py                   │ Start minimerat. Öppna via enkelklick.         │
  ├───────────────────────┼────────────────────────────────────────────────┤
  │ Script/settings_store │ (PLANERAD) Läs/skriv settings.json.            │
  │ .py                   │ Atomär skrivning, punktnotation.               │
  ├───────────────────────┼────────────────────────────────────────────────┤
  │ Script/ui_helpers.py  │ (PLANERAD) Visa/dölj flikar, mushjulsscroll,   │
  │                       │ responsiv layout, högerklick på flik.          │
  └───────────────────────┴────────────────────────────────────────────────┘

  VIKTIGT OM DUBBLETTER:
    folder.py importerar PRIMÄRT från Script/label.py (alias LabelModule).
    label.py och logotyp.py innehåller BÅDA liknande hjälpfunktioner
    (find_inkscape, convert_*, select_logo_file, load_and_resize_logo,
    compute_centered_logo_position, get_export_folder, get_export_path).
    Se KÄNDA BUGGAR (sektion 7) om risk för divergens.
───────────────────────────────────────────────────────────────────────────────
-->


<!--
───────────────────────────────────────────────────────────────────────────────
  4. DETALJERAD FIL-API — IMPORTER & FUNKTIONER PER FIL
  (Klistra in i ny chatt för att se exakt vad som ska matchas.)
───────────────────────────────────────────────────────────────────────────────


  ════════════════════════════════════════════════════════════════════════════
  4.1  folder.py   (HUVUD-GUI / STARTFIL)   ✅ IMPLEMENTERAD
  ════════════════════════════════════════════════════════════════════════════

  STATUS: ✅ Kompilerar OK. Alla funktioner implementerade.

  IMPORTER:
    import os
    import sys
    import tkinter as tk
    from tkinter import ttk, messagebox
    from pathlib import Path
    from datetime import datetime
    from typing import List, Optional
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from ttkthemes import ThemedTk
    import subprocess
    import re
    # Moduler (primärt):
    #   from Script import label as LabelModule
    #   from Script import logotyp as LogoModule
    # Fallback:
    #   import label as LabelModule
    #   import logotyp as LogoModule

  KONSTANTER:
    BINDER_SMALL_WIDTH  = 41 * mm
    BINDER_THICK_WIDTH  = 57 * mm
    BINDER_HEIGHT       = 64 * mm
    PDF_SIDE_MARGIN     = 10 * mm
    PDF_TOP_MARGIN      = 10 * mm
    PDF_SPACING         = 5 * mm
    A4_WIDTH, A4_HEIGHT = A4
    CUT_LINE_COLOR      = colors.grey    ← klipplinje-färg
    CUT_LINE_WIDTH      = 0.3            ← tjocklek (pt)
    CUT_LINE_DASH       = (2, 2)         ← streckmönster
    MONTHS_SE           = ["JAN","FEB","MAR","APR","MAJ","JUN",
                            "JUL","AUG","SEP","OKT","NOV","DEC"]
    DEFAULT_LOGO_FOLDER = Path(__file__).parent / "Logotyp"
    SETTINGS_FILE       = Path(__file__).parent / "settings.json"
                          (PLANERAD)

  MODULFUNKTIONER (top-level):

    get_copyright_year() -> int
      # datetime.now().year

    get_copyright_notice() -> str
      # "© Copyright Tokke2 <år> - All rights reserved"

    _get_out_path(filename: str) -> Path
      # Delegerar till LabelModule.get_export_path(filename).
      # Fallback: skapar <approt>/export/ manuellt om LabelModule saknar
      # get_export_path (bakåtkompatibilitet).
      # Returnerar Path till export/<filename>.

    main() -> None
      # Startbanner (50 tecken).
      # Visar export-mapp via LabelModule.get_export_folder().
      # Registrerar Arial-Bold (fallback: Helvetica-Bold).
      # ThemedTk(theme="arc") -> LabelGUI(root) -> mainloop().
      # (PLANERAT): check_single_instance() -> send_to_existing + exit.
      # (PLANERAT): hide_to_tray(root).

  KLASS: LabelGUI

    __init__(self, root: tk.Tk)
      # root.title = "Pärmetikett Generator <år>"
      # root.geometry = "900x600"
      #
      # Tkinter-variabler:
      #   type_var                 (StringVar: "rygg_smal"/"rygg_tjock"/"index")
      #   auto_shrink              (BooleanVar = True)
      #   multi_label              (BooleanVar = False)
      #   text_size_var            (IntVar = 16)
      #   antal_var                (IntVar = 1)
      #   verifikat_year_var       (IntVar = get_copyright_year())
      #   verifikat_per_month_var  (IntVar = 2)
      #   cut_lines_var            (BooleanVar = True)
      #   logo_top_px_var          (IntVar, init från LabelModule-inställningar)
      #
      # Instance-attribut:
      #   self.prepared_logo       (PIL.Image | None)
      #   self.logo_path           (str | None)
      #   self.labels_text         (List[tk.Text])
      #   self.logo_label          (ttk.Label)
      #   self.label_container     (ttk.Frame i canvas_widget)
      #   self.notebook            (ttk.Notebook)
      #   self.main_tab            (ttk.Frame)
      #   self.help_tab            (ttk.Frame)
      #   self.antal_entry         (ttk.Spinbox)
      #
      # Binder: Ctrl+N -> add_label_hotkey
      #         Command-n -> add_label_hotkey (macOS)

    setup_gui(self) -> None
      # Bygger hela gränssnittet.
      #
      # NOTEBOOK (ttk.Notebook):
      #   Tab "Generator" + Tab "Hjälp"
      #
      # VÄNSTER PANEL (ttk.Frame, padding=10):
      #   Etikettyp (Label + 3 Radiobuttons):
      #     "Smal (41×64 mm)"  -> "rygg_smal"
      #     "Tjock (57×64 mm)" -> "rygg_tjock"
      #     "Index (A4)"       -> "index"
      #     command: update_label_fields(True)
      #
      #   Separator
      #
      #   Logotyp (Label):
      #     Knapp "📁 Välj logotyp (SVG/PNG/JPG)..."  -> choose_logo
      #     Knapp "📂 Öppna Logotyp-mappen"           -> open_logo_folder
      #     self.logo_label (ttk.Label, "Ingen logotyp vald")
      #     "Logga från topp (px):" Spinbox(0–100)
      #       command: on_logo_top_changed
      #       trace_add("write"): on_logo_top_changed
      #
      #   Separator
      #
      #   Inställningar:
      #     "Textstorlek:" + Scale(8–32) + Label(värde)
      #     Checkbutton "✓ Autoanpassa text"              (auto_shrink)
      #     Checkbutton "✓ Flera etiketter"               (multi_label)
      #     Checkbutton "✓ Klipplinjer (kant till kant)"  (cut_lines_var)
      #     "Antal etiketter:" Spinbox(1–50)
      #       command: update_label_fields(True)
      #
      #   Separator
      #
      #   Knapp "📄 SKAPA PDF"            -> create_pdf
      #   Knapp "📤 Öppna Export-mappen"  -> open_export_folder
      #
      #   Separator
      #
      #   Verifikat:
      #     "År:" Spinbox(1900–2200) + "Per mån:" Spinbox(1–12)
      #     Knapp "🧾 GENERERA VERIFIKAT"  -> create_verifikat_pdf
      #
      # HÖGER PANEL (expand=True, fill="both"):
      #   Label "Etiketttext"
      #   scroll_frame (ttk.Frame):
      #     canvas_widget (tk.Canvas) + Scrollbar (vertical)
      #     self.label_container (ttk.Frame i canvas)
      #     bind <Configure> -> uppdatera scrollregion
      #   MUSHJULSSCROLL (implementerat):
      #     canvas_widget.bind_all("<MouseWheel>")   ← Windows/macOS
      #     canvas_widget.bind_all("<Button-4>")     ← Linux (upp)
      #     canvas_widget.bind_all("<Button-5>")     ← Linux (ned)
      #   update_label_fields() körs direkt
      #
      # HJÄLP-FLIK (tk.Text, disabled):
      #   Innehåller: version, copyright, bildformat-status
      #   (Inkscape/Ghostscript), dynamisk anpassning, klipplinjer,
      #   logga-från-topp, etikettyper, verifikat-info,
      #   export-mapp-sökväg, kortkommandon, logotypmapp-sökväg,
      #   installationsinfo.
      #
      # (PLANERAT):
      #   Tema-meny "Utseende" -> Mörkt/Ljust/System
      #   "Visa"-meny -> visa/dölj flikar
      #   Högerklick på flik -> "Dölj [fliknamn]"

    on_logo_top_changed(self) -> None
      # Läser logo_top_px_var (int, min 0).
      # Vid TclError/ValueError: returnerar tyst.
      # Sätter settings.logo_min_top_margin = value.
      # Sätter settings.logo_top_margin     = value.
      # Anropar LabelModule.set_current_settings(settings).

    update_label_fields(self, preserve_content: bool = False) -> None
      # Sparar ev. befintliga textvärden om preserve_content=True.
      # Förstör alla barn i label_container.
      # Skapar N textfält:
      #   count = 12 om "index", annars antal_var.get()
      #   Per fält: ttk.Frame + ttk.Label + tk.Text(h=2, w=40)
      # Återställer innehåll om preserve_content=True.

    add_label_hotkey(self, event=None) -> None
      # Om "index": visar info-dialog.
      # Annars: antal_var += 1 (max 50),
      #   update_label_fields(preserve_content=True).

    open_logo_folder(self) -> None
      # Skapar DEFAULT_LOGO_FOLDER om saknas.
      # Anropar _open_folder_in_os(folder).

    open_export_folder(self) -> None
      # Hämtar export-mapp via LabelModule.get_export_folder().
      # Fallback: <approt>/export/ (skapar vid behov).
      # Anropar _open_folder_in_os(folder).

    _open_folder_in_os(self, folder: Path) -> None
      # Windows: os.startfile(folder)
      # macOS:   subprocess.run(["open", folder])
      # Linux:   subprocess.run(["xdg-open", folder])
      # Vid fel: messagebox.showerror.

    choose_logo(self) -> None
      # LabelModule.select_logo_file() -> (filepath, filetype)
      # LabelModule.load_and_resize_logo(filepath) -> PIL.Image
      # Uppdaterar self.prepared_logo, self.logo_path, logo_label.
      # Grön text om OK, röd om fel, grå om ingen vald.

    _draw_cut_lines(self, c: canvas.Canvas, width: float, height: float,
                    cols: int, rows: int) -> None
      # Returnerar om cut_lines_var == False.
      # saveState() -> setStrokeColor/setLineWidth/setDash
      # Vertikala linjer:
      #   x = PDF_SIDE_MARGIN + col*(width+PDF_SPACING) och +width
      #   c.line(x, 0, x, A4_HEIGHT)  ← kant till kant
      # Horisontella linjer:
      #   y = A4_HEIGHT - PDF_TOP_MARGIN - row*(height+PDF_SPACING)
      #   c.line(0, y, A4_WIDTH, y)   ← kant till kant
      # restoreState()

    create_pdf(self) -> None
      # on_logo_top_changed()
      # Hämtar label_type och texter.
      # Validerar: index=12 fält, annars minst 1 ifylld.
      # Filnamn: rensas från ogiltiga tecken, max 40 tecken.
      # out_path = _get_out_path(filename)  ← export/-mappen
      # canvas.Canvas -> draw_index_labels eller draw_spine_labels
      # c.save() -> messagebox -> open_file(out_path)

    build_verifikat_texts(self, year: int, per_month: int) -> List[str]
      # Returnerar lista: "VERIFIKAT\n<MÅN>\n<NR>\n<ÅR>"
      # 12 månader × per_month, ordning: JAN 1, JAN 2, ..., DEC.

    create_verifikat_pdf(self) -> None
      # on_logo_top_changed()
      # Validerar år (TclError -> fel-dialog).
      # label_type "index" -> "rygg_smal".
      # out_path = _get_out_path(f"verifikat_{year}.pdf")
      # canvas.Canvas -> _draw_verifikat_labels -> c.save()
      # messagebox -> open_file(out_path)

    _draw_verifikat_labels(self, c: canvas.Canvas, texts: List[str],
                           width: float, height: float) -> None
      # max_rows, cols, per_page beräknas.
      # _draw_cut_lines per sida.
      # LabelModule.draw_single_label per lapp.
      # c.showPage() + _draw_cut_lines vid sida-bryt.

    draw_spine_labels(self, c: canvas.Canvas, texts: List[str]) -> None
      # width = SMALL/THICK beroende på type_var.
      # max_rows, cols beräknas.
      # _draw_cut_lines per sida.
      # LabelModule.draw_single_label per etikett.

    draw_index_labels(self, c: canvas.Canvas, texts: List[str]) -> None
      # Logotyp i toppen via LabelModule.draw_logo_on_page().
      # Klipplinjer: 2 vertikala + N horisontella (inline saveState).
      # LabelModule.draw_single_label per rad (ingen logotyp på raderna).

    open_file(self, path: Path) -> None
      # Windows: os.startfile(path)
      # macOS:   subprocess.run(["open", path])
      # Linux:   subprocess.run(["xdg-open", path])

    # === PLANERADE METODER ===
    _load_settings(self) -> None       # Läser settings.json vid start
    _save_settings(self) -> None       # Skriver settings.json
    _apply_theme(self, theme: str) -> None  # Byter tema via theme_manager
    _toggle_tab(self, tab_name: str, visible: bool) -> None
    _on_tab_right_click(self, event) -> None


  ════════════════════════════════════════════════════════════════════════════
  4.2  Script/label.py   (KÄRNLOGIK FÖR RITNING)   ✅ IMPLEMENTERAD
  ════════════════════════════════════════════════════════════════════════════

  STATUS: ✅ Kompilerar OK. Export-mapp implementerad.

  IMPORTER:
    from __future__ import annotations
    import os
    import json
    import shutil
    import tempfile
    import subprocess
    import traceback
    from datetime import datetime
    from typing import Optional, Tuple, List, Dict, Any
    from pathlib import Path
    from dataclasses import dataclass, asdict, field
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.lib.utils import ImageReader
    from PIL import Image
    from tkinter import filedialog, messagebox

  KONSTANTER:
    DEFAULT_LOGO_SIDE_MARGIN   = 2
    DEFAULT_LOGO_TOP_MARGIN    = 5
    DEFAULT_TEXT_SIDE_MARGIN   = 4
    DEFAULT_TEXT_TOP_MARGIN    = 4
    DEFAULT_LOGO_TEXT_SPACING  = 3
    LOGO_MIN_TOP_MARGIN_PX     = 5
    LOGO_MAX_WIDTH_MM          = 40 * mm
    LOGO_MAX_HEIGHT_RATIO      = 0.50
    LOGO_MIN_HEIGHT_RATIO      = 0.10
    MIN_LOGO_HEIGHT_PT         = 3 * mm
    LABEL_LINE_SPACING_FACTOR  = 1.12
    LABEL_MIN_FONT_SIZE        = 4.0
    LABEL_MAX_FONT_SIZE        = 32.0
    LABEL_BORDER_COLOR         = colors.black
    LABEL_BORDER_WIDTH_PT      = 0.3 * mm
    DPI                        = 300
    MM_TO_PIXELS               = DPI / 25.4
    SVG_EXPORT_DPI_FACTOR      = 1.5
    DEFAULT_LOGO_FOLDER        = Path(__file__).parent.parent / "Logotyp"
    PROFILES_FOLDER            = Path(__file__).parent.parent / "Profiler"
    DEFAULT_PROFILE_FILE       = PROFILES_FOLDER / "default_profile.json"
    DEFAULT_EXPORT_FOLDER      = Path(__file__).parent.parent / "export"

  DATACLASS: MarginSettings
    Fält:
      logo_side_margin, logo_top_margin, text_side_margin, text_top_margin,
      logo_text_spacing, logo_max_height_ratio, logo_min_height_ratio,
      logo_min_top_margin, min_font_size, max_font_size, line_spacing,
      profile_name

    Metoder:
      to_dict()             -> dict
      from_dict(cls, data)  -> MarginSettings   [classmethod]
      save_to_file(filepath)-> bool             [JSON]
      load_from_file(cls, filepath) -> Optional [classmethod]

  GLOBAL STATE:
    _current_settings = MarginSettings()

  FUNKTIONER:

    get_export_folder() -> Path
      # Returnerar <approt>/export/, skapar vid behov.

    get_export_path(filename: str) -> Path
      # Returnerar <approt>/export/<filename>.

    get_current_settings() -> MarginSettings
    set_current_settings(settings) -> None
    reset_to_defaults() -> MarginSettings

    list_profiles() -> List[Path]       (* oanvänd enl. beslut)
    save_profile(name, settings) -> bool (* oanvänd)
    load_profile(name) -> Optional[...] (* oanvänd)
    delete_profile(name) -> bool         (* oanvänd)

    get_copyright_year() -> int
    get_copyright_notice() -> str

    find_inkscape() -> Optional[str]
    find_ghostscript() -> Optional[str]
    convert_svg_to_png(svg_path, width_px) -> Optional[str]
    convert_eps_to_png(eps_path, width_px) -> Optional[str]
    select_logo_file() -> Tuple[Optional[str], Optional[str]]
    load_and_resize_logo(filepath, max_width_mm, dpi) -> Optional[Image.Image]

    compute_centered_logo_position(logo_w, logo_h, area_x, area_y,
        area_width, area_height, min_top_margin=5, align_top=True)
        -> Tuple[float, float]
      # Centrerar horisontellt + min topp-marginal.
      # PDF-koordinater (origo nere till vänster).

    _calculate_optimal_logo_size(image, label_width, label_height,
        text_line_count, font_size, settings) -> Tuple[float, float]

    _break_text_into_lines(text_content, canvas, font_name, font_size,
        max_width) -> List[str]

    draw_logo_on_page(canvas, image, label_type="index") -> float
      # A4-logotyp. Centrerad. Topp = max(logo_min_top_margin, 15mm).
      # Returnerar höjd+marginal (pt).

    draw_single_label(canvas, x_pos, y_pos, width, height, text_content,
        prepared_logo_image=None, base_font_name="Helvetica-Bold",
        initial_font_size=12.0, auto_shrink_text=True, settings=None) -> None
      # 1. Ram
      # 2. Logotyp via compute_centered_logo_position + min 5 pt topp
      # 3. Autoanpassad, centrerad text (krympning via while-loop)

  __all__:
    copyright, export (get_export_folder, get_export_path,
    DEFAULT_EXPORT_FOLDER), verktyg, filhantering, ritfunktioner,
    inställningar, profiler (*oanvända), mappar


  ════════════════════════════════════════════════════════════════════════════
  4.3  Script/logotyp.py   (LOGOTYPHANTERING, FRISTÅENDE)   ✅ IMPLEMENTERAD
  ════════════════════════════════════════════════════════════════════════════

  STATUS: ✅ Kompilerar OK. Export-mapp implementerad.

  IMPORTER:
    from __future__ import annotations
    import os
    import shutil
    import tempfile
    import subprocess
    import traceback
    from datetime import datetime
    from typing import Optional, Tuple, List
    from pathlib import Path
    from PIL import Image
    from tkinter import filedialog, messagebox

  KONSTANTER:
    LOGO_MAX_WIDTH_MM      = 50
    DPI                    = 300
    MM_TO_PIXELS           = DPI / 25.4
    SVG_EXPORT_DPI_FACTOR  = 1.5
    LOGO_MIN_TOP_MARGIN_PX = 5
    RASTER_FORMATS         = {'.png','.jpg','.jpeg','.bmp','.gif','.tiff','.tif'}
    VECTOR_FORMATS         = {'.svg','.eps','.ai'}
    ALL_FORMATS            = RASTER_FORMATS | VECTOR_FORMATS
    DEFAULT_LOGO_FOLDER    = Path(__file__).parent.parent / "Logotyp"
    DEFAULT_EXPORT_FOLDER  = Path(__file__).parent.parent / "export"

  FUNKTIONER:

    get_copyright_year() -> int
    get_copyright_notice() -> str

    get_export_folder() -> Path
      # Returnerar <approt>/export/, skapar vid behov.

    get_export_path(filename: str) -> Path
      # Returnerar <approt>/export/<filename>.

    find_inkscape() -> Optional[str]
    find_ghostscript() -> Optional[str]
    convert_svg_to_png(svg_path, width_px) -> Optional[str]
    convert_eps_to_png(eps_path, width_px) -> Optional[str]
    select_logo_file() -> Tuple[Optional[str], Optional[str]]
    load_and_resize_logo(filepath, max_width_mm=50, dpi=300)
        -> Optional[Image.Image]

    compute_centered_logo_position(logo_w, logo_h, area_x, area_y,
        area_width, area_height, min_top_margin=5, align_top=True)
        -> Tuple[float, float]
      # Identisk logik som label.py.

    list_logos_in_folder(folder=None) -> List[Path]
    check_tools() -> dict   # {"inkscape": path|None, "ghostscript": path|None}

  __all__:
    copyright, export (get_export_folder, get_export_path,
    DEFAULT_EXPORT_FOLDER), verktyg, konvertering, logotyp, konstanter


  ════════════════════════════════════════════════════════════════════════════
  4.4  Script/theme_manager.py   (PLANERAD)
  ════════════════════════════════════════════════════════════════════════════

  ANSVAR:
    3 teman (dark/light/system) för Tkinter/ttkthemes.
    Knappar/flikar alltid tydliga med FET text oavsett tema.

  PLANERADE KONSTANTER:
    VALID_THEMES = ("dark", "light", "system")
    LIGHT_COLORS: button_bg=#3D3D3D, button_fg=#000000 (FET)
                  tab_bg=#4A4A4A,    tab_fg=#000000 (FET)
    DARK_COLORS:  button_bg=#D0D0D0, button_fg=#FFFFFF (FET)
                  tab_bg=#C0C0C0,    tab_fg=#FFFFFF (FET)

  PLANERADE FUNKTIONER:
    detect_system_theme() -> str
      # Windows: winreg, macOS: defaults, Linux: gsettings/KDE
    apply_theme(root: tk.Tk, theme: str) -> None
      # Applicerar ttk-stilar, font-weight: bold på knappar/flikar.
    get_theme_colors(theme: str) -> dict


  ════════════════════════════════════════════════════════════════════════════
  4.5  Script/tray_manager.py   (PLANERAD)
  ════════════════════════════════════════════════════════════════════════════

  ANSVAR:
    Single-instance-lock. Systray-ikon. Start minimerat.

  PLANERADE BEROENDEN:
    pystray, PIL.Image, threading, socket/hashlib

  PLANERADE FUNKTIONER:
    check_single_instance(app_name) -> bool
    send_to_existing(app_name) -> bool
    create_tray_icon(root, app_name) -> None
      # Enkelklick -> show_from_tray. Högerklick -> (Visa, Avsluta).
    hide_to_tray(root) -> None    # root.withdraw()
    show_from_tray(root) -> None  # root.deiconify() + root.lift()


  ════════════════════════════════════════════════════════════════════════════
  4.6  Script/settings_store.py   (PLANERAD)
  ════════════════════════════════════════════════════════════════════════════

  ANSVAR:
    Läs/skriv settings.json atomärt. Punktnotation. Trådsäkert.

  PLANERADE FUNKTIONER:
    load_settings(filepath) -> dict
    save_settings(filepath, data) -> None  ← atomär (.tmp->rename)
    get(data, key, default=None) -> Any
    set_value(data, key, value) -> dict

  STANDARDVÄRDEN (settings.json):
    {
      "theme":           "system",
      "window":          {"x":100,"y":100,"width":900,"height":700},
      "tabs":            {"Generator":true,"Hjälp":true},
      "last_label_type": "rygg_smal",
      "last_text_size":  16,
      "logo_top_px":     5,
      "cut_lines":       true,
      "verifikat":       {"year":<aktuellt>,"per_month":2},
      "auto_shrink":     true,
      "multi_label":     false,
      "last_logo_path":  ""
    }


  ════════════════════════════════════════════════════════════════════════════
  4.7  Script/ui_helpers.py   (PLANERAD)
  ════════════════════════════════════════════════════════════════════════════

  ANSVAR:
    Visa/dölj Notebook-flikar. Mushjulsscroll (utökat). Responsiv layout.

  PLANERADE FUNKTIONER:
    bind_mousewheel(widget, canvas_or_listbox) -> None
      # Windows/macOS: <MouseWheel>
      # Linux: <Button-4>/<Button-5>
    toggle_tab(notebook, tab_name, visible) -> None
    add_tab_context_menu(notebook, on_hide_callback) -> None
      # Högerklick -> "Dölj [fliknamn]"
    make_responsive(root) -> None
      # columnconfigure/rowconfigure weight=1
───────────────────────────────────────────────────────────────────────────────
-->


<!--
───────────────────────────────────────────────────────────────────────────────
  5. ANROPSKEDJA / DATAFLÖDE
───────────────────────────────────────────────────────────────────────────────

  START:
    folder.py: main()
      -> (PLANERAT) check_single_instance() -> send_to_existing + exit
      -> LabelModule.get_export_folder()    ← visar mapp vid start
      -> pdfmetrics.registerFont(Arial-Bold) [fallback: Helvetica-Bold]
      -> ThemedTk(theme="arc")
      -> LabelGUI(root)
      -> (PLANERAT) apply_theme(root, theme_from_settings)
      -> (PLANERAT) hide_to_tray(root)     ← startar minimerat
      -> root.mainloop()

  VÄLJ LOGOTYP:
    LabelGUI.choose_logo()
      -> LabelModule.select_logo_file()         (filväljare)
      -> LabelModule.load_and_resize_logo()     (konvertering + skalning)
      -> self.prepared_logo (PIL.Image)

  ÄNDRA "Logga från topp (px)":
    LabelGUI.on_logo_top_changed()
      -> LabelModule.get_current_settings()
      -> settings.logo_min_top_margin = value
      -> settings.logo_top_margin     = value
      -> LabelModule.set_current_settings(settings)

  SKAPA PDF (rygg/index):
    LabelGUI.create_pdf()
      -> on_logo_top_changed()
      -> _get_out_path(filename)              ← export/-mappen
      -> draw_spine_labels() ELLER draw_index_labels()
           -> _draw_cut_lines() per sida
           -> LabelModule.draw_single_label() per etikett
           -> (index) LabelModule.draw_logo_on_page()
      -> c.save() -> open_file(out_path)

  SKAPA VERIFIKAT:
    LabelGUI.create_verifikat_pdf()
      -> on_logo_top_changed()
      -> _get_out_path(f"verifikat_{year}.pdf")
      -> build_verifikat_texts(year, per_month)
      -> _draw_verifikat_labels()
           -> _draw_cut_lines() per sida
           -> LabelModule.draw_single_label() per lapp
      -> c.save() -> open_file(out_path)

  LOGOTYPPLACERING (inuti draw_single_label):
    _calculate_optimal_logo_size()       -> (logo_w, logo_h)
    compute_centered_logo_position()     -> (x, y)
    canvas.drawImage(ImageReader(image), x, y, logo_w, logo_h)

  MUSHJULSSCROLL (implementerat i setup_gui):
    canvas_widget.bind_all("<MouseWheel>")  -> yview_scroll (Windows/macOS)
    canvas_widget.bind_all("<Button-4/5>")  -> yview_scroll (Linux)

  KLIPPLINJER:
    _draw_cut_lines(c, width, height, cols, rows)
      -> Vertikala: kant till kant (y=0 -> A4_HEIGHT)
      -> Horisontella: kant till kant (x=0 -> A4_WIDTH)
      -> saveState/restoreState (ej påverkar etikettritning)

  EXPORT-MAPP:
    _get_out_path(filename) -> LabelModule.get_export_path(filename)
      -> <approt>/export/<filename>
    open_export_folder() -> LabelModule.get_export_folder()
      -> _open_folder_in_os(folder)

  TEMABYTE (PLANERAT):
    LabelGUI._apply_theme(theme)
      -> ThemeManager.apply_theme(root, theme) -> _save_settings()

  FLIK-HANTERING (PLANERAT):
    LabelGUI._toggle_tab(tab_name, visible)
      -> UIHelpers.toggle_tab(notebook, ...) -> _save_settings()

  SYSTRAY (PLANERAT):
    TrayManager.create_tray_icon(root, "Pärmetikett Generator")
      -> Enkelklick: show_from_tray(root)
      -> Avsluta: root.quit()
───────────────────────────────────────────────────────────────────────────────
-->


<!--
───────────────────────────────────────────────────────────────────────────────
  6. GJORT DENNA SESSION (SAMMANFATTNING) — CHECKLISTA
───────────────────────────────────────────────────────────────────────────────

  folder.py:
    [x] Verifikat-funktion (knapp, År, Per mån, build_verifikat_texts,
        create_verifikat_pdf, _draw_verifikat_labels).
    [x] Klipplinjer: konstanter + checkbox + _draw_cut_lines() i alla
        ritmetoder (spine, verifikat, index).
    [x] "Logga från topp (px)": Spinbox + on_logo_top_changed().
    [x] Mushjulsscroll: bind_all <MouseWheel>/<Button-4>/<Button-5>.
    [x] Export/-mapp: _get_out_path() delegerar till LabelModule.
    [x] Knapp "📤 Öppna Export-mappen" + open_export_folder().
    [x] _open_folder_in_os(): DRY-hjälpmetod för mappöppning.
    [x] Hjälptext: export-mapp-sökväg, klipplinjer, mushjul.
    [x] main(): visar export-mapp vid start.

  Script/label.py:
    [x] Alla rättningar (from __future__, __all__, _current_settings, etc.).
    [x] compute_centered_logo_position() (centrering + min 5 pt topp).
    [x] MarginSettings.logo_min_top_margin.
    [x] draw_single_label(): centrerar logotyp + min 5 pt topp.
    [x] draw_logo_on_page(): centrerad + min topp.
    [x] DEFAULT_EXPORT_FOLDER, get_export_folder(), get_export_path().

  Script/logotyp.py:
    [x] Alla rättningar (from __future__, __all__, etc.).
    [x] compute_centered_logo_position() (centrering + min 5 pt topp).
    [x] LOGO_MIN_TOP_MARGIN_PX = 5.
    [x] DEFAULT_EXPORT_FOLDER, get_export_folder(), get_export_path().

  RAMVAL BESLUT:
    [x] Tkinter + ttkthemes BEHÅLLS (ej PySide6).
        Motivering: enkel verktygsdialog, noll extra installation,
        ttkthemes ger tillräckligt modernt utseende.
        Systray: pystray + darkdetect (planerat).

  NYA ÖNSKEMÅL DOKUMENTERADE (ej implementerade ännu):
    [x] 3 teman — dokumenterat i spec + planerade filer.
    [x] Feta, tydliga knappar/flikar — dokumenterat.
    [x] Visa/dölj flikar — dokumenterat.
    [x] Single-instance-lock — dokumenterat.
    [x] Systray + start minimerat — dokumenterat.
    [x] Ingen terminalruta — dokumenterat.
    [x] Alla settings i JSON — dokumenterat.
───────────────────────────────────────────────────────────────────────────────
-->


<!--
───────────────────────────────────────────────────────────────────────────────
  7. KÄNDA FEL / BUGGAR + ÅTGÄRDSPLAN — CHECKLISTA
───────────────────────────────────────────────────────────────────────────────

  [x] BUGG: Script/__init__.py saknas (åtgärdad).
      Allvar: MEDIUM
      Åtgärd: Skapa tom Script/__init__.py.

  [x] BUGG: Kodduplicering label.py ↔ logotyp.py (åtgärdad).
      Allvar: MEDIUM
      Symptom: find_inkscape, convert_*, select_logo_file,
               load_and_resize_logo, compute_centered_logo_position,
               get_export_folder, get_export_path finns i BÅDA.
      Åtgärd: Gör logotyp.py till "single source of truth";
              låt label.py importera därifrån.

  [ ] BUGG: folder.py importerar LogoModule men använder det aldrig.
      Allvar: LÅG
      Åtgärd: Ta bort importen ELLER använd LogoModule aktivt.

  [ ] BUGG: "px" i "Logga från topp" = PDF-punkter (pt, 72 dpi),
            ej fysiska pixlar @300 DPI.
      Allvar: LÅG
      Åtgärd: Bestäm enhet; lägg omräkning px->pt vid behov.

  [ ] BUGG: draw_spine_labels() kan krascha om texts är tom.
      Allvar: MEDIUM
      Åtgärd: Tomhetskontroll (create_pdf validerar mestadels — verifiera).

  [x] BUGG: Arial-Bold registreras men draw-funktioner använder
            "Helvetica-Bold".
      Allvar: LÅG
      Åtgärd: Kontrollera registrering; använd rätt font.

  [ ] BUGG: Långa rutnät kan rita utanför sidan.
      Allvar: MEDIUM
      Åtgärd: Validera rymd per rad; lägg sidbrytning.

  [ ] SAKNAS: Script/__init__.py (tom fil).
      Åtgärd: Skapa direkt.

  [ ] SAKNAS: Tema-hantering (dark/light/system).
      Allvar: HÖG
      Åtgärd: Implementera Script/theme_manager.py på order.

  [ ] SAKNAS: Single-instance-lock + systray.
      Allvar: MEDIUM
      Åtgärd: Implementera Script/tray_manager.py på order.
              Beroenden: pip install pystray darkdetect

  [ ] SAKNAS: Utökad mushjulsscroll (utanför etikettlistan).
      Allvar: LÅG (etikettlistan scrollar redan)
      Åtgärd: Implementera Script/ui_helpers.py på order.

  [ ] SAKNAS: Visa/dölj flikar via meny + högerklick.
      Allvar: MEDIUM
      Åtgärd: Implementera Script/ui_helpers.py på order.

  [x] SAKNAS: Alla settings i settings.json (delvis implementerat).
      Allvar: MEDIUM
      Åtgärd: Implementera Script/settings_store.py på order.

  [ ] BEGRÄNSNING: Ingen förhandsgranskning av etikett.
      Allvar: LÅG (Fas 4)
      Åtgärd: Rendera miniatyr i högerpanel.

  [ ] BEGRÄNSNING: Inkscape/Ghostscript krävs för SVG/EPS.
      Allvar: MEDIUM
      Åtgärd: cairosvg som SVG-fallback (pip install cairosvg).
───────────────────────────────────────────────────────────────────────────────
-->


<!--
───────────────────────────────────────────────────────────────────────────────
  8. RADGRÄNSER & HJÄLPFILSPOLICY
───────────────────────────────────────────────────────────────────────────────

  REGEL:
    - Python-huvudfil:  max 1800 rader -> föreslå uppdelning.
    - Hjälpfil:         max 1200 rader -> föreslå uppdelning.
    - Om svaret inte ryms: dela i 2 delar med kommando emellan.

  NUVARANDE STATUS (uppskattning):
    folder.py         : ~600–700 rader  -> OK
    Script/label.py   : ~800–900 rader  -> OK
    Script/logotyp.py : ~450–550 rader  -> OK

  PLANERADE NYA FILER (hjälpfiler, max 1200 rader var):
    Script/theme_manager.py   (~300 rader)
    Script/tray_manager.py    (~250 rader)
    Script/settings_store.py  (~200 rader)
    Script/ui_helpers.py      (~250 rader)
───────────────────────────────────────────────────────────────────────────────
-->


<!--
───────────────────────────────────────────────────────────────────────────────
  9. ATT IMPLEMENTERA (NYA ÖNSKEMÅL V6.0) — CHECKLISTA
  (Ingen kod skriven för dessa ännu. Implementeras på order.)
───────────────────────────────────────────────────────────────────────────────

  OMEDELBART (Fas 1 — stabilisering):
    [x] Skapa tom Script/__init__.py.
    [x] Eliminera kodduplicering (logotyp.py som källa).
    [x] Fixa font-fallback (Arial-Bold -> Helvetica-Bold).
    [x] Tomhetskontroll i draw_spine_labels.

  UI / TEMA:
    [ ] Skapa Script/theme_manager.py.
    [ ] Endast 3 teman: Mörkt / Ljust / System.
    [ ] System-tema följer OS:ets inställning automatiskt.
    [ ] Knappar/flikar:
          Ljust tema -> mörkgrå bakgrund (#3D3D3D), svart FET text.
          Mörkt tema -> ljusgrå bakgrund (#D0D0D0), vit FET text.
    [ ] Alla knappar/flikar tydliga i ALLA teman.
    [ ] Modernt, färgglatt, responsivt UI.
    [ ] Tema-meny "Utseende" -> Mörkt / Ljust / System.

  FLIKAR / NAVIGATION:
    [ ] Skapa Script/ui_helpers.py.
    [ ] Visa/dölj varje flik via "Visa"-meny (checkable).
    [ ] Högerklick på flik -> "Dölj [fliknamn]".
    [ ] Flik-synlighet sparas i settings.json.

  SCROLL:
    [ ] Utöka mushjulsscroll till alla scrollbara ytor.
        (Etikettlistan scrollar redan via bind_all.)

  SYSTRAY / INSTANS / START:
    [ ] Skapa Script/tray_manager.py.
    [ ] pip install pystray darkdetect
    [ ] Single-instance-lock (socket/lock-fil).
    [ ] Starta ALLTID minimerat i systray med passande ikon.
    [ ] Öppna fönstret via ENKELtryck på systray-ikonen.
    [ ] Start utan terminalfönster (.pyw / pythonw / PyInstaller).

  INSTÄLLNINGAR / PERSISTENS:
    [ ] Skapa Script/settings_store.py.
    [ ] Spara i settings.json: tema, flik-synlighet, fönster,
        etikettyp, textstorlek, logo_top_px, cut_lines,
        verifikat-defaults, senaste logo-sökväg.
    [ ] INGET profil-SKAPANDE (app-till-app; på begäran).

  ARBETSREGLER:
    [ ] Uppdatera ALLA filer i en mapp innan nästa mapp.
    [ ] Skriv alltid HELA filer (ej nedkortat).
    [ ] Workspace-fil alltid i kodruta (lätt att kopiera).
    [ ] Skriv ABSOLUT ingen kod utan uttrycklig order.
    [ ] Behåll ALL befintlig funktionalitet.
───────────────────────────────────────────────────────────────────────────────
-->


<!--
───────────────────────────────────────────────────────────────────────────────
  10. FRAMTIDSPLAN (ROADMAP)
───────────────────────────────────────────────────────────────────────────────

  FAS 1 — Stabilisering (PRIO HÖG, omedelbart):
    [ ] Script/__init__.py (tom).
    [ ] Eliminera kodduplicering.
    [ ] Font-fallback Arial-Bold/Helvetica-Bold.
    [ ] Tomhetskontroll + rutnät utanför sida.

  FAS 2 — UI-modernisering (PRIO HÖG):
    [ ] Script/theme_manager.py: 3 teman.
    [ ] Feta, tydliga knappar/flikar.
    [ ] Färgglatt, responsivt UI.
    [ ] Script/ui_helpers.py: Visa/dölj flikar + utökad scroll.

  FAS 3 — Drift & systemintegration (PRIO MEDIUM):
    [ ] Script/settings_store.py: settings.json.
    [ ] Script/tray_manager.py: single-instance + systray.
    [ ] Start minimerat + öppna via enkelklick.
    [ ] Start utan terminal (.pyw/pythonw/PyInstaller).

  FAS 4 — Funktionsutökning (PRIO LÅG):
    [ ] Live-förhandsgranskning i GUI.
    [ ] Fler etikettstorlekar / egna mått i GUI.
    [ ] Export till PNG-ark / etikettark med stödlinjer.
    [ ] cairosvg-fallback (minska Inkscape-beroende).
    [ ] Flerspråksstöd (SV/EN).

  FAS 5 — Distribution:
    [ ] PyInstaller --noconsole (.exe/.app).
    [ ] Auto-uppdatering / versionskontroll.
    [ ] Installer-paket (Inno Setup / dmg).
───────────────────────────────────────────────────────────────────────────────
-->


<!--
───────────────────────────────────────────────────────────────────────────────
  11. BEROENDEN / INSTALLATION
───────────────────────────────────────────────────────────────────────────────

  PYTHON-PAKET (pip install):
    reportlab        (PDF-generering)
    Pillow           (bildhantering, PIL.Image)
    ttkthemes        (ThemedTk, theme="arc")
    pystray          (PLANERAD — systray-ikon)
    darkdetect       (PLANERAD — OS-tema-detektering)
    tkinter          (medföljer Python; Linux: python3-tk)

  EXTERNA VERKTYG (valfria, för vektor):
    Inkscape    -> SVG + fallback EPS/AI. https://inkscape.org/release/
    Ghostscript -> EPS (primärt). https://ghostscript.com/releases/

  KÖRNING:
    python folder.py         ← terminal visas
    pythonw folder.py        ← Windows utan terminal
    folder.pyw               ← Windows utan terminal (byt namn)
    pyinstaller --noconsole  ← .exe/.app utan terminal
───────────────────────────────────────────────────────────────────────────────
-->


<!--
───────────────────────────────────────────────────────────────────────────────
  12. ARBETSREGLER FÖR FRAMTIDA ÄNDRINGAR (SAMMANFATTNING)
───────────────────────────────────────────────────────────────────────────────

  [ ] Skriv ALDRIG kod utan uttrycklig order.
  [ ] Vid uppdatering: skriv ut HELA filen i kodruta (ej nedkortad).
  [ ] Uppdatera ALLA filer i en mapp innan nästa mapp påbörjas.
  [ ] Workspace-fil alltid uppdaterad och i kodruta.
  [ ] Om kod > 1800 rader (py) / 1200 rader (hjälpfil): föreslå uppdelning.
  [ ] Om svaret inte ryms: dela i 2 delar med kommando emellan.
  [ ] All icke-kod ska vara bortkommenterad i denna spec.
  [ ] Behåll ALL befintlig funktionalitet vid varje ändring.
  [ ] Inget profil-SKAPANDE utan uttrycklig order (app-till-app).
  [ ] Appnamn ALLTID längst upp (före #) -> ChatAI namnger rätt.
───────────────────────────────────────────────────────────────────────────────
-->


<!--
───────────────────────────────────────────────────────────────────────────────
  13. RAMVALSBESLUT — TKINTER VS PYSIDE6
───────────────────────────────────────────────────────────────────────────────

  BESLUT: Tkinter + ttkthemes BEHÅLLS. PySide6 är INTE aktuellt.

  MOTIVERING:
    ✅ Pärmetikett Generator är en enkel verktygsdialog
    ✅ Tkinter ingår i Python — noll extra installation
    ✅ ttkthemes (arc) ger tillräckligt modernt utseende
    ✅ Befintlig kod fungerar, hög omskrivningskostnad för liten vinst
    ✅ Systray löses med pystray + darkdetect (pip install)

  PySide6 hade passat om:
    - Komplex UI med många anpassade widgets/animationer
    - Redan Qt-baserade delar i projektet
    - Krav på hög DPI-skalning på Windows (4K)

  SYSTRAY-LÖSNING MED TKINTER:
    pip install pystray darkdetect
    Script/tray_manager.py (se sektion 4.5)
───────────────────────────────────────────────────────────────────────────────
-->


<!--
───────────────────────────────────────────────────────────────────────────────
  14. KOMPLETT KOD — ALLA IMPLEMENTERADE FILER
───────────────────────────────────────────────────────────────────────────────

  Samtliga filer finns i fullständigt, kompilerat skick:

  folder.py          (~650 rader)   Tkinter GUI, klipplinjer,
                                    mushjulsscroll, export/-mapp
  Script/label.py    (~850 rader)   Ritlogik, MarginSettings,
                                    export-mapp, centrering
  Script/logotyp.py  (~500 rader)   Logotyphantering, export-mapp,
                                    centrering

  TOTALT: ~2000 rader Python-kod
          0 syntaxfel
          Alla kompilerar OK
          Export-mapp implementerad i alla tre filer
          Mushjulsscroll implementerat i folder.py
───────────────────────────────────────────────────────────────────────────────
-->