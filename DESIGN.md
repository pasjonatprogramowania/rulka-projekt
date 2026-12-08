---
name: Symulacja taktyczna
description: Sztabowa nakładka operacyjna do edycji scenariusza i odtwarzalnej symulacji walki na mapie OSM
colors:
  ink: "#0B0B0D"
  surface: "#121216"
  surface-raised: "#1B1B20"
  line: "#2C2C34"
  text: "#F2F2F5"
  muted: "#9A9AA6"
  dim: "#90909C"
  accent: "#FFB86B"
  accent-ink: "#171207"
  accent-soft: "#2B2113"
  own: "#4C8FD6"
  enemy: "#C25B5B"
  success: "#34D399"
  danger: "#FF7B7B"
  map-forest: "#3E6B4A"
  map-water: "#2F6F8F"
  map-paper: "#E8E3D8"
  line-strong: "#3A3A44"
  line-hover: "#4A4A55"
  accent-hover: "#FFC986"
  danger-soft: "#2C1717"
  danger-line: "#6A3535"
  danger-text: "#FF9B9B"
  success-line: "#2F5B45"
  overlay-line: "rgba(255,255,255,0.16)"
  overlay-line-strong: "rgba(255,255,255,0.2)"
  row-line: "#222228"
  event-text: "#C9C9D2"
  event-detect: "#FFC46B"
  event-hit: "#E0A0A0"
  event-miss: "#93939E"
  event-move: "#A9BDD0"
  zoom-text: "#D5D5DE"
  zoom-hover: "#232329"
  attribution-link: "#B9B9C4"
  scale-line: "#C9C9D2"
  scale-border: "#5A5A66"
  scroll-thumb: "#34343D"
  scroll-thumb-hover: "#464651"
  map-open: "#F3F0E7"
  forest-outline: "rgba(24,44,30,0.55)"
  water-outline: "rgba(20,48,64,0.55)"
typography:
  display:
    fontFamily: "Segoe UI, system-ui, sans-serif"
    fontSize: "17px"
    fontWeight: 600
    lineHeight: "1.15"
  headline:
    fontFamily: "Segoe UI, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 650
    lineHeight: "1.2"
  body:
    fontFamily: "Segoe UI, system-ui, sans-serif"
    fontSize: "12px"
    fontWeight: 400
    lineHeight: "1.45"
  label:
    fontFamily: "Segoe UI, system-ui, sans-serif"
    fontSize: "11px"
    fontWeight: 600
    lineHeight: "1.2"
    letterSpacing: "0.05em"
  mono:
    fontFamily: "Cascadia Mono, Consolas, monospace"
    fontSize: "11px"
    fontWeight: 400
    lineHeight: "1.3"
rounded:
  xs: "2px"
  sm: "3px"
  md: "4px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "14px"
  lg: "24px"
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.accent-ink}"
    rounded: "{rounded.sm}"
    height: "28px"
    padding: "0 10px"
  button-default:
    backgroundColor: "{colors.surface-raised}"
    textColor: "{colors.text}"
    rounded: "{rounded.sm}"
    height: "28px"
    padding: "0 10px"
  tool-active:
    backgroundColor: "{colors.accent-soft}"
    textColor: "{colors.accent}"
    rounded: "{rounded.sm}"
    height: "42px"
    width: "62px"
  panel:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.md}"
  input:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.text}"
    rounded: "{rounded.sm}"
    height: "28px"
  task-label:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.accent}"
    rounded: "{rounded.sm}"
    padding: "1px 5px"
---

# Design System: Symulacja taktyczna

## Overview

**Creative North Star: "Sztabowa nakładka operacyjna"**

System jest ciemnym, precyzyjnym instrumentem wokół jasnej mapy. Użytkownik pracuje na scenariuszu taktycznym: widzi OSM, siatkę 200 m, jednostki APP-6A i znaki działań, a nie dashboard ani stronę marketingową. Chrome jest ciche i gęste; mapa pozostaje głównym obszarem roboczym. Amber jest zarezerwowany dla aktywnego trybu i głównej akcji. Błękit i czerwień znaczą wyłącznie strony konfliktu.

Mapa startuje w Warszawie-Bemowie (52,253497, 20,897119). Online kafle OSM są ładowane bezpośrednio przez Leaflet; offline działa deterministyczny fallback SVG. Siatka, trasy i jednostki są nakładkami, nigdy tłem zastępującym mapę.

**Key Characteristics:**
- Pełnoekranowa mapa, panele jako nakładki.
- Ciemny neutralny chrome, jasna mapa, jeden amberowy akcent.
- Gęsta typografia 11-17 px, mono tylko dla czasu i współrzędnych.
- APP-6A rysowane wektorowo, nie emoji.
- Zero gradientów, KPI-kart, glow i dekoracyjnych cieni.

## Colors

Paleta jest restrained: 70% ciemnych neutralnych powierzchni, 20% jasnego tekstu, 10% amberu. Kolory stron i terenu są semantyczne, nie dekoracyjne.

### Primary
- **Amber operacyjny** (#FFB86B): wyłącznie aktywny tryb, primary action, zaznaczona jednostka i fokus. Tekst na amberze: #171207.
- **Amber soft** (#2B2113): tło aktywnego narzędzia; nie używać jako ogólnego tła panelu.

### Secondary
- **Błękit własny** (#4C8FD6): ramka APP-6A, trasa i etykieta jednostki własnej.
- **Czerwień przeciwnika** (#C25B5B): ramka APP-6A, trasa i etykieta przeciwnika.
- **Zieleń potwierdzenia** (#34D399): zakończenie symulacji, sukces.
- **Czerwień zniszczenia** (#FF7B7B): zniszczona jednostka, błąd, destrukcyjna akcja.

### Neutral
- **Tusz** (#0B0B0D): tło poza mapą, inputy.
- **Powierzchnia** (#121216): panele i pasek symulacji.
- **Powierzchnia podniesiona** (#1B1B20): kontrolki, hover.
- **Linia** (#2C2C34): hairline i obramowania.
- **Tekst** (#F2F2F5): podstawowy tekst.
- **Muted** (#9A9AA6): etykiety i pomoc.
- **Dim** (#90909C): metadane o niższym priorytecie, nadal ≥4.5:1.
- **Papier mapy** (#E8E3D8): fallback offline.
- **Las** (#3E6B4A) i **woda** (#2F6F8F): wypełnienia z opacity 52-55%.

### Named Rules
**The One Accent Rule.** Amber pojawia się tylko tam, gdzie wskazuje aktywny tryb lub główną akcję. Nie jest ozdobą.

**The Side Is Not a Color Rule.** Strona jednostki ma zawsze etykietę słowną i ramkę APP-6A; kolor nie jest jedynym nośnikiem.

## Typography

**Display Font:** Segoe UI (system-ui, sans-serif)
**Body Font:** Segoe UI (system-ui, sans-serif)
**Label/Mono Font:** Cascadia Mono (Consolas, monospace)

**Character:** Jeden pragmatyczny sans dla całego interfejsu; mono tylko dla pomiarów. Typografia jest cicha, gęsta i czytelna w złym świetle.

### Hierarchy
- **Display** (600, 17 px, 1.15): zegar symulacji, nazwa jednostki w inspektorze.
- **Headline** (650, 14 px, 1.2): nagłówek panelu i nazwa scenariusza.
- **Title** (650, 12 px, 1.3): nagłówki sekcji i tabel.
- **Body** (400, 12 px, 1.45): opisy, dziennik, komunikaty.
- **Label** (600, 11 px, 0.05em, uppercase): etykiety pól, legenda, tryb.
- **Mono** (400, 11 px): zegar, czas zdarzeń, współrzędne, liczby w tabelach.

### Named Rules
**The 11 px Floor Rule.** Funkcjonalny tekst nie schodzi poniżej 11 px; treść ma 12 px. Detektor nie może znaleźć mniejszego tekstu.

**The Measurement Rule.** Mono jest zarezerwowane dla danych mierzonych; nie jest kostiumem „technicznym”.

## Layout

Mapa zajmuje cały viewport pod 46 px topbarem. Panele są nakładkami, nie kolumnami:
- Toolrail 72 px po lewej, od 60 px od góry, przewijalny.
- Inspektor 316 px po prawej, 60-70 px od dołu, własny scroll.
- Panel warstw 260 px po lewej, pod topbarem, zamykany.
- Dziennik zdarzeń 372 × 198 px w lewym dolnym rogu, zwijany.
- Pasek symulacji 50 px, od 92 px od lewej, 10 px od dołu; zegar, akcje, współrzędne, tryb.
- Pusty stan 312 px w prawym górnym obszarze, nie zasłania narzędzi.

Warstwy mapy: OSM, siatka, jednostki APP-6A, działania/trasy, zdarzenia; każda ma checkbox i opacity 20-100%. Kolejność: kafle 200, siatka 350, zadania 420, jednostki 620, zdarzenia 640. Siatka jest półprzezroczysta; teren otwarty prawie niewidoczny, las i woda czytelne.

Desktop 1280×800 i 1920×1080 są referencyjne. Poniżej 1024 px panel inspektora zwęża się do 286 px, dziennik do 320 px, a mode-hint się ukrywa. Aplikacja jest zaprojektowana jako narzędzie desktopowe, nie mobilne; audit odnotowuje przycięte kontrolki przy 390 px jako P2.

## Elevation & Depth

System jest flat-by-default. Głębokość niosą tonacja powierzchni i 1 px obramowania, nie cień. Jeden cień strukturalny jest zarezerwowany dla paneli i paska symulacji:

- **Panel elevation** (box-shadow: 0 10px 28px rgba(0, 0, 0, 0.42)): panele, inspector, warstwy, event log, simbar, toast.

Mapa i jej kafle są płaskie. Brak neonowego glow, colored halo, glass i backdrop-blur jako dekoracji.

### Named Rules
**The Flat Map Rule.** Mapa nie dostaje cienia ani gradientu. Głębokość należy do chrome, nie do terenu.

## Shapes

Formy są ciche i narzędziowe: promień 3 px dla kontrolek, 4 px dla paneli i paska. Brak pillów, dużych zaokrągleń i asymetrycznych kart. Obramowania są pełne, 1 px; nie stosować jednoszczelinowych akcentów ani ozdobnych pasków.

APP-6A: prostokąt 48 × 30 px, obrys 2 px w kolorze strony, wypełnienie #F7F7F2, wektorowy symbol rodzaju wojsk i szczebel. Etykieta pod ramką: ciemna płytka 11 px, pełna nazwa w inspektorze.

Znaki działań: grot strzałki dla natarcia, łuk 170° dla obrony, linia przerywana dla marszu, okrąg rejonu dla rozmieszczenia. Kształty są rozróżnialne bez koloru.

## Components

### Buttons
- **Shape:** 3 px, wysokość 28 px, padding 0 10 px.
- **Primary:** amber tło, #171207 tekst, 650; tylko Uruchom i główne akcje kontekstowe.
- **Hover / Focus:** hover jaśniejsza powierzchnia; focus 2 px amber z offsetem 1 px.
- **Secondary / Ghost:** powierzchnia podniesiona lub transparentna z linią; destructive ma czerwoną linię i wymaga drugiego kliknięcia.

### Panels
- **Corner:** 4 px; **Background:** #121216; **Border:** 1 px #2C2C34; **Shadow:** panel elevation; **Padding:** 10-14 px.
- **Header:** 38 px, 12 px/650; sekcje 11 px uppercase.

### Inputs / Fields
- **Style:** #0C0C10, 1 px linia, 3 px, 28 px wysokości, 11 px label.
- **Focus:** amber border, bez glow; błąd przez toast i przywrócenie wartości.
- **Disabled:** opacity 0.42; brak martwych kontrolek.

### Navigation / Toolrail
- 72 px, ikony 17 px rysowane wektorowo, etykiety 11 px, nie uppercase.
- Aktywny tryb: amber soft tło, amber tekst, pełna obwódka.
- Tryb kursora jest zawsze widoczny w toolrailu i w mode-hint.

### APP-6A Units
- Wektorowe SVG, ramka strony, rodzaj wojsk, szczebel, etykieta.
- Wybrana: amber dashed frame i amber label. Zniszczona: grayscale, opacity 0.55, nadal widoczna.
- Etykieta może być przycięta na mapie; pełna nazwa w inspektorze i title.

### Simulation Controls
- Start primary; Pauza, Krok, Reset jako secondary. Prędkość 1-20× w select.
- Zegar mono 17 px; status 11 px uppercase; zdarzenia mają czas MM:SS/ HH:MM:SS.
- Dziennik: 12 px treść, 11 px czas, kolory semantyczne dla detekcji/ognia/zniszczenia.

### Toast / Empty State
- Toast: 12 px, pełna obwódka sukcesu lub błędu, zamknięcie, 6 s.
- Empty: „Brak jednostek w scenariuszu”, dwie akcje: Dodaj jednostkę i Wczytaj przykład. Zero dead-endów.

## Do's and Don'ts

### Do:
- **Do** utrzymuj mapę jako centrum; minimum 75% widocznej powierzchni roboczej.
- **Do** używaj amberu tylko dla aktywnego trybu, primary action i selekcji.
- **Do** pokazuj tryb kursora stale w toolrailu i w pasku symulacji.
- **Do** dawaj każdemu błędowi wyjście: brak trasy, brak MPS, brak amunicji, zły plik, koniec symulacji.
- **Do** rysuj APP-6A i ikony jako SVG; etykiety i szczebel muszą być czytelne.
- **Do** stosuj tokeny z tego pliku; zmiany kolorów i typografii najpierw tutaj.
- **Do** sprawdzaj 1280×800, 1920×1080 i stan 390×844 (ryzyko przycięcia).

### Don't:
- **Don't** dodawaj gradientów, neonowego glow, glass, backdrop-blur jako dekoracji.
- **Don't** buduj KPI-kart, „feature cards”, sekcji numerowanych ani marketingu.
- **Don't** używaj emoji jako ikon systemowych.
- **Don't** ukrywaj trybu pracy ani akcji wyjścia.
- **Don't** wprowadzaj drugiego akcentu kolorystycznego; strony konfliktu to nie akcent.
- **Don't** zmniejszaj funkcjonalnego tekstu poniżej 11 px.
- **Don't** zamieniaj mapy w tło pod dashboardem.
