# Jak używać tego vaulta

W skrócie: **wrzucasz cokolwiek do `inbox/`, uruchamiasz `/przetworz`, a potem szukasz.**
Porządkowaniem, tytułami, tagami i linkami zajmuje się Claude.

## Instalacja

Potrzebujesz Pythona 3.12+, gita, Obsidiana i Claude Code. W folderze vaulta:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Komendy Claude'a wołają `.venv/Scripts/python`, czyli układ z Windowsa.

## Pierwsze otwarcie

1. Uruchom Obsidiana. W oknie startowym (lub w menu „Zarządzaj sejfami…”) wybierz
   **Otwórz folder jako sejf**. Obsidian po polsku nazywa vault sejfem.
2. Wskaż folder, do którego sklonowałaś to repozytorium.
3. Naciśnij **Ctrl+N**. Nowy plik powinien pojawić się w folderze `inbox`. Jeśli tak jest,
   konfiguracja działa.

## Na co dzień

### 1. Wrzucaj

**Ctrl+N**, **Ctrl+V** i gotowe. Bez tytułu, tagów i formatowania. Nadaje się:

- fragment newslettera albo cały newsletter,
- sam link, najlepiej z jednym zdaniem, po co go zapisujesz,
- własna myśl, np. „chyba wreszcie rozumiem から i ので”.

Jeden temat na plik. PDF-ów i obrazków wrzuconych luzem Claude na razie nie przetwarza.

### 2. Przetwarzaj

Raz na kilka dni otwórz ten folder w VS Code (albo terminal w tym folderze i `claude`)
i wpisz:

```
/przetworz
```

Claude zapisze pełny tekst w `sources/`, a z rzeczy wartych zapamiętania zrobi notatki
w `notes/`. Na raz bierze najwyżej 10 wrzutek; jeśli zostało więcej, uruchom jeszcze raz.
Reklamy i ogłoszenia nie dostają notatek, ale ich tekst nadal da się znaleźć.

### 3. Szukaj

| Chcę… | Jak |
|---|---|
| znaleźć słowo w całym vaulcie | **Ctrl+Shift+F** |
| otworzyć notatkę, której tytuł pamiętam | **Ctrl+O** |
| zapytać własnymi słowami | `/zapytaj co czytałam o testach w pytest?` w Claude Code |
| przejrzeć wszystko po kolei | `index.md` |
| zobaczyć jeden temat | panel „Tagi” albo wyszukiwanie `tag:#japonski` |
| zobaczyć powiązania | **Ctrl+G** (graf) |

`/zapytaj` mówi, z których plików wziął odpowiedź, i oddziela to od swojej ogólnej wiedzy.
Niczego nie zapisuje bez Twojej zgody.

## Gdy linku nie udało się pobrać

Niektóre strony wymagają logowania albo blokują programy (np. Wikipedia). Wrzutka zostaje
wtedy w `inbox/` z ostrzeżeniem. Otwórz stronę w przeglądarce, skopiuj tekst, wklej go pod
ostrzeżeniem i uruchom `/przetworz` jeszcze raz.

Na stronach pobranych z linku może brakować furigany, tabel złożonych z samych linków,
a czasem całej sekcji, którą program wziął za menu albo baner. Jeśli były w niej przykłady
kodu, Claude wspomni o tym w raporcie. Gdy tekst jest ważny, najpewniej go wkleić.
Wklejony tekst zostaje dokładnie taki, jaki był.

## Pisanie własnych notatek

Najprościej: wrzuć myśl do `inbox/`, a Claude zrobi z niej notatkę i zachowa oryginał.

Możesz też pisać i poprawiać wprost w `notes/`. Nowy plik w tym folderze wypełnisz
szablonem: **Ctrl+P** → „Wstaw szablon”. Nazwy możesz zmieniać w Obsidianie,
linki poprawią się same.

Nie zmieniaj tylko tekstów w `sources/`. To oryginały, do których wracają notatki.

## Co zmienił Claude i jak to cofnąć

Każde `/przetworz` kończy się commitem. Twoje zmiany sprzed uruchomienia dostają osobny,
„ręczne zmiany”, więc nic się nie miesza. W terminalu, w tym folderze:

```bash
git log --oneline            # co się działo
git show                     # ostatnia zmiana, linia po linii
git revert --no-edit HEAD    # cofnij ostatnie /przetworz; wrzutki wrócą do inbox/
```

`git revert` dodaje nowy commit, więc samo cofnięcie też można cofnąć. Jeśli masz
niezapisane w gicie zmiany albo chcesz cofnąć coś starszego, poproś Claude'a.

Własne notatki trzymaj w **prywatnym** repozytorium: w `sources/` są pełne teksty cudzych
artykułów, których nie wolno publikować.

## Porządki

Raz na miesiąc albo gdy coś Cię uwiera:

- `/porzadki` szuka duplikatów, sprzeczności i bałaganu w tagach. Pokazuje listę propozycji
  i robi tylko to, co wybierzesz.
- `.venv\Scripts\python -m tools lint` sprawdza zerwane linki i zaległości. „Błędy” są do
  naprawienia, „ostrzeżenia” tylko do wiadomości.

## Gdy notatki Ci nie odpowiadają

Powiedz to Claude'owi: „notatki są za długie”, „nie rób notatek z newsów o AI”. Zasady są
w `CLAUDE.md` i można je zmienić w każdej chwili. Na początku warto to zrobić kilka razy.
