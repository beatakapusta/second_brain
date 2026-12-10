---
typ: zrodlo
rodzaj: wklejka
tytul: Snake Digest — fixtures w conftest.py i autouse
autor: Snake Digest
dodano: 2026-12-10
przetworzono: true
notatki: ["[[Fixtures w pytest — zakres i współdzielenie]]"]
---
Z (wymyślonego) newslettera Snake Digest:

Tip of the week: share fixtures through conftest.py. You don't import them, pytest discovers conftest.py in the test directory and in all parent directories. A fixture in a deeper conftest.py overrides one with the same name higher up, which is handy for swapping a real client for a fake in one subfolder.

Also: use `autouse=True` sparingly. Autouse fixtures are invisible in the test signature, so a reader can't tell why something happens.
