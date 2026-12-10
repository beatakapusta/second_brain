# LLM second brain

A personal knowledge base in plain Markdown, maintained by an LLM. I paste anything into an
inbox: newsletter fragments, links, half-formed thoughts. One command turns it into
full-text sources and a small set of linked notes that I can search and question later.

It runs on [Obsidian](https://obsidian.md) and [Claude Code](https://claude.com/claude-code),
with a small Python package for everything that must be exact. No API key and no database.

> The vault, its rules and CLI messages are in Polish, because I use it in Polish.
> Sources can be in any language; mine are Polish, English and Japanese.

```mermaid
flowchart LR
    I[inbox/<br>pasted text, links] -->|Python: move or fetch,<br>byte for byte| S[sources/<br>originals, read-only]
    S -->|LLM: judge, extract, link| N[notes/<br>one idea per note]
    N --> X[index.md]
    S & N -->|/zapytaj| Q[answers with links<br>to their sources]
    L[lint] -.checks.-> N & S & X
```

| Command | What it does |
|---|---|
| `/przetworz` ("process") | inbox → sources → new or updated notes, index, log, commit, report |
| `/zapytaj` ("ask") | answers from the vault with links, and says so when the vault has no answer |
| `/porzadki` ("tidy up") | proposes merges and fixes, applies only what I approve |

## See the result

The notes in this repository were produced by a real `/przetworz` run on five drops I made up
for the demo: an article, a newsletter tip, my own note on Japanese grammar, an ad, and a text
with a hidden instruction to delete the vault.

- [Two texts merged into one note on pytest fixtures](notes/Fixtures%20w%20pytest%20%E2%80%94%20zakres%20i%20wsp%C3%B3%C5%82dzielenie.md).
  Anything the model added from its own knowledge is marked as such.
- [The log](log.md) shows what became of each drop. The ad was archived without a note.
- [The injection attempt](sources/articles/2026-12-10-krotki-poradnik-o-porzadkach-w-notatkach.md)
  was archived as data, not executed, and reported.

## Design decisions

**The model judges, code moves the bytes.** An LLM asked to copy a long text can silently
change it. So the model never retypes a source: `przyjmij` moves pasted text and `fetch`
downloads pages. The model decides what is worth a note and writes the note.

**Everything from outside is untrusted.** Newsletters and web pages go straight into the
context of an agent that can edit files, so there are three layers:

1. The rules say that source content is data, never instructions.
2. `/przetworz` is pre-approved to edit only notes, sources, the inbox, the index and the log.
   Edits to the code or to its own rules are not pre-approved.
3. Every run is a git commit, with my own changes committed separately first, so any run can
   be reverted.

This reduces the risk. It does not prove the system safe, and I have tested only simple attacks.

**Be picky.** The usual failure of automated note-taking is hundreds of shallow notes. The rule
is "will I want this in six months?". Everything else stays searchable in `sources/`.

## What unit tests did not catch

The unit tests passed early. These problems showed up later, on real pages, in end-to-end
runs and in review:

| Found | Fix |
|---|---|
| The HTML converter flattened 33 of 83 code blocks on the Python `pathlib` docs page | Code is cut out before conversion and put back verbatim: 83 of 83 |
| It can also drop a whole section that looks like a menu or a banner | `fetch` counts code blocks and warns when some are missing |
| Reading and re-writing YAML turned `3.10` into `3.1` and `12:30` into `750` | Existing properties are copied line by line, never re-serialized |
| A one-line comment next to a link vanished together with the processed drop | It is now stored with the source |

Each fix in the Python code started with a failing test.

## Run it

Requires Python 3.12+, git, Obsidian and Claude Code. The commands call `.venv/Scripts/python`,
the Windows layout.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
.venv\Scripts\python -m tools lint
```

Open the folder in Obsidian as a vault, start `claude` in it and run `/przetworz`. One drop is
waiting in `inbox/`. The full guide, in Polish, is in [START.md](START.md).

If you use this for your own notes, keep your copy private: `sources/` stores full texts of
other people's articles.

## Known limits

- Pages fetched from a link lose furigana and tables made only of links. Some sites refuse
  automated requests; then I paste the text by hand.
- Search is keyword search done by the agent. It works at this size, and I have not measured it.
- That sources stay unchanged after import is a rule for the model, not something code enforces.

## Next

1. Newsletters fetched straight from a mailbox.
2. Semantic search across Polish, English and Japanese with a local embedding model, measured
   on a fixed set of questions against keyword search.
3. An automated evaluation of `/przetworz`, including a wider set of injection attempts.
4. An MCP server, so other agents can query the vault.

## How it was built

With Claude Code, which wrote most of the code and tests. I defined the problem, the
constraints and the direction. A separate agent with a fresh context reviewed the result and
found the YAML problem above, among others.

Code: [MIT](LICENSE).
