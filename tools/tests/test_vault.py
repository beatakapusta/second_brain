"""Czytanie vaulta: frontmatter, linki i ich rozwiązywanie."""
from datetime import date
from pathlib import PurePosixPath

import pytest
import yaml
from conftest import write

from tools.vault import (
    LinkIndex, body_links, dump_document, meta_links, read_document, split_frontmatter,
    unquoted_link_keys, vault_files)


def test_roundtrip_keeps_body_exact():
    meta = {"typ": "zrodlo", "tytul": "から: „cytat”", "dodano": date(2026, 12, 9)}
    body = "\n  Pierwszy wiersz\n---\nto nie frontmatter\n\n"
    text = dump_document(meta, body)
    raw, parsed = split_frontmatter(text)
    assert (yaml.safe_load(raw), parsed) == (meta, body)
    assert list(yaml.safe_load(raw)) == ["typ", "tytul", "dodano"]   # kolejność zostaje
    assert "から" in text


@pytest.mark.parametrize("text", ["zwykły tekst", "---\nkreska na początku, bez drugiej", "", "\n---\na: 1\n---\n"])
def test_text_without_frontmatter_is_all_body(text):
    assert split_frontmatter(text) == (None, text)


@pytest.mark.parametrize("text, expected", [
    ("[[A]] [[B|b]] [[C#nagłówek]] ![[img.png|200]]", ["A", "B", "C", "img.png"]),
    (r"| [[A\|b]] |", ["A"]),                        # link w tabeli
    ("[[#nagłówek]]", []),
    ("`[[ -f x ]]` [[A]]", ["A"]),
    ("```bash\n[[ -f x ]]\n```\n[[A]]", ["A"]),
    ("> ~~~\n> [[x]]\n> ~~~\n[[A]]", ["A"]),         # kod w cytacie
    ("````\n```\n[[x]]\n```\n````\n[[A]]", ["A"]),   # blok w bloku
    (r"\[\[nie\]\] [[A]]", ["A"]),
    ("2. ```bash\n   [[ -f x ]]\n   ```\n[[A]]", ["A"]),   # kod w punkcie listy
    ("- > ```\n  > [[x]]\n  > ```\n[[A]]", ["A"]),
    ("```\n- ```\n[[x]]\n```\n[[A]]", ["A"]),            # `- ```` w środku nie zamyka bloku
    ("```git log``` [[A]]\n[[B]]", ["A", "B"]),           # trzy znaki, ale w jednej linii
])
def test_body_links(text, expected):
    assert body_links(text) == expected


@pytest.mark.parametrize("target, expected", [
    ("python 3.13", "notes/Python 3.13.md"),         # kropka to nie rozszerzenie
    ("Python 3.13.md", "notes/Python 3.13.md"),
    ("notes/Python 3.13", "notes/Python 3.13.md"),
    ("diagram.png", "sources/attachments/diagram.png"),
    ("attachments/diagram.png", "sources/attachments/diagram.png"),
    ("inny/diagram.png", None),
    ("diagram", None),
    ("Python 3", None),
])
def test_resolve(target, expected):
    index = LinkIndex([PurePosixPath("notes/Python 3.13.md"),
                       PurePosixPath("sources/attachments/diagram.png")])
    assert index.resolve(target) == (PurePosixPath(expected) if expected else None)


def test_links_in_properties():
    meta = yaml.safe_load('zrodla: ["[[A|a]]", "[[B]]"]\nnotatki: [[C]]')
    assert meta_links(meta) == ["A", "B"]
    assert unquoted_link_keys(meta) == ["notatki"]


def test_unreadable_files_are_reported_not_raised(vault):
    (vault / "notes/a.md").write_bytes("zażółć".encode("cp1250"))
    write(vault, "notes/b.md", "---\ntags: [a\n---\ntreść")
    write(vault, "notes/c.md", "﻿---\ntyp: notatka\n---\ntreść")
    write(vault, "notes/d.md", "---\ndata: 2026-02-30\n---\ntreść")
    write(vault, "notes/e.md", "---\nsam tekst\n---\ntreść")
    assert "UTF-8" in read_document(vault, PurePosixPath("notes/a.md")).error
    for name in "bde":
        assert "YAML" in read_document(vault, PurePosixPath(f"notes/{name}.md")).error
    good = read_document(vault, PurePosixPath("notes/c.md"))
    assert (good.meta, good.body, good.error) == ({"typ": "notatka"}, "treść", None)


def test_vault_files_skip_tooling(vault):
    for path in ("notes/a.md", "tools/x.md", "docs/x.md", "templates/x.md", ".claude/x.md", "inbox/.gitkeep"):
        write(vault, path, "x")
    assert [str(p) for p in vault_files(vault)] == ["index.md", "log.md", "notes/a.md"]
