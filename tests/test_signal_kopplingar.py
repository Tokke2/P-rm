"""Signal-kopplings-vakter (v1.15.3) — P0-klassen "Qt skickar checked
in i metodens parametrar".

Användarrapport: "varför, när det är och alltid ska vara 2 per månad
vid verifikat" — felet "Antalet lappar per månad måste vara 1–12"
visades trots att fältet visade 2. Rotorsak: direkt .clicked.connect(
self.create_verifikat_pdf) skickade Qt:s checked=False in i parametern
per_month → int(False)=0 → valideringsfel. Knappen fungerade ALDRIG i
Qt-versionen (BÅDA-knappen, utan parametrar, fungerade)."""

from __future__ import annotations

import ast
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

QT_SOURCE = (ROOT / "folder.py").read_text(encoding="utf-8")

from Script import verifikat as VerifikatModule  # noqa: E402
from Script import settings_store  # noqa: E402


def _method_params(name: str) -> int:
    """Antal positionella parametrar (efter self) för MainWindow.metod."""
    tree = ast.parse(QT_SOURCE)
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ClassDef)
            and node.name == "MainWindow"
        ):
            for item in node.body:
                if isinstance(item, (ast.FunctionDef,)) and item.name == name:
                    args = item.args
                    params = args.args + args.posonlyargs
                    return max(0, len(params) - 1)  # self räknas bort
    raise AssertionError(f"MainWindow.{name} saknas")


class SignalKopplingsTests(unittest.TestCase):
    def test_no_direct_connect_to_param_methods(self) -> None:
        """INGEN .connect(self.M) där M har positionella parametrar —
        Qt skickar då signal-argument (checked etc.) in i dem (P0)."""
        offenders = []
        for match in re.finditer(
            r"\.(?:clicked|toggled|triggered)\.connect\(self\.(\w+)\)",
            QT_SOURCE,
        ):
            name = match.group(1)
            if _method_params(name) > 0:
                offenders.append(f"{name} ({_method_params(name)} params)")
        self.assertEqual(offenders, [], "direkta kopplingar med parametrar")

    def test_verifikat_one_uses_lambda(self) -> None:
        """'Skapa valt antal / månad' anropar UTAN Qt:s checked-arg."""
        self.assertIn(
            "lambda _checked=False: self.create_verifikat_pdf()",
            QT_SOURCE,
        )
        self.assertNotIn(
            ".clicked.connect(self.create_verifikat_pdf)", QT_SOURCE
        )

    def test_create_pdf_uses_lambda(self) -> None:
        """'SKAPA PDF' — print_after styrs av dedikerade knappar."""
        self.assertNotIn(".clicked.connect(self.create_pdf)", QT_SOURCE)
        self.assertIn(
            "lambda _checked=False: self.create_pdf()", QT_SOURCE
        )
        self.assertIn(
            "lambda: self.create_pdf(print_after=True)", QT_SOURCE
        )

    def test_bool_guard_in_create_verifikat_pdf(self) -> None:
        """Belt+suspenders: bool är ALDRIG ett antal — fältet vinner."""
        start = QT_SOURCE.index("def create_verifikat_pdf")
        block = QT_SOURCE[start:QT_SOURCE.index("\n    def ", start + 4)]
        self.assertIn("isinstance(per_month, bool)", block)


class VerifikatValideringTests(unittest.TestCase):
    def test_two_per_month_is_valid(self) -> None:
        """'alltid ska vara 2 per månad' — 2 är och förblir giltigt."""
        self.assertEqual(VerifikatModule.validate_per_month(2), 2)
        self.assertEqual(VerifikatModule.MIN_PER_MONTH, 1)
        self.assertEqual(VerifikatModule.MAX_PER_MONTH, 12)

    def test_bool_raises_documented_trap(self) -> None:
        """int(False)=0 → fel — därför vaktas bool bort i GUI:t."""
        with self.assertRaises(ValueError):
            VerifikatModule.validate_per_month(False)

    def test_default_is_two_and_persisted(self) -> None:
        """2 per månad är default + sparas (användarens standard)."""
        self.assertEqual(settings_store.DEFAULT_SETTINGS[
            "verifikat_per_month"], 2)
        self.assertIn('get("verifikat_per_month", 2)', QT_SOURCE)
        self.assertIn('"verifikat_per_month": self.per_month_spin.value()',
                      QT_SOURCE)


if __name__ == "__main__":
    unittest.main()


class StandardKnapptests(unittest.TestCase):
    """v1.16.3: verifikat-standarden = 2 lappar/månad — accent-knappen
    skapar ALLTID exakt 2 (oavsett fältet), BÅDA utan accent."""

    def test_standard_button_accent_and_always_two(self) -> None:
        self.assertIn('QPushButton("🧾 Skapa STANDARD (2 / månad)")',
                      QT_SOURCE)
        std = QT_SOURCE[QT_SOURCE.index("verifikat_std = QPushButton"):
                        QT_SOURCE.index("verifikat_one = QPushButton")]
        self.assertIn('setObjectName("accent")', std)
        self.assertIn("self.create_verifikat_pdf(2)", std)

    def test_bada_button_no_longer_accent(self) -> None:
        self.assertNotIn(
            'verifikat_both.setObjectName("accent")', QT_SOURCE
        )

    def test_default_two_unchanged(self) -> None:
        from Script import settings_store
        self.assertEqual(
            settings_store.DEFAULT_SETTINGS["verifikat_per_month"], 2
        )
