# Issue 08 — Zapis/odczyt JSON/XML w GUI i przykłady

**Status:** zrobione (2026-12-08)

## Cel

Udostępnić pełny eksport/import scenariusza w GUI, walidację błędów i gotowe scenariusze jednym kliknięciem.

## Zakres

- `api.py`: `/api/scenario/export|import`, `/api/examples`.
- `static/app.js`: download/upload, wybór przykładu, empty state.
- `tactical_sim/data/*`.
- `tests/e2e/test_app.py` (round-trip przez UI).

## Zależności

Issue 03, 06.

## Kryteria akceptacji

- [x] Eksport JSON i XML z GUI.
- [x] Import z pliku; format z rozszerzenia; czytelny błąd.
- [x] Round-trip przez UI: nazwa, jednostki, teren bez zmian.
- [x] 2 przykłady dostępne jednym kliknięciem (JSON/XML).
- [x] Nowy scenariusz z potwierdzeniem; pusty stan z wyjściem.

## Wymagane testy

- Unit: round-trip, błędy.
- E2E: download JSON/XML, nowy, import, asercje stanu.

## Definition of Done

E2E zielone; przykłady w obu formatach; błędy bez dead-endów.
