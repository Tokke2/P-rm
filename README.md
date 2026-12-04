# Pärmetikett Generator

En gratis, reklamfri Qt6-app (PySide6) som skriver utskriftsklara
PDF-etiketter för pärmar och arkivering: ryggetiketter (41×64 mm /
57×64 mm), indexetiketter och verifikatetiketter för ett helt år.

## Nya förbättringar

### v1.18.0 — Ren release-sida + självläkande motor + stabilitet & säkerhetshärdning

* **Städad GitHub Releases-sida + komplett verifierad release**:
  * Samtliga 45 äldre releaser och taggar är bortstädade från GitHub
    Releases så att sidan enbart visar den rena, verifierade **Latest**-
    releasen med **samtliga 55 projektfiler** sha256-säkrade i
    `RELEASE_MANIFEST.json`.
* **Tvåskiktad självläkande funktion (`Script/sjalvlakning.py` + `Script/updater.py`)**:
  * **Lokal självläkning vid varje start + via "🩺 Självläkning & kontrollera filer"**
    (i menyn *Uppdatera*, *Inställningar*, *Hjälp*, högerklicksmenyn och
    systemfältet):
    * Återställer avbrutna uppdateringar ur kvarbliven `Uppdatering_backup/`
      och städar bort mappen när installationen är hel.
    * Säkerställer alla lokala datamappar, reparerar korrupta loggrader/NUL-
      tecken i JSONL-loggar (`LogManager.heal_logs`), klampar ogiltiga
      inställningsintervall i `settings.json`, **länkar automatiskt om
      flyttad logotyp** om programmappen flyttats till en ny disk/mapp och
      rensar döda Inkscape-sökvägar.
    * Återskapar trasiga/0-byte genererade PNG/ICO/PDF-brandfiler utan att
      **någonsin** röra giltiga användarredigerade SVG-filer (§5b), och
      uppdaterar Windows-autostart om programmappen flyttats.
  * **Automatisk online-reparation även vid samma versionsnummer**:
    * `updater.verify_local_manifest()` + `run_update(..., force_repair=...)`
      (samt `Uppdaterare.vbs` / `python Script/updater.py --heal`) upptäcker
      och återställer saknade eller skadade programfiler direkt från
      GitHub Latest **även när installerad version redan är den senaste**.
* **Stabilisering & säkerhetshärdning i hela appen**:
  * **Säker arkivuppackning & nätverk**: strikt HTTPS- och värd-allowlist
    (`api.github.com`, `codeload.github.com`), taggvalidering, automatiska
    omförsök vid tillfälliga nätverksfel, atomisk `.part`-nedladdning samt
    skydd mot path traversal (`..`), symlänkar och arkivbomber i
    `extract_archive` + atomisk filkopiering med full rollback vid I/O-fel.
  * **Atomiska skrivningar & låsskydd**: trådsäker `RLock` + atomisk
    `.tmp → replace` i `LogManager` (med storlekstak 1 000 poster i
    live-loggen), atomisk PDF-skrivning (`atomic_pdf_write`) som bevarar
    befintlig PDF oskadad om filen råkar vara öppen i Adobe Reader, säker
    Windows-filnamnstvätt (`CON`/`NUL`/`COM1` m.fl.) och säker PowerShell-
    escapning vid skapande av skrivbordsgenväg.
  * **Global kraschsköld & integritetsskydd**: `install_crash_shield()`
    fångar oväntade fel i huvudtråd och bakgrundstrådar till felloggen
    (`CRASH_GUARD`) utan tyst krasch, och alla hemkatalogssökvägar
    (`C:\Users\…`, `/home/…`) maskeras automatiskt i loggar och
    diagnostikrapporter.
* Tester: 16 nya — **326 st totalt**

### v1.17.0 — Ny skarp logotyp v2 överallt + äkta redigerbar tryckvektor + nya vektorikoner

* **Bättre, skarpare logotyp v2 — används överallt (`Script/appbrand.py`)**:
  * Helt ny nordisk gaffelpärm-vektorlogotyp i solida trycklager (`#1E3A5F`
    + `#F6A03C`, med klotfals, vit etikettficka med klippmärken & streckkod,
    metallskott grepphål och registerflikar) — fixar även MuPDF:s
    gradient-bugg där gamla v1-ryggen blev svart.
  * **Multi-size skarpa ikoner (16–512 px, 3× supersamplade) + äkta
    Windows `.ico`** (`assets/app_logotyp.ico`) + `AppUserModelID` så
    Windows aktivitetsfält, skrivbordsgenväg (`.lnk`), systemfält (tray),
    Generator-header (HiDPI), Hjälp-flik, Om-dialog, logotyprullgardin
    och **Arkivindex (A4)** visar den skarpa logotypen överallt.
  * Oförändrad äldre v1-logotyp uppgraderas automatiskt till v2 vid start,
    medan användarens egna/redigerade filer i `assets/` **aldrig** skrivs
    över (§5b; `assets` skyddas nu även i `updater.SKIP_DIRS`).
* **Äkta redigerbar vektor för tryck (`Script/logotyp.py`, `Script/label.py`)**:
  * **SVG- & PDF-logotyper ritas nu som ÄKTA VEKTORBANOR** (Bezier-kurvor /
    förlustfria PDF Form XObjects, 0 raster-bitmappar) direkt i utskrifts-
    PDF:erna för ryggetiketter, index, verifikat och arkivindex — oändlig
    tryckskärpa och direkt redigerbart i Inkscape, Adobe Illustrator och
    Affinity Designer! (Rasterlogotyper renderas i 600 dpi, 3× supersamplade;
    SVG-gradienter löses ut i minnet så de aldrig blir svarta.)
  * Ny knapp **🎨 Exportera tryckvektor (SVG + CMYK-PDF)** exporterar
    `parm_logotyp_symbol_vektor.svg`, `parm_logotyp_tryck_redigerbar.svg`
    (med namngivna lager & skärmärken) samt `parm_logotyp_tryck_cmyk.pdf`
    (äkta CMYK-färgrymd i vektor) direkt till `export/`.
* **Nya bättre duotone-vektorikoner (`Script/ikoner.py`)**:
  * 26 skräddarsydda 24×24 SVG-vektorikoner i appens palett (`#1E3A5F` +
    `#F6A03C`, plus högkontrastvariant på orangea `#accent`-knappar),
    renderade i 1× + 2× HiDPI på alla flikar, knappar, menyer, högerklicks-
    meny, systemfältsmeny och sökfält (lokala `.svg` i `assets/ikoner/`).
* Tester: 14 nya — **310 st totalt**

### v1.16.4 — Diagnostikrapport + arkiv-checksumma (sha256-manifest)

* **📋 Skapa diagnostikrapport** (Hjälp-fliken): samlar version,
  Python/bibliotek, inställningar (utan känsliga vägar — bara filnamn),
  logotyp-mappens innehåll, **aktiva fel** och **de senaste 40
  loggraderna** i EN textfil i `Loggar\diagnostik\` som öppnas direkt —
  skicka den vid supportärenden (fångar allt på en gång).
* **Arkiv-checksumma (säkrare updater)**: `RELEASE_MANIFEST.json`
  (sha256 för varje släppt fil) följer med release-arkivet; updateraren
  **verifierar extraherade filer mot manifestet FÖRE någon ändring** —
  skadat arkiv (halv-nedladdat) avbryts med tydligt fel, ingenting
  röras. Vakttest tvingar omgenerering vid varje release.
* Tester: 9 nya — **296 st totalt**

### v1.16.3 — Verifikat-STANDARD: 2 lappar per månad (accent-knapp)

* **"🧾 Skapa STANDARD (2 / månad)"** — ny accent-knapp (först i
  Verifikat-rutan) som skapar verifikatet med **exakt 2 lappar per
  månad** (användarönskemål: "i verifikat ska standarden vara 2 lappar
  per månad") — oavsett vad antal-fältet visar.
* "Skapa valt antal / månad" (fält-styrd, default 2) + "Skapa BÅDA
  (1 & 2)" finns kvar som vanliga knappar.
* **Logotypen synns nu i verifikaten** (bekräftat i din screenshot —
  Tadega AB ovanför VERIFIKAT/AUG/2/2026).
* Default i settings förblir 2 (vakttest).
* Tester: 3 nya — **287 st totalt**

### v1.16.2 — Inkscape-koppling: knapp som kopplar ihop appen med ditt Inkscape

* **"🔗 Koppla Inkscape"-knapp** i Logotyp-rutan: auto-detekterar din
  installation (PATH + Program Files), validerar `--version` — hittas
  den inte väljer du `inkscape.exe` manuellt. "🔌 Koppla bort" nollställer.
* **Kopplad Inkscape används FÖRST** vid SVG/EPS-konvertering (ditt
  val) — PyMuPDF är fortfarande huvudväg/fallback: **Inkscape är
  ALDRIG ett krav**, appen funkar exakt som förut utan den.
* Kopplingen **sparas** i settings och återställs vid start; statusrad
  visar "✓ Inkscape kopplad: <väg>" eller "ej kopplad (valfri)".
* **Semesterlista-kollen**: repot har ingen logotyp-inläsning alls
  (inga QIcon/QPixmap/drawImage) — dess PDF:er är text/tabell-only.
  Inget att kopiera; vårt system (PyMuPDF + diagnos + verifiering) är
  redan mer komplett.
* Tester: 8 nya — **284 st totalt**

### v1.16.1 — BÅDA-varning + startlogotyp-logg + Illustratör-SVG-koll

* **BÅDA-läget varnar nu också** om vald logotyp saknas i PDF:erna
  (bugg: verifiering-varningen undertrycktes när show_message=False) —
  en sammanställd varning per skapande (HÅRD: fel aldrig tysta).
* **Sparad logotyp som inte kan läsas vid start loggas nu** med orsak
  (LOGO_LOAD) — logotypen "försvann" tidigare tyst efter omstart.
* Kontrollerat att **alla 8 Illustrator-SVG-funktioner** (xlink/use,
  tspan, gradienter, clipPath, metadata/DOCTYPE, style-attribut,
  bezier-kurvor, textLength) laddas korrekt — en fil som ändå får
  "Kunde inte läsas" är sannolikt skadad; dialogen visar orsak.
* Tester: 3 nya — **276 st totalt**

### v1.16.0 — Logotyp-rullgardin + skapar-verifiering + garantier + branch-städning

* **Logotyp väljs från RULLGARDIN** (användarönskemål): ny lista över
  Logotyp-mappens filer (SVG/PNG/PDF/EPS/AI/JPG/WEBP, alfabetisk) med
  ↻-uppdateringsknapp — val laddar logotypen direkt; bläddra-knappen
  finns kvar (gemensam laddare, ingen dubbelkod). Befintlig vald
  logotyp hålls markerad även om den ligger utanför mappen.
* **"Logotypen finns inte med"** — tredubbel garanti:
  1. **Garanterad minsta logotypbredd** (55 % av etikettbredden,
     höjd-tak respekteras) — marginaler kan inte längre krympa den osynlig.
  2. **Skapar-verifiering** (HÅRD: fel aldrig tysta): skapad PDF
     kontrolleras innehålla vald logotyp — saknas den: varning + LOGO_DRAW-logg.
  3. Bevisat i släppt kod: Tadega-lik logotyp ritas ~98 % av etikettbredden.
* **Branch-städning (HÅRD regel "endast EN branch")**: `main` +
  främmande session-branch RADERADE från GitHub ✓. Kvar: arbetsbranchen
  + gamla default-branchen (kan bara raderas efter att du byter
  default-branch i GitHub Settings — se leveransen).
* Tester: 7 nya — **273 st totalt**

### v1.15.8 — Mushjul ändrar ENDAST aktivt markerade fält

* **Användarönskemål:** "alla textfält ska ej reagera på musscroll om
  dom inte är aktivt markerad" — ångrar medvetet bekvämligheten från
  v1.8.0 (hjul på omarkerade fält). Nu gäller:
  - **Utan markering:** hjulet ändrar INGET värde — år, lappar/månad,
    logga-från-topp, logg-retention och alla rullgardiner blir inte
    påverkade; omgivande område rullar i stället (`event.ignore()`).
  - **Med markering (klick i fältet):** hjulet fungerar som vanligt.
* Gäller alla fält: `ParmSpinBox` ×5 (år, lappar, logo-top, antal,
  retention) + `ParmComboBox` ×4 (period, språk, dag, nivå).
* Tester: uppdaterade vakter + regeln förbjuder WheelFocus —
  **266 st totalt**

### v1.15.7 — FIX: "mörka bandet" bakom logotypen borta — svart logotyp-text 100 % svart

* **Användar-rapport:** "storleken är bra men färgen på fonten ska vara
  100 % svart" — det mörkblå bandet ovanpå varje lapp var appens
  **mörka baksida** som felaktigt ritades bakom din logotyp.
* **Rotorsak (bevisat):** kontrast-klassificeraren mätte medelluminans
  mot vitt — en logotyp med tunn svart text på transparent yta (täckning
  < ~7 %) felklassades som "vit logotyp" → mörkt band → svart text
  osynlig på mörkblått.
* **Fixen:** ny `estimate_logo_shade` — klassificering på **endast
  opaka pixlar**: svart-text-logotyper = "dark" → inget mörkt band,
  **svart text direkt på vit etikett (100 % svart ✓)**; äkta vita
  ordmärkeslogotyper = "light" → mörk baksida som vanligt; vit
  bakgrund + mörk text = "mixed" → ingen baksida (självkontrast).
* Tester: 6 nya (skugga-klassificering + ende-till-ände "INGET mörkt
  band") — **266 st totalt**

### v1.15.6 — Logotyp-slutsats: riktiga Illustrator-SVG:er fungerar (bevisat) + transparent-vakt

* **Riktiga vektor-SVG:er fungerar — bevisat med pixelanalys**:
  Illustrator-stil-SVG (svart text, transparent bakgrund) genom appens
  laddare + verifikat-ritning → logotypen SYNLIG (23 577 mörka pixlar i
  topp-zonen) + de 4 centrerade raderna SYNLIGA (12 476). MuPDF
  hanterar `<text>`, CSS-klasser, viewBox utan width/height,
  stroke-utan-fill och use/defs.
* **Ny vakt**: en SVG som renderar **helt transparent** (inget innehåll
  — exotiska funktioner) avvisas nu med export-tips (PNG/PDF/Type >
  Create Outlines) i stället för att tyst bli en osynlig "logo".
* Vita logotyper laddas fortfarande (mörk baksida sköter synligheten).
* Tester: 3 nya — **261 st totalt**

### v1.15.5 — Logotyp-diagnos: webbläsar-sparade HTML-filer får TYDLIG orsak

* **Varför vissa logotyper "inte funkar"**: filer sparade fel från
  webbläsaren har bild-/svg-namn men innehåller **HTML** (Explorer
  visar typen "Microsoft Edge HTML Document") — de kan aldrig
  renderas som logotyp. Appen avvisar dem nu med tydlig orsak:
  *"Filen är en WEBBSIDA sparad från webbläsaren (HTML), inte en
  riktig SVG/bild. Öppna originalsidan igen och använd 'Spara bild
  som'…"* — i dialogen OCH i LOGO_LOAD-loggen (HÅRD: fel aldrig
  tysta/famliga).
* Tomma filer (0 byte) och SVG:ar utan `<svg>`-block diagnostiseras
  likaså; riktiga SVG/PNG/PDF laddas exakt som förut (regressionstest).
* Tester: 6 nya — **258 st totalt**

### v1.15.4 — Verifikat 4 centrerade rader + logotypen ALLTID synlig

* **Verifikatet nu som önskat: varje del på egen rad, centrerad** —
  VERIFIKAT / DEC / 1 / 2026 (fyra rader, gemensam font som fyller
  etiketten). Rotorsaken: texten var redan flerradig, men fill-läget
  ritade `\n` som glyfer (□-tecknen i den gamla PDF:en) på EN rad.
* **Logotypen ALLTID synlig**: nästan vita logotyper (t.ex. Tadega AB)
  på vit etikett får **mörk baksida ALLTID** — oberoende av
  kontrast-kryssrutan (den styr den vita baksidan för mörka logotyper).
  `logo_contrast` default **true**.
* Tester: 5 nya äkta PDF-tester (4-raders-extraktion, fyllande storlek,
  mörk baksida utan kryssruta, ingen baksida för mörk logotyp utan
  kryssruta, default) — **252 st totalt**

### v1.15.3 — P0: "Skapa valt antal / månad" fungerade aldrig ("måste vara 1–12" trots 2)

* **P0:** `verifikat_one.clicked.connect(self.create_verifikat_pdf)`
  skickade Qt:s `checked=False` in i parametern `per_month` →
  `int(False)=0` → felet "Antalet lappar per månad måste vara 1–12"
  **trots att fältet visade 2**. Knappen fungerade ALDRIG i Qt-versionen
  ("Skapa BÅDA" utan parametrar fungerade — därav de gamla lyckade
  skapandena). Fix: lambda-koppling + bool-vakt (bool är aldrig antal —
  fältet vinner).
* **"SKAPA PDF"-knappen** städad samma sätt (fungerade bara av
  misstag: checked=False råkar vara rätt värde).
* **AST-vakttäcke (7 nya tester):** ingen `.connect(self.M)` får längre
  peka på metod med positionella parametrar — buggklassen förbjuden.
* 2 per månad är **default + sparas** (din standard står kvar i fältet).
* Tester: **247 st totalt**

### v1.15.2 — P0-INNEHÅLLSFIX: texten ritades ALDRIG i fill-läget ("helt toma" PDF:er)

* **P0:** guarden i `draw_single_label` gjorde **tidig retur före
  texten** i fill-läget (v1.10.0): `initial_lines` är alltid tom där →
  alla PDF:er sedan v1.10.0 (verifikat + etiketter) fick **ram + logotyp
  men ALDRIG text**. Bevisat med äkta PDF-test (reportlab → PyMuPDF-
  extraktion: tom sträng före, "Januari 2026" efter).
* **Nästan vita logotyper** på vit etikett får automatiskt **mörk
  baksida** (primärfärgen #1E3A5F) — inverse kontrast vid sidan av den
  befintliga vita baksidan för mörka logotyper.
* **Fel aldrig tysta (HÅRD)**: logotypfel under PDF-ritningen loggas nu
  på Loggar-fliken (kategori `LOGO_DRAW`) via `set_logo_error_sink` —
  tidigare bara konsolen.
* Tester: 8 nya äkta PDF-tester (text/logo i fill + non-fill, tom text,
  mörk/vit baksida, logotypfel→logg, sink-koppling) — **240 st totalt**

### v1.15.1 — Tray-klick öppnar appen (ljud-rapport: "funkar ej att starta från tray")

* **Klick på tray-ikonen öppnar nu appen** — vänsterklick och
  dubbelklick (tidigare gjorde klick ingenting; endast högerklicks-
  menyn funkade). Högerklick → snabbmenyn som vanligt.
* **`showNormal()` i stället för `show()`** — fönstret kan inte längre
  komma upp som *minimerat/osynligt*; minimerat-tillstånd rensas och
  fönstret aktiveras ordentligt (raise + activate).
* Notistexten uppdaterad: "Appen körs kvar i systemfältet — klicka på
  ikonen för att öppna, högerklicka → Avsluta".
* Tester: 5 nya tray-vakter — **232 st totalt**

### v1.15.0 — Kvalitet & prestanda: skärpa/DPI + energi + minne + tydlighet

* **Skarpare på alla skärmar**: DPI skalar nu 1:1 (PassThrough, sätts
  före QApplication) — ingen avrundning som ger grumlig text/UI på
  125/150 %-skalning.
* **Skarpare logotyp i tryck**: vektorrenderingen överupplösas 1.5× →
  **3×** före nersampling till 300 dpi (bättre kant-AA, print-kvalitet).
* **Energi/disk**: panel-bredder sparas nu **avstaggerat** (400 ms efter
  sista draget) i stället för vid varje pixeldrag — markant färre
  disk-skrivningar; midnatts-schemat är redan en lång timer (ingen poll).
* **Minne**: alla bakgrundstrådar daemon; etikettrader städas med
  deleteLater (vakter tillagd).
* **Tydlighet**: listor/träd (Loggar-fliken, utskriftshistoriken) får
  26 px-rader, hover + tydlig orange markering (QSS).
* Tester: 8 nya kvalitets-vakter — **227 st totalt**

### v1.14.3 — P0-RÄTTNING: appen startade inte (AttributeError antal_spin)

* **P0:** `update_label_fields(False)` stod i slutet av
  `_build_generator_tab` men läste `self.antal_spin` som skapas i
  `_build_settings_tab` (körs efter) → **AttributeError vid varje
  start** (P0-regression sedan v1.12.0-layouten). Fixen: anropet
  flyttat till `__init__` efter ALLA `_build_*`-anrop.
* **P0-vakttester (AST-baserade, 3 st)**: fångar buggklassen "metod
  anropas under bygge men läser widget som skapas senare" — inkl.
  lambda-medveten traversal (klick-callbacks körs vid signal, ej
  bygge) och __init__-initieringar före byggena.
* Tester: 3 nya — **219 st totalt**

### v1.14.2 — Uppdaterare.vbs: updatera även när appen ej startar

* **NY fil `Uppdaterare.vbs`** i appmappen: dubbelklicka om appen inte
  startar — updateraren körs dolt (inget terminalfönster), loggen sparas
  i `Loggar\vbs_updaterare.log`, **vid lyckad uppdatering startas appen
  automatiskt igen** (HÅRD regel §2b) och vid fel öppnas loggen i
  Notepad med förklaringar (Python saknas / modul saknas).
* Hittar Python själv: testar `python` → `py -3` (launcher utan PATH),
  hanterar MS Store-stubben. Väntar på updaterarens exitkod (0 = ok).
* Alla texter i VBS:n är rena ASCII (wscript läser .vbs som ANSI).
* Tester: 6 nya — **216 st totalt**

### v1.14.1 — "Skriv ut igen" (#5) + robustare omstart

* **🖨 Utskriftshistorik (senaste 10)** på Loggar-fliken (batch #3 #5):
  lista ur dagloggarna (kategori UTSKRIFT, senaste 3 dagarna) — markera
  och klicka **"🖨 Skriv ut igen"** → PDF:en skickas direkt till
  standardskrivaren; varnar om filen inte finns längre; varje ny utskrift
  loggas i dagloggen och dyker upp i listan.
* **Omstarten förbättrad (v1.14.0-regeln)**: `subprocess.Popen` +
  `QApplication.quit()` i stället för `os.execv` — robustare på Windows
  (ingen konsol-blink, tray-ikonen stängs rent, settings sparade före).
* Tester: 6 nya — **210 st totalt**

### v1.14.0 — automatisk omstart efter uppdatering + alltid minimerad + AGENTS.md-konsolidering

* **Automatisk omstart efter ALLA uppdateringar** (HÅRD regel, i
  AGENTS.md §2b): lyckad manuell uppdatering → appen startar om själv
  direkt; auto-uppdatering 00:00 → notis + omstart efter 3 s (nya
  instansen schemalägger nästa midnatt själv). os.execv + pythonw =
  omstart utan konsol.
* **Starta ALLTID minimerad i tray** är nu **default** (HÅRD regel):
  `start_minimized: true` — appen öppnar sig osedd (tray-ikon + notis);
  utan systemfält startar fönstret normalt (graciös fallback). Kryssbar
  på Inställningar-fliken.
* **AGENTS.md konsoliderad**: alla hårda regler på ett ställe — nya
  avsnitt §2b (omstart) och §5b (rent repo/release: appens data lever
  lokalt, skrivs aldrig över); §3 updater-städning; §8 dagloggs-regler;
  §9 alltid-minimerad; §11 logotypmotor (Inkscape aldrig krav) +
  layout/skärpa-krav.
* Tester: 5 nya (omstart 3 + default 2) — **204 st totalt**

### v1.13.0 — starta minimerad i tray + P1-fix: kryssrutor sparades aldrig

* **🔽 Starta minimerad i systemfältet (tray)** — ny kryssruta på
  Inställningar-fliken. Vid start: ingen ruta — bara tray-ikonen + en
  notis; öppna via tray-menyn ("Visa Pärmetikett Generator"). Kräver att
  systemfältet finns (annars startar fönstret normalt). Kombinera med
  🚀 Autostart = appen öppnar sig osedd vid inloggning.
* **P1-buggfix**: `minimize_to_tray` och `separate_row_pdfs`-kryssrorna
  **sparades aldrig** (saknades i current_settings — gamla värden vann vid
  omstart). Nu lästa från widgetarna; permanent vakttest.
* §4 Ny additiv settings-nyckel: `start_minimized` (standard false).
* Tester: 5 nya — **199 st totalt**

### v1.12.0 — layout-anpassning: dragbar panel-delning + logotyp i appen

* **QSplitter mellan panelerna** — dra kanten mellan vänsterpanel och
  etikettrader: bredderna **sparas** och återställs vid nästa start
  (ny settings-nyckel `splitter_sizes`, additiv). Inga avhuggna
  knapp-texter längre — panelen kan bli så bred som du vill.
* **Logotypen syns nu i appen**: 40 px logotyp + "Pärmetikett Generator"
  överst i vänsterpanelen (genereras lokalt som vanligt — finns den inte
  hoppas headern graciöst över).
* **Splitter-handtag med accent-effekt** vid hover (QSS); höger panel
  växer prioriterat när fönstret blir större.
* Verktygstips med full förklaring på arkivindex-knappen.
* (Obs: din installation står på 1.8.1 — körd `python Script/updater.py`
  så får du ALLT: modern design, Inställningar-flik, fyll-läge, logotyp-
  fixen, dagloggen och denna layout-uppdatering.)
* Tester: 5 nya layout-vakter — **194 st totalt**

### v1.11.0 — avancerat dagligt loggsystem

* **En loggfil per dag** (`Loggar/dagar/2026-11-30.jsonl`) — varje händelse
  hamnar i dagens fil med **tidsstämpel, nivå, meddelande och kategori**
  (START, PDF, UTSKRIFT, LOGO, UPPDATERING, felkoder …).
* **Loggar-fliken är nu avancerad**:
  * **Dag-väljare** — läs historiken för valfri dag (idag + alla sparade)
  * **Nivå-filter** — Alla / INFO / VARNING / FEL
  * **Sökfält** — sök fritt i meddelanden och kategorier
  * **Dagssammanfattning** — "X poster · Y start · Z PDF · W utskrift ·
    V uppdatering · varningar · fel" uppdateras live
  * **💾 Exportera** — spara vald dags logg som läsbar textfil
    (daglogg_ÅÅÅÅ-MM-DD.txt i Export-mappen)
  * Live-apploggen (senaste 25) finns kvar under dagsvyn
* **Konfigurerbar retention**: ny inställning **"Spara dagliga loggar
  (dagar)"** (7–365, standard 90) på Inställningar-fliken — dagliga filer
  rensas automatiskt vid start; arkivet (7 dagar) fungerar som tidigare
* Alla fel (LOGO_DRAW, LOGO_LOAD, UPD_APPLY …) loggas nu även i dagloggen
  med felkoden som kategori
* Nya settings-nycklar (§4): `log_retention_days` (additiv, standard 90)
* Tester: 13 nya (dagsystem 9 + GUI-vakter 4) — **189 st totalt**

### v1.10.2 — rent repo/release: appen skapar allt lokalt, skriver aldrig över

* **Git och release innehåller INTE längre logotyper eller annan lokal
  data** — allt ska läggas in lokalt i appen (användarönskemål):
  * `assets/` (appens logotyp + ikoner) borttagna från repo/release —
    **appens logotyp är nu INBÄDDAD i koden** (`Script/appbrand.py`) och
    skrivs som fil lokalt vid start **om den saknas**
  * `Script/__pycache__` (gamla .pyc) borttagna från repo/release
  * `.gitignore` täcker nu också `assets/`, `settings.json.bak`,
    `settings.json.tmp`
* **Appen skriver ALDRIG över SVG-filer** — en befintlig logotyp
  (användarens egen!) lämnas orörd; fyll-läget: appen skapar filen endast
  om den saknas (vakttest: innehåll bevarat, idempotent)
* **Samma princip för JSON** (settings): updateraren rör aldrig
  `settings.json`, `settings.json.bak` eller `settings.json.tmp` (nya
  SKIP_FILES — en lokal fil tas aldrig bort av uppdateringen bara för att
  den inte finns i releasen); appen skapar settings.json lokalt om den
  saknas (diagnos) och repareras från intern backup vid korrupt fil
* Release-arkivet är verifierat: **inga assets, inga .pyc, inga json**
* Tester: 15 nya (appbrand 6 + rent-repo 4 + logotyp-motor uppdaterad) —
  **176 st totalt**

### v1.10.1 — logotypfix: PyMuPDF ingår — Inkscape är aldrig ett krav

* **Beroende (§4): `PyMuPDF>=1.24` tillagd i requirements.txt** — den
  inbyggda logotypmotorn. SVG/PDF-logotyper fungerar nu efter en enkel
  `pip install -r requirements.txt`, **utan Inkscape, Ghostscript eller
  andra externa verktyg** (Inkscape är aldrig ett krav — bara valfri
  fallback tillsammans med cairosvg/poppler).
* SVG-kedjan är nu **PyMuPDF → cairosvg → Inkscape** (PyMuPDF först;
  var verifierad offline med riktig SVG-rendering: synliga pixlar +
  logotypen syns i genererad PDF även med fyll-läget).
* **Ritfel syns nu på Loggar-fliken** (kod LOGO_DRAW) istället för tysta
  konsolutskrifter — en logotyp som inte kan ritas kan aldrig försvinna
  utan spår.
* Hjälp-fliken visar nu **"Logotypmotor: PyMuPDF ✓ (ingår — inga externa
  verktyg krävs; Inkscape är aldrig ett krav)"** (eller tydlig instruktion
  om PyMuPDF saknas).
* **Viktigt för updaterade installationer:** updateraren kopierar filer
  men installerar inte Python-paket — kör en gång:
  `python -m pip install -r requirements.txt`
* Tester: 6 nya (inkl. två riktiga SVG→PNG→PDF-renderingstester) —
  **167 st totalt**.

### v1.10.0 — Tjock rygg som standard + Inställningar-flik + text fyller alltid etiketten

* **Tjock rygg är standard** (57×64 mm) — Smal/Index väljs som vanligt;
  ändras bara för nya installationer (din sparade inställning vinner).
* **Ny Inställningar-flik** (Generator | **Inställningar** | Hjälp | Loggar)
  — här ställs allt in, i två kort: **Etiketter & utskrift** (Flera
  etiketter, Klipplinjer, Hörnmarkeringar, Streckkod, Logotypkontrast,
  Antal) och **App & system** (Auto-uppdatering 00:00 + Sök uppdatering,
  Autostart, Tray vid stängning, PDF per rad). Vänsterpanelen i Generator
  är nu ren: bara Etikettyp, Logotyp och åtgärder.
* **Texten fyller alltid etiketten (5 px marginal) — delas aldrig upp**:
  * Nytt fyll-läge i etikettritningen: texten är alltid **EN rad** som
    automatiskt **växer eller krymper** tills den fyller etiketten med
    **5 px marginal** från kanterna (bredd + höjd beaktas; logotypens
    utrymme respekteras)
  * Radbrytningen är helt avstängd i fyll-läget — långa texter krymper i
    stället (vakttest anropar aldrig radbrytaren)
  * "Textstorlek" + "Autoanpassa text"-kryssrutan är borttagna (verkar
    alltid) — gamla settings-nycklar sparas oförändrade för kompatibilitet
  * Gäller rygg-etiketter, index-etiketter och verifikatetiketter
* Tester: 11 nya (fill-matematik 6 + flik/standard 5) — **161 st totalt**

### v1.9.0 — ny design: snyggare, enklare, proffsigare, modernare

* **Modern QSS design-system** (brandfärgerna bevarade: djupblå + orange):
  * **Kort-look**: varje grupp (Etikettyp, Logotyp, Inställningar,
    Verifikat) är ett vitt kort med mjuk kant + rundade hörn
  * **Platta "understryknings"-flikar** — aktiv flik markeras med orange
    underkant istället för tyng 3D-panel
  * **Tysta sekundära knappar** (vit + kant, hover-blå nyans) så att den
    fyllda orange accentknappen (SKAPA PDF) verkligen sticker ut
  * **Mjuka tillstånd**: hover, pressed, disabled, fokus-orange ring på
    inmatningar, stilrena menyer, mörk tooltip, smala (8px) scrollbars
  * Kryssrutor/radioknappar med rundade indikatorer i accentfärg;
    Loggar-tabellen med ränder + ljus headerrad
* **Enklare UI** — samma funktioner, mindre brus:
  * Utvecklar-suffix borttagna från alla synliga texter: inte längre
    "(#1)"/"(#22)"/"(#16)"/"(REQ-K4)" i knappar/rutor/menyer (vakttest
    ser till att de aldrig kommer tillbaka)
  * "Antal etiketter" är nu en horisontell rad; ren fönstertitel
    ("Pärmetikett Generator" utan årtal)
  * Appens logotyp är nu även **ikon i aktivitetsfältet** (taskbar)
* Språkbytet (sv/en) fungerar som vanligt live — alla nya texter är
  översatta; mushjul, tray, autostart osv. oförändrade
* Tester: 5 nya design-vakttester — **150 st totalt**

### v1.8.1 — P0-buggfix språkbyte + updateraren städar inaktiva filer

* **Kraschfix (språk/GUI)**: `apply_language` kallade `text()` på
  QGroupBox — men QGroupBox har `title()`/`setTitle()` (v1.8.0-
  regression). Nu separerad gren; "Inställningar" är också översättnings-
  klar. Vakttest ser till att grenen förblir separerad.
* **Updateraren städar INAKTIVA filer** (användarönskemål): efter varje
  lyckad uppdatering rensas
  * `__pycache__`-mappar + `*.pyc`/`*.pyo` (bytecode)
  * överblivna `*.tmp` (t.ex. halvskriven settings.json.tmp)
  * **tomma mappar** (när en mapp blivit tom efter att dess filer
    raderats som utgångna)
  * Användardata skyddas alltid: `Loggar/`, `Logotyp/`, `Profiler/`,
    `export/`, `Uppdatering_backup/` röras aldrig.
  * Antal städade poster rapporteras i JSON-bootstrap (`"städade": N`)
    och i apploggen.
* Tester: 7 nya (städning 5 + språk-vakt 2) — 145 st totalt.
* Uppdatera: `python Script/updater.py` (v1.8.1 städar samtidigt som den
  uppdaterar).

### v1.8.0 — tray, skriv ut direkt, språk sv/en, mushjul, start utan terminal + 2 förslag

* **Systemfältsikon (tray) (#1)**: ikon i systemfältet med snabbmeny (visa,
  sök uppdatering, auto-upd-på/av, Stöd-menyn, Avsluta). Ny kryssruta
  **"📁 Minimera till systemfältet (tray) vid stängning"** — stäng = körs
  kvar i tray (notis första gången). **Tray-notis** när auto-uppdatering
  00:00 installerat något.
* **🖨 Skriv ut direkt (#2)**: ny knapp bredvid SKAPA PDF — skickar PDF:n
  direkt till standardskrivaren (Windows print-verb); PDF:en sparas som
  vanligt i Export-mappen.
* **📄 Skapa även separata PDF:er per rad (#5)**: kryssruta — utöver den
  samlade PDF:en skapas en egen fil per etikettrad (bra när flera personer
  ska dela upp utskriften).
* **GUI-språk sv/en (#7)**: menyn **Hjälp & Stöd → 🌍 Språk / Language** —
  hela gränssnittet (flikar, menyer, knappar, rutor, tabellrubriker) +
  fullständig hjälptext översätts **live, utan omstart**. Sparas i
  settings (`gui_language`).
* **Mushjul på omarkerade rullgardiner** (användarönskemål): Qt6 vägrar
  wheelevents på widget utan fokus — nu lyssnar alla rullgardiner
  (period/språk) och spinboxar (år/lappar/antal/storlek/toppx) på mushjulet
  direkt vid hovring, utan att klicka först.
* **Start utan terminal (§9)**: **`Starta_Parmetikett.vbs`** i
  programmappen — dubbelklicka, appen startar med pythonw (inget fönster).
  Nytt menyval **"📎 Skapa skrivbordsgenväg (utan terminal)"** skapar en
  .lnk på skrivbordet (pythonw, ikon, rätt arbetskatalog). Autostart-valet
  (🚀 checkbox/meny) finns kvar som tidigare.
* **Settings-självdiagnos (#9)**: settings.json kontrolleras vid start —
  korrupt fil **repareras automatiskt från intern backup**
  (settings.json.bak, uppdaterad vid varje sparning); sparningen är nu
  atomisk (ingen halvskriven fil). Loggas på Loggar-fliken.
* Nya settings-nycklar (§4): `minimize_to_tray`, `separate_row_pdfs`,
  `gui_language` — alla med svenska-standardvärden, inga gamla nycklar
  borttagna.
* Tester: 15 nya (settings-diagnos 6 + vakttester 9) — **138 st totalt**.

### v1.7.4 — förslagsbatch #2 (10-meddelanderegeln)

* Uppdaterarens JSON-bootstrap bekräftad live av användaren (ok/verified,
  5 filer, backup borttagen vid verifiering).
* PDFSORTER_FORSLAG.md: batch #1 arkiverad, **batch #2 visad** (10 nya,
  icke-återbrukade förslag i Qt-eran: tray-ikon, skriv ut direkt,
  headless-CLI, dra-och-släpp-rader, samlad serie-PDF, filnamnsmall,
  GUI-språk, "Vad är nytt", settings-självdiagnos, dela-fil).
* Ingen kodändring i GUI/moduler — dokument-/ledger-uppdatering.

### v1.7.3 — P0-buggfix: QUrl importerad från fel Qt-modul

* **Kraschfix**: `QUrl` bor i **QtCore** (inte QtGui) — `cannot import
  name 'QUrl' from 'PySide6.QtGui'` på Windows. Importen flyttad:
  `QtCore(QUrl, QTimer, Qt)` + `QtGui(QAction, QDesktopServices, QFont, QIcon)`.
* **Ny vakt mot fel modulplacering**: testet validerar VARJE PySide6-
  import i folder.py mot **PySide6:s .pyi-stubbar** (den officiella
  modulplaceringen — textfiler, fungerar även där grafikbiblioteket
  saknas). Negativt verifierad: hittar fel som denna.
* Tester: 123 st totalt.
* Uppdatera en installation som inte startar: `python Script/updater.py`

### v1.7.2 — P0-buggfix: NameError QAction vid menybygget (v1.7.0-regression)

* **Kraschfix**: menyerna kallade `QAction`/`QMenu`/`QDesktopServices`/
  `QUrl` — men import-raderna kom aldrig in i folder.py (v1.7.0-
  regression; redigeringen rapporterade framgång men applicerades inte).
  Nu importerade korrekt från `PySide6.QtGui` respektive `PySide6.QtWidgets`.
* **Ny vaktklass som hade fångat detta i sandbox**: AST-audit kontrollerar
  att VARJE Qt-namn som används också importeras (körs alltid, kräver
  inget grafikbibliotek) + pyflakes-vakt mot alla undefined names (när
  pyflakes finns). pyflakes kördes även manuellt — noll undefined names.
* Kosmetisk fix: onödig `Dict[str, List[str]]`-annotation i test_updater.
* Tester: 3 nya — 122 st totalt.
* Uppdatera en installation som inte startar: `python Script/updater.py`

### v1.7.1 — P0-buggfix: autostart kraschade appstarten på Windows

* **Kraschfix (winreg-API)**: autostart kallade `key.QueryValueEx(...)` —
  men `winreg.PyHKEY`-objektet har bara `Close`/`Detach`;
  `SetValueEx`/`QueryValueEx`/`DeleteValue` finns på **modulnivå** med
  nyckeln som första argument. Kraschen inträffade vid appstart när
  autostart-checkboxen initierades (v1.7.0-regression).
* **Försvarslag**: alla winreg-anrop är nu insvepta så att en udda
  registery-implementation aldrig kan krascha appstarten — autostart
  blir bara no-op med fellogg.
* Permanent regressionstest med exakt riktig winreg-API-simulering
  (3 nya tester) — 119 st totalt.
* Uppdatera en installation som inte startar: `python Script/updater.py`

### v1.7.0 — menyer (Uppdatera + Hjälp & Stöd) + stöd-meny à la TaskBord

* **Ny menybar**:
  * **Uppdatera**: "⬇️ Sök uppdatering nu (REQ-K4)", "🕒 Auto-uppdatering
    00:00 varje dag" (av/på — synkad med checkboxen), "📂 Öppna Export-mappen"
  * **Hjälp & Stöd**: "🚀 Autostart vid inloggning" (av/på — synkad),
    **💖 Stöd Pärmetikett Generator…** → Donera via PayPal / Bjud på en
    kaffe via Ko-fi / ⭐ Ge en stjärna på GitHub, "🐞 Rapportera fel /
    förslag", "🌐 GitHub-projektet", "ℹ️ Om Pärmetikett Generator"
    (version + stödinfo)
* **Högerklick på fönstret** → 💖 Stöd … + uppdatering + Om
  (samma mönster som TaskBord)
* Donationslänkar öppnas i **standardwebbläsaren**; appen hanterar aldrig
  betalningsuppgifter
* **SUPPORT.md** tillagd (stöd/hjälp-dokument anpassad till appen) och
  länkad från README; Hjälp-fliken har en STÖD-sektion
* Tester: 8 nya vakttester för menyer/stöd — **116 st totalt**

### v1.6.0 — Qt är nu appen (tkinter ersatt)

* **`folder.py` är nu Qt6-appen** (PySide6) — tkinter-versionen är
  **ersatt**. Samma layout och alla funktioner som tidigare: flikarna
  Generator/Hjälp/Loggar, checkrutor per rad, streckkoder, arkivindex,
  verifikat (manad/kvartal/halvar × se/en/no), updater (REQ-K4) +
  auto-uppdatering 00:00 varje dag
* **Automatisk hög-DPI** (Qt6) → skarpast möjliga text på 4K/skalning (§11)
* **QSS-design i logotypens färger** (djupblå + orange), inbyggd
  sortering + kolumnflyttning i Loggar-tabellen (§10)
* **Autostart vid inloggning** med `pythonw.exe` — **utan terminal** (§9);
  skanning/konvertering körs med `CREATE_NO_WINDOW` (konsol blinkar aldrig)
* **`folder_qt.py`** är nu en kompatibel startare (gamla genvägar och
  autostart-poster pekar dit — de fortsätter fungera)
* **Beroenden (§4):** `requirements.txt` — PySide6 krävs nu,
  `ttkthemes` borttagen (tkinter-GUI:t finns inte längre). Inga andra
  ändringar; alla Script-moduler oförändrade.
* Kör: `python folder.py` (eller `pythonw folder.py` — utan terminal)
* Tester: 108 st, alla gröna

### v1.5.0 — Qt6-version med samma layout + autostart + helt utan terminal

* **Ny Qt6-version** (`folder_qt.py`, PySide6) — **exakt samma layout och
  funktioner** som tkinter-versionen (samma flikar Generator/Hjälp/Loggar,
  samma paneler och knappar), med:
  * **Automatisk hög-DPI-skärpa** (Qt6 skalar själv → skarpast möjliga
    text på 4K/skalning, §11)
  * **QSS-design i logotypens färger** (djupblå #1E3A5F + orange #F6A03C)
  * Loggar-tabellen har **inbyggd sortering (klick) och kolumnflyttning
    (dra)** — ännu smidigare än tkinter-versionen (§10)
  * Samma updater (REQ-K4) + **auto-uppdatering 00:00** + tyst startkontroll
  * Startar i max höjd-läge med anpassad bredd (`availableGeometry` =
    skärm minus taskbar, §11)
* **Autostart vid inloggning** (ny checkbox): skapar Windows
  autostart-post med **pythonw.exe** → appen startar automatiskt vid
  inloggning **utan terminal** (`Script/autostart.py`, HKCU Run-nyckel)
* **Helt utan terminal (§9)**:
  * `pythonw.exe` används av autostart (ingen konsol vid start)
  * **Skanning/konvertering** (PyMuPDF/Ghostscript/Inkscape) körs nu med
    `CREATE_NO_WINDOW` på Windows — konsolfönstret **blinkar aldrig**
  * pythonw-skydd: `sys.stdout/stderr` omdirigeras om de saknas (print
    kraschar inte längre vid terminalfri start) — i båda versionerna
* **Kör Qt-versionen:** `python folder_qt.py` (kräver `pip install
  PySide6` — nytt beroende i requirements.txt). Tkinter-versionen
  (`folder.py`) finns kvar som fallback utan beroenden.
* Tester: 20 nya (autostart med fake-registret, no-console, statisk
  Qt- struktur-audit) — **105 st totalt**

### v1.4.1 — P0-buggfix: appen startade inte på Windows

* **Kraschfix (ttk-options)**: `ttk.Combobox` fick felaktigt `command=`
  (ttk har ingen sådan option — kraschade med `unknown option "-command"`
  vid start på Windows/Python 3.15). Period- och språk-väljarna binder nu
  `<<ComboboxSelected>>` i stället.
* **Dold krasch fixad i samma svep**: `ttk.Checkbutton(width=2)` (bredd är
  inte en ttk.Checkbutton-option) — borttagen.
* **Statisk vaktest** (`tests/test_gui_statik.py`): AST-skanning av
  folder.py som förbjuder ogiltiga ttk-options för alltid (körs även utan
  tkinter/display).
* **Bootstrap-uppdatering**: `python Script/updater.py` kör updateraren
  **utan GUI** — används om appen inte kan starta (exakt detta läge):
  den jämför filer mot Latest-releasen och lagar installationen.

### v1.4.0 — auto-uppdatering 00:00 varje dag (REQ-K4)

* **Auto-uppdatering varje midnatt**: appen kör REQ-K4-uppdateringen
  automatiskt kl **00:00** om en nyare Latest-release finns — helt tyst,
  inga dialoger på natten, allting loggas i apploggen/felloggen
* **Uppecatchning**: startar du appen inom 5 minuter efter 00:00 utförs
  den missade körningen direkt
* Av/på via checkboxen **"🕒 Auto-uppdatering 00:00 varje dag"** i
  vänsterpanelen (standard: **på**), sparas i settings.json
  (`auto_update_daily`)
* Samma säkerhet som manuell uppdatering: filjämförelse (sha256), backup
  tas bort först vid verifierad uppdatering, rollback vid fel, main-releaser
  vägras
* Serialiseringslås — auto- och manuell uppdatering kan aldrig köras
  samtidigt

### v1.3.0 — uppdaterare i appen (REQ-K4, §3)

* **Ny knapp "⬇️ Sök uppdatering (REQ-K4)"** i vänsterpanelen:
  1. Hämtar senaste **Latest**-release från GitHub (api.github.com)
  2. **Vägrar releaser som pekar på `main`** (§1 — jobba aldrig emot main)
  3. **Jämför filer** (relativ sökväg + sha256) mot release-källarkivet
     (codeload.github.com) — **uppdaterar endast det som skiljer**
  4. **Backar upp** varje fil som ändras/raderas till `Uppdatering_backup/`
  5. Verifierar efteråt: filuppsättning + hash ska **exakt** matcha releasen
  6. **Backup tas bort först när verifieringen lyckats** — vid fel: full rollback
* **Tyst kontroll vid appstart** (bakgrundstråd): loggar i apploggen om en
  ny release finns — nedladdning sker först när användaren klickar
* Användardata (`settings.json`, `Loggar/`, `Logotyp/`, `Profiler/`,
  `export/`) röras **aldrig** av uppdateraren
* Allt loggas i Loggar-fliken (UPD_CHECK/UPD_DOWNLOAD/UPD_APPLY/UPD_VERIFY)
* Ny fil `VERSION.txt` (installerad version) — uppdateras av updateraren
* Inga externa beroenden: standardbibliotek (`urllib`, `tarfile`, `hashlib`)
* Kör i bakgrundstråd — GUI:t fryser inte (§9: inget terminalfönster)

### v1.2.0 — loggsystem (§8) + skärm/DPI-paket (§11)

* **Komplett loggsystem** — ny flik **Loggar**:
  * **Fellogg** visar alla **aktiva fel** — när ett fel åtgärdats (t.ex.
    lyckad logotypinläsning) försvinner det **automatiskt**; fel kan också
    **rensas manuellt** (valda eller alla)
  * **Applogg** sparar händelser: skapade PDF:er, valda logotyper, städning
  * **Gårdagens loggposter arkiveras** till `Loggar/arkiv/`, och arkiverade
    loggar **raderas automatiskt efter 7 dagar** (vid varje appstart)
  * Felloggens kolumner kan **sorteras** (klick på kolumnhuvud) och
    **flyttas** (dra huvudet) enligt §10
* **Skärm & skärpa (§11)**:
  * **DPI-medveten** start på Windows (`SetProcessDpiAwarenessContext`) —
    skarp text på 4K/hög skärmskalning, ingen grumlig rendering
  * Fönstret startar i **max höjd-läge** anpassat efter skärmen (minus
    taskbar) med **anpassad bredd** (sparad bredd minns), centrerad
  * Tydligare typsnitt (Segoe UI + skalning efter DPI)
* **Appens logotyp som vektor för tryck** — `assets/app_logotyp.svg`
  (redigerbar) + kvadratisk PNG-ikon som används som **fönsterikon**; ny
  knapp **⭐ Använd appens logotyp** lägger den direkt på etiketterna
* **Buggfix (SVG)**: PyMuPDF-rendering av SVG öppnas nu via filsökväg —
  korrekt proportioner på kvadratiska SVG-logotyper (tidigare kunde
  sidhöjden bli fel via stream-öppning)
* Kör i Windows utan terminalfönster: starta med `pythonw.exe` (§9)

### v1.1.0 — nya funktioner (förslag från 25-listan)

* **Checkruta per etikettrad** — kryssa för exakt vilka rader som ska
  skrivas ut eller ingå i arkivindex.
* **Smart arkivindex (#1)** — knappen _Skapa arkivindex_ genererar ett
  A4-ark med alla ikryssade etiketter och platskoder A1-01, A1-02 …
* **Streckkod Code 128-B (#2)** — valfri streckkod i etikettens underkant
  (kodad från etikettens första rad; verifikat kodar period + nummer + år).
* **Kvartal & halvår (#10)** — verifikat kan nu skapas per månad, kvartal
  (Q1–Q4) eller halvår (H1–H2).
* **Flerspråkiga etiketter (#11)** — månadsförkortningar på svenska,
  engelska eller norska (se/en/no).
* **Automatisk logotypkontrast (#16)** — mörka logotyper får automatiskt
  en vit baksida så de förblir tydliga på etiketten.
* **Förstärkta hörnmarkeringar (#22)** — L-formade markeringar i varje
  etiketthörn för exakt trimning.
* Nya inställningar (sparas som vanligt i `settings.json`):
  `verifikat_period`, `verifikat_language`, `barcode_labels`,
  `corner_marks`, `logo_contrast`.

### Tidigare

* **Logotyper i PDF, SVG, EPS och AI** — förutom PNG/JPG/TIFF m.fl.
  PDF-logotyper använder första sidan. Vektorer renderas i hög upplösning,
  tomma marginaler beskärs och logotypen centreras automatiskt på etiketten.
  Konvertering sker med det som finns installerat:
  * PDF: PyMuPDF → Ghostscript → Inkscape → pdftoppm
  * SVG: Inkscape → cairosvg → PyMuPDF
  * EPS/AI: Ghostscript → Inkscape
  Saknas alla converterare visas ett tydligt felmeddelande i stället för en
  tom etikett. Status syns på Hjälp-fliken.
* **Verifikat för hela året, uppdelat i 1 och 2 per månad** — knappen
  _Skapa BÅDA (1 & 2 per månad)_ skapar båda varianterna i ett svep:
  * `verifikat_2026_1_per_manad.pdf` — 12 lappar
  * `verifikat_2026_2_per_manad.pdf` — 24 lappar
  Ordningen är alltid JAN 1, JAN 2, FEB 1, FEB 2, … DEC.
  Det går fortfarande att välja 3–12 lappar per månad med den andra knappen.
* **Inställningar sparas** i `settings.json` (år, antal per månad, etikettyp,
  textstorlek, klipplinjer, logotyp, fönsterstorlek m.m.).
* **Robustare PDF-generering** — korrekt typsnittsfallback, bättre
  radbrytning av långa ord, sidbrytning som aldrig ritar utanför arket och
  ett enda ställe för all logotyphantering (`Script/logotyp.py`).

## Stöd Pärmetikett Generator

Appen är gratis och reklamfri — donationer är helt frivilliga och låser
inte upp några extra funktioner. Du hittar länkarna i appen via
**Högerklicka → 💖 Stöd Pärmetikett Generator…** eller menyn
**Hjälp & Stöd**:

| Tjänst | Länk |
| --- | --- |
| PayPal | [Donera via PayPal](https://paypal.me/Rickard3dPrint) |
| Ko-fi | [Bjud på en kaffe via Ko-fi](https://ko-fi.com/tokke2) |

Hjälp till utan att donera: ge [projektet en stjärna på GitHub](https://github.com/Tokke2/P-rm),
rapportera fel/förslag i [Issues](https://github.com/Tokke2/P-rm/issues)
eller dela projektet. Läs mer i [SUPPORT.md](SUPPORT.md).

## Installation

Python 3.9+ (projektet är utvecklat för 3.12):

```bash
python -m pip install -r requirements.txt
python folder.py
```

`requirements.txt` innehåller bara det nödvändiga (reportlab, Pillow,
ttkthemes). För vektorlogotyper räcker det med **en** av converterarna:

```bash
python -m pip install pymupdf        # PDF + SVG, rekommenderas
python -m pip install cairosvg       # SVG (behöver libcairo)
# eller installera Ghostscript, Inkscape / poppler på systemnivå
```

## Användning

1. Välj etikettyp (Smal, Tjock eller Index).
2. Klicka **Välj logotyp** och välj en PDF-, SVG-, EPS-, AI- eller bildfil.
   Filen kan också läggas i mappen `Logotyp/` och väljas därifrån.
3. Fyll i etiketttexterna till höger (Ctrl+N lägger till ett fält).
4. Klicka **SKAPA PDF**. Filen hamnar i `export/` och öppnas automatiskt.
5. För verifikat: välj år och klicka **Skapa BÅDA (1 & 2 per månad)**.
   Båda PDF:erna hamnar i `export/`.

Klipplinjer, textstorlek, autoanpassning och logotypens avstånd från toppen
kan justeras i vänsterpanelen. Allt sparas tills nästa gång appen startar.

## Tester

```bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

Testerna är huvudsakligen huvudlösa (de behöver inte Tk): de kontrollerar
verifikatordning och filnamn, PDF-ritning samt import av PDF-/SVG-/PNG-logotyp.

## Filstruktur

| Fil | Ansvar |
| --- | --- |
| `folder.py` | Huvud-GUI och PDF-skapande |
| `Script/label.py` | Ritlogik för etiketter + typsnitt |
| `Script/logotyp.py` | Logotypimport och konvertering (PDF/SVG/EPS/raster) |
| `Script/verifikat.py` | Ren logik för verifikattexter och filnamn |
| `Script/settings_store.py` | Läs/skriv `settings.json` |
| `spec.md` | Utförlig teknisk specifikation |

© Copyright Rickard Längkvist — All rights reserved.
