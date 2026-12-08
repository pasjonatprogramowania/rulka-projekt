# REVIEW.md — niezależny przegląd (read-only)

Reviewer czyta ten plik z gałęzi bazowej, nie z working tree. Ocenia wyłącznie diff i dowody. Nie modyfikuje kodu. Każde znalezisko: `Important | Nit | Pre-existing`, `file:line`, jedno zdanie uzasadnienia. Maks. 5 nitów.

## 1. Poprawność domenowa

- [ ] Wzory w kodzie są zgodne z `docs/DOMAIN_SPEC.md` i materiałami źródłowymi (PDF/PPT).
- [ ] `mu(j,r)` ma skalowanie `(Pow/Pow_ref)^2` i `(r_ref/r)^2`.
- [ ] `P_hit` odpowiada independent 2D normal i wzorowi z `Φ`/`erf`; argumenty `W/(2σ)`, `H/(2σ)`.
- [ ] `σ` zależy od zasięgu, nie jest stałe.
- [ ] `pz(i,j)` jest w [0,1] i ma sens dla klasy celu.
- [ ] `λ` jest dzielone równomiernie na wykryte cele; amunicja schodzi przy strzale.
- [ ] Prędkość: `v(d)` dla `d<=D`, `0` dla `d>D`, las `0.25*v0`, średnia dwóch kwadratów.
- [ ] A* omija wodę, preferuje teren otwarty, zwraca `None` przy braku trasy.
- [ ] LOS blokuje las, woda nie blokuje; przypadek skosu i krawędzi.
- [ ] **Reset procesu niszczenia po ruchu dowolnej jednostki** — test istnieje i przechodzi.

## 2. Regresje i kontrakty

- [ ] Brak zmiany zachowania poza zakresem issue.
- [ ] JSON/XML round-trip bezstratny; walidacja odrzuca złe typy, brak pól, złą długość terenu.
- [ ] REST/WebSocket nie zwracają 4xx/5xx w normalnym przepływie; błędy użytkownika mają czytelny komunikat.
- [ ] Seed daje identyczny przebieg; zmiana seed zmienia zdarzenia.
- [ ] Brak wycieku danych poza scenariusz; brak sekretów.

## 3. Jakość kodu

- [ ] `ruff check`, `ruff format --check`, `mypy tactical_sim` przechodzą.
- [ ] Brak martwego kodu, nieużywanych importów, nieuzasadnionych `type: ignore`, `except: pass`.
- [ ] Walidacja na granicy zaufania; brak `eval`, brak path traversal.
- [ ] Nazwy i komentarze wyjaśniają „why”, nie „what”.
- [ ] Zmiana jest minimalna; brak nowych zależności bez uzasadnienia.

## 4. Testy

- [ ] Testy jednostkowe pokrywają wzory i przypadki brzegowe (nie tylko happy path).
- [ ] Testy property-based dla `P_hit`, round-tripu, A*.
- [ ] E2E uruchamia prawdziwy proces Pythona i przeglądarkę: warstwy, malowanie, jednostki, zadania, import/eksport, Play/Pause/Step/Reset.
- [ ] Bramka czystości: 0 błędów konsoli, 0 odpowiedzi HTTP ≥ 400, zrzuty ekranu.
- [ ] Testy nie są osłabiane (`skip`, `sleep`, zmienione asercje).

## 5. UI/UX i APP-6A

- [ ] Zastosowano `DESIGN.md`; brak gradientów, KPI-kart, glow, emoji, „Feature 1”.
- [ ] Mapa dominuje; panele są kompaktowe i zamykane.
- [ ] Tryb kursora widoczny; każda akcja ma feedback; każdy błąd ma wyjście.
- [ ] APP-6A: ramka strony, rodzaj wojsk, szczebel, etykieta; symbole czytelne.
- [ ] Działania: natarcie (groty/trasa), obrona (łuk), marsz (dash), rozmieszczenie (rejon).
- [ ] Kontrast, fokus, klawiatura, `prefers-reduced-motion`.

## 6. Dokumentacja i ADR

- [ ] `DOMAIN_SPEC.md` zawiera wzory, parametry i jawne założenia.
- [ ] `DESIGN.md` opisuje realny system, nie życzenia.
- [ ] Każda zmiana architektury ma ADR w `docs/adr/`.
- [ ] `README.md` pozwala uruchomić projekt od zera.
- [ ] `docs/PROGRESS.md` zawiera wynik ostatniej bramki.

## 7. Dowody

- [ ] `verify.py --fast` i `--full` — zielone, wynik w opisie commita/issue.
- [ ] Zrzuty ekranu w `tests/e2e/artifacts/` aktualne.
- [ ] Reviewer nie widział wcześniejszych ocen ani celu autora; ocenia diff i dowody.
