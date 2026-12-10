"""Lint: co jest błędem, co ostrzeżeniem, a co jest w porządku."""
import os
from datetime import datetime, timedelta

import pytest
from conftest import write

from tools.__main__ import main
from tools.lint import format_report, run_lint

NOW = datetime(2026, 12, 9, 12, 0)
NOTE = "---\ntyp: notatka\ntags: [programowanie/python]\nutworzono: 2026-12-09\n---\n"
SOURCE = "---\ntyp: zrodlo\nrodzaj: wklejka\ndodano: 2026-12-09\nprzetworzono: {}\nnotatki: {}\n---\n"


def found(root):
    return {(p.category, str(p.path)) for p in run_lint(root, NOW)}


@pytest.fixture
def healthy(vault):
    write(vault, "notes/A.md", NOTE + "Sedno. [[B]]")
    write(vault, "notes/B.md", NOTE + "Sedno.")
    write(vault, "sources/articles/s.md", SOURCE.format("true", '["[[A]]"]') + "tekst")
    write(vault, "index.md", "- [[A]] — a\n- [[B]] — b\n")
    return vault


def test_healthy_vault_is_clean(healthy):
    assert run_lint(healthy, NOW) == []
    assert format_report([]) == "Vault w porządku: 0 błędów, 0 ostrzeżeń."


@pytest.mark.parametrize("path, text, category", [
    ("notes/A.md", NOTE + "[[B]] [[Nie ma]]", "Zerwane linki"),
    ("index.md", "[[A]] [[B]] [[Nie ma]]", "Zerwane linki"),
    ("sources/articles/s.md", SOURCE.format("true", '["[[Nie ma]]"]'), "Zerwane linki"),
    ("notes/A.md", "[[B]] bez frontmattera", "Brakujące właściwości"),
    ("notes/A.md", NOTE.replace("[programowanie/python]", "[]") + "[[B]]", "Brakujące właściwości"),
    ("sources/articles/s.md", "sam tekst", "Brakujące właściwości"),
    ("notes/A.md", "---\ntags: [a\n---\n[[B]]", "Niepoprawny plik"),
    ("sources/articles/s.md", SOURCE.format("true", "[[A]]"), "Niepoprawny plik"),
])
def test_errors(healthy, path, text, category):
    write(healthy, path, text)
    assert (category, path) in {(p.category, str(p.path)) for p in run_lint(healthy, NOW) if p.is_error}


@pytest.mark.parametrize("path, text, category", [
    ("sources/articles/s.md", SOURCE.format("true", "[]") + "if [[ -f x ]]; then",
     "Zerwane linki w surowym tekście"),
    ("inbox/x.md", "[[ -f x ]]", "Zerwane linki w surowym tekście"),
    ("log.md", "[[Scalona notatka]]", "Zerwane linki w surowym tekście"),
    ("notes/C.md", NOTE + "Sama. [[s]]", "Notatki bez połączeń"),
    ("notes/C.md", NOTE + "[[A]]", "Notatki poza index.md"),
    ("sources/articles/s.md", SOURCE.format("false", "[]"), "Źródła czekające na /przetworz"),
])
def test_warnings_do_not_count_as_errors(healthy, path, text, category):
    write(healthy, path, text)
    problems = run_lint(healthy, NOW)
    assert (category, path) in found(healthy)
    assert not any(p.is_error for p in problems)


def test_non_utf8_drop_is_a_warning(healthy):
    (healthy / "inbox/x.md").write_bytes("zażółć".encode("cp1250"))
    assert ("Nieczytelne wrzutki", "inbox/x.md") in found(healthy)


@pytest.mark.parametrize("days, reported", [(6, False), (8, True)])
def test_old_drops(healthy, days, reported):
    drop = write(healthy, "inbox/plik.pdf", "x")
    stamp = (NOW - timedelta(days=days)).timestamp()
    os.utime(drop, (stamp, stamp))
    assert (("Stare wrzutki", "inbox/plik.pdf") in found(healthy)) is reported


def test_exit_codes(healthy, capsys):
    write(healthy, "notes/C.md", NOTE + "Sama.")
    assert main(["lint"], root=healthy) == 0
    write(healthy, "notes/C.md", NOTE + "[[Nie ma]]")
    assert main(["lint"], root=healthy) == 1
    out = capsys.readouterr().out
    assert "BŁĘDY (1)" in out and "notes/C.md: [[Nie ma]]" in out
