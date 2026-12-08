# Issue 09 — Wizualizacja symulacji i inspektor live

**Status:** zrobione (2026-12-08)

## Cel

Sterować symulacją w czasie rzeczywistym i wizualizować ruch, wykrycia, ogień, straty, dziennik oraz żywy stan jednostki.

## Zakres

- `api.py`: WebSocket, Hub, start/pause/step/reset/speed.
- `static/app.js`: zegar, przyciski, event log, efekty na mapie, sync inspektora.
- `tests/e2e/test_app.py` (przebieg walki).

## Zależności

Issue 04, 05, 06, 07.

## Kryteria akceptacji

- [x] Start/Pauza/Krok/Reset i regulacja prędkości.
- [x] Zegar symulacji i status.
- [x] Animacja pozycji, linie wykrycia/ognia, oznaczenia zniszczeń.
- [x] Dziennik chronologiczny z czasem i komunikatem.
- [x] Inspektor live: broń, amunicja, MPS, prędkość, status.
- [x] Deterministyczny seed w scenariuszu.

## Wymagane testy

- Unit: snapshot, determinizm, reset.
- E2E: start, detekcja/strzał, pauza, krok, reset, zerowy log po resecie.

## Definition of Done

E2E zielone; brak błędów konsoli; screenshot przebiegu.
