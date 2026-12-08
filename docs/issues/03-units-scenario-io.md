# Issue 03 — Jednostki, wyposażenie, zadania i JSON/XML

**Status:** zrobione (2026-12-08)

## Cel

Modelować strukturę wojsk, pięć typów środków walki, amunicję, MPS i zadania; zapewnić bezstratny zapis/odczyt JSON/XML z walidacją.

## Zakres

- `models.py`: `Unit`, `WeaponSlot`, `Resource`, `Task`, `WeaponType`, presety jednostek.
- `scenario_io.py`: JSON, XML, walidacja, `ScenarioFormatError`, przykłady.
- `tactical_sim/data/przyklad-1/2` (JSON + XML).
- `scripts/make_examples.py`.
- `tests/test_models.py`, `tests/test_scenario_io.py`, `tests/test_properties.py`.

## Zależności

Issue 01, 02.

## Kryteria akceptacji

- [x] Każda jednostka ma 5 typów środków walki (bieżące/normatywne) i amunicję.
- [x] MPS bieżące/normatywne; walidacja zakresów.
- [x] Zadania: natarcie, obrona, marsz, rozmieszczenie; cel i start.
- [x] JSON i XML przechodzą round-trip bez strat.
- [x] Uszkodzony plik daje czytelny komunikat po polsku.
- [x] Co najmniej 2 scenariusze przykładowe w obu formatach.

## Wymagane testy

- Unit: walidacja modeli, round-trip, złe typy, brak pól, zła długość terenu.
- Property: round-trip dla losowego tekstu.
- E2E: import/eksport przez GUI (Issue 08).

## Definition of Done

Wszystkie testy zielone; przykłady w obu formatach; DOMAIN_SPEC zawiera schemat.
