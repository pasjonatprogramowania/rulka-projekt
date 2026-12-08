# Issue 06 — Szablon mapy OSM, warstwy i malowanie terenu

**Status:** zrobione (2026-12-08)

## Cel

Zbudować aplikację mapową z OSM i fallbackiem offline, pięcioma warstwami z opacity oraz malowaniem lasu/wody/terenu otwartego myszą.

## Zakres

- `api.py`: `/api/tiles`, REST scenariusza/terenu, statyki.
- `static/index.html`, `style.css`, `app.js`; vendor Leaflet.
- `tests/e2e/test_app.py` (warstwy, malowanie).

## Zależności

Issue 01, 02, 03.

## Kryteria akceptacji

- [x] OSM bezpośrednio w Leaflet online + proxy/fallback offline (SVG).
- [x] 5 warstw: OSM, siatka, jednostki, działania, zdarzenia; checkbox + opacity.
- [x] Mapa z pan/zoom i współrzędnymi geograficznymi (odczyt kursora).
- [x] Malowanie terenu myszą; natychmiastowa wizualizacja przejezdności.
- [x] Mapa dominuje ekran; panele są nakładkami.
- [x] Brak błędów konsoli/HTTP w normalnym przepływie.

## Wymagane testy

- Unit: walidacja zmian terenu.
- E2E: przełączanie warstw, malowanie, odczyt API, screenshot.

## Definition of Done

E2E zielone; DESIGN.md opisuje system; fallback działa bez sieci.
