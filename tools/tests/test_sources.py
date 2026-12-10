"""Źródła: nazwy plików, zapis i przyjmowanie wrzutek bez zmiany treści."""
from datetime import date
from pathlib import PurePosixPath

import pytest
import yaml
from conftest import write

from tools.__main__ import main
from tools.sources import find_by_url, import_drop, save_source, slugify
from tools.vault import read_document, split_frontmatter

TODAY = date(2026, 12, 9)


@pytest.mark.parametrize("title, slug", [
    ("Fixtures w pytest: zażółć GĘŚLĄ jaźń!", "fixtures-w-pytest-zazolc-gesla-jazn"),
    ("から vs ので", "から-vs-ので"),
    ("食べるのが好き", "食べるのが好き"),              # が nie może się rozpaść na か i znaczek
    ('a/b\\c:d*e?"f"<g>|#^[h]', "a-b-c-d-e-f-g-h"),
    ("🎉🎉", "bez-tytulu"),
])
def test_slugify(title, slug):
    assert slugify(title) == slug


def test_long_title_is_cut_at_word_boundary():
    assert slugify("słowo " * 30) == "-".join(["slowo"] * 10)


def test_long_title_without_spaces_is_still_cut():
    assert slugify("日本語" * 30) == "日本語" * 20


def test_import_moves_text_unchanged(vault):
    text = "Wstęp  \n\n```\nkod\n\n\nkod\n```\n\n"
    drop = write(vault, "inbox/Bez nazwy.md", text)
    path = import_drop(vault, drop, rodzaj="wklejka", tytul="Mój tekst", today=TODAY)
    assert path == vault / "sources/articles/2026-12-09-moj-tekst.md"
    assert not drop.exists()
    doc = read_document(vault, PurePosixPath("sources/articles/2026-12-09-moj-tekst.md"))
    assert doc.body == text
    assert doc.meta == {"typ": "zrodlo", "rodzaj": "wklejka", "tytul": "Mój tekst",
                        "dodano": TODAY, "przetworzono": False, "notatki": []}


def test_import_keeps_existing_properties(vault):
    drop = write(vault, "inbox/x.md", "---\ntags: [clippings]\nauthor: Anna\n---\ntekst")
    path = import_drop(vault, drop, rodzaj="artykul", tytul="X", today=TODAY)
    raw, body = split_frontmatter(path.read_text(encoding="utf-8"))
    meta = yaml.safe_load(raw)
    assert (meta["tags"], meta["author"], meta["typ"], body) == (["clippings"], "Anna", "zrodlo", "tekst")


def test_import_copies_properties_verbatim(vault):
    """YAML wczytany i zapisany od nowa zmieniłby 3.10 w 3.1, 12:30 w 750, a `no` w false."""
    own = "wersja: 3.10\ngodzina: 12:30\nkod: 0123\nodp: no\ntemat: #python\n# mój komentarz\n"
    drop = write(vault, "inbox/x.md", f"---\n{own}---\ntekst")
    path = import_drop(vault, drop, rodzaj="wklejka", tytul="X", today=TODAY)
    raw, body = split_frontmatter(path.read_text(encoding="utf-8"))
    assert raw.endswith(own)
    assert (yaml.safe_load(raw)["typ"], body) == ("zrodlo", "tekst")


def test_own_title_wins_over_the_given_one(vault):
    drop = write(vault, "inbox/x.md", "---\ntytul: Mój własny tytuł\nautor: Anna\n---\ntekst")
    path = import_drop(vault, drop, rodzaj="wklejka", tytul="Inny", autor="Ktoś", today=TODAY)
    raw, _ = split_frontmatter(path.read_text(encoding="utf-8"))
    assert (raw.count("tytul:"), raw.count("autor:")) == (1, 1)
    meta = yaml.safe_load(raw)
    assert (meta["tytul"], meta["autor"]) == ("Mój własny tytuł", "Anna")


@pytest.mark.parametrize("text", [
    "---\nzwykły tekst między kreskami\n---\ndalej",
    "---\n# Python Weekly #512\n---\nTreść numeru",              # dla YAML-a to komentarz
    "---\nnotatki: sprawdzić rozdział 3\n---\ntekst",            # nazwa zajęta przez vault
    "---\ntyp: notatka\ntags: [a]\n---\ntekst",
    "---\ntytul:\n---\ntekst",                                   # puste pole, a tytuł podany
    "---\npowiazane: [[Fixtures]]\n---\ntekst",                  # link bez cudzysłowu
    "---\n{a: 1}\n---\ntekst",                                   # nie da się dopisać linii obok
    "---\ndata: 2026-02-30\n---\ntekst",
])
def test_block_that_cannot_be_properties_stays_in_the_text(vault, text):
    """Lepiej zostawić blok w treści niż zgubić choć słowo."""
    drop = write(vault, "inbox/x.md", text)
    path = import_drop(vault, drop, rodzaj="wklejka", tytul="X", today=TODAY)
    raw, body = split_frontmatter(path.read_text(encoding="utf-8"))
    assert body == text
    assert yaml.safe_load(raw)["tytul"] == "X"


def test_second_source_with_same_title_gets_number(vault):
    paths = [save_source(vault, rodzaj="wklejka", tytul="X", body=b, today=TODAY) for b in "ab"]
    assert [p.name for p in paths] == ["2026-12-09-x.md", "2026-12-09-x-2.md"]
    assert paths[0].read_text(encoding="utf-8").endswith("a")


def test_command_saves_all_given_properties(vault, capsys):
    write(vault, "inbox/x.md", "tekst")
    assert main(["przyjmij", "inbox/x.md", "--rodzaj", "artykul", "--tytul", "Tytuł: z dwukropkiem",
                 "--autor", "Anna", "--url", "https://a.pl/x", "--data", "2026-11-10"], root=vault) == 0
    printed = capsys.readouterr().out.strip()
    meta = read_document(vault, PurePosixPath(printed)).meta
    assert (meta["tytul"], meta["autor"], meta["url"], meta["data"]) == (
        "Tytuł: z dwukropkiem", "Anna", "https://a.pl/x", date(2026, 11, 10))


@pytest.mark.parametrize("path, content", [
    ("inbox/pusta.md", b"  \n"),
    ("inbox/zle.md", "zażółć".encode("cp1250")),
    ("inbox/plik.pdf", b"%PDF"),
    ("notes/A.md", b"tekst"),                       # tylko pliki z inbox/
])
def test_rejected_drop_stays_untouched(vault, path, content, capsys):
    (vault / path).write_bytes(content)
    assert main(["przyjmij", path, "--rodzaj", "wklejka", "--tytul", "X"], root=vault) == 1
    assert capsys.readouterr().err.strip()
    assert (vault / path).read_bytes() == content
    assert not list((vault / "sources/articles").glob("*.md"))


def test_missing_drop_is_explained(vault, capsys):
    assert main(["przyjmij", "inbox/nie-ma.md", "--rodzaj", "wklejka", "--tytul", "X"], root=vault) == 1
    assert "nie-ma.md" in capsys.readouterr().err


def test_find_by_url(vault):
    path = save_source(vault, rodzaj="artykul", tytul="X", body="b", today=TODAY, url="https://a.pl/x")
    assert find_by_url(vault, "https://a.pl/x") == path
    assert find_by_url(vault, "https://a.pl/y") is None
