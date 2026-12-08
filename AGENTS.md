# AGENTS.md - kontrakt pracy i workflow projektu

Plik kanoniczny: AGENTS.md (w rozmowach nazywany agent.md). Repozytorium: rulka-projekt.
Remote: https://github.com/pasjonatprogramowania/rulka-projekt. Główna gałąź: master.

Ten dokument jest wiążący dla każdego agenta i człowieka. Opisuje nie tylko zasady, ale pełny, powtarzalny workflow: od wyboru issue, przez TDD, weryfikację, review i audyt, do commita i pusha. Jeśli reguła koliduje z materiałem źródłowym lub bezpieczeństwem, zatrzymaj pracę i opisz konflikt zamiast zgadywać.

## 1. Cel produktu i źródła prawdy

Aplikacja Python do edycji scenariusza taktycznego, zobrazowania sytuacji na mapie OSM i dyskretno-zdarzeniowej symulacji walki. Wymagania funkcjonalne: Zadanie projektowe-new.pdf. Matematyka: docs/DOMAIN_SPEC.md, wyprowadzona z model_walki-projekt_2026.pdf i Wykładów 1-3. Wizualność: DESIGN.md. Decyzje architektoniczne: docs/adr/. Backlog: docs/issues/ i GitHub Issues.

Kolejność źródeł prawdy:
1. Materiały źródłowe PDF/PPT w katalogu głównym.
2. docs/DOMAIN_SPEC.md (wzory, parametry, jawne założenia).
3. DESIGN.md (tokeny i reguły wizualne).
4. AGENTS.md (proces i bramki).
5. docs/PROGRESS.md (historia decyzji i wyników).
6. docs/adr/ (decyzje architektoniczne).

Nie zmieniaj wzoru matematycznego bez jednoczesnej aktualizacji DOMAIN_SPEC.md i testu. Nie zmieniaj palety bez aktualizacji DESIGN.md i strony .impeccable/design.json.

## 2. Stack i środowisko

- Python 3.11+ (projekt testowany na 3.12).
- FastAPI + uvicorn + Pydantic v2.
- Waniliowy JavaScript + Leaflet 1.9.4 vendorowany lokalnie.
- pytest, hypothesis, mypy, ruff.
- Playwright + pytest-playwright dla E2E.
- uv jako menedżer środowiska; venv nie jest commitowany.
- Windows PowerShell jest głównym shelllem; ścieżki mogą zawierać spacje.

Instalacja:
    uv sync --python 3.12 --extra dev
    uv run playwright install chromium

Uruchomienie:
    uv run python -m tactical_sim
    uv run python -m tactical_sim --no-browser --port 8000
    uv run tactical-sim --no-browser

Tryb offline/testowy:
    $env:TACTICAL_TILES="offline"
    uv run python -m tactical_sim

## 3. Mapa repozytorium

- tactical_sim/models.py - Pydantic: Scenario, Unit, WeaponType, Task, Resource, ModelParams; walidacja; 5 typów środków walki.
- tactical_sim/terrain.py - Grid, passable, LOS supercover DDA, A*.
- tactical_sim/movement.py - v(d), las 0.25*v0, średnia dwóch kwadratów, MPS.
- tactical_sim/combat.py - mu(j,r), sigma(r), P_hit, pz, split_rate.
- tactical_sim/engine.py - DES, kolejka, epoki resetu, amunicja, zniszczenia, snapshot.
- tactical_sim/scenario_io.py - JSON/XML, walidacja, round-trip, przykłady.
- tactical_sim/api.py - REST, WebSocket, /api/config, proxy/fallback kafli, statyki.
- tactical_sim/static/index.html - struktura UI, h1, landmarki, panele.
- tactical_sim/static/style.css - tokeny CSS, layout, komponenty.
- tactical_sim/static/app.js - Leaflet, warstwy, APP-6A, inspektor, dziennik, tryby myszy.
- tactical_sim/data/ - dwa scenariusze w JSON i XML.
- tests/ - testy jednostkowe i property-based.
- tests/e2e/ - Playwright, bramka czystości runtime, zrzuty ekranu.
- scripts/verify.py - bramka fast/full.
- scripts/make_examples.py - jedyne źródło przykładów.
- scripts/ui_audit.py - powtarzalny audyt 5 viewportów, runtime-audit.json.
- docs/DOMAIN_SPEC.md - wzory i parametry.
- docs/adr/ - ADR 0001-0004.
- docs/issues/ - dokładnie 10 issues.
- docs/audits/ - raport UI, detector.json, runtime-audit.json, artefakty.
- docs/PROGRESS.md - dziennik i ostatnia bramka.
- PRODUCT.md - kontekst produktu.
- DESIGN.md - oficjalny format DESIGN.md z frontmatterem tokenów.

## 4. Stan bazowy (2026-12-08)

Head po pracach nad mapą: f95237a. Bramka: verify.py --full = 5/5; pytest unit = 64; pytest e2e = 5; detector = 0 po dodaniu palety do DESIGN.md. GitHub Issues: 10 otwartych, numeracja #1, #4, #6, #8, #10, #12, #14, #16, #18, #20. Nie zakładaj, że liczby issue są ciągłe; mapowanie jest w sekcji 12.

Mapa referencyjna: 52,253497, 20,897119 (Warszawa-Bemowo), jako środek domyślnej mapy 24x16 i obu przykładów. OSM jest ładowany bezpośrednio w Leaflet online; proxy i fallback SVG działają offline.

## 5. Role i delegacja

Orchestrator: prowadzi issue, pilnuje zakresu, uruchamia bramki i aktualizuje PROGRESS. Nie implementuje i nie recenzuje tego samego fragmentu w tej samej rundzie.

Domain agent: wzory, scenariusz, A*/LOS, DES, serializacja. Czyta DOMAIN_SPEC i źródła. Nie dotyka CSS/JS poza niezbędnym kontraktem API.

GUI agent: /impeccable, DESIGN.md, komponenty, APP-6A, stany, E2E wizualne. Nie wymyśla matematyki; korzysta z API.

Test agent: najpierw testy RED; property-based dla formuł; E2E dla przepływów; nie osłabia asercji.

Reviewer: świeży kontekst, read-only, REVIEW.md, diff i dowody. Nie edytuje plików. Zgłasza Important/Nit z file:line. Nie widzi wcześniejszych ocen autora.

Zasada izolacji: subagent dostaje pełny kontekst zadania i listę plików. Nie uruchamiaj dwóch agentów na tych samych plikach. Wynik subagenta traktuj jak propozycję; weryfikuj bramką.

## 6. Cykl issue - od planu do pusha

### Faza 0 - Wejście

1. Odczytaj PRODUCT.md, DOMAIN_SPEC.md, DESIGN.md, REVIEW.md, docs/PROGRESS.md i wybrane issue.
2. Sprawdź git status; working tree musi być czysty albo świadomie odizolowany.
3. Uruchom verify.py --fast jako baseline. Jeśli czerwony, nie zaczynaj feature; opisz blokadę.
4. Wybierz jedno issue. Nie łącz dwóch niezależnych celów w jednym commicie.

### Faza 1 - Plan i kontrakt

Zapisz w issue lub roboczym planie:
- Cel jednym zdaniem i mierzalne kryteria akceptacji.
- Dokładną listę plików, które zmienisz.
- Testy, które powstaną najpierw (unit/property/E2E).
- Zależności i ryzyka (dane, API, UI, matematyka).
- Definition of Done i dowody, które zbierzesz.
- Czy potrzebny jest ADR (nowy format, framework, protokół, silnik, granica modułów).

Jeśli wymaganie jest niejednoznaczne: przyjmij najmniejsze sensowne założenie, zapisz je w DOMAIN_SPEC.md i w issue; nie zgaduj parametrów.

### Faza 2 - RED

1. Napisz test, który pada z właściwego powodu.
2. Uruchom tylko targeted test; potwierdź RED.
3. Nie pisz implementacji przed testem, chyba że zmiana jest czysto dokumentacyjna.
4. Dla GUI użyj Playwright i prawdziwego procesu; nie mockuj Leaflet, chyba że testujesz fallback sieci.

### Faza 3 - GREEN

1. Najmniejsza zmiana, która spełnia test i kryteria.
2. Trzymaj logikę domenową w Pythonie; JS tylko renderuje i wysyła intencje.
3. Nie dodawaj abstrakcji na zapas; trzecie użycie jest progiem.
4. Waliduj na granicy zaufania: JSON/XML, REST, WS, kafle.
5. Zachowaj kontrakty: nazwy pól, format XML, seed, reset, API.

### Faza 4 - REFACTOR i bramka fast

1. Usuń duplikację wprowadzoną przez zmianę; nie refaktoruj sąsiedniego kodu.
2. Uruchom:
    uv run ruff check .
    uv run ruff format --check .
    uv run mypy tactical_sim
    uv run pytest -q -m "not e2e"
   albo jedną komendą:
    uv run python scripts/verify.py --fast
3. Jeśli mypy/ruff zgłasza problem, napraw źródło, nie wyciszaj.
4. Limit 3 rund na ten sam błąd; potem RCA i raport blokady.

### Faza 5 - E2E i live

1. Dla zmian backendu uruchom żywy proces i sprawdź endpointy.
2. Dla zmian GUI uruchom:
    uv run python scripts/verify.py --full
   Bramka startuje prawdziwy proces Pythona i Chromium.
3. Dla zmian UI wykonaj dodatkowo:
    uv run python scripts/ui_audit.py
   i obejrzyj artifacts/ui-1280x800.png, ui-1920x1080.png, ui-390x844.png.
4. Sprawdź: 0 błędów konsoli, 0 HTTP >=400 w normalnym przepływie, brak poziomego overflow na 1024+.
5. Zapisz zrzuty i wynik w docs/PROGRESS.md.

### Faza 6 - Niezależny review

1. Spawnij reviewer w świeżym kontekście; podaj commit SHA/range, REVIEW.md, DOMAIN_SPEC.md.
2. Reviewer jest read-only; nie edytuje plików i nie zmienia kryteriów.
3. Otrzymujesz znaleziska Important/Nit z file:line. Weryfikuj każde w kodzie, nie przyjmuj automatycznie.
4. Popraw Important i uzasadnione Nit; odrzucenie uzasadnij.
5. Re-review tylko nowego diffu + wcześniejszych znalezisk; bez powtarzania zamkniętych punktów.
6. Limit 3 rund review; po trzeciej bez zamknięcia Important zatrzymaj i eskaluj.

### Faza 7 - Commit i push

1. Upewnij się, że working tree zawiera tylko zamierzone pliki; usuń logi i artefakty tymczasowe.
2. git add konkretne pliki; nie git add -A na ślepo.
3. Commit message: typ(scope): krótki cel; w treści co/why; stopka:
    Verified: ruff, mypy, pytest-unit (N), pytest-e2e (N), impeccable detect (0)
4. Jeden commit = jeden logiczny zakres. Nie mieszaj dokumentacji z feature, chyba że dokument jest częścią kontraktu.
5. Push:
    git push origin master
   dla zmian na branchu: git push -u origin issue/<nr>-<slug>
6. Zaktualizuj GitHub Issue: komentarz z wynikiem bramki i linkiem do commita; zamknij dopiero po DoD.
7. Zaktualizuj docs/PROGRESS.md i ewentualnie docs/issues/NN.

### Faza 8 - Domknięcie

- Issue ma status done tylko gdy bramka --full jest zielona i dowody są w repo.
- PROGRESS zawiera datę, wynik, decyzje, znane ograniczenia.
- ADR dodany, jeśli zmiana dotyczy architektury.
- Design/audyt zaktualizowane, jeśli zmiana dotyczy GUI.
- Remote zawiera commit; lokalny working tree czysty.

## 7. Bramki jakości

Fast (working loop):
    uv run python scripts/verify.py --fast
Zawiera ruff check, ruff format --check, mypy tactical_sim, pytest -m "not e2e".

Full (przed commitem z GUI/integracją):
    uv run python scripts/verify.py --full
Zawiera fast + pytest -m e2e na żywym procesie i Chromium.

UI audit:
    uv run python scripts/ui_audit.py
Zapisuje docs/audits/runtime-audit.json i zrzuty 1280/1440/1920/1024/390.

Detector:
    C:/Users/pawel/.config/opencode/skills/impeccable/scripts/impeccable.cmd detect --json tactical_sim/static/index.html tactical_sim/static/style.css tactical_sim/static/app.js
Wynik musi być [] albo każdy finding ma świadome, opisane uzasadnienie.

Bramka czystości runtime: 0 błędów konsoli, 0 pageerror, 0 odpowiedzi HTTP >=400, 0 nieetykietowanych pól, 0 zbyt małych celów dotykowych w scope desktop.

## 8. Testy - strategia

- E2E pierwsze dla przepływów użytkownika: warstwy, malowanie, jednostki, JSON/XML, symulacja, reset.
- Unit dla wzorów, walidacji, A*, LOS, prędkości, pz, amunicji, MPS.
- Property-based: P_hit w [0,1] i monotoniczny, A* poprawny, round-trip JSON/XML, LOS symetryczny i zgodny z dokładnym superpokryciem.
- Differential/oracle: A* vs Dijkstra, serializacja JSON vs XML.
- Nie mockuj domeny; mock tylko granicy sieci, jeśli testujesz fallback.
- Nie dodawaj sleepów maskujących race; używaj wait_for_function/expect.
- Nie usuwaj ani nie wyciszaj testów, nie zmieniaj kryteriów pod commit.

Aktualny zakres: 64 unit + 5 E2E; przy każdej zmianie zaktualizuj liczbę w PROGRESS.

## 9. Design i /impeccable

Przed każdą zmianą GUI:
1. Uruchom impeccable context.
2. Przeczytaj DESIGN.md i PRODUCT.md.
3. Załaduj /impeccable; dla nowej powierzchni new-work/operate, dla audytu audit.md.
4. Nie zmieniaj palety bez aktualizacji frontmattera DESIGN.md i .impeccable/design.json.
5. Po zmianie: detector, ui_audit.py, zrzuty 1280/1920/390.
6. Zapisz raport w docs/audits/ (nowa data), zaktualizuj README audytów.

Zasady wizualne: mapa centrum, amber tylko primary/active, błękit/czerwień tylko strony, zero gradientów/glow/KPI-kart/emoji, minimum 11 px tekstu funkcjonalnego, 12 px treści, APP-6A wektorowe.

DESIGN.md używa oficjalnego formatu: frontmatter tokenów + 8 sekcji (Overview, Colors, Typography, Layout, Elevation & Depth, Shapes, Components, Do's and Don'ts). Tokeny są normatywne; proza wyjaśnia zastosowanie. Sidecar .impeccable/design.json niesie cienie, motion, breakpointy i komponenty, których schemat frontmattera nie mieści.

## 10. Domena i matematyka

- mu(j,r) = mu_ref * (Pow(j)/Pow_ref)^2 * (r_ref/r)^2; czas do wykrycia Exp(mu).
- P_hit = (2*Phi(W/(2*sigma_s))-1) * (2*Phi(H/(2*sigma_w))-1); sigma rośnie z r.
- pz(i,j) dla klas soft/armor/heavy; zniszczenie zmniejsza liczbę środków.
- Ogień per środek walki: tylko cele w zasięgu tego środka; lambda_s * count / N_in_range.
- Reset procesu po ruchu dowolnej jednostki: epoch, unieważnienie zdarzeń, czyszczenie detekcji, ponowne planowanie.
- Prędkość: v(d)=v0+(v_max-v_min)*d/D dla d<=D; 0 poza trasą; las 0.25*v0; średnia dwóch kwadratów.
- Seed jest jedynym źródłem losowości; ten sam seed = ten sam log.
- Każde odstępstwo: DOMAIN_SPEC.md sekcja 9 i test.

## 11. Bezpieczeństwo i granice zaufania

- Aplikacja lokalna, single-user, bez autoryzacji; nie wystawiać publicznie.
- Każdy import JSON/XML walidowany Pydantic/ElementTree; odrzucaj nieznane elementy i puste sekcje.
- Brak eval, brak wykonywania kodu z plików, brak path traversal w przykładach.
- Proxy kafli tylko dla walidowanych z/ x/ y; bez SSRF.
- Nazwy jednostek i zdarzenia renderowane jako text/escapeHtml; bez wstrzykiwania HTML.
- Nie loguj sekretów; nie commituj .env, tokenów, cache.

## 12. Git, GitHub i issue

Remote istnieje. Kanoniczne GitHub Issues (10):
- #1 - Issue 01 Bootstrap, DOMAIN_SPEC, ADR, harness
- #4 - Issue 02 Terrain, LOS, A*
- #6 - Issue 03 Units, equipment, JSON/XML
- #8 - Issue 04 Movement, speed, MPS
- #10 - Issue 05 DES, detection, destruction, reset
- #12 - Issue 06 OSM shell, layers, terrain painting
- #14 - Issue 07 APP-6A, tactical graphics, editor
- #16 - Issue 08 JSON/XML GUI + examples
- #18 - Issue 09 Simulation visualization
- #20 - Issue 10 Hardening, audit, README

Pliki docs/issues/01-10 są źródłem treści; numery GitHub nie muszą być ciągłe. Nie twórz nowych issues poza limitem 10 bez usunięcia/zamknięcia innego.

Gałęzie: dla nowej pracy issue/<numer>-<slug>; małe dokumentacyjne zmiany mogą iść bezpośrednio na master, jeśli bramka jest zielona. Przed commitem sprawdź git status i git diff --check. Po pushu zweryfikuj git status -sb.

## 13. Dokumentacja obowiązkowa

- README.md - uruchomienie, testy, przykłady, ograniczenia.
- docs/DOMAIN_SPEC.md - wzory, parametry, założenia.
- DESIGN.md - tokeny i reguły wizualne (oficjalny format).
- .impeccable/design.json - sidecar tokenów.
- docs/adr/NNNN-*.md - każda decyzja architektoniczna.
- docs/audits/README.md + raport z datą + runtime-audit.json + detector.json + zrzuty.
- docs/PROGRESS.md - status, decyzje, bramki, znane ograniczenia.
- docs/issues/01-10 - zakres, zależności, kryteria, testy, DoD.
- AGENTS.md - ten workflow.

## 14. Definition of Ready / Done

Ready: issue ma cel, zakres plików, zależności, mierzalne kryteria, testy i ryzyka; źródła domenowe są dostępne; baseline fast jest zielony.

Done:
- Kryteria issue spełnione.
- Testy RED->GREEN, unit + E2E, bez skip/sleep.
- verify.py --full 5/5 (lub fast dla czystej dokumentacji).
- Detector 0 lub uzasadnione findings.
- UI audit bez P0/P1 w scope; P2/P3 opisane.
- Brak błędów konsoli/HTTP w normalnym przepływie.
- ADR dodany, jeśli dotyczy architektury.
- DESIGN.md/PROGRESS/audit zaktualizowane.
- Commit z Verified, push, issue zamknięte.

## 15. Incident i limit 3 rund

Jeśli ten sam błąd/test/review nie zamyka się po 3 rundach:
1. Stop.
2. Zapisz hipotezy i dowody (log, test, diff).
3. Wskaż root cause albo brak danych.
4. Nie zmieniaj losowo kodu; zaproponuj rollback lub eksperyment.
5. Zaktualizuj PROGRESS i poproś człowieka o decyzję, jeśli blokada jest produktowa.

## 16. Znane ograniczenia

- Single-user, brak auth; nie wystawiać publicznie.
- Brak uzupełnień amunicji/MPS, ewakuacji, obszarowego ognia pośredniego.
- Pow(j) = W*H; brak rzutu zależnego od kierunku (DOMAIN_SPEC §9.6).
- Brak uników jednostka-jednostka; wspólny kwadrat możliwy, para nie strzela (DOMAIN_SPEC §9.10).
- Mapa desktop-first; 390 px clipping (audyt P2).
- Pełny snapshot/log przy ticku; do optymalizacji (P2).
- Część palety w JS; do przeniesienia do tokenów (P2).

## 17. Szybka checklista startowa

    git status
    uv run python scripts/verify.py --fast
    # wybierz issue i zapisz plan
    # RED test
    uv run pytest -q tests/test_....py
    # GREEN implementacja
    uv run python scripts/verify.py --full
    uv run python scripts/ui_audit.py        # dla GUI
    # detector dla GUI
    # review w świeżym kontekście
    # poprawki + verify --full
    git add <pliki>
    git commit -m "..." -m "Verified: ..."
    git push origin master
    # komentarz/zamknięcie GitHub Issue + PROGRESS

## 18. Czego nie robić

- Nie zgaduj wzorów ani parametrów.
- Nie omijaj walidacji i nie wyciszaj mypy/ruff.
- Nie usuwaj testów, nie dodawaj skip bez powodu.
- Nie zmieniaj REVIEW.md pod bieżący commit.
- Nie mieszaj niepowiązanych refaktorów z feature.
- Nie commituj sekretów, logów, cache, .venv, dist.
- Nie dodawaj zależności bez uzasadnienia i ADR, jeśli zmienia architekturę.
- Nie buduj dashboardu/KPI-kart wokół mapy.
- Nie oznaczaj done bez świeżej bramki.
