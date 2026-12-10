"""HTML → Markdown: treść, metadane i stare japońskie kodowania."""
from datetime import date
from pathlib import Path

import pytest

from tools.html_md import html_to_article

DATA = Path(__file__).parent / "data"


def test_article_becomes_markdown():
    article = html_to_article((DATA / "artykul.html").read_bytes(), "https://blog.example.com/post")
    assert (article.tytul, article.autor, article.data) == ("Fixtures w pytest", "Anna Nowak", date(2026, 11, 10))
    for fragment in ("(https://blog.example.com/docs/fixtures)", "```python", "## Zakres",
                     "(https://blog.example.com/img/a.png)", "| function |", "日本語"):
        assert fragment in article.tresc
    assert "Polityka cookies" not in article.tresc          # stopka


@pytest.mark.parametrize("encoding", ["utf-8", "shift_jis", "euc-jp"])
def test_japanese_encodings(encoding):
    ja = "「から」は主観的な理由を表し、「ので」は客観的な理由を表します。" * 5
    html = (f'<html><head><meta charset="{encoding}"><title>からとので</title></head>'
            f'<body><article><p>{ja}</p></article></body></html>')
    assert ja in html_to_article(html.encode(encoding), "https://example.jp/").tresc


def test_empty_page():
    assert html_to_article(b"<html><body></body></html>", "https://a.pl/") is None


PARAGRAPH = "<p>" + "To jest zwykły akapit, wystarczająco długi, żeby strona wyglądała na artykuł. " * 4 + "</p>"
CODE = "def f():\n    a = 1\n\n\n    return a_b * 2"


def convert(fragment: str) -> str:
    html = f"<html><body><article><h1>T</h1>{PARAGRAPH}{fragment}{PARAGRAPH}</article></body></html>"
    return html_to_article(html.encode(), "https://a.pl/").tresc


@pytest.mark.parametrize("wrapper", [
    "{}", "<div class='highlight'>{}</div>", "<ul><li>Krok pierwszy: {}</li></ul>",
    "<dl><dt>funkcja</dt><dd><p>Opis.</p>{}</dd></dl>", "<blockquote>{}</blockquote>",
    "<table><tr><td>{}</td></tr></table>",
])
def test_code_blocks_survive_unchanged(wrapper):
    """Trafilatura sama gubi puste linie, a kod w listach zlepia w jedną linię."""
    result = convert(wrapper.format(f"<pre>{CODE}</pre>"))
    assert f"\n```\n{CODE}\n```\n" in result


def test_code_language_and_html_entities():
    result = convert('<pre><code class="hljs language-python">x = <span>a</span> &lt; b</code></pre>')
    assert "\n```python\nx = a < b\n```\n" in result


def test_line_breaks_as_tags_inside_code():
    assert "\n```\na = 1\nb = 2\n```\n" in convert("<pre><span>a = 1<br>b = 2</span></pre>")


def test_code_that_contains_a_fence():
    assert "\n````\n```\nx\n```\n````\n" in convert("<pre>```\nx\n```</pre>")


def test_many_blocks_keep_their_places():
    blocks = "".join(f"<p>Przykład numer {n}, opisany całym zdaniem.</p><pre>kod {n};</pre>" for n in range(12))
    result = convert(blocks)
    for n in range(12):
        assert result.index(f"numer {n},") < result.index(f"kod {n};")
    assert result.count("```") == 24


def test_lost_code_blocks_are_counted():
    """Trafilatura wycina sekcje, które nazywają się jak menu albo baner - nie wolno tego przemilczeć."""
    html = (f"<html><body><article><h1>T</h1>{PARAGRAPH}<pre>zostaje</pre>{PARAGRAPH}"
            f"<section id='cookies'><h2>Cookies</h2>{PARAGRAPH}<pre>ginie</pre></section></article></body></html>")
    article = html_to_article(html.encode(), "https://a.pl/")
    assert (article.bloki_kodu, article.zgubione_bloki) == (2, 1)
    assert "zostaje" in article.tresc
