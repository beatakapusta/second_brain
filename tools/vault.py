"""Czytanie vaulta: lista plików, frontmatter i linki [[...]]."""
from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import yaml

# Katalogi, które nie są treścią. Te z kropką na początku (.obsidian, .venv...) pomijamy zawsze.
TOOLING_DIRS = frozenset({"tools", "docs", "templates"})

FRONTMATTER = re.compile(r"\A---[ \t]*\n(.*?)^---[ \t]*(?:\n|\Z)", re.DOTALL | re.MULTILINE)
# Blok może zacząć się w punkcie listy („2. ```bash”), a ```kod``` w jednej linii to nie blok.
FENCE_OPEN = re.compile(r"^[ \t>]*(?:(?:[-*+]|\d+[.)])[ \t>]+)*(`{3,}(?!.*`)|~{3,})")
FENCE_CLOSE = re.compile(r"^[ \t>]*(`{3,}|~{3,})[ \t]*$")
INLINE_CODE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)")
WIKILINK = re.compile(r"\[\[([^\[\]\n]+)\]\]")


@dataclass(frozen=True)
class Document:
    """Plik Markdown z vaulta; `error` mówi, czemu nie dało się go odczytać."""
    path: PurePosixPath
    meta: dict
    body: str
    error: str | None = None


def vault_files(root: Path) -> list[PurePosixPath]:
    """Pliki z treścią, jako ścieżki względem vaulta."""
    files = []
    for folder, dirs, names in root.walk():
        dirs[:] = [d for d in dirs if not d.startswith(".")
                   and not (folder == root and d in TOOLING_DIRS)]
        files += [PurePosixPath((folder / name).relative_to(root).as_posix())
                  for name in names if not name.startswith(".")]
    return sorted(files)


def split_frontmatter(text: str) -> tuple[str | None, str]:
    """Surowy YAML i treść; bez frontmattera - (None, cały tekst)."""
    match = FRONTMATTER.match(text)
    return (match.group(1), text[match.end():]) if match else (None, text)


def dump_document(meta: dict, body: str, raw_extra: str = "") -> str:
    """Plik z właściwościami i treścią. `raw_extra` to gotowe linie YAML, dopisywane dosłownie."""
    raw = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=float("inf"))
    return f"---\n{raw}{raw_extra}---\n{body}"


def read_document(root: Path, path: PurePosixPath) -> Document:
    try:
        text = (root / path).read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return Document(path, {}, "", "plik nie jest zapisany w UTF-8")
    raw, body = split_frontmatter(text)
    if raw is None:
        return Document(path, {}, body)
    try:
        meta = yaml.safe_load(raw)
    except (yaml.YAMLError, ValueError) as exc:     # ValueError: data, której nie ma w kalendarzu
        detail = " ".join(str(exc).split())
        return Document(path, {}, body, f"niepoprawny YAML: {detail}")
    if meta is None:
        meta = {}
    if not isinstance(meta, dict):
        return Document(path, {}, body, "niepoprawny YAML: to nie są właściwości „nazwa: wartość”")
    return Document(path, meta, body)


def _without_code(body: str) -> str:
    """Treść bez bloków kodu i kodu w linii - tam [[...]] nie jest linkiem."""
    kept, fence = [], ""
    for line in body.split("\n"):
        if fence:
            closing = FENCE_CLOSE.match(line)
            if closing and closing[1].startswith(fence):
                fence = ""
        elif opening := FENCE_OPEN.match(line):
            fence = opening[1]
        else:
            kept.append(INLINE_CODE.sub("", line))
    return "\n".join(kept)


def _targets(text: str) -> list[str]:
    """Cele linków bez aliasu i nagłówka. W tabelach kreska aliasu jest poprzedzona `\\`."""
    found = (m.split("|")[0].rstrip("\\").split("#")[0].strip() for m in WIKILINK.findall(text))
    return [target for target in found if target]


def body_links(body: str) -> list[str]:
    return _targets(_without_code(body))


def meta_links(meta: dict) -> list[str]:
    def strings(value):
        if isinstance(value, str):
            yield value
        elif isinstance(value, dict):
            for item in value.values():
                yield from strings(item)
        elif isinstance(value, list):
            for item in value:
                yield from strings(item)

    return [target for text in strings(meta) for target in _targets(text)]


def unquoted_link_keys(meta: dict) -> list[str]:
    """Właściwości z [[X]] bez cudzysłowu: dla YAML-a to lista w liście, nie link."""
    return [str(key) for key, value in meta.items()
            if isinstance(value, list) and any(isinstance(item, list) for item in value)]


def _key(name: str) -> str:
    return unicodedata.normalize("NFC", name).casefold()


class LinkIndex:
    """Rozwiązuje linki jak Obsidian: po nazwie w całym vaulcie albo po (końcówce) ścieżki."""

    def __init__(self, files: Iterable[PurePosixPath]):
        self._by_name: dict[str, list[PurePosixPath]] = defaultdict(list)
        for path in files:
            self._by_name[_key(path.name)].append(path)

    def resolve(self, target: str) -> PurePosixPath | None:
        for candidate in (_key(target), _key(target + ".md")):
            for path in self._by_name.get(candidate.rsplit("/", 1)[-1], ()):
                if ("/" + _key(str(path))).endswith("/" + candidate):
                    return path
        return None
