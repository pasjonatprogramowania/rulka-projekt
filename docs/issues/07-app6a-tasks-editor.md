# Issue 07 — APP-6A, znaki działań i edytor jednostki

**Status:** zrobione (2026-12-08)

## Cel

Renderować jednostki zgodnie z APP-6A, znaki działań taktycznych oraz umożliwić edycję struktury, wyposażenia i zadań myszą.

## Zakres

- `app.js`: `symbolSvg`, warstwa jednostek, trasy/łuki/groty, inspektor, tryby myszy.
- `index.html`/`style.css`: inspektor, toolrail, panel warstw.
- `api.py`: `POST/PATCH/DELETE /api/units`, `GET /api/routes`.
- `tests/e2e/test_app.py` (jednostki, broń, MPS, zadanie).

## Zależności

Issue 03, 06.

## Kryteria akceptacji

- [x] Ramka strony, rodzaj wojsk, szczebel, etykieta; SVG wektorowe.
- [x] Dodawanie własnych/ przeciwnika, wybór, drag, usuwanie z potwierdzeniem.
- [x] Edycja nazwy, strony, rodzaju, szczebla, 5 typów broni, amunicji, MPS.
- [x] Zadania: natarcie, obrona, marsz, rozmieszczenie — myszą.
- [x] Trasa A*, grot, łuk obrony, rejon rozmieszczenia, brak trasy.
- [x] Tryb kursora zawsze widoczny.

## Wymagane testy

- Unit: walidacja patchy jednostek.
- E2E: dodanie 2 stron, edycja, APP-6A, narysowanie natarcia, screenshot.

## Definition of Done

E2E zielone; DESIGN.md opisuje APP-6A; brak slopu.
