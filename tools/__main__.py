"""Narzędzia vaulta.

Użycie (z katalogu vaulta):
    .venv/Scripts/python -m tools --help
"""
from __future__ import annotations

import argparse
import sys
from datetime import date, datetime
from pathlib import Path

VAULT_ROOT = Path(__file__).resolve().parent.parent


def setup_console() -> None:
    """Windows koduje potok w cp1250, a tu są polskie i japońskie teksty."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m tools",
        description="Narzędzia vaulta: lint, pobieranie i zapis źródeł.")
    commands = parser.add_subparsers(title="komendy", metavar="komenda", required=True)

    lint = commands.add_parser("lint", help="sprawdza linki, właściwości i zaległości")
    lint.set_defaults(run=run_lint_command)

    take = commands.add_parser("przyjmij", help="przenosi wrzutkę z inbox/ do źródeł, bez zmiany treści")
    take.add_argument("plik", help="ścieżka względem vaulta, np. inbox/notatka.md")
    take.add_argument("--rodzaj", required=True, choices=("wklejka", "artykul", "wlasne"))
    take.add_argument("--tytul", required=True)
    take.add_argument("--autor")
    take.add_argument("--url")
    take.add_argument("--data", type=date.fromisoformat, help="data publikacji, RRRR-MM-DD")
    take.set_defaults(run=run_take_command)

    fetch = commands.add_parser("fetch", help="pobiera stronę z linku jako źródło")
    fetch.add_argument("url")
    fetch.add_argument("--zapisz", action="store_true", help="zapisz w sources/articles/ i wypisz ścieżkę")
    fetch.set_defaults(run=run_fetch_command)
    return parser


# Importy w funkcjach: `lint` nie ma czekać na załadowanie bibliotek do pobierania stron.

def run_lint_command(args: argparse.Namespace, root: Path) -> int:
    from tools.lint import format_report, run_lint

    problems = run_lint(root, datetime.now())
    print(format_report(problems))
    return 1 if any(problem.is_error for problem in problems) else 0


def run_take_command(args: argparse.Namespace, root: Path) -> int:
    from tools.sources import SourceError, import_drop

    try:
        path = import_drop(root, root / args.plik, rodzaj=args.rodzaj, tytul=args.tytul, today=date.today(),
                           autor=args.autor, url=args.url, data=args.data)
    except SourceError as exc:
        print(exc, file=sys.stderr)
        return 1
    print(path.relative_to(root.resolve()).as_posix())
    return 0


def run_fetch_command(args: argparse.Namespace, root: Path) -> int:
    from urllib.parse import urlsplit

    from tools.fetch import FetchError, fetch_article
    from tools.sources import find_by_url, save_source, source_text

    known = find_by_url(root, args.url) if args.zapisz else None
    if known:
        return _report_known_link(known, root)
    try:
        final_url, article = fetch_article(args.url)
    except FetchError as exc:
        print(exc, file=sys.stderr)
        return 1
    if article.zgubione_bloki:
        print(f"Uwaga: w treści brakuje {article.zgubione_bloki} z {article.bloki_kodu} bloków kodu ze strony. "
              "Mogła wypaść cała sekcja, porównaj z oryginałem.", file=sys.stderr)
    address = urlsplit(final_url)
    fields = dict(rodzaj="artykul", tytul=article.tytul or address.netloc + address.path, autor=article.autor,
                  url=final_url, data=article.data, body=article.tresc, today=date.today())
    if not args.zapisz:
        print(source_text(**fields), end="")
        return 0
    known = find_by_url(root, final_url)        # skrócony link mógł prowadzić do znanego artykułu
    if known:
        return _report_known_link(known, root)
    print(save_source(root, **fields).relative_to(root).as_posix())
    return 0


def _report_known_link(path: Path, root: Path) -> int:
    print("Ten link już jest w vaulcie.", file=sys.stderr)
    print(path.relative_to(root).as_posix())
    return 0


def main(argv: list[str] | None = None, root: Path = VAULT_ROOT) -> int:
    setup_console()
    args = build_parser().parse_args(argv)
    return args.run(args, root)


if __name__ == "__main__":
    sys.exit(main())
