# Issue 02 — Model terenu, przejezdność i LOS

**Status:** zrobione (2026-12-08)

## Cel

Zaimplementować sieć kwadratów z typami terenu, blokowaniem ruchu przez wodę, blokowaniem LOS przez las oraz testy przypadków brzegowych.

## Zakres

- `tactical_sim/terrain.py`: `Grid`, `passable`, `los_cells`, `has_los`, sąsiedzi, A*.
- `tactical_sim/models.py`: `Terrain`, `MapConfig`, walidacja długości terenu.
- `tests/test_terrain.py`, `tests/test_properties.py`.

## Zależności

Issue 01.

## Kryteria akceptacji

- [x] Woda blokuje ruch, ale nie LOS.
- [x] Las blokuje LOS (także na skosie i na krawędziach).
- [x] A* omija wodę, preferuje teren otwarty i zwraca `None` bez trasy.
- [x] Diagonalny ruch nie ścina narożnika wody.
- [x] Siatka jest edytowalna przez API/GUI (Issue 06).

## Wymagane testy

- Unit: LOS, przejezdność, A*, brak trasy, skos, koszt.
- Property: ścieżka A* zawsze poprawna dla losowych przeszkód.
- E2E: malowanie lasu/wody i odczyt scenariusza (Issue 06).

## Definition of Done

Testy zielone; DOMAIN_SPEC opisuje LOS i przejezdność; brak regresji.
