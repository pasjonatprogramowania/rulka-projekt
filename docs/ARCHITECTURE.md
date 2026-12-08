# Architektura

```
przeglądarka (Leaflet + SVG + WebSocket)
        │  REST: scenariusz, jednostki, teren, import/eksport, kafle
        │  WS: start/pause/step/reset/speed + tick(state, event)
        ▼
FastAPI (tactical_sim/api.py)
        │
        ├── models.py        Pydantic: Scenario, Unit, WeaponType, Task, ModelParams
        ├── scenario_io.py   JSON/XML + walidacja + przykłady
        ├── terrain.py       Grid, LOS, A*
        ├── movement.py      v(d), las, średnia kroku
        ├── combat.py        mu, sigma, P_hit, pz
        └── engine.py        DES, kolejka, epoch/reset, seed, snapshot
```

## Przepływ edycji

1. UI wysyła intencję (np. `PATCH /api/units/{id}`).
2. API waliduje cały scenariusz przez Pydantic (nie tylko patch).
3. Hub resetuje symulację i broadcastuje stan.
4. UI odświeża warstwy i inspektor.

## Przepływ symulacji

1. `POST /ws/sim` — klient otrzymuje `init` ze snapshotem.
2. `start` → pętla `engine.step()` → `tick` z pełnym snapshotem i zdarzeniem.
3. Opóźnienie animacji zależy od `dt` zdarzenia i mnożnika prędkości.
4. `pause`/reset anulują pętlę; `step` wykonuje jedno zdarzenie.

## Granice

- Matematyka nie zna HTTP/UI; testuje się ją bez serwera.
- API nie zawiera wzorów; wywołuje moduły domenowe.
- JS nie liczy LOS/A*; tylko rysuje wynik z API.
- Scenariusz jest jedynym nośnikiem stanu między sesjami; symulacja jest odtwarzalna z niego i seeda.

## Decyzje

- `docs/adr/0001-python-fastapi-leaflet.md`
- `docs/adr/0002-des-engine-and-reset.md`
- `docs/adr/0003-scenario-format-and-terrain.md`
- `docs/adr/0004-osm-direct-tiles.md`

## Ograniczenia

- Single-user, brak autoryzacji; nie wystawiać publicznie.
- Brak uzupełnień, ewakuacji, ognia pośredniego obszarowego.
- Kafle OSM podlegają polityce dostawcy; cache i fallback są lokalne.
