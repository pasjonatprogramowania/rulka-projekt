# Specyfikacja domenowa — model walki i aplikacja

Dokument jest jedynym źródłem prawdy dla matematyki i parametrów implementacji. Powstał z analizy:

- `Zadanie projektowe-new.pdf` — 10 wymagań funkcjonalnych,
- `model_walki-projekt_2026.pdf` — model terenu, jednostki, przemieszczania i niszczenia,
- `Wykład 1. Procesy podstawowe V2.pptx` — wykrywanie, ogień bezpośredni, trafienie, intensywność rażenia,
- `Wykład 2. Stochastyczne modele walki_v1.ppt` — kontekst modeli stochastycznych,
- `Wykład 3. Deterministyczne modele walki_v1.ppt` — kontekst modeli Lanchestera.

## 1. Teren — sieć kwadratów

- Siatka `cols × rows` kwadratów o boku `d` (domyślnie 200 m).
- Indeksowanie: `(x, y)`, `x` rośnie na wschód, `y` na północ; `(0,0)` to południowo-zachodni kwadrat.
- Terrain scenariusza jest listą `rows × cols` wartości `open | forest | water`.
- **Teren otwarty** — pełna przejezdność i widoczność.
- **Las** — blokuje linię obserwator–cel; prędkość poruszania `0.25 * v0`.
- **Woda** — brak możliwości przemieszczania; nie blokuje widoczności (zgodnie z modelem źródłowym, gdzie tylko las wpływa na LOS).
- LOS jest liczona jako superpokrycie odcinka między środkami kwadratów. Las w dowolnym kwadracie odcinka, w tym w kwadracie obserwatora lub celu, blokuje widoczność. Woda nie blokuje.
- Przejezdność: kwadrat wody jest nieprzejezdny. Ruch diagonalny jest dozwolony, ale nie może ścinać narożnika, którego oba kwadraty ortogonalne są nieprzejezdne.

## 2. Jednostka

Jednostka przechowuje:

- identyfikator, nazwę, stronę (`own` — własne, `enemy` — przeciwnik),
- szczebel (`druzyna | pluton | kompania | batalion | brygada`),
- rodzaj wojsk (`piechota | zmechanizowane | czolgi | artyleria | rozpoznanie`),
- klasę celu (`soft | armor | heavy`) i wymiary prostokąta celu `W × H` [m],
- położenie `(x, y)` i kierunek `heading_deg`,
- pięć typów niejednorodnych środków walki; dla każdego: liczba bieżąca/normatywna i amunicja bieżąca/normatywna,
- MPS: stan bieżący/normatywny [l],
- zadanie: rodzaj (`attack | defense | march | assembly`), cel `(x, y)`, czas rozpoczęcia `start_s`.

### 2.1. Domyślne typy środków walki

Wartości są realistyczne, jawnie przyjęte dla projektu i edytowalne w pliku scenariusza. `σ` podano dla `r_ref = 1000 m`; w innym zasięgu rosną liniowo.

| id | nazwa | zasięg [m] | λ [strz./s] | σ_s [m] | σ_w [m] | pz soft | pz armor | pz heavy |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| km | Karabin maszynowy 7,62 mm | 900 | 1,20 | 0,55 | 0,45 | 0,18 | 0,01 | 0,005 |
| ag | Granatnik automatyczny 30 mm | 1700 | 0,45 | 0,85 | 0,70 | 0,32 | 0,05 | 0,02 |
| ppk | Przeciwpancerny pocisk kierowany | 2600 | 0,06 | 0,25 | 0,25 | 0,08 | 0,68 | 0,52 |
| armata | Armata czołgowa 125 mm | 2200 | 0,18 | 0,35 | 0,30 | 0,35 | 0,72 | 0,60 |
| mozdzierz | Moździerz 82 mm | 4000 | 0,25 | 1,60 | 1,40 | 0,40 | 0,08 | 0,04 |

`pz(i, j)` jest prawdopodobieństwem zniszczenia celu klasy `j` pod warunkiem trafienia środkiem typu `i`.

### 2.2. Domyślne zestawy jednostek

| rodzaj | klasa celu | W × H [m] | km | ag | ppk | armata | moździerz | MPS [l] |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| piechota | soft | 12 × 6 | 9 / 900 | 2 / 200 | 2 / 8 | 0 | 0 | 60/80 |
| zmechanizowane | armor | 7 × 3,2 | 3 / 600 | 1 / 100 | 2 / 8 | 1 / 30 | 0 | 280/350 |
| czolgi | heavy | 7 × 3,5 | 2 / 400 | 0 | 0 | 1 / 40 | 0 | 360/450 |
| artyleria | soft | 14 × 6 | 1 / 200 | 0 | 0 | 0 | 6 / 120 | 220/300 |
| rozpoznanie | soft | 5,5 × 2,6 | 2 / 300 | 0 | 1 / 4 | 0 | 0 | 120/160 |

Zapis `liczba / amunicja` oznacza stan bieżący; normatywny jest równy wartości podanej w scenariuszu (domyślnie taki sam).

## 3. Model przemieszczania

### 3.1. Prędkość

W terenie otwartym, dla przebytej odległości `d` i długości trasy `D`:

```
v(d) = v0 + (v_max - v_min) * d / D     dla 0 <= d <= D
v(d) = 0                                dla d > D
```

Przyjęta interpretacja: `d(t)` to odległość przebyta po trasie, a `D` to długość trasy. Źródło podaje `D` bez definicji; interpretacja `D = długość trasy` jest spójna z warunkiem `v=0` po zakończeniu trasy i jest jawnie przyjęta w tym projekcie. Domyślnie `v0 = v_min = 10 km/h`, `v_max = 50 km/h`, więc prędkość rośnie od 10 do 50 km/h.

W lesie: `v = 0.25 * v0 = 2.5 km/h` (dla domyślnych parametrów). W wodzie: `v = 0`.

Dla przejścia między dwoma kwadratami używana jest **średnia arytmetyczna** prędkości obu kwadratów:

```
v_step = (v(cell_a, d) + v(cell_b, d + step)) / 2
```

Czas przejścia: `Δt = step / v_step`. Krok ortogonalny ma długość `d`, diagonalny `d * sqrt(2)`.

### 3.2. A*

Trasa jest wyznaczana algorytmem A* po kwadratach przejezdnych. Koszt krawędzi jest czasem przejścia:

- teren otwarty: `dystans / v_max`,
- las: `dystans / (0.25 * v0)`,
- woda: krawędź nie istnieje.

Heurystyka: odległość euklidesowa / `v_max` (dopuszczalna). Ruch 8-kierunkowy. Brak trasy jest jawnym stanem `Brak trasy A*` w interfejsie i dzienniku.

### 3.3. MPS

Zużycie: `mps_per_km * step_m / 1000` litrów na każdy krok. Gdy MPS = 0, ruch jest blokowany zdarzeniem `blocked_mps`; stan jednostki przyjmuje `Brak MPS`.

## 4. Model wykrywania

Dla pary jednostek (obserwator, cel) w zasięgu i przy LOS:

```
F(t) = 1 - exp(-mu(j, r) * t)
mu(j, r) = mu_ref * (Pow(j) / Pow_ref)^2 * (r_ref / r)^2
```

gdzie `Pow(j) = W_j * H_j` to powierzchnia rzutu prostokątnego celu, `r` — odległość między środkami kwadratów, `mu_ref` — referencyjna intensywność wykrywania przy `r_ref` i `Pow_ref`. Czas do wykrycia jest losowany z rozkładu wykładniczego o intensywności `mu`.

Gdy w zasięgu jest `N` celów, intensywność wykrywania jest dzielona równomiernie: każda para otrzymuje `mu / N`. Wykrywanie nie zależy od typu uzbrojenia obserwatora w tej implementacji — zależy od powierzchni celu i odległości, zgodnie z `mu(j,r)` z PDF. Zasięg obserwacji to maksymalny zasięg środków walki posiadanych przez jednostkę (liczba > 0).

## 5. Model strzelania i trafienia

### 5.1. Prawdopodobieństwo trafienia

Cel jest prostokątem `W × H`; celowanie w środek `(0,0)`; punkt trafienia `(U_s, U_w)` ma niezależny dwuwymiarowy rozkład normalny:

```
U_s ~ N(0, σ_s(i, r)),  U_w ~ N(0, σ_w(i, r))
σ_s(i, r) = σ_s_ref(i) * r / r_ref
σ_w(i, r) = σ_w_ref(i) * r / r_ref
```

Prawdopodobieństwo trafienia:

```
P_hit = (2 * Φ(W / (2σ_s)) - 1) * (2 * Φ(H / (2σ_w)) - 1)
```

gdzie `Φ` jest dystrybuantą standardowego rozkładu normalnego (implementacja przez `erf`). Wzór jest równoważny całce gęstości po prostokącie i jest testowany względem jawnego wzoru z `erf`.

### 5.2. Zniszczenie

Po trafieniu losowane jest zniszczenie z prawdopodobieństwem `pz(i, j)`. Zniszczenie jednego środka walki zmniejsza liczbę środków wybranego typu o 1 (losowanie typu proporcjonalnie do liczby posiadanych środków). Jednostka jest zniszczona, gdy suma jej środków walki osiągnie 0.

### 5.3. Intensywność ognia

Wykład podaje dla pojedynczego środka:

```
λ_N = (γ_W * λ_s * P_z) / (γ_W + λ_s * P_z)
P_z = P_{K|H} * P_hit
γ_W = 1 / E{T_W},  λ_s = 1 / E{τ_s}
```

Implementacja zdarzeniowa używa `λ_s = lambda_s` dla każdego typu środka i skaluje je liczbą posiadanych środków danego typu. Jeśli jednostka wykryła `N_i` celów **w zasięgu środka typu i**, strumień ognia tego typu ma intensywność `lambda_s(i) * count_i / N_i` i każde zdarzenie wybiera losowo jeden z celów w tym zasięgu (rozkład równomierny). Daje to równomierny podział intensywności na cele z różnych jednostek przeciwnika. Każdy strzał zużywa 1 jednostkę amunicji danego typu, a zasięg jest sprawdzany dla konkretnego środka, nie dla całej jednostki.

Uproszczenie: `P_z` jest stosowane jako `P_hit * pz` w pojedynczym strzale; nie modelujemy jawnie procesu `λ_N` dla całej walki, tylko strumień zdarzeń ognia zgodny z `λ_s`. Zależność `λ_N` jest udokumentowana jako relacja analityczna z wykładu, ale nie jest osobnym procesem silnika; testowana jest formuła `P_hit`, podział intensywności i zużycie amunicji.

## 6. Proces niszczenia i reset

Dla każdej jednostki proces jest naprzemienny: wykrycie → strzał → (trafienie/zniszczenie) → kolejny strzał lub ponowne wykrywanie. Proces startuje, gdy cel znajdzie się w zasięgu i LOS.

**Każda zmiana położenia dowolnej jednostki** (zdarzenie `move`) powoduje:

1. inkrementację epoki procesu (`epoch`),
2. unieważnienie wszystkich oczekujących zdarzeń wykrycia i ognia z poprzedniej epoki,
3. wyczyszczenie zbiorów wykrytych celów,
4. ponowne zaplanowanie wykrywania dla par w zasięgu i LOS.

To jest wymóg modelu i regresja jest pokryta testem `test_movement_resets_destruction_process`.

## 7. Parametry modelu (domyślne)

| parametr | wartość | znaczenie |
|---|---:|---|
| `seed` | 42 | ziarno generatora losowego |
| `v0_kmh` | 10 | prędkość początkowa |
| `v_max_kmh` | 50 | prędkość maksymalna |
| `v_min_kmh` | 10 | dolna prędkość we wzorze |
| `mu_ref` | 0,02 1/s | referencyjna intensywność wykrywania |
| `r_ref_m` | 1000 | referencyjna odległość |
| `pow_ref_m2` | 12 | referencyjna powierzchnia celu |
| `mps_per_km` | 10 l/km | zużycie MPS |
| `max_time_s` | 7200 | limit czasu symulacji |
| `cell_size_m` | 200 | bok kwadratu |
| `cols × rows` | 30 × 20 | domyślna siatka |
| `lat0, lon0` | 52,2391; 20,8619 | południowo-zachodni narożnik domyślnej mapy 24×16; środek 52,253497, 20,897119 (Warszawa-Bemowo) |

## 8. Scenariusz i formaty

Scenariusz zawiera: wersję, nazwę, opis, mapę, teren, jednostki, katalog broni i parametry modelu. JSON jest serializacją modelu Pydantic. XML używa elementów `scenario`, `map`, `terrain` (wiersze z kodami `o/f/w`), `weapons`, `units`, `model`. Oba formaty są walidowane i przechodzą bezstratny round-trip; przykłady znajdują się w `tactical_sim/data/przyklad-1.*` i `przyklad-2.*`.

## 9. Jawne założenia i odstępstwa

1. `D` w wzorze prędkości = długość trasy; po jej zakończeniu `v=0` (źródło nie definiuje `D`). 
2. Las blokuje LOS także w kwadracie obserwatora i celu; woda nie blokuje LOS.
3. Wykrywanie nie zależy od typu środka obserwatora, tylko od powierzchni celu i odległości; zasięg wynika z maksymalnego zasięgu posiadanych środków.
4. `pz(i,j)` jest uproszczoną macierzą typ środka × klasa celu (soft/armor/heavy), a nie pełną macierzą 5 × 5 typów jednostek.
5. Moździerz jest traktowany jak środek wymagający LOS i zasięgu; nie modelujemy obszaru rażenia ani ognia pośredniego z wykładu (poza parametrem `kind=indirect`).
6. `Pow(j)` jest przybliżone stałą powierzchnią `W × H`; nie używamy rzutu prostopadłego zależnego od kierunku (`heading_deg`) mimo `heading_deg` w modelu jednostki.
7. Brak uzupełnień amunicji/MPS i brak ewakuacji; stany maleją w trakcie symulacji.
8. Czas między strzałami jest wykładniczy z `lambda_s`; `λ_N` z wykładu jest relacją analityczną, nie osobnym procesem.
9. Każdy środek walki ma własny maksymalny zasięg; ogień jest dozwolony tylko do celów w zasięgu **tego** środka, a intensywność dzielona jest przez liczbę celów w zasięgu tego środka. Wykrywanie może nastąpić z zasięgu dłuższego środka.
10. Silnik nie wykonuje uników ani rezerwacji kwadratów w czasie ruchu; walidacja zajętości dotyczy autoringu scenariusza. Dwie jednostki mogą wspólnie zająć kwadrat (np. wspólny cel), ale taka para nie prowadzi ognia, bo odległość między nimi wynosi 0.
11. Parametry domyślne są realistyczne, ale nie są danymi doktrynalnymi; są edytowalne w scenariuszu.

## 10. Mapowanie wymagań

| Wymaganie | Implementacja |
|---|---|
| 1. edycja scenariusza | REST + GUI: jednostki, broń, amunicja, MPS, zadania |
| 2. edycja GUI | Leaflet, malowanie terenu, drag & drop, inspektor |
| 3. XML/JSON | `scenario_io.py`, walidacja, round-trip |
| 4. symulacja | `engine.py` (DES) |
| 5. wizualizacja | warstwa zdarzeń, dziennik, zegar |
| 6. OSM i warstwy | OSM bezpośrednio w Leaflet + proxy/fallback SVG, 5 warstw z opacity |
| 7. APP-6A | `symbolSvg` (ramka, rodzaj, szczebel, etykieta) |
| 8. działania taktyczne | natarcie, obrona, marsz, rozmieszczenie |
| 9. mysz | tryby kursora, malowanie, drag, rysowanie zadań |
| 10. siatka przejezdności | warstwa terenu + legenda |
