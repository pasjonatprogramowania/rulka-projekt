# Issue 04 — Przemieszczanie, prędkość i A*

**Status:** zrobione (2026-12-08)

## Cel

Wyznaczać trasę A* z kosztem czasu i realizować ruch z prędkością zależną od terenu, średnią dwóch kwadratów, oraz zużyciem MPS.

## Zakres

- `movement.py`: `open_speed_kmh`, `cell_speed_kmh`, `step_speed_kmh`, `step_time_s`.
- `terrain.py`: koszt A*.
- `engine.py`: zdarzenia `task_start`, `move`, `arrived`, `blocked_mps`.
- `tests/test_movement.py`, `test_engine.py`.

## Zależności

Issue 02, 03.

## Kryteria akceptacji

- [x] `v(d)` rośnie od `v0` do `v_max` na trasie; `0` poza trasą.
- [x] Las daje `0.25*v0`; woda blokuje ruch.
- [x] Przejście między kwadratami używa średniej arytmetycznej.
- [x] Czas zdarzenia zależy od prędkości i długości kroku.
- [x] MPS maleje; brak MPS blokuje ruch i jest widoczny w statusie/dzienniku.
- [x] A* preferuje szybszy teren.

## Wymagane testy

- Unit: wzór prędkości, las, średnia, czas, MPS, brak trasy.
- Property: poprawność ścieżki A*.
- E2E: ruch jednostek po trasie (Issue 09).

## Definition of Done

Testy zielone; DOMAIN_SPEC opisuje interpretację `D`; brak regresji.
