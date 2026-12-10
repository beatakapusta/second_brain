---
typ: zrodlo
rodzaj: wklejka
tytul: 'Pytest fixtures: what scope really does'
dodano: 2026-12-10
przetworzono: true
notatki: ["[[Fixtures w pytest — zakres i współdzielenie]]"]
---
Pytest fixtures: what scope really does

Fixtures run before (and after) your tests. The part people miss is *scope*: a fixture is created once per `function` (default), `class`, `module`, `package` or `session`.

```python
@pytest.fixture(scope="session")
def db():
    conn = connect()


    yield conn
    conn.close()
```

The pitfall: a session-scoped fixture that returns mutable state leaks between tests. One test changes it, another one fails, and only in a certain order. Keep the expensive *connection* session-scoped and roll back in a function-scoped wrapper.

A session fixture cannot request a function-scoped one: pytest raises ScopeMismatch.

On CI we check that the database is ready first, outside Python:

if [[ -f /tmp/db.ready ]]; then pytest; fi
