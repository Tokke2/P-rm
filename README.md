# Pärmetikett Generator

Gratis och reklamfri Qt6-app (PySide6) för utskriftsklara PDF-etiketter:
ryggetiketter (`41×64 mm` / `57×64 mm`), A4-index, verifikatetiketter och arkivindex.

## Funktioner

* **Etiketter, snabbverktyg & verifikat:** ryggetiketter (enkel- eller **dubbelsidiga** med innehållslista på baksidan), flerradig inklistring direkt från urklipp/Excel med 1-klicks Ångra, A4-index, verifikat (`se`/`en`/`no`) och arkivindex med valfri Code 128-streckkod.
* **Luftig layout & 3 teman:** valbart *Ljust*, *Mjukt kontorstema* och *Mörkt tema* live utan omstart, hopfällbara avancerade vektorverktyg samt skarpa HiDPI-ikoner i hela appen.
* **Skarp vektorlogotyp v3:** SVG och PDF ritas som äkta redigerbara vektorbanor för tryck (inkl. exporterbart SVG + CMYK-PDF-paket).
* **Självläkning, autoinstallation av tillägg & lokal ZIP-backup:** använder alltid **systemets Python**, autoinstallerar/reparerar saknade tillägg (`PySide6`, `msvc-runtime`, `reportlab`, `Pillow`, `PyMuPDF`) vid start, verifierar filer mot `RELEASE_MANIFEST.json` och skyddar 100 % av lokal data vid uppdatering.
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
