# Issue 10 — Utwardzenie, audyt i finalna weryfikacja

**Status:** zrobione (2026-12-08)

## Cel

Domknąć jakość: pełne E2E, audyt anty-slop, zgodność z 10 wymaganiami, dokumentacja uruchomienia i weryfikacja w czystym środowisku.

## Zakres

- `README.md`, `docs/PROGRESS.md`, `docs/adr/`.
- `tests/` — pełna suita; `scripts/verify.py --full`.
- `tests/e2e/artifacts/` — dowody wizualne.
- Audyt `/impeccable` i detektor; poprawki.

## Zależności

Issues 01–09.

## Kryteria akceptacji

- [x] `verify.py --fast` i `--full` zielone.
- [x] 10/10 wymagań z `Zadanie projektowe-new.pdf` ma pokrycie w kodzie i testach.
- [x] Zero błędów konsoli JS i HTTP ≥ 400 w E2E.
- [x] Czytelny README: instalacja, uruchomienie, testy, formaty, offline.
- [x] ADR-y aktualne; brak nieuzasadnionych zależności.
- [x] Zrzuty ekranu kluczowych stanów w repozytorium.
- [x] Ostatnia bramka zapisana w `docs/PROGRESS.md`.

## Wymagane testy

- Unit + property + E2E full.
- Test czystego startu `uv sync` + `uv run python -m tactical_sim`.
- Audyt wizualny 1440×900, 1280×800, 1920×1080.

## Definition of Done

Wszystkie bramki zielone, dokumentacja kompletna, commit z `Verified:`, push do remote.
