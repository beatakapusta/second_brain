"""Pobieranie stron: zrozumiałe błędy, nic zbędnego w vaulcie, jeden link = jedno źródło."""
from pathlib import Path

import pytest
import requests

from tools.__main__ import main

PAGE = (Path(__file__).parent / "data/artykul.html").read_bytes()


def fake_get(monkeypatch, *, status=200, content_type="text/html; charset=utf-8", body=PAGE,
             final_url=None, exc=None):
    """Podmienia samo wyjście do sieci; zwraca listę pobranych adresów."""
    calls = []

    def get(url, **kwargs):
        calls.append(url)
        if exc:
            raise exc
        response = requests.Response()
        response.status_code = status
        response.url = final_url or url
        response._content = body
        if content_type:
            response.headers["Content-Type"] = content_type
        return response

    monkeypatch.setattr("tools.fetch.requests.get", get)
    return calls


def saved(vault):
    return list((vault / "sources/articles").glob("*.md"))


@pytest.mark.parametrize("setup, fragment", [
    ({"status": 404}, "404"),
    ({"status": 403}, "403"),
    ({"content_type": "application/pdf"}, "application/pdf"),
    ({"body": b"<html><body></body></html>"}, "treści"),
    ({"exc": requests.Timeout()}, "czas"),
    ({"exc": requests.ConnectionError()}, "połączyć"),
    ({"exc": requests.TooManyRedirects("pętla")}, "pętla"),
])
def test_failures_explain_themselves_and_save_nothing(vault, monkeypatch, capsys, setup, fragment):
    fake_get(monkeypatch, **setup)
    assert main(["fetch", "https://a.pl/x", "--zapisz"], root=vault) == 1
    assert fragment in capsys.readouterr().err
    assert saved(vault) == []


@pytest.mark.parametrize("url", ["file:///C:/x.html", "a.pl/x", "https://"])
def test_only_http_links(vault, monkeypatch, capsys, url):
    calls = fake_get(monkeypatch)
    assert main(["fetch", url], root=vault) == 1
    assert calls == []
    assert capsys.readouterr().err.strip()


def test_page_without_content_type_is_treated_as_html(vault, monkeypatch, capsys):
    fake_get(monkeypatch, content_type=None)
    assert main(["fetch", "https://a.pl/x", "--zapisz"], root=vault) == 0
    assert len(saved(vault)) == 1


def test_page_without_title_is_named_after_address(vault, monkeypatch, capsys):
    text = "To jest akapit bez żadnego tytułu, ale na tyle długi, żeby uznać go za treść strony. " * 4
    fake_get(monkeypatch, body=f"<html><body><article><p>{text}</p></article></body></html>".encode())
    assert main(["fetch", "https://blog.example.com/o-testach", "--zapisz"], root=vault) == 0
    assert saved(vault)[0].name.endswith("-blog-example-com-o-testach.md")


def test_without_flag_prints_source_and_saves_nothing(vault, monkeypatch, capsys):
    fake_get(monkeypatch)
    assert main(["fetch", "https://a.pl/x"], root=vault) == 0
    assert capsys.readouterr().out.startswith("---\ntyp: zrodlo\nrodzaj: artykul\n")
    assert saved(vault) == []


def test_same_link_twice_gives_one_source(vault, monkeypatch, capsys):
    calls = fake_get(monkeypatch, final_url="https://a.pl/artykul")
    for link in ("https://t.co/1", "https://t.co/1", "https://a.pl/artykul"):
        assert main(["fetch", link, "--zapisz"], root=vault) == 0
    paths = capsys.readouterr().out.split()
    assert len(set(paths)) == 1 and len(paths) == 3
    assert len(saved(vault)) == 1
    assert len(calls) == 2                                  # trzeci raz bez pobierania


@pytest.mark.parametrize("second", [
    "https://a.pl/art#zakres", "https://a.pl/art/", "https://a.pl/art?utm_source=x&utm_campaign=y"])
def test_same_page_behind_another_link_is_not_saved_again(vault, monkeypatch, capsys, second):
    fake_get(monkeypatch)
    for link in ("https://a.pl/art", second):
        assert main(["fetch", link, "--zapisz"], root=vault) == 0
    assert len(saved(vault)) == 1


def test_different_query_is_a_different_page(vault, monkeypatch, capsys):
    fake_get(monkeypatch)
    for link in ("https://a.pl/art?id=1", "https://a.pl/art?id=2&utm_source=x"):
        assert main(["fetch", link, "--zapisz"], root=vault) == 0
    assert len(saved(vault)) == 2


def test_lost_code_is_reported_but_page_is_saved(vault, monkeypatch, capsys):
    text = "<p>" + "To jest akapit na tyle długi, żeby uznać go za treść strony. " * 5 + "</p>"
    fake_get(monkeypatch, body=(f"<html><body><article>{text}<pre>a</pre>{text}<section id='cookies'>{text}"
                                f"<pre>b</pre></section></article></body></html>").encode())
    assert main(["fetch", "https://a.pl/x", "--zapisz"], root=vault) == 0
    assert "1 z 2" in capsys.readouterr().err
    assert len(saved(vault)) == 1
