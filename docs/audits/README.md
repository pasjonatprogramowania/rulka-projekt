# Audyty techniczne

Katalog przechowuje wyniki audytów UI/UX i runtime dla aplikacji.

## Najnowszy audyt

- **Data:** 2026-12-08
- **Zakres:** desktop 1280×800, 1440×900, 1920×1080; dodatkowo 1024×768 i 390×844 jako risk check.
- **Tryb:** E2E offline, kafle fallback, brak zewnętrznych żądań.
- **Raport:** [2026-12-08-ui-audit.md](2026-12-08-ui-audit.md)
- **Metryki:** [runtime-audit.json](runtime-audit.json)
- **Detektor Impeccable:** [detector.json](detector.json) — 0 znalezisk.
- **Score:** [audit-score.json](audit-score.json) — 15/20 Good.

## Dowody wizualne

- [ui-1280x800.png](artifacts/ui-1280x800.png)
- [ui-1440x900.png](artifacts/ui-1440x900.png)
- [ui-1920x1080.png](artifacts/ui-1920x1080.png)
- [ui-1024x768.png](artifacts/ui-1024x768.png)
- [ui-390x844.png](artifacts/ui-390x844.png)
- [osm-online.png](artifacts/osm-online.png) — rzeczywisty OSM pod siatką
- [state-terrain.png](artifacts/state-terrain.png) — malowanie terenu

## Odtworzenie

    uv run python scripts/ui_audit.py

Skrypt uruchamia prawdziwy proces aplikacji w trybie offline, przechodzi przez pięć viewportów, zbiera metryki etykiet, landmarków, celów dotykowych, clippingu, konsoli i sieci, zapisuje zrzuty oraz runtime-audit.json.

## Zakres i ograniczenia

Aplikacja jest narzędziem desktopowym (PRODUCT.md: 1280 px+). Viewport 390 px jest raportowany jako ryzyko responsywności, nie jako podstawowy target. Audyt nie mierzy wydajności GPU ani nie testuje fizycznych urządzeń dotykowych; te obszary są oznaczone jako residual risk.
