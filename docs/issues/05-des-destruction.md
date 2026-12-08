# Issue 05 — DES, wykrywanie, trafienie i zniszczenie

**Status:** zrobione (2026-12-08)

## Cel

Zaimplementować dyskretno-zdarzeniowy proces niszczenia: wykrycie → strzał → trafienie/zniszczenie, z resetem po ruchu dowolnej jednostki i deterministycznym seedem.

## Zakres

- `combat.py`: `mu`, `sigma`, `P_hit`, `pz`, podział intensywności.
- `engine.py`: kolejka, epoki, detekcje, ogień, amunicja, zniszczenia, snapshot.
- `tests/test_combat.py`, `tests/test_engine.py`, `tests/test_properties.py`.

## Zależności

Issue 02, 03, 04.

## Kryteria akceptacji

- [x] `mu(j,r) = mu_ref*(Pow/Pow_ref)^2*(r_ref/r)^2`.
- [x] Czas do wykrycia z rozkładu wykładniczego.
- [x] `P_hit` z 2D normalnego i wzoru `Φ`; monotoniczność względem zasięgu/rozmiaru.
- [x] `pz(i,j)`; zniszczenie zmniejsza liczbę środków walki.
- [x] `λ_s` dzielone na wykryte cele; amunicja schodzi.
- [x] **Reset procesu po ruchu dowolnej jednostki** — test regresyjny.
- [x] Ten sam seed = identyczny log; inny seed = inny przebieg.
- [x] Brak amunicji/MPS blokuje odpowiednio ogień/ruch.

## Wymagane testy

- Unit: wzory, reset, determinizm, amunicja, MPS, brak LOS przez las.
- Property: `P_hit` w [0,1] i monotoniczny.
- E2E: detekcje, strzały, zniszczenia w dzienniku (Issue 09).

## Definition of Done

Testy zielone; DOMAIN_SPEC zawiera założenia i relację `λ_N`; ADR 0002.
