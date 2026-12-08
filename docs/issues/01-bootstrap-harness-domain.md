# Issue 01 — Bootstrap, specyfikacja domenowa, ADR i harness

**Status:** zrobione (2026-12-08)

## Cel

Utworzyć repozytorium Python 3.11+, wyekstrahować matematykę z materiałów źródłowych do `docs/DOMAIN_SPEC.md`, zapisać decyzje architektoniczne i ustanowić deterministyczny harness (AGENTS/REVIEW/verify/PROGRESS).

## Zakres

- `pyproject.toml`, `uv.lock`, `.venv` (lokalnie), `tactical_sim/`, `tests/`, `scripts/`.
- `docs/DOMAIN_SPEC.md`, `docs/ARCHITECTURE.md`, `docs/adr/0001-*.md`, `docs/adr/0002-*.md`.
- `AGENTS.md`, `REVIEW.md`, `scripts/verify.py`, `docs/PROGRESS.md`.
- `docs/issues/` — dokładnie 10 plików.

## Zależności

Brak (fundament).

## Kryteria akceptacji

- [x] `uv sync --python 3.12 --extra dev` tworzy środowisko.
- [x] `uv run python scripts/verify.py --fast` kończy się kodem 0.
- [x] `DOMAIN_SPEC.md` zawiera wzory, tabelę 5 typów środków walki i jawne założenia.
- [x] Istnieją co najmniej trzy ADR-y: stack, silnik/reset oraz format/teren.
- [x] `AGENTS.md` zawiera wymóg ADR dla każdej zmiany architektury.
- [x] Backlog ma ≤ 10 issues.

## Wymagane testy

- Unit: import pakietu, walidacja pustego scenariusza.
- E2E: aplikacja startuje i `/api/health` zwraca 200.

## Definition of Done

Bramka fast zielona; dokumenty istnieją; brak sekretów; commit z `Verified:`.
