# Symulacja taktyczna — model walki Rulki

Interaktywna aplikacja Python do zobrazowania sytuacji taktycznej i dyskretno-zdarzeniowej symulacji walki na sieci kwadratów 200 m, z podkładem OpenStreetMap, symbolami APP-6A i zapisem scenariusza w JSON/XML.

![Mapa OSM w Warszawie pod siatką taktyczną](tests/e2e/artifacts/08-osm-online.png)

## Wymagania

- Python 3.11+ (testowane na 3.12),
- [uv](https://docs.astral.sh/uv/) (zalecane) lub `venv` + `pip`,
- przeglądarka Chromium do testów E2E (opcjonalnie).

## Uruchomienie

```powershell
uv sync --python 3.12 --extra dev
uv run python -m tactical_sim
```

Aplikacja otworzy `http://127.0.0.1:8000/`. Bez automatycznego otwierania przeglądarki:

```powershell
uv run python -m tactical_sim --no-browser --port 8000
# albo po instalacji:
uv run tactical-sim --no-browser
```

Tryb offline kafli (testy, brak sieci):

```powershell
$env:TACTICAL_TILES="offline"; uv run python -m tactical_sim
```

## Co jest w środku

| Wymaganie | Realizacja |
|---|---|
| 1. edycja scenariusza | jednostki, 5 typów środków walki, amunicja, MPS, zadania, teren |
| 2. edycja GUI | mapa Leaflet, malowanie terenu, drag & drop, inspektor |
| 3. JSON/XML | eksport/import z walidacją i bezstratnym round-tripem |
| 4. symulacja | DES: A*, prędkość, wykrywanie, ogień, zniszczenia |
| 5. wizualizacja | warstwa zdarzeń, dziennik, zegar, inspektor live |
| 6. OSM i warstwy | 5 warstw z opacity + OSM bezpośrednio + proxy/fallback offline |
| 7. APP-6A | ramka strony, rodzaj wojsk, szczebel, etykieta (SVG) |
| 8. działania | natarcie, obrona, marsz, rozmieszczenie |
| 9. mysz | tryby kursora, malowanie, przesuwanie, rysowanie zadań |
| 10. siatka | kolory terenu, legenda, przejezdność |

## Pierwsze kroki

1. `Warstwy` → sprawdź podkład OSM, siatkę i legendę.
2. `Las` / `Woda` / `Otwarty` → maluj teren kliknięciem lub przeciąganiem.
3. `Własna` / `Przeciwnik` → wstaw jednostkę, potem edytuj ją w inspektorze.
4. `Natarcie` / `Obrona` / `Marsz` / `Rozmieszczenie` → wskaż cel na mapie.
5. `Zapisz JSON` / `Zapisz XML`; `Wczytaj plik`; `Wczytaj przykład`.
6. `Uruchom`, `Pauza`, `Krok`, `Reset`; prędkość 1×–20×.

## Scenariusze przykładowe

W `tactical_sim/data/`:

- `przyklad-1.json`, `przyklad-1.xml` — „Przełamanie na Bemowie”, 30×20, jezioro, pasy lasu, 8 jednostek; środek mapy 52,253497, 20,897119.
- `przyklad-2.json`, `przyklad-2.xml` — „Bliskie starcie”, 16×12, szybki test wykrywania i ognia.

Oba są dostępne w GUI z listy „Wczytaj przykład” i przez `GET /api/examples`. Generator: `uv run python scripts/make_examples.py`.

## Model

Skrót:

- `mu(j,r) = mu_ref * (Pow(j)/Pow_ref)^2 * (r_ref/r)^2`, czas do wykrycia `Exp(mu)`.
- `P_hit = (2Φ(W/2σ_s)-1)(2Φ(H/2σ_w)-1)`, `σ` rośnie liniowo z zasięgiem.
- `pz(i,j)` — macierz typ środka × klasa celu.
- Ogień: `λ_s` na typ, dzielone równomiernie na wykryte cele; amunicja −1 na strzał.
- Ruch: `v(d)=v0+(v_max−v_min)d/D`, las `0.25v0`, średnia dwóch kwadratów, MPS na km.
- **Każdy ruch resetuje proces niszczenia** (epoka, unieważnienie zdarzeń, ponowne wykrywanie).
- Seed w scenariuszu → identyczny przebieg.

Pełne wzory, parametry i założenia: `docs/DOMAIN_SPEC.md`.

## Weryfikacja

```powershell
uv run python scripts/verify.py --fast   # ruff + format + mypy + pytest (unit)
uv run playwright install chromium       # raz, dla E2E
uv run python scripts/verify.py --full   # + pytest tests/e2e
```

Bramka `--full` uruchamia prawdziwy proces Pythona i Chromium. Testy E2E sprawdzają warstwy, malowanie, dodawanie i edycję jednostek, APP-6A, zadania, round-trip JSON/XML, Play/Pause/Step/Reset oraz zerowy log po resecie. Wymagana jest czysta konsola JS i brak HTTP ≥ 400.

Zrzuty ekranu: `tests/e2e/artifacts/` (m.in. `01-warstwy-teren.png`, `02-jednostki-zadanie.png`, `04-symulacja.png`).

## Audyty i dokumentacja wizualna

- `DESIGN.md` — oficjalny format tokenów (frontmatter) + 8 sekcji systemu.
- `.impeccable/design.json` — sidecar tokenów, cieni, motion i breakpointów.
- `docs/audits/README.md` — indeks audytów i zrzutów.
- `docs/audits/2026-12-08-ui-audit.md` — raport 15/20 Good, 0 P0/P1, 3 P2, 2 P3.
- `docs/audits/runtime-audit.json` — 5 viewportów, 0 błędów konsoli/sieci, 0 nieetykietowanych pól, 0 clippingu na 1024+.
- `docs/audits/detector.json` — detektor Impeccable: 0 znalezisk.

## Struktura

```
tactical_sim/
  models.py        modele i walidacja
  terrain.py       siatka, LOS, A*
  movement.py      prędkość, las, MPS
  combat.py        wykrywanie, P_hit, pz
  engine.py        DES, reset, seed
  scenario_io.py   JSON/XML
  api.py           FastAPI, WS, kafle
  static/          Leaflet + APP-6A + UI
  data/            przykłady JSON/XML
tests/             unit + property
tests/e2e/         Playwright + zrzuty
docs/              DOMAIN_SPEC, DESIGN, ADR, issues, PROGRESS
scripts/           verify.py, make_examples.py
```

## Decyzje i ograniczenia

- FastAPI + Leaflet + WebSocket, cała matematyka w Pythonie: `docs/adr/0001-python-fastapi-leaflet.md`.
- Silnik DES i reset przez epoki: `docs/adr/0002-des-engine-and-reset.md`.
- Format JSON/XML, LOS i A*: `docs/adr/0003-scenario-format-and-terrain.md`.
- OSM bezpośrednio w Leaflet + fallback: `docs/adr/0004-osm-direct-tiles.md`.
- Interpretacja `D` jako długości trasy oraz inne założenia: `docs/DOMAIN_SPEC.md` §9.
- Aplikacja jest lokalna, single-user, bez autoryzacji — nie wystawiać publicznie.
- Brak uzupełnień amunicji/MPS, ewakuacji i obszarowego ognia pośredniego.
- Kafle OSM są pobierane bezpośrednio w przeglądarce; proxy i deterministyczny fallback działają bez sieci.

## Materiały źródłowe

`Zadanie projektowe-new.pdf`, `model_walki-projekt_2026.pdf`, `Wykład 1. Procesy podstawowe V2.pptx`, `Wykład 2. Stochastyczne modele walki_v1.ppt`, `Wykład 3. Deterministyczne modele walki_v1.ppt` — pozostają w katalogu głównym jako źródło wymagań.
