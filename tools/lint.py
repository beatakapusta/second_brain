"""Przegląd vaulta: błędy do naprawienia i ostrzeżenia, na które warto rzucić okiem."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import groupby
from pathlib import Path, PurePosixPath

from tools.vault import (
    Document, LinkIndex, body_links, meta_links, read_document, unquoted_link_keys, vault_files)

REQUIRED = {
    "notes": ("typ", "tags", "utworzono"),
    "sources": ("typ", "rodzaj", "dodano", "przetworzono"),
}
OLD_DROP = timedelta(days=7)
INDEX = PurePosixPath("index.md")
LOG = PurePosixPath("log.md")


@dataclass(frozen=True)
class Problem:
    is_error: bool
    category: str
    path: PurePosixPath
    detail: str


def run_lint(root: Path, now: datetime) -> list[Problem]:
    files = vault_files(root)
    links = LinkIndex(files)
    docs = [read_document(root, path) for path in files if path.suffix.lower() == ".md"]
    problems = [problem for doc in docs for problem in _check_document(doc, links)]
    problems += _check_notes(docs, links)
    problems += _check_old_drops(root, files, now)
    return problems


def _check_document(doc: Document, links: LinkIndex) -> Iterator[Problem]:
    area = _area(doc.path)
    if doc.error:
        if area == "inbox":
            yield Problem(False, "Nieczytelne wrzutki", doc.path, doc.error)
        else:
            yield Problem(True, "Niepoprawny plik", doc.path, doc.error)
        return

    missing = [key for key in REQUIRED.get(area, ()) if doc.meta.get(key) in (None, "", [])]
    if missing:
        yield Problem(True, "Brakujące właściwości", doc.path, ", ".join(missing))
    if area != "inbox":
        for key in unquoted_link_keys(doc.meta):
            yield Problem(True, "Niepoprawny plik", doc.path, f"{key}: link [[...]] musi być w cudzysłowie")

    # Wrzutek, treści źródeł i dziennika nie wolno poprawiać, więc tam to tylko ostrzeżenie.
    raw = area == "inbox" or doc.path == LOG
    yield from _broken(doc, meta_links(doc.meta), links, raw)
    yield from _broken(doc, body_links(doc.body), links, raw or area == "sources")

    if area == "sources" and doc.meta.get("przetworzono") is False:
        yield Problem(False, "Źródła czekające na /przetworz", doc.path, "przetworzono: false")


def _broken(doc: Document, targets: list[str], links: LinkIndex, raw: bool) -> Iterator[Problem]:
    category = "Zerwane linki w surowym tekście" if raw else "Zerwane linki"
    for target in dict.fromkeys(targets):
        if links.resolve(target) is None:
            yield Problem(not raw, category, doc.path, f"[[{target}]]")


def _check_notes(docs: list[Document], links: LinkIndex) -> Iterator[Problem]:
    connected: set[PurePosixPath] = set()
    indexed: set[PurePosixPath | None] = set()
    for doc in docs:
        targets = {links.resolve(target) for target in meta_links(doc.meta) + body_links(doc.body)}
        if doc.path == INDEX:
            indexed = targets
        elif _area(doc.path) in ("notes", "books"):
            others = {t for t in targets if t and t != doc.path and _area(t) in ("notes", "books")}
            if others:
                connected |= others | {doc.path}
    for doc in docs:
        if _area(doc.path) == "notes":
            if doc.path not in connected:
                yield Problem(False, "Notatki bez połączeń", doc.path, "brak linków do i od innych notatek")
            if doc.path not in indexed:
                yield Problem(False, "Notatki poza index.md", doc.path, "index.md do niej nie linkuje")


def _check_old_drops(root: Path, files: list[PurePosixPath], now: datetime) -> Iterator[Problem]:
    for path in files:
        if _area(path) == "inbox":
            age = now - datetime.fromtimestamp((root / path).stat().st_mtime)
            if age > OLD_DROP:
                yield Problem(False, "Stare wrzutki", path, f"czeka {age.days} dni")


def _area(path: PurePosixPath) -> str:
    """Główny folder pliku; pusty tekst dla plików w katalogu głównym."""
    return path.parts[0] if len(path.parts) > 1 else ""


def format_report(problems: list[Problem]) -> str:
    if not problems:
        return "Vault w porządku: 0 błędów, 0 ostrzeżeń."
    lines: list[str] = []
    for title, is_error in (("BŁĘDY", True), ("OSTRZEŻENIA", False)):
        selected = sorted((p for p in problems if p.is_error is is_error),
                          key=lambda p: (p.category, p.path))
        if not selected:
            continue
        lines += ["", f"{title} ({len(selected)})"] if lines else [f"{title} ({len(selected)})"]
        for category, group in groupby(selected, key=lambda p: p.category):
            lines.append(f"{category}:")
            lines += [f"  {p.path}: {p.detail}" for p in group]
    return "\n".join(lines)
