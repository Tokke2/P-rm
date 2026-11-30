"""P0-vakt (v1.14.3): startordning — metodanrop får inte läsa widgets
som skapas senare.

Regressionsfall: update_label_fields(False) stod i slutet av
_build_generator_tab men läste self.antal_spin som skapas i
_build_settings_tab (som körs EFTER) → AttributeError vid varje start
(release 1.12.0–1.14.2). AST-baserad vakt fångar buggklassen."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QT_SOURCE = (ROOT / "folder.py").read_text(encoding="utf-8")


def _main_window() -> ast.ClassDef:
    tree = ast.parse(QT_SOURCE)
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == "MainWindow":
            return node
    raise AssertionError("MainWindow saknas")


def _methods(cls: ast.ClassDef) -> dict[str, ast.FunctionDef]:
    return {
        n.name: n for n in cls.body
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def _walk_no_lambda(fn: ast.AST):
    """AST-traversal som INTE går in i lambda-kroppar (körs vid signal-
    tidpunkt, ej vid bygge — t.ex. clicked.connect(lambda: ...))."""
    stack = [fn]
    while stack:
        node = stack.pop()
        if isinstance(node, ast.Lambda):
            continue
        yield node
        stack.extend(ast.iter_child_nodes(node))


def _self_call_name(node: ast.AST) -> str | None:
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "self"
    ):
        return node.func.attr
    return None


def _self_attr_reads(fn: ast.FunctionDef) -> set[str]:
    reads: set[str] = set()
    for node in ast.walk(fn):
        if (
            isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name)
            and node.value.id == "self"
        ):
            reads.add(node.attr)
    return reads


def _self_attr_assigns(fn: ast.FunctionDef) -> list[tuple[int, str]]:
    """(rad, attribut) för alla self.X = ... / self.X: T = ... i metoden."""
    assigns: list[tuple[int, str]] = []
    for node in ast.walk(fn):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if (
                    isinstance(target, ast.Attribute)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "self"
                ):
                    assigns.append((node.lineno, target.attr))
        elif (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Attribute)
            and isinstance(node.target.value, ast.Name)
            and node.target.value.id == "self"
        ):
            assigns.append((node.lineno, node.target.attr))
    return assigns


class P0StartupOrdningTests(unittest.TestCase):
    """Vakttester: attribut-ordning vid uppstart (P0-regression 1.12.x)."""

    def setUp(self) -> None:
        self.cls = _main_window()
        self.methods = _methods(self.cls)
        self.init = self.methods["__init__"]

    def _reads_incl_callees(self, name: str) -> set[str]:
        """self.X-läsningar i metoden + metoder den anropar (en nivå).
        Lambdas hoppas över (deras kod körs vid signal, ej direkt)."""
        called = {name}
        for cname in list(called):
            for node in _walk_no_lambda(self.methods[cname]):
                callee = _self_call_name(node)
                if callee in self.methods:
                    called.add(callee)
        reads: set[str] = set()
        for cname in called:
            reads |= {
                node.attr
                for node in _walk_no_lambda(self.methods[cname])
                if (
                    isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Name)
                    and node.value.id == "self"
                )
            }
        # Method-anrop är inte widget-attribut
        return {a for a in reads if a not in self.methods}

    def test_update_label_fields_called_after_all_tabs(self) -> None:
        """P0-fixen: anropet står i __init__ EFTER alla _build_*-anrop."""
        calls = [
            (node.lineno, name)
            for node in ast.walk(self.init)
            if (name := _self_call_name(node))
        ]
        upd = [ln for ln, m in calls if m == "update_label_fields"]
        self.assertEqual(len(upd), 1, "exakt ett init-anrop förväntas")
        for build in (
            "_build_generator_tab", "_build_settings_tab",
            "_build_help_tab", "_build_logg_tab",
        ):
            bl = [ln for ln, m in calls if m == build]
            self.assertTrue(bl, f"{build} anropas ej i __init__")
            self.assertLess(
                bl[0], upd[0],
                f"{build} måste köras FÖRE update_label_fields (P0)",
            )

    def test_no_build_method_reads_later_created_widgets(self) -> None:
        """Ingen _build_*-metod får anropa en metod som läser widgets
        som bara skapas i SENARE _build_*-metoder (P0-regressionen).
        Attribut som sätts i __init__ FÖRE första bygget räknas som
        tidigt skapade (t.ex. label_rows, logo_path)."""
        calls = []
        for node in ast.walk(self.init):
            name = _self_call_name(node)
            if name and name.startswith("_build_"):
                calls.append((node.lineno, name))
        calls.sort()
        order: list[str] = []
        for _line, name in calls:
            if name not in order:
                order.append(name)
        first_build_line = calls[0][0]
        pre_build = {
            attr for line, attr in _self_attr_assigns(self.init)
            if line < first_build_line
        }
        all_assigns = pre_build | {
            attr for fn in self.methods.values()
            for _line, attr in _self_attr_assigns(fn)
        }

        for index, build in enumerate(order):
            for node in _walk_no_lambda(self.methods[build]):
                callee = _self_call_name(node)
                if callee not in self.methods or callee.startswith("_build"):
                    continue
                for attr in self._reads_incl_callees(callee):
                    if attr not in all_assigns:
                        continue  # Qt-API (t.ex. screen()) — ej vårt attribut
                    creators = [
                        i for i, b in enumerate(order)
                        if attr in {
                            a for _l, a in _self_attr_assigns(self.methods[b])
                        }
                    ]
                    ok = bool(creators) and max(creators) <= index
                    ok = ok or attr in pre_build
                    self.assertTrue(
                        ok,
                        f"P0-ordningsbugg: {build} anropar {callee} som "
                        f"läser self.{attr} — skapas i "
                        f"{[order[i] for i in creators]} (senare)",
                    )

    def test_update_label_fields_widgets_exist(self) -> None:
        """Alla widgets update_label_fields läser skapas före anropet i
        __init__ (i tidiga _build_* eller i __init__ före byggen)."""
        upd_line = min(
            node.lineno for node in ast.walk(self.init)
            if _self_call_name(node) == "update_label_fields"
        )
        early_assigns = {
            attr for line, attr in _self_attr_assigns(self.init)
            if line < upd_line
        }
        for build in ("_build_generator_tab", "_build_settings_tab"):
            early_assigns |= {
                attr for _line, attr in _self_attr_assigns(self.methods[build])
            }
        for attr in self._reads_incl_callees("update_label_fields"):
            self.assertIn(
                attr, early_assigns,
                f"self.{attr} läses av update_label_fields men skapas "
                f"ej före anropet (P0)",
            )


if __name__ == "__main__":
    unittest.main()
