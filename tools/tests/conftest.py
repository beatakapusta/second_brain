"""Wspólne dla testów: mini-vault w katalogu tymczasowym."""
from pathlib import Path

import pytest

FOLDERS = ("inbox", "notes", "books", "sources/articles", "sources/newsletters", "sources/attachments")


def write(root: Path, path: str, text: str) -> Path:
    """Zapisuje plik tak jak Obsidian: UTF-8, końce linii LF."""
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")
    return target


@pytest.fixture
def vault(tmp_path: Path) -> Path:
    for folder in FOLDERS:
        (tmp_path / folder).mkdir(parents=True)
    write(tmp_path, "index.md", "")
    write(tmp_path, "log.md", "")
    return tmp_path
