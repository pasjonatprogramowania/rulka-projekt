# PROGRESS — dziennik harnessu

## Status backlogu

| # | Issue | Status | Bramka |
|---|---|---|---|
| 01 | Bootstrap, DOMAIN_SPEC, ADR, harness | done | fast |
| 02 | Terrain, LOS, A* | done | fast + E2E |
| 03 | Units, equipment, JSON/XML | done | fast + E2E |
| 04 | Movement, speed, MPS | done | fast |
| 05 | DES, detection, destruction, reset | done | fast |
| 06 | OSM shell, layers, terrain painting | done | E2E |
| 07 | APP-6A, tactical graphics, editor | done | E2E |
| 08 | JSON/XML GUI + examples | done | E2E |
| 09 | Simulation visualization | done | E2E |
| 10 | Hardening, audit, README | done | full |

## Ostatnia bramka

```
uv run python scripts/verify.py --fast
ruff check: PASS
ruff format --check: PASS
mypy: PASS (9 plików)
pytest unit: PASS (64 testów)
WYNIK: 4/4
```

```
uv run python scripts/verify.py --full
ruff check: PASS
ruff format --check: PASS
mypy: PASS (9 plików)
pytest unit: PASS (64 testów)
pytest e2e: PASS (5 testów, Chromium)
WYNIK: 5/5
```

Detektor `/impeccable` na `index.html`, `style.css`, `app.js`: **0 znalezisk**.

## Niezależny review

- **Runda 1 (de7e9ca):** 2 Important, 5 Nit. Ważne: (1) zasięg ognia nie był sprawdzany per środek walki, (2) brak ADR formatu JSON/XML/terenu. Naprawione w 52b89dd: zasięg per środek + podział po celach w zasięgu, ADR 0003, LOS supercover DDA z narożnikami, walidacja zajętości kwadratu, jawne założenie rzutu celu, usunięcie nieprawdziwej deklaracji o teście λ_N, odrzucanie pustego <weapons>.
- **Runda 2 (52b89dd):** 1 Important + 2 Nit. Ważne: float-owy DDA gubił narożniki (LOS niesymetryczny). Naprawione: całkowitoliczbowe DDA (20 736/20 736 par zgodnych z dokładnym superpokryciem, 0 asymetrii), test symetrii, `split_rate` używany przez silnik, jawny brak uników jednostka-jednostka w DOMAIN_SPEC §9.10.
- **Runda 3 (dd954b8):** 0 Important, 2 Nit. Naprawione: `split_rate` w obu ścieżkach ognia oraz test `los_cells` względem dokładnego domkniętego superpokrycia dla wszystkich par 8×8.

## Design i audyt (2026-12-08)

- `DESIGN.md` przepisany na oficjalny format DESIGN.md (frontmatter tokenów + 8 sekcji), sidecar `.impeccable/design.json`.
- Detektor Impeccable: **0 znalezisk** po dodaniu pełnej palety do frontmattera.
- `scripts/ui_audit.py`: 5 viewportów, 0 błędów konsoli/sieci, 0 nieetykietowanych pól, 0 zbyt małych celów, 0 clippingu na 1024/1280/1440/1920; 9 przyciętych kontrolek na 390 px (P2, desktop-first).
- Ocena audytu: **15/20 Good**; P0 0, P1 0, P2 3, P3 2; raport `docs/audits/2026-12-08-ui-audit.md`.
- AGENTS.md rozszerzony o pełny cykl pracy, role, bramki, ADR, design, review i push.

## Decyzje

- **2026-12-08 — stack:** FastAPI + WebSocket + waniliowy Leaflet; Python jest jedynym źródłem logiki. ADR 0001.
- **2026-12-08 — silnik:** DES z kolejką priorytetową, epokami resetu i jednym `random.Random(seed)`. ADR 0002.
- **2026-12-08 — prędkość:** `D` = długość trasy; `v=0` po zakończeniu. Źródło nie definiuje `D`; założenie w DOMAIN_SPEC §3.1 i §9.
- **2026-12-08 — pz:** uproszczona macierz 5 typów × 3 klasy celu (soft/armor/heavy), edytowalna w scenariuszu.
- **2026-12-08 - kafle:** OSM bezpośrednio w Leaflet; proxy z cache i deterministyczny fallback SVG offline; testy E2E w trybie `TACTICAL_TILES=offline`. ADR 0004.
- **2026-12-08 - format i teren:** JSON/XML, LOS superpokryciem DDA, A* kosztem czasu; ADR 0003.
- **2026-12-08 - OSM:** bezpośrednie kafle Leaflet online, proxy/fallback offline, współrzędne 52,253497, 20,897119; ADR 0004.

## Clean-room

- Zbudowano wheel `dist/tactical_sim-0.1.0-py3-none-any.whl`.
- Instalacja w osobnym venv (Python 3.12) z koła: `/api/health` 200, `/` 200, `/api/examples` zwraca oba przykłady.
- Statyki Leaflet i pliki `data/*.json|xml` są w wheelu.

## Znane ograniczenia

- Single-user, brak autoryzacji; nie wystawiać poza localhost.
- Brak uzupełnień amunicji/MPS, ewakuacji, obszarowego ognia pośredniego.
- Brak uników jednostka-jednostka w ruchu; dwie jednostki mogą wspólnie zająć kwadrat (np. wspólny cel), ale nie prowadzą wtedy ognia.
- Moździerz ma LOS i zasięg, ale nie modeluje rozrzutu obszarowego z wykładu o ogniu pośrednim.
- Dziennik UI jest ograniczony do 300 ostatnich zdarzeń; pełny log jest w snapshocie.

## Dowody wizualne

- `tests/e2e/artifacts/01-warstwy-teren.png`
- `tests/e2e/artifacts/02-jednostki-zadanie.png`
- `tests/e2e/artifacts/03-import-eksport.png`
- `tests/e2e/artifacts/04-symulacja.png`
- `tests/e2e/artifacts/05-reset.png`
- `tests/e2e/artifacts/06-layout-1280.png`
- `tests/e2e/artifacts/07-layout-1920.png`
- `tests/e2e/artifacts/08-osm-online.png` (ręczny przebieg online z OSM)

## Następne kroki (poza zakresem)

- Uzupełnienia logistyczne i ewakuacja.
- Obszarowy ogień pośredni i macierz pz 5 × 5.
- Eksport wyników symulacji do CSV/PDF.
- Wielu użytkowników i trwałe sesje.
