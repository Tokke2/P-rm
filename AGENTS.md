# AGENTS.md — Regler för Tokke2/P-rm (Pärmetikett Generator)

> **KONSOLIDERAD 2026-11-30 (v1.14.0):** samtliga användarens regler
> samlade här — inget behöver letas i chattar. Nya regler läggs in hit
> direkt (metaregel §7).

Den här filen är den **enda sanningskällan** för arbetsregler i repot.
Varje ny chatt/agent ska läsa den **först** och följa alla regler utan
undantag. Regler markerade **HÅRD** får aldrig brytas.

**Anpassning per app:** filen gäller appen *Pärmetikett Generator*
(`folder.py` + `Script/`). Regler märkta **[APP]** är anpassade för just
denna app; övriga regler är universella. Vid ny app kopieras filen till det
repots rot, universella regler behålls och **[APP]**-reglerna skrivs om efter
appens teknik (se §12).

---

## 1. Branch-reglerna (HÅRD)

* Repot ska alltid ha **exakt EN arbetsbranch**: den aktuella
  arena-branchen — och den är samtidigt **standardbranch** som består
  **även efter byte av chatt**. En ny chatt fortsätter alltid på samma
  arbetsbranch; skapa aldrig en ny om en aktiv finns. Alla gamla
  session-brancher tas bort.
* **Branch-överlämning (2026-11-25):** plattformen skapade
  `arena/684c29e9-p-rm` som ny arbetsbranch, baserad exakt på
  `arena/5b52c0a6-p-rm` (b4a7882). Den gamla branchen är raderad lokalt;
  fjärr-radering blockeras av GitHub så länge den är default-branch
  (kräver admin-rättighet). Den är **frusen — läs/committa/pusha aldrig
  dit**. Gäller tills admin-rättighet byter default-branch, varefter
  `arena/5b52c0a6-p-rm` (och `main`) raderas helt.
* **Branch-städning genomförd (2026-12-01):** `main` RADERAD från
  GitHub ✓ och främmande session-branch `arena/813a1786-p-rm` RADERAD ✓
  — regeln "jobba aldrig emot main" är nu historisk (den finns inte).
  Kvar på GitHub: arbetsbranchen `arena/684c29e9-p-rm` + den gamla
  `arena/5b52c0a6-p-rm` som är GitHub:s default-branch och EJ kan
  raderas innan default byts (sandboxens token saknar admin-rätt för
  `PATCH /repos`). **Användaren byter** i GitHub → Settings → General →
  Default branch = `arena/684c29e9-p-rm` → därefter raderas den gamla
  helt och kriteriet "exakt EN branch" är uppnått.
* **Aldrig merge eller PR** — inte `git merge`, inte `gh pr merge`, inte
  `gh pr create`; inga mergar och inga pull requests i någon form.
  Ändringar committas alltid direkt på arbetsbranchen. Befintliga PR:er
  **stängs** (aldrig mergas) — PR #1 stängdes 2026-11-25 pga denna regel.
* Om gamla brancher dyker upp igen: ta bort dem så att endast **en** branch
  är kvar.

## 2. Release-regeln (HÅRD)

* Vid **varje kodförändring** ska GitHub-releasen alltid uppdateras **i samma
  veva som pushen**:
  1. Pusha koden till arbetsbranchen.
  2. Skapa/uppdatera release som innehåller **exakt** den pushade koden.
  3. Markera releasen som **Latest**.
* En release som inte speglar senaste koden är alltid ett **fel**.
* **Kort text på Release-sidan & i `README.md` (HÅRD, v1.18.1):** håll både
  GitHub Release-beskrivningen och `README.md` **korta och koncisa** — inga
  långa textmassor eller historiska changelog-väggar.
* **Inga personuppgifter i git eller release — men donationsmenyn kvar (HÅRD, v1.18.1–v1.18.2):**
  inga personnamn, kund-/företagsnamn eller privata lokala sökvägar får
  finnas i spårade filer eller release-noter — **undantaget** donationsmenyn
  och dess frivilliga donationslänkar (`SUPPORT_LINKS` i appen samt
  donationssektionen i `README.md` och `SUPPORT.md`), som alltid ska finnas
  kvar både i appen och på GitHub.
* Versionshöjning: patch för buggfixar, minor för ny funktionalitet,
  major vid breaking change.
* **Driftnotis (sandlåda):** uppladdning till `uploads.github.com` är
  blockerad — använd därför releasens **auto-genererade källarkiv** (zipball/
  tarball, hämtas via `api.github.com`/`codeload.github.com`) som
  uppdaterarens jämförelsekälla. Kommandomönster:
  `gh release create vX.Y.Z --target <arbetsbranch> --latest --notes "…"`.
  Egen asset-uppladdning (`gh release upload`) fungerar inte i sandlådan.

## 2b. Automatisk omstart efter uppdatering (HÅRD)

* Efter **ALLA lyckade uppdateringar** startar appen **om automatiskt**
  — både manuella ("Sök uppdatering") och auto-uppdatering 00:00.
  Ingen manuell "starta om"-instruktion krävs: `folder.py` →
  `_restart_app()` (os.execv, pythonw = ingen konsol).
* Nya instansen schemalägger själv nästa midnatt vid start.

## 3. REQ-K4 — filjämförelse i uppdateraren (HÅRD)

* Appens uppdaterare jämför **filer** (namn + innehåll/hash) mot den
  senaste **Latest**-markerade releasen och uppdaterar **endast det som
  skiljer** — aldrig halv-uppdaterat läge.
* Ingen release får markeras **Latest** utan att exakt spegla branchens kod.
* Uppdateringen ska vara säker: backup tas bort **först när** uppdateringen
  verifierats som lyckad.

## 4. Inga tysta beroende- eller gränssnittsbrott (HÅRD)

* Beroenden (`requirements.txt`, `requirements-dev.txt`) och interna
  gränssnitt (importer, funktions-/klasssignaturer, `settings.json`-nycklar)
  får **inte** ändras tyst.
* Varje sådan ändring ska nämnas **explicit** i commit-meddelande och i
  changeloggen (`spec.md` / `README.md`) — och vara bakåtkompatibel, eller
  tydligt märkt som breaking med motivering.

## 5. Testkrav innan klar (HÅRD)

* Inget arbete är "klart" förrän testerna passerar lokalt:
  `python -m unittest discover -s tests`
* Testerna körs **alltid** före push och release. Ny funktionalitet ska
  komma med tester när det är rimligt.

## 5b. Rent repo & release — appens data lever lokalt (HÅRD)

* Git och release innehåller **inga logotyper, ingen JSON, ingen
  bytecode** — bara kod + dokumentation. Användaren lägger in allt
  lokalt i appen.
* Appens brandfiler (app_logotyp.svg/_512/_128) är **inbäddade i
  koden** (`Script/appbrand.py`) och skrivs **lokalt vid start endast
  om de saknas** — appen **skriver ALDRIG över** befintliga SVG-/ikon-
  filer (användarens egna bevaras; vakttester).
* Samma princip för JSON: `settings.json`/`.bak`/`.tmp` är i
  `.gitignore` + updaterarens SKIP_FILES — en lokal fil tas **aldrig**
  bort av uppdateringen bara för att release saknar den. Appen skapar
  settings lokalt om den saknas och reparerar från intern backup vid
  korrupt fil (atomisk sparning).
* **Uppdatering rör ALDRIG lokalt sparade uppgifter (HÅRD, v1.18.1):**
  `Script/updater.py` (`is_protected_local_path`, `PROTECTED_LOCAL_EXTS`,
  `SKIP_DIRS`, `SKIP_FILES` samt manifest-styrda `to_remove`) får **aldrig**
  skriva över eller radera appens lokalt sparade uppgifter (`settings.json`,
  egna `.json`/`.csv`/`.db`/`.ini`/`.lnk`/bilder/PDF, `Logotyp/`, `Profiler/`,
  `Loggar/`, `export/`, `assets/`, `data/` eller lokala filer som ej ingick
  i föregående `RELEASE_MANIFEST.json`).
* `.gitignore` ska alltid täcka: `assets/ Loggar/ Logotyp/ Profiler/
  export/ Uppdatering_backup/ __pycache__/ *.py[cod] settings.json*`.
  Vakttester på `git ls-files` förbjuder avvikelser.

## 6. Förslagslistor (HÅRD)

* **10-meddelanderegeln:** Efter var **10:e chattmeddelande** visas en **ny
  förslagslista med 10 helt nya förslag** — **aldrig återbrukade** från
  tidigare listor.
* **25-förslagslistan:** Överblicken **"25 nya förslag som konkurrenterna
  saknar och användare efterfrågar"** ska **alltid skrivas i chatten** när
  den tas fram eller uppdateras.
* **Alltid i chatten:** båda listorna skrivs alltid ut **i chatten** (synliga
  i konversationen — inte bara i filer) och förs dessutom i
  `PDFSORTER_FORSLAG.md` som återbruk-ledger; gamla listor återbrukas
  aldrig.

## 7. Regel-insättning på GitHub (HÅRD — metaregel)

* Skriver användaren "**- hård regel**" eller "**regel**" i chatten ska den
  nya regeln **omedelbart** skrivas in i denna fil, pushas till
  arbetsbranchen och inkluderas i release-uppdateringen (§2) — i samma tur.

## 8. Loggning & felhantering (HÅRD — [APP])

* Appen ska ha **två kompletta loggar**: **applog** (all normal
  händelselogging) och **fellog**.
* **Felloggen innehåller alla aktiva fel.** När ett fel har blivit åtgärdat
  tas det **automatiskt bort** från felloggen.
* Användaren ska också kunna **rensa bort fel manuellt** ur loggen efter att
  de är åtgärdade.
* **Gårdagens loggar arkiveras** automatiskt, och **arkiverade loggar
  raderas efter 7 dagar**.
* **Avancerat dagligt loggsystem (v1.11.0):** en loggfil per dag
  (`Loggar/dagar/YYYY-MM-DD.jsonl`) med tidsstämpel, **nivå**
  (INFO/VARNING/FEL) och **kategori** (START/PDF/UTSKRIFT/LOGO/
  felkoder). GUI: dag-väljare + nivå-filter + sök + dagssammanfattning
  + textexport. Retention för dagfilerna standard **90 dagar**
  (inställbar 7–365; rensas automatiskt vid start).

## 9. Terminalfönster (HÅRD — [APP])

* Inget terminal-/konsolfönster visas, **varken vid start eller skanning** —
  konsolen ska alltid startas **minimerat/dolt** (t.ex. `pythonw.exe` eller
  `CREATE_NO_WINDOW` på Windows).
* **Appen startar ALLTID minimerad i tray** (HÅRD sedan v1.14.0,
  default `start_minimized: true`): ingen ruta vid start — bara
  tray-ikonen + notis; öppnas via **klick på tray-ikonen** (vänsterklick/dubbelklick,
  v1.15.1) eller tray-menyn; visning använder showNormal (rensar
  minimerat-tillstånd). Utan systemfält startar fönstret normalt
  (graciös fallback).
* Själva appfönstret följer skärmreglerna i §11 (max höjd-läge, anpassad
  bredd).

## 10. Tabeller & kolumner (regel — [APP])

* Har appen tabeller/kolumner ska användaren kunna **sortera** kolumner
  (klick på kolumnhuvud) och **flytta** dem (dra-och-släpp) — med vald
  ordning ihåkommen mellan sessioner.

## 11. Stående kvalitetskrav ([APP] — alltid beakta)

* **Skärpa & skärm**: skarp rendering vid alla DPI/skärmstorlekar — ingen
  grumlig text/bild/kolumn; tydliga typsnitt; layout som anpassar sig till
  skärmen; fönstret startar i max höjd-läge (beroende på skärm) med anpassad
  bredd; allt synligt, minimal scroll.
* **Design**: bättre logotyp (skarp, används överallt; vektor/redigerbar för
  tryck) och nya bättre ikoner; layout med **sparad dragbar panel-delning**
  (QSplitter) + brand-header i appen (v1.12.0). Implementerade kvalitets-
  defaults (v1.15.0): DPI skalar 1:1 (PassThrough, före QApplication),
  logotypen överupplösas 3× före nersampling till 300 dpi, panel-bredder
  sparas avstaggerat (400 ms — ingen disk-skrivning per pixeldrag),
  listvyer 26 px-rader med tydlig markering.
* **Innehåll i PDF:er verifieras med äkta PDF-tester** (v1.15.2):
  reportlab-PDF skapas och text/logotyp extraheras (PyMuPDF) — en
  rendering som "ser OK ut" räcker inte; fill-läget MÅSTE rita texten.
* **Logotypmotor**: PyMuPDF (ingår i requirements) är huvudväg för
  SVG/PDF-logotyper — **Inkscape eller andra externa verktyg är ALDRIG
  ett krav** (valfria fallbacks: cairosvg → Inkscape). Logotypfel syns
  på Loggar-fliken (`LOGO_LOAD`/`LOGO_DRAW` — v1.15.2: även fel under
  PDF-ritningen via `set_logo_error_sink`) — **aldrig tysta fel**.
  Diagnos (v1.15.5): webbläsar-sparade HTML-filer med bild-/svg-namn
  avvisas med tydlig orsak ("WEBBSIDA sparad från webbläsaren … spara
  om med 'Spara bild som'") i dialog + LOGO_LOAD-logg. v1.15.6: även
  SVG:ar som renderar HELT transparent (inget innehåll) avvisas med
  export-tips (PNG/PDF/Create Outlines); vita logotyper laddas (mörk
  baksida sköter synligheten). MuPDF hanterar text/CSS/viewBox/defs
  i SVG (bevisat med pixelanalys). v1.15.7: kontrast-klassificeringen
  använder ENBART opaka pixlar (estimate_logo_shade: light/dark/mixed)
  — gamla mean-luminans-mot-vitt felklassade tunna svarta textlogotyper
  (täckning < ~7 %) som "vit" → mörkt band bakom → svart text osynlig;
  nu: svart text på vit etikett (100 % svart), vit ordmärkeslogotyp får
  mörk baksida, vit bg + mörk text ('mixed') får ingen baksida.
  Nästan vita logotyper på vit etikett får automatiskt mörk baksida.
* **Prestanda**: bättre minneshantering, snabbare, energisnålare.
* **Mushjul (v1.15.8)**: textfält/rullgardiner ska EJ reagera på
  musscroll om de inte är aktivt markerade — `ParmComboBox`/`ParmSpinBox`
  (StrongFocus + `hasFocus`-vakt) gäller ALLA fält; utan fokus rullar
  omgivande område i stället (`event.ignore()`).
* **Logotyp-garantier (v1.16.0)**: garanterad minsta logotypbredd
  (55 % av etikettbredden, höjd-tak respekteras) + **skapar-verifiering** —
  skapad verifikat/etikett-PDF kontrolleras innehålla vald logotyp
  (annars varning + LOGO_DRAW-logg, aldrig tyst); logotyp väljs från
  **RULLGARDIN** ur Logotyp-mappen (↻-uppdatering, bläddra kvar som alt).
* **Inställningar**: egen underflik för att skapa profiler **endast i
  appar som använder profiler** (Pärmetikett Generator har profilhantering
  i `Script/label.py` → subflik aktuell här); ruttvalet/"valet av ruta"
  från ttk-versionens projektskapare ska återinföras **enbart i appar
  som faktiskt hade det** i sin ttk-version.
* **Updater**: säkrare och bättre (se §3); **auto-uppdatering 00:00 varje
  dag** — appen kör REQ-K4-uppdateringen automatiskt vid midnatt om en
  nyare Latest-release finns (tyst, loggas i apploggen; missad midnatt
  uppcatchas om appen startar inom 5 minuter efter 00:00); **omstart
  sker automatiskt efteråt** (§2b).
* **Updateraren städar INAKTIVA filer** efter varje lyckad, verifierad
  uppdatering: `__pycache__` + `*.pyc/*.pyo` + överblivna `*.tmp` +
  tomma mappar — men **rör aldrig** användardata (SKIP_DIRS: Loggar/
  Logotyp/Profiler/export/Uppdatering_backup). Antal rapporteras som
  `"städade"` i JSON-bootstrapen.

## 12. Anpassning per app

* Denna fil anpassas **efter varje app**: universella regler (§1–§7) följer
  med oförändrade till nästa app-repo, medan **[APP]**-reglerna (§8–§11)
  skrivs om efter den appens teknik och funktioner. Filen ligger alltid i
  repots rot.
