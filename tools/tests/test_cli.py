"""CLI: kodowanie konsoli."""
import os
import subprocess
import sys
from pathlib import Path

VAULT_ROOT = Path(__file__).resolve().parents[2]


def test_help_is_utf8_even_when_console_is_not():
    """Windows domyślnie koduje potok w cp1250 - japoński by wywracał program."""
    result = subprocess.run(
        [sys.executable, "-m", "tools", "--help"], cwd=VAULT_ROOT, capture_output=True,
        env={**os.environ, "PYTHONIOENCODING": "cp1250"})
    assert result.returncode == 0, result.stderr.decode("utf-8", "replace")
    assert "źródeł" in result.stdout.decode("utf-8")
