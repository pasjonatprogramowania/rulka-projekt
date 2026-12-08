# DESIGN — Symulacja taktyczna

## 1. Kontekst i tryb

`Operate`: użytkownik buduje scenariusz i prowadzi symulację na mapie. Interfejs ma zniknąć w zadaniu; mapa jest warsztatem, nie tłem. Tryb autonomiczny: runda pytań produktowych została zastąpiona jawnymi założeniami w `PRODUCT.md`; budowa jest code-led (ekran aplikacji). Wizualizacja opiera się na kierunku **Sztabowa nakładka operacyjna**, nie na marketingu.

## 2. Direction contract

**Świat:** sztabowa nakładka operacyjna — arkusz mapy przykryty precyzyjnymi, ciemnymi przyrządami: listwą trybów, legendą warstw, inspektorem i dziennikiem. Typ, gęstość, paleta i jeden ruch sygnaturowy; organizacja ekranu pozostaje standardowym narzędziem mapowym.

**Pierwszy widok:** pełnoekranowa mapa OSM (offscreen: czytelny podkład zastępczy), siatka 200 m z lasem/wodą, jednostki APP-6A, trasy i znaki działań. Górny pasek: nazwa scenariusza, przykłady, zapis/odczyt. Lewa listwa: tryb kursora. Prawy inspektor: wybrana jednostka. Dół: zegar, Play/Pauza/Krok/Reset, prędkość, współrzędne, tryb. Dziennik zdarzeń lewym dolnym rogu.

**Ruch sygnaturowy:** „żywa legenda” — kolor i kształt APP-6A niosą stronę i rodzaj wojsk, a warstwa, tryb i współrzędne są stale widoczne bez otwierania modala. Amber oznacza tylko aktywny tryb i główną akcję; błękit/czerwień tylko strony konfliktu.

**Odrzucone:** kafelkowy dashboard KPI, gradienty, neonowe poświaty, karty „feature”, ozdobne ikony emoji, przezroczyste szkło jako dekoracja, numery sekcji.

## 3. Paleta i materialy

| token | wartość | rola |
|---|---|---|
| `--bg` | `#0B0B0D` | tło poza mapą / 70% |
| `--surface` | `#121216` | panele, pasek |
| `--surface-2` | `#1B1B20` | kontrolki, hover |
| `--line` | `#2C2C34` | hairline |
| `--text` | `#F2F2F5` | tekst podstawowy / 20% |
| `--muted` | `#9A9AA6` | etykiety, pomoc |
| `--accent` | `#FFB86B` | primary action, aktywny tryb / 10% |
| `--own` | `#4C8FD6` | jednostki własne, APP-6A |
| `--enemy` | `#C25B5B` | przeciwnik, APP-6A |
| `--success` | `#34D399` | zakończenie, potwierdzenie |
| `--danger` | `#FF7B7B` | zniszczenie, usuwanie |
| `las` | `#3E6B4A` @ 52% | teren leśny |
| `woda` | `#2F6F8F` @ 55% | woda |

Mapa pozostaje jasna (kafle OSM/fallback), żeby jednostki i siatka były czytelne. Ciemne chrome nie konkuruje z treścią. Brak gradientów; cień paneli ma offset i rozmycie. Kolor nigdy nie jest jedynym nośnikiem informacji: strona ma etykietę i ramkę, teren ma legendę, tryb ma tekst.

## 4. Typografia

- Jedna rodzina UI: `"Segoe UI", system-ui, -apple-system, sans-serif`.
- Mono wyłącznie dla danych pomiarowych: zegar, współrzędne, czas zdarzeń, liczby w tabelach.
- Skala: 11 / 12 / 13 / 14 / 17 px. Bez fluid clampów; minimum funkcjonalnego tekstu 11 px, treść 12 px.
- Etykiety pól 11 px uppercase z trackingiem 0.05em; nagłówki paneli 12 px; nazwa jednostki 14 px.
- Liczby `font-variant-numeric: tabular-nums`.
- Długie nazwy jednostek są przycinane z wielokropkiem i dostępne w `title`; inspektor pokazuje pełną nazwę.
- Zakaz wyświetlania nagłówków opisujących układ („Sekcja 1”, „Krok 2 z 5”).

## 5. Układ i warstwy

- `#map` zajmuje cały viewport pod paskiem górnym; panele są nakładkami, nie kolumnami zabierającymi mapę.
- Topbar 46 px; toolrail 72 px (lewa, przewijalna); inspector 316 px (prawa, 60-70 px od dołu); layers 260 px (lewa, pod topbarem); event panel 372 × 198 px (lewy dół); simbar 50 px (dół, 92-10 px).
- Współrzędne geograficzne i indeks kwadratu są stale widoczne w pasku symulacji; aktualizują się przy ruchu kursora.
- Kolejność mapy: kafle (200) → siatka (350) → zadania (420) → jednostki (620) → zdarzenia (640). Panele UI: 1000–1100; toast 2000.
- Panele warstw i inspektor są zamykane; pusty stan nie zasłania mapy (prawy górny róg).
- Pięć warstw z niezależnym checkboxem i opacity: podkład OSM, sieć kwadratów, jednostki APP-6A, działania/trasy, zdarzenia.
- Na 1280×800 i 1920×1080 mapa pozostaje centralna; panele mają stałą szerokość i własny scroll. Poniżej 1020 px tryb-hint się ukrywa, ale mapa i inspektor zostają.

## 6. Komponenty i stany

| komponent | default | hover | active/selected | disabled | error/empty |
|---|---|---|---|---|---|
| tool | line, muted | surface-2 | amber tint + border | — | tryb niedostępny → toast |
| btn | surface-2, line | jaśniejszy | wciśnięty | opacity .42 | akcja destrukcyjna → confirm |
| input/select | #0C0C10, line | line-strong | amber border | — | walidacja → toast, przywrócenie |
| inspector | panel | — | wybrana jednostka | — | brak wyboru → panel zamknięty |
| event row | time + message | — | — | — | brak zdarzeń → pusty dziennik |
| sim | Gotowa | — | Symulacja / Pauza | start/pauza/krok | zakończona → komunikat |

- **Primary action**: `Uruchom` (amber). W kontekście edycji: `Zastosuj zadanie`; zapis pliku jest w górnym pasku.
- **Destructive**: `Usuń jednostkę` i `Nowy` wymagają drugiego kliknięcia z etykietą potwierdzenia; nie ma modala.
- **Empty**: „Brak jednostek w scenariuszu” + `Dodaj jednostkę` / `Wczytaj przykład`; brak martwego końca.
- **Error**: toast z treścią błędu serwera i zamknięciem; uszkodzony plik nie zmienia scenariusza.
- **Focus**: 2 px amber, offset 1; wszystkie kontrolki osiągalne Tabem.
- **Copy**: dosłowne polskie etykiety wojskowe; brak marketingu; przyciski nazywają akcję.

## 7. APP-6A

- Prostokątna ramka 48 × 30 px, obrys 2 px w kolorze strony (błękit/czerwień), wypełnienie `#F7F7F2`.
- Rodzaj wojsk rysowany wektorowo: piechota — skrzyżowane linie, czołgi — owal, zmechanizowane — owal z liniami, artyleria — wypełniony okrąg, rozpoznanie — ukośna linia.
- Szczebel: kropka (drużyna), I, II, III, X (pluton…brygada) w górnej części ramki.
- Etykieta pod ramką: nazwa jednostki, ciemna płytka, pełna nazwa w inspektorze; wybór — amber obwódka i amber etykieta.
- Zniszczona jednostka: szarość i obniżona opacity; nadal widoczna z etykietą.

## 8. Znaki działań

- **Natarcie** - ciągła trasa A* w kolorze strony + grot strzałki na końcu.
- **Obrona** - łuk 170° (dashed) wokół rejonu, zorientowany w stronę podejścia.
- **Marsz** - trasa dashed + punkt docelowy.
- **Rozmieszczenie** - okrąg rejonu (dashed).
- Na mapie nie ma etykiet tekstowych działań (nie zasłaniają jednostek); znaczenie kształtów jest w legendzie warstw i w inspektorze. Wyjątek: „BRAK TRASY A*” przy błędzie planowania.
- Brak trasy: amber linia przerywana do celu + „BRAK TRASY A*”; jednocześnie dziennik i status po starcie symulacji.

## 9. Dostępność

- Kontrast tekstu ≥ 4.5:1 (muted #9A9AA6 na #121216 ≈ 5.6:1; amber na ciemnym > 8:1).
- Fokus widoczny; inputy mają `label`; checkboxy mają tekst; suwaki mają `aria-label`.
- Status nie tylko kolorem: „Własne/Przeciwnik”, „Zniszczona”, etykiety trybu, legenda.
- Ruch tylko stanu (marker, linie zdarzeń); `prefers-reduced-motion` wyłącza przejścia.
- Mapa jest pointer-first zgodnie z wymaganiem; wszystkie pozostałe akcje mają klawiaturowe odpowiedniki standardowych kontrolek.

## 10. Audyt wizualny (dowody)

Zrzuty z E2E w `tests/e2e/artifacts/`:

- `01-warstwy-teren.png` — warstwy, malowanie lasu/wody, offline fallback, pusty stan.
- `02-jednostki-zadanie.png` — dwie strony, inspektor, edycja broni/MPS, APP-6A, natarcie.
- `03-import-eksport.png` — round-trip XML/JSON, przykładowy scenariusz.
- `04-symulacja.png` — przebieg, dziennik, linie ognia, zegar.
- `05-reset.png` — reset do stanu początkowego.
- `06-layout-1280.png` — audyt 1280×800, widoczny tryb i pełny pasek.
- `07-layout-1920.png` — audyt 1920×1080, brak poziomego przewijania.
- `08-osm-online.png` — rzeczywisty OSM pod siatką (Warszawa-Bemowo, tryb online).

Poprawki po pierwszym audycie: przeniesienie pustego stanu z lewej kolumny (kolizja z panelem warstw), usunięcie tekstu z każdego kafla offline (powtarzalny szum), poprawa formatu czasu zdarzeń (sekundy), usunięcie etykiet tekstowych działań z mapy (nachodziły na jednostki; zostały znaki taktyczne i legenda), podniesienie minimalnego tekstu do 11 px i kontrastu `--dim`, dodanie odczytu współrzędnych. Detektor `/impeccable` po poprawkach: 0 znalezisk. Mapa pozostaje czysta; panele nie zasłaniają jej bez potrzeby.

## 11. Anty-slop — kontrola końcowa

- [x] Brak gradientów, glow, glass, ozdobnych cieni.
- [x] Brak kafelków KPI i „feature cards”; panele pełnią funkcje.
- [x] Jedna główna akcja w kontekście; reszta w pasku.
- [x] Prawdziwe dane i jednostki, brak Lorem/Acme/Feature 1.
- [x] Mapa ≥ 75% powierzchni roboczej; chrome to nakładki.
- [x] Każdy tryb kursora widoczny w toolrailu i w `modeHint`.
- [x] Każdy stan pusty/błąd/brak trasy/brak MPS/koniec ma wyjście lub akcję.
- [x] Ikony rysowane wektorowo, bez emoji.
- [x] Kolory stron mają etykiety i ramki, nie tylko barwę.
