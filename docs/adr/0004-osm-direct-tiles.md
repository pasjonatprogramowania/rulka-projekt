# 0004. OSM bezpośrednio w Leaflet, proxy jako fallback

- Status: accepted
- Data: 2026-12-08
- Issue: 06

## Kontekst

Mapa ma być widoczna pod siatką taktyczną, a nie zastąpiona przez syntetyczny podkład. Wcześniejszy wariant pobierał kafle przez Pythonowy proxy /api/tiles/...; przy obciążeniu/rate limit OSM część kafli wracała jako fallback i mapa wyglądała niejednorodnie. Testy E2E muszą działać bez sieci i bez zewnętrznych żądań.

## Decyzja

- W trybie online przeglądarka ładuje kafle bezpośrednio z https://tile.openstreetmap.org/{z}/{x}/{y}.png przez L.tileLayer, z atrybucją OSM.
- GET /api/config zwraca offline; przy TACTICAL_TILES=offline frontend od razu używa lokalnego proxy /api/tiles/...
- Po pierwszym tileerror warstwy bezpośredniej frontend przełącza całą warstwę na proxy (które nadal może oddać OSM z cache albo deterministyczny fallback SVG).
- Współrzędne referencyjne: 52,253497, 20,897119 (Warszawa-Bemowo) jako środek domyślnej mapy i przykładów.

## Alternatywy

1. Tylko Pythonowy proxy — wolniejszy, wrażliwy na rate limit i mieszane kafle; odrzucone.
2. Tylko CDN/OSM bez fallbacku — brak trybu offline i testów deterministycznych; odrzucone.
3. Wbudowane kafle offline — duże, nieaktualne, problem licencyjny; odrzucone.

## Konsekwencje

- Normalne uruchomienie wymaga sieci, aby zobaczyć OSM; bez sieci działa proxy/fallback.
- Bezpośrednie kafle OSM podlegają polityce dostawcy i limitom; atrybucja jest widoczna.
- Testy E2E ustawiają TACTICAL_TILES=offline, więc nie wykonują zewnętrznych żądań.
- 08-osm-online.png jest dowodem ręcznego uruchomienia online; pozostałe zrzuty E2E są offline.
