"""Pobieranie stron z linków. Każdy błąd ma powód, który da się przeczytać."""
from __future__ import annotations

from urllib.parse import urlsplit

import requests

from tools.html_md import Article, html_to_article

TIMEOUT = 30
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; article-fetcher/1.0)"}
HTML_TYPES = ("text/html", "application/xhtml+xml")


class FetchError(Exception):
    """Strony nie da się pobrać; komunikat jest dla człowieka."""


def fetch_article(url: str) -> tuple[str, Article]:
    """Adres po przekierowaniach i treść strony."""
    if not _is_web_address(url):
        raise FetchError(f"To nie jest adres strony (http/https): {url}")
    try:
        response = requests.get(url, timeout=TIMEOUT, headers=HEADERS)
    except requests.Timeout:
        raise FetchError(f"Przekroczony czas oczekiwania ({TIMEOUT} s): {url}") from None
    except requests.ConnectionError:
        raise FetchError(f"Nie udało się połączyć: {url}") from None
    except requests.RequestException as exc:
        raise FetchError(f"Nie udało się pobrać {url}: {exc}") from None

    if not response.ok:
        raise FetchError(f"Serwer odpowiedział błędem {response.status_code}: {url}")
    content_type = response.headers.get("Content-Type", "text/html").split(";")[0].strip().lower()
    if content_type not in HTML_TYPES:
        raise FetchError(f"To nie jest strona HTML, tylko {content_type}: {url}")
    article = html_to_article(response.content, response.url)
    if article is None:
        raise FetchError(f"Na stronie nie ma treści do wyciągnięcia: {url}")
    return response.url, article


def _is_web_address(url: str) -> bool:
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    return parts.scheme in ("http", "https") and bool(parts.netloc)
