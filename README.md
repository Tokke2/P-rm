# Pärmetikett Generator

Gratis och reklamfri Qt6-app (PySide6) för utskriftsklara PDF-etiketter:
ryggetiketter (`41×64 mm` / `57×64 mm`), A4-index, verifikatetiketter och arkivindex.

## Funktioner

* **Etiketter & verifikat:** ryggetiketter, A4-index, verifikat för hela året (månad/kvartal/halvår, `se`/`en`/`no`) samt arkivindex med platskoder och valfri Code 128-streckkod.
* **Skarp vektorlogotyp v3 & vektorikoner:** SVG och PDF ritas som äkta redigerbara vektorbanor för tryck (inkl. exporterbart SVG + CMYK-PDF-paket samt skarpa HiDPI-ikoner i hela appen).
* **Självläkning & säker uppdatering:** automatisk kontroll och reparation av programfiler mot `RELEASE_MANIFEST.json` / GitHub Latest, atomiska skrivningar och kraschskydd.
* **Skyddad lokal data:** lokalt sparade inställningar, logotyper, profiler, loggar och exporter skrivs **aldrig** över eller raderas vid uppdatering.
* **Tyst drift:** startar utan terminalfönster (`pythonw.exe`) med systemfältsikon (tray) och automatisk midnattskontroll.

## Snabbstart (Windows)

```powershell
python -m pip install -r requirements.txt
```

* **Starta appen:** dubbelklicka på `Starta_Parmetikett.vbs` (eller kör `pythonw folder.py`).
* **Uppdatera / reparera utan GUI:** dubbelklicka på `Uppdaterare.vbs` (eller kör `python Script/updater.py --heal`).
* **Kör tester:** `python -m unittest discover -s tests`

## Stöd Pärmetikett Generator

Appen är helt fri att använda utan konton eller inlåsning — donationer är frivilliga och finns även i appens meny **💖 Donera / Stöd** (samt i [SUPPORT.md](SUPPORT.md)):

| Tjänst | Länk |
| --- | --- |
| PayPal | [Donera via PayPal](https://paypal.me/Rickard3dPrint) |
| Ko-fi | [Bjud på en kaffe via Ko-fi](https://ko-fi.com/tokke2) |

© Copyright Tokke2 — All rights reserved.
