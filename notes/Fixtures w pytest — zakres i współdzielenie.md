---
typ: notatka
tags: [programowanie/python, programowanie/testy]
zrodla: ["[[2026-12-10-pytest-fixtures-what-scope-really-does]]", "[[2026-12-10-snake-digest-fixtures-w-conftest-py-i-autouse]]"]
utworzono: 2026-12-10
zaktualizowano: 2026-12-10
---
Fixture w pytest powstaje raz na swój zakres (`scope`): domyślnie raz na test, ale może żyć przez całą klasę, moduł, pakiet albo sesję. Szerszy zakres oszczędza czas, za to mutowalny stan zaczyna wyciekać między testami. Innym plikom fixtures udostępnia się przez `conftest.py`, bez importów.

## Zakres

Zakresy od najwęższego: `function` (domyślny), `class`, `module`, `package`, `session`. Kod przed `yield` przygotowuje zasób, kod po `yield` sprząta:

```python
@pytest.fixture(scope="session")
def db():
    conn = connect()
    yield conn
    conn.close()
```

**Pułapka:** fixture o zakresie `session`, który zwraca mutowalny stan, przenosi zmiany z jednego testu do następnych. Jeden test zmienia stan, inny pada, i to tylko przy określonej kolejności uruchamiania. Rada ze źródła: drogie *połączenie* trzymaj w zakresie `session`, a każdy test dostaje je przez fixture o zakresie `function`, który po teście robi rollback.

Szkic takiego wrappera (mój, nie ze źródła; zakłada połączenie z transakcjami, np. DB-API):

```python
@pytest.fixture
def tx(db):
    yield db
    db.rollback()
```

**Kierunek zależności:** fixture o szerszym zakresie nie może zażądać fixture o węższym. Fixture `session`, który prosi o fixture `function`, kończy się błędem `ScopeMismatch`. W drugą stronę wolno, jak `tx` korzystający z `db` wyżej.

## Współdzielenie przez `conftest.py`

- Fixtures z `conftest.py` się nie importuje. pytest sam znajduje `conftest.py` w katalogu testu i we wszystkich katalogach nadrzędnych.
- Fixture z głębiej położonego `conftest.py` nadpisuje fixture o tej samej nazwie z wyższego poziomu. Tak można w jednym podfolderze podmienić prawdziwego klienta na atrapę (fake).

Przykładowy układ (moja ilustracja):

```text
tests/
  conftest.py          # client → prawdziwy klient
  integracyjne/
  jednostkowe/
    conftest.py        # client → fake, tylko w tym folderze
```

## `autouse=True` — oszczędnie

Fixture z `autouse=True` działa w każdym teście w swoim zasięgu, choć nie widać go w sygnaturze testu. Czytający test nie ma jak się domyślić, skąd bierze się dane zachowanie. Dlatego Snake Digest radzi używać `autouse` rzadko.

## Gotowość bazy na CI

Pierwsze źródło na CI sprawdza poza Pythonem, czy baza jest gotowa, zanim uruchomi testy:

```bash
if [[ -f /tmp/db.ready ]]; then pytest; fi
```

**Uwaga (moja, nie ze źródła):** gdy pliku nie ma, ten `if` bez `else` kończy się kodem 0. Testy się nie uruchomią, a CI i tak pokaże sukces. Bezpieczniej przerwać z błędem:

```bash
[[ -f /tmp/db.ready ]] || { echo "Baza nie jest gotowa" >&2; exit 1; }
pytest
```
