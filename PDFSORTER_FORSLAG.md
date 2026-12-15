# PDFSORTER — Förslagslista

Denna fil driver **10-meddelanderegeln** (se `AGENTS.md`): efter var 10:e
chattmeddelande läggs en ny batch med **10 helt nya förslag** — aldrig
återbrukade. Gamla batcher arkiveras längst ner och används aldrig igen.

> **Städad 2026-11-25:** de gamla v1.0.0-raderna är borttagna. Filen började
> om ren (filen fanns inte i detta repo tidigare).

**Räknare:** batch #5 visad 2026-12-04 (≥10 nya chattmeddelanden sedan
batch #4) — nästa batch (10 helt nya förslag, ej återbrukade) visas
efter 10 chattmeddelanden därefter. Båda listtyperna (10-batchen och
25-förslagslistan) ska alltid även **skrivas i chatten** (AGENTS.md §6).

---

## Arkiverad batch — "25 förslag" (2026-11-25 · skriven i chatten)

25 nya förslag som konkurrenterna saknar och användare efterfrågar —
**inget** av dessa får återbrukas i framtida listor:

1. Smart arkivindex — auto-genererat A4-indexark med alla pärmar + platskoder
2. Streckkoder (Code 128/EAN) på ryggetiketter för scannersökning
3. Färgkodning per kund/avdelning — färgband/rand i etikettens kant
4. Hyllplatsfält med auto-numrering (A1-01, A1-02 …) för pärmserier
5. Serier/dubbletter i ett svep — "12 identiska pärmar" med löpnummer
6. Årsringsbibliotek — "kopiera förra årets etikettuppsättning"
7. Validering av verifikatnummer — varnar för dubletter/gap i serien
8. Bevarandetidsfält ("Arkiveras till 2031", GDPR/bokföringslag)
9. Skrivarkalibrering — sparade marginaler per skrivare, träffar rutmönstret exakt
10. Kvartals-/halvårsgenerator (Q1–Q4, H1–H2) utöver månader
11. Flerspråkiga etiketter (sv/en/no) med en växel
12. Mall-läge med skrivskydd — lås layout, låt bara texter ändras
13. Foto/scanna pärmrygg → OCR-förslag på ny etikett
14. "Hitta rätt pärm" — skriv verifikatnummer, se pärm + månadslapp
15. Indexflikar i färg för snabb bläddring i pärmryggen
16. Automatisk logotypkontrast (ljus/mörk text efter bakgrund, WCAG)
17. Inbyggd mm-skala att skriva ut och mäta pärmryggens bredd med
18. Batch-ID i sidfot — spårbarhet: vilken dator/körning som skrev ut
19. PDF/A-arkivering av etikettfilerna (långtidsbevarande-krav)
20. Signaturrad på verifikatet — "utskrivet av / granskat av" + datum
21. Kontrollfält: antal lappar per pärm kontrolleras mot arkivplanen
22. Klipplinjer med förstärkta hörnmarkeringar för exakt trimning
23. Skyddsläge — skrivskydda inställningar med PIN (standardiserade kontor)
24. Snabbknappar för topp-3-konfigurationer (enklicksutskrift)
25. Övervakad mapp — CSV/JSON i mappen → PDF skapas automatiskt

---

## Arkiverad batch — #1 (2026-11-25) · 10 nya förslag

**Statusuppdatering 2026-11-25 (v1.1.0):** användaren valde att bygga
25-listans nr 1, 2, 10, 11, 16, 22 + en checkruta per rad. De är nu
**byggda och testade** — se statuskolumnen nedan (arkiverade listans
förslag #1–#25). Inga av dem får återbrukas i nya listor.

| # | Förslag | Beskrivning | Status |
|---|---------|-------------|--------|
| 1 | Filjämförande uppdaterare (REQ-K4) | Uppdateraren jämför filnamn + hash mot senaste Latest-release och uppdaterar endast det som skiljer. Backup tas bort först när uppdateringen verifierats. | Ny |
| 2 | Auto-rensning av loggar | Arkiverade loggar rensas automatiskt efter 7 dagar vid start. | Ny |
| 3 | Profilhanterare i Inställningar | Egen underflik där man skapar, byter och tar bort profiler (sparade förinställningar per kund/avdelning). Endast appar som använder profiler. | Ny |
| 4 | WYSIWYG-förhandsvisning | Ett live-preview av etiketten/verifikatet innan PDF skapas — ser ut precis som utskriften. | Ny |
| 5 | Batch-import från CSV/Excel | Importera hela etikettlistor från CSV/XLSX med kolumnmappning och felkontroll. | Ny |
| 6 | QR-kod på verifikatetiketter | Valfri QR-kod som länkar till journal/mapp/ärendenummer, renderad i vektor-PDF. | Ny |
| 7 | Hög-DPI-läge med skalbar UI | Skarp text och logotyp på alla skärmar (4K/skalning), fönstret startar i max höjd-läge med anpassad bredd och minimal scroll. | Ny |
| 8 | Mörkt/ljust tema | Temaväljare med hög kontrast för utskriftsmiljöer med svagt ljus; följer systeminställning. | Ny |
| 9 | Utskriftsarkiv med sökning | Historik over skapade PDF:er med sökning, återskapande och statistik per månad. | Ny |
| 10 | Energisnål läge | Lazy-rendering och paus av förhandsjobb vid batteridrift; lägre minnesanvändning vid stora listor. | Ny |

---

## Arkiverad batch — #2 (2026-11-25) · 10 nya förslag

**Status 2026-11-30:** #1 (tray) och #9 (settings-diagnos) byggda i
v1.8.0; #2 (skriv ut direkt) i v1.8.0; #5 (separata PDF:er) i v1.8.0;
#7 (GUI-språk) i v1.8.0. Övriga (3 headless-CLI, 4 dra-och-släpp-rader,
6 filnamnsmall, 8 "Vad är nytt"-popup, 10 dela-fil) står kvar som
tillgängliga — men arkiverade, återbrukas **aldrig** i nya listor.

Qt-era (v1.7.x): menyer, stöd-meny, autostart och auto-uppdatering finns.
Batch #2 — helt nya förslag, inget återbrukat från 25-listan eller batch #1:

| # | Förslag | Beskrivning |
|---|---------|-------------|
| 1 | Systemfältsikon (tray) | Minimera till tray med snabbmeny (sök uppdatering, Stöd-meny, avsluta); toast-notis när auto-uppdatering 00:00 installerat något. |
| 2 | Skriv ut direkt | "🖨 Skriv ut"-knapp bredvid SKAPA PDF — skickar PDF:n direkt till standardskrivaren (Windows print-verb), ingen filjakt i Utforskaren. |
| 3 | Kommandoradsläge (headless) | `python folder.py --svep 2026 --sprak se` genererar utan GUI — scriptbart/schemalägbart via Windows Schemaläggaren. |
| 4 | Dra-och-släpp för etikettrader | Ordna om etikettraderna med Qt-native move-rows: dra rader i valfri ordning, infoga mellan rader — tillsammans med checkrutan per rad. |
| 5 | Samlad serie-PDF (val) | Utöver separata filer: en samlad PDF för hela pärmserien (alla rader i ett dokument) — kryssbar "Skapa även samlad PDF". |
| 6 | Anpassningsbara filnamn | Namnmall för utdata, t.ex. `{klient}_{period}_{datum}.pdf` med datum/tid/placeholders — ingen manuellt ombytnamning. |
| 7 | GUI-språk (sv/en) | Växla gränssnittets språk i menyn (verifikatens se/en/no finns redan — detta gäller själva appen). |
| 8 | "Vad är nytt"-popup | Vid uppdaterad version: liten dialog med release-noterna (lokalt ur release-metadata) + menyval "Vad är nytt?". |
| 9 | Självdiagnos av settings | Kontrollerar settings.json vid start; reparerar/återställer från intern backup vid korrupt fil (loggas på Loggar-fliken). |
| 10 | Dela skapad fil | Högerklick/knapp "Dela" — e-posta PDF:n via standardklienten (mailto med instruktion) eller öppna mappen med filen markerad. |

---

## Arkiverad batch — #3 (2026-11-30) · 10 nya förslag

**Status 2026-12-01:** #5 (utskriftshistorik + "Skriv ut igen") byggd i
v1.14.1. Övriga (statistik-diagram, etikettpositionsval, schemalagd
månadsgenerering, dubblettvarning, skrivarspecifika inställningar,
auto-sortering, sök & ersätt, snabbkommandon, månadsrapport-PDF) står
kvar som tillgängliga — men arkiverade, återbrukas **aldrig** i nya listor.

Qt-era (v1.7.x): menyer, stöd-meny, autostart och auto-uppdatering finns.
Batch #3 — helt nya förslag, inget återbrukat från 25-listan eller batch #1/#2:

| # | Förslag | Beskrivning |
|---|---------|-------------|
| 1 | Statistik-diagram på Loggar-fliken | Stapeldiagram ur dagloggen: PDF:er/utskrifter/fel per dag (ren Qt-målning, inga extra beroenden) + 7-dagars-trend. |
| 2 | Etikettpositionsval ("valet av ruta" från ttk-eran) | Välj placering/ordning för texterna i PDF-rutnätet (kolumn + radstart) — återinför valet som fanns i ttk-versionen. |
| 3 | Schemalagd månadsgenerering | Auto-skapar verifikat-PDF:erna den 1:a varje månad (tyst, till Export — loggas på Loggar-fliken). |
| 4 | Dubblettvarning | Varning i GUI:t när två etikettrader får identisk text (innan utskrift). |
| 5 | Utskriftshistorik med "Skriv ut igen" | Lista ur dagloggen: vilka PDF:er skrevs ut när — en klick-knapp skriver ut samma fil igen. |
| 6 | Skrivarspecifika inställningar | Spara skrivarnamn + marginaler per skrivare — rätt inställning väljs automatiskt. |
| 7 | Auto-sortering av etikettrader | En knapp: sortera raderna A→Ö eller numeriskt (checkrutor följer med). |
| 8 | Sök & ersätt över alla rader | Sök/ersätt i alla etikettrader med förhandsgranskning av ändringarna innan de appliceras. |
| 9 | Snabbkommandon | Ctrl+P = skriv ut direkt, Ctrl+E = Export-mappen, F5 = sök uppdatering, Ctrl+F = sök i loggar (dokumenteras i Hjälp). |
| 10 | Månadsrapport-PDF | Sammanfattning av månadens aktivitet ur dagloggen (poster/PDF/utskrift/fel) som utskriftsklar A4. |

---

## Arkiverad batch — #4 (2026-12-01) · 10 nya förslag

Helt nya förslag — inget återbrukat från 25-listan eller batch #1/#2/#3:

| # | Förslag | Beskrivning |
|---|---------|-------------|
| 1 | Namngivna förinställningar (profiler) | Spara hela inställnings-uppsättningen (logotyp, typ, marginaler, år/lappar) som namngiven förinställning — snabbbyte i en rullgardin. |
| 2 | CSV-import av etikettrader | Läs CSV/Excel-export → fyll etikettradrna med kolumn-mappning (förhandsvisning innan). |
| 3 | QR-kod på etiketten | Valbar QR (länk/verifikat-ID) bredvid streckkoden — ren Python, inga nya tunga beroenden. |
| 4 | Live-förhandsvisning av etiketten | Liten rendering av en etikett i Generator-panelen (samma ritmotor → PNG via PyMuPDF), uppdateras vid varje ändring. |
| 5 | Revisionsspår-CSV | Export av allt skapade/utskrivna (ur dagloggen) som CSV — redo för bokföringen. |
| 6 | Antal kopior per lapp | "×N kopior"-val vid skapande — samma lapp flera gånger utan att skapa PDF:en flera gånger. |
| 7 | "Ny session"-knapp | Nollställ etiketter + period/år med ett klick (snabbstart ny månad, settings bevarade). |
| 8 | Danska + finska månadsnamn | Verifikat-språken utökas till 5 (se/en/no + da/fi). |
| 9 | Skrivarkontroll före direktutskrift | Varning om standardskrivaren är offline/pausad innan "Skriv ut direkt". |
| 10 | Månadssamling-PDF | Samlar månadens alla skapade PDF:er i EN A4-samling med innehållsförteckning först. |

---

## Aktiv batch — #5 (2026-12-04) · 10 nya förslag

Helt nya förslag — inget återbrukat från 25-listan eller batch #1–#4:

| # | Förslag | Beskrivning |
|---|---------|-------------|
| 1 | Brutet räkenskapsår i verifikat | Välj valfri startmånad (t.ex. maj–april eller sep–aug) för bolag med brutet räkenskapsår. |
| 2 | **BYGGD (v1.19.0):** Dubbelsidig rygglapp (fram- & insida) | Valfri baksida på pärmetiketten med speglad X-position och innehållslista (eller skrivlinjer) som syns genom plastfickans insida. |
| 3 | **BYGGD (v1.19.0):** Lokal säkerhetskopiering i ett klick (ZIP) | Exportera/återställ alla lokala inställningar, profiler och logotyper som ett verifierat `.zip`-paket inför datorbyte (`Script/lokal_backup.py`). |
| 4 | Automatisk versal-/titelformatering | Val per etikett att automatiskt formatera inmatad text som `VERSALER`, `Titelstil` eller trimmad text. |
| 5 | Etikettark-läge (självhäftande pärmark) | Stöd för färdigstansade självhäftande pärmetikettark (utan egna klipplinjer) utöver vanligt A4. |
| 6 | Ångra / Gör om för etikettlistan | Snabbhistorik som återställer senast raderade eller rensade etikettrader med ett klick. |
| 7 | Valbar dekorram innanför klippkanten | Tunn ram eller avrundad innerlinje runt etiketten för tydligare pärmryggar. |
| 8 | Räkenskapsårs-intervall på etiketten | Automatisk datumrad under rubriken (t.ex. `2026-01-01 – 2026-12-31`) styrd av valt år. |
| 9 | **BYGGD (v1.21.0):** Klistra in flerradig lista direkt i rader | Kopiera flera rader från Urklipp och fördela dem automatiskt till Etikett 1..N i ett steg (inkl. tabb-separerad framsida/baksida och 1-klicks Ångra). |
| 10 | Linjerade reservetiketter på lediga rutor | Fyll ut oanvända platser på A4-arket med linjerade reservetiketter för handskrift så inget papper slösas. |

---

## Byggda förslag — 25-listan (2026-11-25 · skriven i chatten)

Från "25 förslag som konkurrenterna saknar" (arkiverad nedan) byggdes
följande i **v1.1.0**, plus en **checkruta per etikettrad** (välj vad som
ska skrivas ut):

| Nr i 25-listan | Funktion | Implementering |
|----------------|----------|----------------|
| 1 | Smart arkivindex | `Script/arkivindex.py` — A4-indexark med platskoder A1-01… + knapp i GUI:t |
| 2 | Streckkoder | `Script/streckkod.py` — Code 128-B (ISO 15417, verifierad tabell) i etikettens underkant |
| 10 | Kvartal/halvår | `verifikat.py` periodlägen: manad/kvartal (Q1–Q4)/halvar (H1–H2) + GUI-val |
| 11 | Flerspråkiga etiketter | månadsförkortningar se/en/no i verifikat + GUI-val |
| 16 | Automatisk logotypkontrast | `logotyp.estimate_luminance()` + vit baksida bakom mörka logotyper |
| 22 | Förstärkta hörnmarkeringar | `label.corner_mark_lines()` — L-formade hörnmarkeringar per etikett |
| — | Checkruta per rad | `folder.py`: kryssa per etikettrad → styr utskrift + arkivindex |

---

## Arkiverade batcher

Batcher #1–#2 + 25-listan är arkiverade (se ovan). Arkiverade förslag
återbrukas **aldrig** i nya listor.
