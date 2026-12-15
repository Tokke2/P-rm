# Fil: Script/loggar.py — Loggsystem (AGENTS.md §8)
#
# Komplett loggsystem med TVÅ loggar:
#   * applog  — alla normala händelser (INFO/VARNING)
#   * fellog  — ALLA AKTIVA fel; när ett fel åtgärdats tas det bort
#
# Regler som implementeras:
#   * Felloggen innehåller alla aktiva fel (unika per kod)
#   * Åtgärdat fel → bort från felloggen (resolve_error / clear_errors)
#   * Gårdagens loggposter arkiveras (arkiv/<logg>_<datum>.jsonl)
#   * Arkiverade loggar raderas efter 7 dagar
#
# Ingen GUI-kod och inga externa beroenden — kan användas av folder.py,
# alla Script-moduler och automatiska tester. Skriver ENDAST filer (§9:
# inget terminalfönster krävs).

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent / "Loggar"
APP_LOG_NAME = "app_log.jsonl"
FEL_LOG_NAME = "fel_log.jsonl"
ARKIV_DIR_NAME = "arkiv"
RENSA_EFTER_DAGAR = 7          # arkiverade loggar raderas efter 7 dagar
DAG_DIR_NAME = "dagar"         # avancerat: en fil per dag (YYYY-MM-DD.jsonl)
DAG_RETENTION_DAGAR = 90       # dagliga loggfiler sparas i 90 dagar
MAX_APP_LOG_ENTRIES = 1000     # tak för live-apploggen (§11 minne/hastighet)


def _now_stamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _date_of(ts: str) -> str:
    """'2026-11-25 09:00:00' → '2026-11-25'."""
    return (ts or "")[:10]


class LogManager:
    """Hanterar applog, fellog och arkivmappen."""

    def __init__(self, base: Path = BASE_DIR):
        self.base = Path(base)
        self.app_path = self.base / APP_LOG_NAME
        self.fel_path = self.base / FEL_LOG_NAME
        self.arkiv_dir = self.base / ARKIV_DIR_NAME
        self.dag_dir = self.base / DAG_DIR_NAME
        self._lock = threading.RLock()
        self.base.mkdir(parents=True, exist_ok=True)
        self.arkiv_dir.mkdir(parents=True, exist_ok=True)
        self.dag_dir.mkdir(parents=True, exist_ok=True)

    # ── Lågnivå: läs/skriv JSONL (atomiskt + trådsäkert) ─
    @staticmethod
    def _read(path: Path) -> List[Dict[str, Any]]:
        entries: List[Dict[str, Any]] = []
        try:
            if path.is_file():
                with path.open("r", encoding="utf-8", errors="replace") as handle:
                    for line in handle:
                        line = line.replace("\x00", "").strip()
                        if not line:
                            continue
                        try:
                            entry = json.loads(line)
                        except ValueError:
                            continue  # hoppa över trasiga rader
                        if isinstance(entry, dict):
                            entries.append(entry)
        except OSError as exc:
            print(f"[Loggar] Kunde inte läsa {path.name}: {exc}")
        return entries

    @staticmethod
    def _write(path: Path, entries: List[Dict[str, Any]]) -> None:
        """Skriver JSONL atomiskt via .tmp → os.replace så att strömavbrott
        eller låsning aldrig lämnar en trunkerad/tom loggfil."""
        tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = "".join(
                json.dumps(entry, ensure_ascii=False) + "\n"
                for entry in entries
            )
            tmp.write_text(payload, encoding="utf-8")
            try:
                os.replace(tmp, path)
            except PermissionError:
                # Windows antivirus/indexerare kan tillfälligt låsa målet
                with path.open("w", encoding="utf-8") as handle:
                    handle.write(payload)
                tmp.unlink(missing_ok=True)
        except OSError as exc:
            tmp.unlink(missing_ok=True)
            print(f"[Loggar] Kunde inte skriva {path.name}: {exc}")

    @staticmethod
    def _append(path: Path, entry: Dict[str, Any]) -> None:
        """Lägger EN post sist i en JSONL-fil (daglig logg)."""
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except OSError as exc:
            print(f"[Loggar] Kunde inte lägga till i {path.name}: {exc}")

    # ── Applog ───────────────────────────────────────────
    def log_app(
        self, meddelande: str, nivå: str = "INFO", kategori: str = ""
    ) -> None:
        """Lägger till en händelse i apploggen + dagens dagliga loggfil."""
        entry = {
            "ts": _now_stamp(), "nivå": nivå,
            "meddelande": str(meddelande), "kategori": kategori,
        }
        with self._lock:
            entries = self._read(self.app_path)
            entries.append(entry)
            if len(entries) > MAX_APP_LOG_ENTRIES:
                entries = entries[-MAX_APP_LOG_ENTRIES:]
            self._write(self.app_path, entries)
            self._append(self.day_file_path(), entry)

    def recent_app(self, limit: int = 100) -> List[Dict[str, Any]]:
        """De senaste apploggraderna (äldst först)."""
        with self._lock:
            return self._read(self.app_path)[-max(1, limit):]

    # ── Avancerad daglig logg (v1.11.0) ──────────────────
    def day_file_path(self, day: Optional[str] = None) -> Path:
        """Sökvägen till dagens (eller angivna dagens) loggfil."""
        if day is None:
            day = _now_stamp()[:10]
        return self.dag_dir / f"{day}.jsonl"

    def list_days(self) -> List[str]:
        """Alla dagar med loggfil, senaste först (YYYY-MM-DD)."""
        days = [p.stem for p in self.dag_dir.glob("*.jsonl")
                if len(p.stem) == 10]
        return sorted(days, reverse=True)

    # ── Fellog (aktiva fel) ──────────────────────────────
    def log_error(self, kod: str, meddelande: str, nivå: str = "FEL") -> None:
        """Registrerar/uppdaterar ett AKTIVT fel (unikt per kod).

        Loggas samma kod igen uppdateras tid, meddelande och räknaren —
        felloggen innehåller alltid exakt en rad per aktiv felkod.
        Även dagloggen får en post (kategori = felkoden).
        """
        with self._lock:
            self._append(self.day_file_path(), {
                "ts": _now_stamp(), "nivå": nivå,
                "meddelande": f"[{kod}] {meddelande}", "kategori": kod,
            })
            entries = self._read(self.fel_path)
            for entry in entries:
                if entry.get("kod") == kod:
                    entry.update({
                        "ts": _now_stamp(),
                        "meddelande": str(meddelande),
                        "nivå": nivå,
                        "antal": int(entry.get("antal", 1)) + 1,
                    })
                    break
            else:
                entries.append({
                    "kod": kod,
                    "ts": _now_stamp(),
                    "meddelande": str(meddelande),
                    "nivå": nivå,
                    "antal": 1,
                })
            self._write(self.fel_path, entries)

    def resolve_error(self, kod: str) -> bool:
        """Tar bort ett aktivt fel när det åtgärdats. True om det fanns."""
        with self._lock:
            entries = self._read(self.fel_path)
            remaining = [entry for entry in entries if entry.get("kod") != kod]
            if len(remaining) == len(entries):
                return False
            self._write(self.fel_path, remaining)
            return True

    def clear_errors(self, koder: Optional[List[str]] = None) -> int:
        """Rensar fel manuellt — None/[] = alla, annars bara angivna koder.

        Returnerar antalet borttagna fel.
        """
        with self._lock:
            entries = self._read(self.fel_path)
            if not koder:
                removed, remaining = len(entries), []
            else:
                wanted = set(koder)
                removed = sum(
                    1 for entry in entries if entry.get("kod") in wanted
                )
                remaining = [
                    entry for entry in entries
                    if entry.get("kod") not in wanted
                ]
            if removed:
                self._write(self.fel_path, remaining)
            return removed

    def active_errors(self) -> List[Dict[str, Any]]:
        """Alla aktiva fel (felloggens innehåll)."""
        with self._lock:
            return self._read(self.fel_path)

    # ── Arkiv & rensning ─────────────────────────────────
    def archive_yesterday(self) -> Dict[str, int]:
        """Arkiverar gårdagens loggposter.

        * Applog: gamla rader FLYTTAS till arkiv/app_log_<igår>.jsonl.
        * Fellog: gårdagens fel SNAPSHOT:as till arkiv/fel_log_<igår>.jsonl
          (aktiva fel stannar kvar i felloggen tills de åtgärdats).
        """
        with self._lock:
            today = datetime.now().strftime("%Y-%m-%d")
            yesterday = (datetime.now() - timedelta(days=1)).strftime(
                "%Y-%m-%d"
            )
            moved = {"app": 0, "fel": 0}

            # Applog: flytta allt som INTE är från idag.
            app_entries = self._read(self.app_path)
            keep = [entry for entry in app_entries
                    if _date_of(entry.get("ts", today)) >= today]
            old = [entry for entry in app_entries
                   if _date_of(entry.get("ts", today)) < today]
            if old:
                self._merge_archive(
                    self.arkiv_dir / f"app_log_{yesterday}.jsonl", old
                )
                self._write(self.app_path, keep)
                moved["app"] = len(old)

            # Fellog: snapshot av gårdagens fel (aktiva stannar).
            fel_entries = self._read(self.fel_path)
            yesterday_errors = [
                entry for entry in fel_entries
                if _date_of(entry.get("ts", today)) == yesterday
            ]
            if yesterday_errors:
                self._merge_archive(
                    self.arkiv_dir / f"fel_log_{yesterday}.jsonl",
                    yesterday_errors,
                )
                moved["fel"] = len(yesterday_errors)
            return moved

    def _merge_archive(self, path: Path, new_entries: List[Dict[str, Any]]) -> None:
        """Lägger till poster i arkivfilen utan dubletter (ts+meddelande)."""
        existing = self._read(path)
        seen = {
            (entry.get("ts"), entry.get("meddelande")) for entry in existing
        }
        for entry in new_entries:
            key = (entry.get("ts"), entry.get("meddelande"))
            if key not in seen:
                existing.append(entry)
                seen.add(key)
        self._write(path, existing)

    def load_day(
        self, day: str,
        nivå: Optional[str] = None,
        query: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Alla poster för en dag — valfritt filtrerat på nivå och text."""
        entries = self._read(self.day_file_path(day))
        if nivå and nivå != "Alla":
            entries = [e for e in entries if e.get("nivå") == nivå]
        if query:
            needle = query.lower()
            entries = [
                e for e in entries
                if needle in str(e.get("meddelande", "")).lower()
                or needle in str(e.get("kategori", "")).lower()
            ]
        return entries

    _SUMMARY_KEYWORDS = (
        ("start", "App startad"),
        ("pdf", "PDF skapad"),
        ("utskrift", "Utskrift skickad"),
    )

    def day_summary(self, day: str) -> Dict[str, Any]:
        """Dagssammanfattning: räknare per nivå + händelsetyper."""
        entries = self._read(self.day_file_path(day))
        summary: Dict[str, Any] = {
            "dag": day, "poster": len(entries),
            "info": 0, "varning": 0, "fel": 0,
            "start": 0, "pdf": 0, "utskrift": 0, "uppdatering": 0,
            "kategorier": {},
        }
        for entry in entries:
            level = str(entry.get("nivå", "INFO"))
            if level == "INFO":
                summary["info"] += 1
            elif level == "VARNING":
                summary["varning"] += 1
            elif level == "FEL":
                summary["fel"] += 1
            message = str(entry.get("meddelande", ""))
            for key, needle in self._SUMMARY_KEYWORDS:
                if needle in message:
                    summary[key] += 1
            if (message.startswith("Uppdatering")
                    or "AUTO-UPD" in message
                    or "Ny release" in message):
                summary["uppdatering"] += 1
            kategori = str(entry.get("kategori", "")) or "övrigt"
            summary["kategorier"][kategori] = (
                summary["kategorier"].get(kategori, 0) + 1
            )
        return summary

    def export_day_text(self, day: str) -> str:
        """Människoläsbar textversion av en dags logg (för export)."""
        entries = self._read(self.day_file_path(day))
        lines = [
            f"Pärmetikett Generator — daglogg {day}",
            f"Poster: {len(entries)}",
            "=" * 60,
        ]
        for entry in entries:
            ts = str(entry.get("ts", ""))
            level = str(entry.get("nivå", "INFO"))
            kategori = str(entry.get("kategori", ""))
            message = str(entry.get("meddelande", ""))
            prefix = f" [{kategori}]" if kategori else ""
            lines.append(f"{ts}  [{level}]{prefix}  {message}")
        return "\n".join(lines) + "\n"

    def format_all_logs_text(
        self,
        *,
        selected_day: Optional[str] = None,
        app_version: str = "",
        filter_level: Optional[str] = None,
        search_query: Optional[str] = None,
        redact_paths: bool = True,
    ) -> str:
        """Samlar ALL text ur loggarna i ett kopieringsklart felsökningsblock.

        Innehåller:
          1. Huvud med tidsstämpel, appversion, Python/OS och översikt
          2. Aktiva fel ur felloggen (fel_log.jsonl)
          3. Ev. aktivt filtrerad vy (om nivå-/sökfilter är valt i GUI:t)
          4. Vald daglogg (och dagens daglogg om en annan dag är vald)
          5. Live-applogg (app_log.jsonl)
          6. Arkiverade loggar (Loggar/arkiv/*.jsonl, 7-dagarsfönster)

        När *redact_paths* är True (standard) saneras användarsökvägar
        (C:\\Users\\…, /home/…) automatiskt så texten tryggt kan klistras in
        vid support och felsökning.
        """
        import platform
        import sys as _sys

        with self._lock:
            now_str = _now_stamp()
            today = now_str[:10]
            day = (selected_day or today).strip() or today

            fel_entries = self._read(self.fel_path)
            app_entries = self._read(self.app_path)
            day_entries = self._read(self.day_file_path(day))
            today_entries = (
                self._read(self.day_file_path(today)) if day != today else []
            )
            archive_files = sorted(
                self.arkiv_dir.glob("*.jsonl"), reverse=True
            )
            all_days = self.list_days()

        ver_label = f"v{app_version.lstrip('v')}" if app_version else "okänd"
        lines: List[str] = [
            "=== PÄRMETIKETT GENERATOR — SAMLADE LOGGAR FÖR FELSÖKNING ===",
            f"Kopierad: {now_str}",
            f"Version: {ver_label}  |  Python: {_sys.version.split()[0]} "
            f"({platform.system()} {platform.release()})",
            f"Översikt: {len(fel_entries)} aktiva fel · "
            f"{len(day_entries)} rader i daglogg ({day}) · "
            f"{len(app_entries)} rader i live-applogg · "
            f"{len(all_days)} sparade dagloggar · "
            f"{len(archive_files)} arkivfiler",
            "=" * 64,
            "",
            f"=== 1. AKTIVA FEL (felloggen) — {len(fel_entries)} st ===",
        ]
        if fel_entries:
            for item in fel_entries:
                ts = str(item.get("ts", ""))
                kod = str(item.get("kod", "?"))
                niv = str(item.get("nivå", "FEL"))
                antal = int(item.get("antal", 1))
                msg = str(item.get("meddelande", ""))
                lines.append(f"{ts}  [{niv}] [{kod}] (×{antal})  {msg}")
        else:
            lines.append("Inga aktiva fel.")

        has_filter = bool(
            (filter_level and filter_level != "Alla")
            or (search_query and search_query.strip())
        )
        if has_filter:
            filtered = self.load_day(
                day,
                nivå=filter_level,
                query=(search_query or "").strip() or None,
            )
            lines.extend([
                "",
                f"=== AKTUELLT FILTER (dag={day}, nivå={filter_level or 'Alla'}, "
                f"sök={search_query or ''!r}) — {len(filtered)} rader ===",
            ])
            if filtered:
                for entry in filtered:
                    ts = str(entry.get("ts", ""))
                    lvl = str(entry.get("nivå", "INFO"))
                    kat = str(entry.get("kategori", ""))
                    pref = f" [{kat}]" if kat else ""
                    lines.append(
                        f"{ts}  [{lvl}]{pref}  {entry.get('meddelande', '')}"
                    )
            else:
                lines.append("Inga rader matchar filtret.")

        def _append_entries_section(
            heading: str, entries_list: List[Dict[str, Any]]
        ) -> None:
            lines.extend(["", f"=== {heading} — {len(entries_list)} rader ==="])
            if not entries_list:
                lines.append("(tom)")
                return
            for entry in entries_list:
                ts = str(entry.get("ts", ""))
                lvl = str(entry.get("nivå", "INFO"))
                kat = str(entry.get("kategori", ""))
                kod = str(entry.get("kod", ""))
                tag = kat or kod
                pref = f" [{tag}]" if tag else ""
                lines.append(
                    f"{ts}  [{lvl}]{pref}  {entry.get('meddelande', '')}"
                )

        _append_entries_section(f"2. DAGLOGG ({day})", day_entries)
        if day != today:
            _append_entries_section(
                f"2b. DAGENS DAGLOGG ({today})", today_entries
            )
        _append_entries_section("3. LIVE-APPLOGG (app_log.jsonl)", app_entries)

        lines.extend([
            "",
            f"=== 4. ARKIVERADE LOGGAR (senaste {RENSA_EFTER_DAGAR} dgr) "
            f"— {len(archive_files)} fil(er) ===",
        ])
        if archive_files:
            for apath in archive_files[:14]:
                a_entries = self._read(apath)
                lines.append(f"-- {apath.name} ({len(a_entries)} rader) --")
                for entry in a_entries[-200:]:
                    ts = str(entry.get("ts", ""))
                    lvl = str(entry.get("nivå", "INFO"))
                    tag = str(entry.get("kategori") or entry.get("kod") or "")
                    pref = f" [{tag}]" if tag else ""
                    lines.append(
                        f"  {ts}  [{lvl}]{pref}  {entry.get('meddelande', '')}"
                    )
        else:
            lines.append("(inga arkivfiler)")

        full_text = "\n".join(lines) + "\n"
        if redact_paths:
            try:
                from Script import sjalvlakning as _sjalv
                return _sjalv.redact_sensitive_text(full_text)
            except Exception:
                return full_text
        return full_text

    def cleanup_days(self, days: int = DAG_RETENTION_DAGAR) -> List[str]:
        """Raderar dagliga loggfiler äldre än *days* dagar (default 90)."""
        if days < 1:
            raise ValueError("days måste vara >= 1.")
        cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        deleted: List[str] = []
        for path in self.dag_dir.glob("*.jsonl"):
            if len(path.stem) == 10 and path.stem < cutoff:
                try:
                    path.unlink()
                    deleted.append(path.name)
                except OSError as exc:
                    print(f"[Loggar] Kunde inte radera {path.name}: {exc}")
        return deleted

    def print_history(
        self, days: int = 3, limit: int = 10,
    ) -> List[Dict[str, str]]:
        """Senaste utskrifterna ur dagloggarna (batch #3 #5).

        Returnerar [{ts, fil}] — senaste först — lästa från poster med
        kategori "UTSKRIFT" de senaste *days* dagarna, max *limit* st.
        """
        result: List[Dict[str, str]] = []
        day = datetime.now()
        for offset in range(days):
            stamp = (day - timedelta(days=offset)).strftime("%Y-%m-%d")
            entries = self._read(self.day_file_path(stamp))
            # Senaste först: dagar nyast→äldst, inom dagen baklänges.
            for entry in reversed(entries):
                if entry.get("kategori") != "UTSKRIFT":
                    continue
                message = str(entry.get("meddelande", ""))
                if ":" not in message:
                    continue
                fil = message.rsplit(":", 1)[-1].strip()
                if not fil:
                    continue
                result.append({"ts": str(entry.get("ts", "")), "fil": fil})
        return result[:max(1, limit)]

    def cleanup_archive(self, days: int = RENSA_EFTER_DAGAR) -> List[str]:
        """Raderar arkiverade loggar äldre än *days* dagar (standard 7)."""
        if days < 1:
            raise ValueError("days måste vara >= 1.")
        cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        deleted: List[str] = []
        for path in self.arkiv_dir.glob("*.jsonl"):
            date_part = path.stem.rsplit("_", 1)[-1]  # …_2026-11-18
            if len(date_part) == 10 and date_part < cutoff:
                try:
                    path.unlink()
                    deleted.append(path.name)
                except OSError as exc:
                    print(f"[Loggar] Kunde inte radera {path.name}: {exc}")
        return deleted

    def heal_logs(self) -> Dict[str, int]:
        """Självläker skadade JSONL-loggfiler och överblivna .tmp-filer.

        * Rensar trasiga/trunkerade rader och NUL-tecken ur app_log,
          fel_log och dagloggar utan att röra giltiga poster.
        * Trimmar app_log om den vuxit över MAX_APP_LOG_ENTRIES.
        * Rensar överblivna *.tmp i Loggar/.
        """
        reparerade = 0
        rensade_rader = 0
        tmp_rensade = 0
        with self._lock:
            self.base.mkdir(parents=True, exist_ok=True)
            self.arkiv_dir.mkdir(parents=True, exist_ok=True)
            self.dag_dir.mkdir(parents=True, exist_ok=True)

            targets = [self.app_path, self.fel_path]
            targets.extend(sorted(self.dag_dir.glob("*.jsonl")))
            for path in targets:
                if not path.is_file():
                    continue
                try:
                    raw_lines = path.read_text(
                        encoding="utf-8", errors="replace"
                    ).splitlines()
                except OSError:
                    continue
                valid: List[Dict[str, Any]] = []
                bad_in_file = 0
                for raw in raw_lines:
                    cleaned = raw.replace("\x00", "").strip()
                    if not cleaned:
                        continue
                    try:
                        parsed = json.loads(cleaned)
                    except ValueError:
                        bad_in_file += 1
                        continue
                    if isinstance(parsed, dict):
                        if "\x00" in raw:
                            bad_in_file += 1
                        valid.append(parsed)
                    else:
                        bad_in_file += 1
                trimmed = False
                if path == self.app_path and len(valid) > MAX_APP_LOG_ENTRIES:
                    valid = valid[-MAX_APP_LOG_ENTRIES:]
                    trimmed = True
                if bad_in_file > 0 or trimmed:
                    self._write(path, valid)
                    reparerade += 1
                    rensade_rader += bad_in_file

            for tmp_file in self.base.rglob("*.tmp"):
                if tmp_file.is_file():
                    try:
                        tmp_file.unlink()
                        tmp_rensade += 1
                    except OSError:
                        pass

        return {
            "reparerade_filer": reparerade,
            "rensade_rader": rensade_rader,
            "tmp_rensade": tmp_rensade,
        }

    def daily_housekeeping(
        self, day_retention: int = DAG_RETENTION_DAGAR,
    ) -> Dict[str, Any]:
        """Körs vid appstart: självläk trasiga rader + arkivera gårdagens
        loggar + rensa arkiv + dagliga loggfiler enligt retention."""
        with self._lock:
            healed = self.heal_logs()
            moved = self.archive_yesterday()
            deleted = self.cleanup_archive()
            deleted_days = self.cleanup_days(day_retention)
            return {
                "lakta": healed,
                "arkiverade": moved,
                "raderade": deleted,
                "raderade_dagar": deleted_days,
            }


# Delad standardinstans för hela appen.
logg = LogManager()


__all__ = [
    "BASE_DIR",
    "APP_LOG_NAME",
    "FEL_LOG_NAME",
    "ARKIV_DIR_NAME",
    "RENSA_EFTER_DAGAR",
    "DAG_DIR_NAME",
    "DAG_RETENTION_DAGAR",
    "MAX_APP_LOG_ENTRIES",
    "LogManager",
    "logg",
]
