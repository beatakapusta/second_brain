"""Zapis źródeł w sources/articles/. Treść jest nietykalna, nic nie zostaje nadpisane."""
from __future__ import annotations

import re
import unicodedata
from datetime import date
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

import yaml

from tools.vault import dump_document, read_document, split_frontmatter, unquoted_link_keys, vault_files

ARTICLES = PurePosixPath("sources/articles")
NOT_WORD = re.compile(r"[\W_]+")

# Właściwości, którymi zarządza vault, i te, w których pierwszeństwo ma wpis właścicielki.
MANAGED = frozenset({"typ", "rodzaj", "dodano", "przetworzono", "notatki"})
DESCRIPTIVE = frozenset({"tytul", "autor", "url", "data"})


class SourceError(Exception):
    """Źródła nie da się zapisać; komunikat jest dla człowieka."""


def slugify(title: str, limit: int = 60) -> str:
    """Nazwa pliku z tytułu: polskie litery bez ogonków, japońskie bez zmian."""
    text = unicodedata.normalize("NFC", title).lower().replace("ł", "l")
    slug = NOT_WORD.sub("-", "".join(_plain(char) for char in text)).strip("-")
    if len(slug) > limit:
        at_word = slug[:limit + 1].rpartition("-")[0]
        # Japoński nie ma spacji: cięcie „na słowie” mogłoby zostawić sam początek tytułu.
        slug = at_word if len(at_word) >= limit // 2 else slug[:limit]
    return slug or "bez-tytulu"


def _plain(char: str) -> str:
    """`ę` → `e`; znaki spoza alfabetu łacińskiego (np. `が`) zostają w całości."""
    base = unicodedata.normalize("NFKD", char)
    return base.encode("ascii", "ignore").decode() if base[0].isascii() else char


def source_text(*, rodzaj: str, tytul: str, body: str, today: date, autor: str | None = None,
                url: str | None = None, data: date | None = None, own: str = "") -> str:
    """Gotowa zawartość pliku źródła. `own` to właściwości z wrzutki, kopiowane linia w linię."""
    known = {"typ": "zrodlo", "rodzaj": rodzaj, "tytul": tytul, "autor": autor, "url": url, "data": data,
             "dodano": today, "przetworzono": False, "notatki": []}
    taken = yaml.safe_load(own) if own else {}
    meta = {key: value for key, value in known.items() if value is not None and key not in taken}
    return dump_document(meta, body, own)


def save_source(root: Path, *, tytul: str, today: date, **fields) -> Path:
    """Zapisuje źródło pod wolną nazwą; przy powtórce dokłada -2, -3..."""
    text = source_text(tytul=tytul, today=today, **fields)
    folder = root / ARTICLES
    folder.mkdir(parents=True, exist_ok=True)
    stem = f"{today.isoformat()}-{slugify(tytul)}"
    number = 1
    while True:
        path = folder / (f"{stem}.md" if number == 1 else f"{stem}-{number}.md")
        try:
            with path.open("x", encoding="utf-8", newline="\n") as file:
                file.write(text)
            return path
        except FileExistsError:
            number += 1


def find_by_url(root: Path, url: str) -> Path | None:
    """Źródło z tej samej strony, nawet gdy link ma inne `utm_*`, kotwicę albo końcowy ukośnik."""
    wanted = _page(url)
    for path in vault_files(root):
        if path.parts[0] == "sources" and path.suffix == ".md":
            if _page(read_document(root, path).meta.get("url")) == wanted:
                return root / path
    return None


def _page(url: object) -> tuple[str, ...] | None:
    try:
        parts = urlsplit(url) if isinstance(url, str) else None
    except ValueError:
        return (url,)
    if parts is None:
        return None
    query = [item for item in parts.query.split("&") if not item.startswith("utm_")]
    return parts.netloc.lower(), parts.path.rstrip("/"), "&".join(query)


def _can_be_properties(raw: str) -> bool:
    """Czy blok spomiędzy `---` da się dopisać do właściwości źródła, nic nie gubiąc ani nie zmieniając.

    Wklejony tekst też potrafi zaczynać się od `---`, a nagłówek `# ...` YAML czyta jak komentarz.
    """
    try:
        own = yaml.safe_load(raw)
        combined = yaml.safe_load(f"typ: zrodlo\n{raw}")
    except (yaml.YAMLError, ValueError):
        return False
    if not isinstance(own, dict) or combined != {"typ": "zrodlo"} | own:
        return False
    empty = {key for key in DESCRIPTIVE & own.keys() if own[key] is None}
    return not (MANAGED & own.keys() or empty or unquoted_link_keys(own))


def import_drop(root: Path, drop: Path, *, rodzaj: str, tytul: str, today: date, autor: str | None = None,
                url: str | None = None, data: date | None = None) -> Path:
    """Przenosi wrzutkę z inbox/ do źródeł. Najpierw zapis, potem usunięcie - nic nie ginie."""
    root, drop = root.resolve(), drop.resolve()
    if not drop.is_relative_to(root / "inbox") or drop.suffix.lower() != ".md":
        raise SourceError(f"To nie jest plik .md z inbox/: {drop}")
    if not drop.is_file():
        raise SourceError(f"Nie ma takiej wrzutki: {drop}")
    try:
        text = drop.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise SourceError(f"Plik nie jest zapisany w UTF-8: {drop.name}. "
                          "Otwórz go w VS Code, wybierz „Reopen with Encoding”, potem „Save with Encoding” → UTF-8. "
                          "Nie zapisuj go z Obsidiana, bo polskie litery mogą przepaść.") from None
    own, body = split_frontmatter(text)
    if own is not None and not _can_be_properties(own):
        own, body = None, text
    if not body.strip():
        raise SourceError(f"Wrzutka jest pusta: {drop.name}")
    path = save_source(root, rodzaj=rodzaj, tytul=tytul, body=body, today=today, autor=autor, url=url,
                       data=data, own=own or "")
    drop.unlink()
    return path
