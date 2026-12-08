# 0001. Python-first: FastAPI + WebSocket + Leaflet

- Status: accepted
- Data: 2026-12-08
- Issue: 01, 06, 09

## Kontekst

Wymaganiem projektu jest Python 3.11+ dla całej logiki domenowej i symulacji oraz w pełni interaktywna mapa OSM z warstwami, myszą i testami E2E. Aplikacja ma działać lokalnie, jednym poleceniem, także bez sieci (fallback kafli). Interfejs musi być precyzyjny, bez „AI slopu”, a testy E2E mają sterować prawdziwą przeglądarką.

## Decyzja

- Backend: FastAPI + uvicorn, Pydantic v2, WebSocket dla symulacji, REST dla scenariusza i kafli.
- Frontend: waniliowy JavaScript + Leaflet 1.9.4 vendorsowany lokalnie, SVG APP-6A i znaki taktyczne generowane w JS.
- Wszystkie obliczenia (A*, LOS, prędkość, wykrywanie, trafienie, DES) w Pythonie.
- Kafle OSM przez proxy `/api/tiles/...` z cache i deterministycznym fallbackiem SVG.
- Testy: pytest + hypothesis; E2E: pytest-playwright na żywym procesie.

## Alternatywy

1. **PySide6 + QWebEngineView** — cięższy deployment, gorsze testy przeglądarkowe, duplikacja logiki UI; odrzucone.
2. **Tkinter/Qt mapa rysowana w Pythonie** — brak OSM i płynnej interakcji; odrzucone.
3. **Dash/Streamlit** — ograniczona kontrola nad zdarzeniami myszy i warstwami; odrzucone.
4. **Leaflet z CDN** — niedopuszczalne przy pracy offline i testach; odrzucone.

## Konsekwencje

- Wymagana przeglądarka Chromium do E2E; serwer jest single-user.
- Python pozostaje jedynym źródłem prawdy; JS tylko renderuje i wysyła intencje.
- Proxy kafli wymaga polityki User-Agent i cache; offline działa bez sieci.
- WebSocket wymaga testu stanu i reconnectu; UI nie może polegać na pollingu.
