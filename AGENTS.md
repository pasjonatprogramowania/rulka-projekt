# AGENTS.md — kontrakt pracy w repozytorium

Ten plik jest wiążący dla każdego agenta i człowieka pracującego nad projektem. Repozytorium: `rulka-projekt`.

## Cel

Interaktywna aplikacja Python do zobrazowania sytuacji taktycznej i dyskretno-zdarzeniowej symulacji walki. Wszystkie wymagania: `Zadanie projektowe-new.pdf`; matematyka: `docs/DOMAIN_SPEC.md`.

## Architektura

- `tactical_sim/models.py` — modele Pydantic, walidacja scenariusza, katalog 5 środków walki.
- `tactical_sim/terrain.py` — siatka, LOS, A*.
- `tactical_sim/movement.py` — prędkość i czas kroku.
- `tactical_sim/combat.py` — `mu`, `P_hit`, `pz`.
- `tactical_sim/engine.py` — DES, reset procesu, deterministyczny seed.
- `tactical_sim/scenario_io.py` — JSON/XML, walidacja, round-trip.
- `tactical_sim/api.py` — FastAPI, REST, WebSocket, kafle, statyki.
- `tactical_sim/static/` — Leaflet, APP-6A SVG, UI.
- `tactical_sim/data/` — dwa scenariusze przykładowe w JSON i XML.
- `tests/` — pytest, hypothesis; `tests/e2e/` — Playwright.
- `docs/adr/` — decyzje architektoniczne.

## Komendy

```powershell
uv sync --python 3.12 --extra dev
uv run python scripts/verify.py --fast
uv run python scripts/verify.py --full
uv run python -m tactical_sim --no-browser --port 8000
uv run python scripts/make_examples.py
uv run playwright install chromium
```

Pełna bramka `--full` uruchamia żywy proces i przeglądarkę. Nie wolno oznaczać zadania jako gotowego bez wyniku bramki.

## Zasady

1. **TDD**: najpierw test (RED), potem implementacja (GREEN), potem refaktor. Wyjątek: czysta dokumentacja.
2. **Bez psucia wyroczni**: nie usuwaj testów, nie dodawaj `skip`/`xfail` bez uzasadnienia, nie zmieniaj `REVIEW.md` pod bieżący commit, nie maskuj wyścigów `sleep`.
3. **Typy**: `mypy tactical_sim` musi przechodzić; `# type: ignore` tylko z konkretnym kodem i powodem.
4. **Lint**: `ruff check` i `ruff format --check` bez błędów. Formatter działa automatycznie po edycji — nie cofaj jego zmian.
5. **Walidacja na granicy zaufania**: każdy import JSON/XML, każde wejście REST walidowane przez Pydantic; błędy po polsku, bez wycieku stack trace do UI.
6. **Bezpieczeństwo**: brak `eval`, brak wykonywania kodu z plików; ścieżki przykładów bez `..`; kafle tylko z zaufanego proxy.
7. **GUI**: obowiązkowy `/impeccable` przed każdą zmianą wizualną; `DESIGN.md` jest wiążący. Zakaz slopu: gradienty, KPI-karty, glow, emoji-ikony, marketingowy copy. Mapa jest centrum.
8. **APP-6A**: symbole wektorowe, ramka strony, rodzaj wojsk, szczebel, etykieta; nie upraszczać do kolorowych punktów.
9. **Matematyka**: każda zmiana wzoru wymaga testu jednostkowego i wpisu w `DOMAIN_SPEC.md`; sprzeczność ze źródłem wymaga jawnego założenia.
10. **ADR**: każda zmiana architektury (framework, protokół, granica modułów, format danych, silnik) wymaga nowego pliku `docs/adr/NNNN-*.md` (status, kontekst, decyzja, konsekwencje, alternatywy). Bez ADR zmiana nie jest gotowa.
11. **Zakres**: minimalna zmiana, bez nieproszonych funkcji; usuwaj tylko sieroty własnej zmiany.
12. **Commit**: atomowy, opis what/why + `Verified: <checks>`; bez sekretów i plików tymczasowych.

## Harness — cykl issue

Plan → testy (RED) → implementacja → `verify.py --fast` → E2E/live → niezależny review względem `REVIEW.md` → poprawki → `verify.py --full` → commit + aktualizacja `docs/PROGRESS.md`.

Limit 3 rund naprawczych na ten sam błąd; potem stop, analiza przyczyny i raport blokady. Nie zgaduj.

## UI/UX

- Jedna główna akcja na kontekst; etykiety dosłowne: „Dodaj jednostkę”, „Rysuj natarcie”, „Uruchom symulację”, „Zapisz XML”.
- Tryb kursora zawsze widoczny (toolrail + `modeHint`).
- Każdy stan pusty/błąd/brak trasy/brak MPS/koniec ma akcję wyjścia.
- Paleta i tokeny: `DESIGN.md`; paleta projektu wygrywa z ogólnymi preferencjami.
- Po zmianie GUI: zrzut ekranu, inspekcja konsoli i sieci, sprawdzenie 1280×800 i 1920×1080.

## Definition of Done

- Kryteria issue spełnione, testy jednostkowe i E2E zielone.
- `verify.py --fast` i `--full` zielone; wynik w `docs/PROGRESS.md`.
- Brak błędów konsoli JS i odpowiedzi HTTP ≥ 400 w normalnym przepływie.
- `DOMAIN_SPEC.md` i `DESIGN.md` zaktualizowane, jeśli zmiana ich dotyczy.
- ADR dodany dla zmian architektonicznych.
- Commit z `Verified: ...`; issue zamknięte.
