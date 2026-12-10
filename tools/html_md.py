"""Zamiana strony HTML na Markdown z metadanymi. Nie dotyka sieci ani vaulta."""
from __future__ import annotations

import re
import warnings
from dataclasses import dataclass
from datetime import date

# urllib3 (przez trafilaturę) narzeka przy imporcie na brak PySocks, którego nie używamy.
warnings.filterwarnings("ignore", message="SOCKS support")

import trafilatura  # noqa: E402
from lxml import etree  # noqa: E402
from trafilatura.metadata import extract_metadata  # noqa: E402
from trafilatura.utils import load_html  # noqa: E402


@dataclass(frozen=True)
class Article:
    tytul: str | None
    autor: str | None
    data: date | None
    tresc: str
    bloki_kodu: int = 0         # ile było na stronie
    zgubione_bloki: int = 0     # ile nie trafiło do treści: znak, że wypadła cała sekcja


def html_to_article(html: bytes | str, url: str) -> Article | None:
    """Główna treść strony, bez menu i stopki; None, gdy nie ma czego wyciągnąć.

    Podawaj bajty, nie tekst: kodowanie rozpoznaje się wtedy także ze znaczników strony.
    """
    tree = load_html(html)
    if tree is None:
        return None
    meta = extract_metadata(tree, default_url=url)
    blocks = _take_out_code(tree)
    content = trafilatura.extract(
        tree, url=url, output_format="markdown", include_links=True, include_formatting=True,
        include_images=True, include_tables=True, include_comments=False)
    if not content or not content.strip():
        return None
    kept = len(set(CODE_MARK.findall(content)))
    content = _put_code_back(content, blocks).strip() + "\n"
    return Article(meta.title or None, meta.author or None, _date(meta.date), content,
                   bloki_kodu=len(blocks), zgubione_bloki=len(blocks) - kept)


# Trafilatura gubi puste linie w kodzie, a bloki zagnieżdżone w listach zlepia w jedną linię.
# Dlatego kod czeka z boku, a w tekście zastępuje go znacznik z samych liter i cyfr.
CODE_MARK = re.compile(r"\s*BLOKKODU(\d+)X[ \t]*\n*")
LANGUAGE = re.compile(r"\blang(?:uage)?-([\w+#-]+)")


def _take_out_code(tree) -> list[str]:
    """Podmienia każdy <pre> na znacznik; zwraca gotowe bloki Markdown."""
    blocks = []
    for pre in list(tree.iter("pre")):
        if pre.getparent() is None:
            continue
        for line_break in pre.iter("br"):
            line_break.tail = "\n" + (line_break.tail or "")
        code = "".join(pre.itertext()).strip("\n")
        classes = " ".join(element.get("class", "") for element in pre.iter("pre", "code"))
        language = LANGUAGE.search(classes)
        longest = max((len(run) for run in re.findall(r"`+", code)), default=0)
        fence = "`" * max(3, longest + 1)
        mark = etree.Element("p")
        mark.text, mark.tail = f"BLOKKODU{len(blocks)}X", pre.tail
        pre.getparent().replace(pre, mark)
        blocks.append(f"{fence}{language[1] if language else ''}\n{code}\n{fence}")
    return blocks


def _put_code_back(content: str, blocks: list[str]) -> str:
    return CODE_MARK.sub(lambda match: f"\n\n{blocks[int(match[1])]}\n\n", content)


def _date(text: str | None) -> date | None:
    try:
        return date.fromisoformat(text) if text else None
    except ValueError:
        return None
