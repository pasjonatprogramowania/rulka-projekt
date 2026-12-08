# 0003. Format scenariusza JSON/XML oraz model terenu/LOS/A*

- Status: accepted
- Data: 2026-12-08
- Issue: 02, 03, 08

## Kontekst

Scenariusz jest jedynym trwałym artefaktem projektu: musi przenieść mapę, teren, jednostki, wyposażenie, zadania, katalog broni i parametry modelu między sesjami bez strat. Wymagane są dwa formaty (JSON i XML), czytelna walidacja oraz round-trip. Teren, LOS i A* są częścią tego samego kontraktu, bo decydują o tym, co scenariusz znaczy w symulacji.

## Decyzja

- JSON: bezpośrednia serializacja modeli Pydantic v2, extra="forbid", walidacja całego scenariusza przy każdym zapisie/odczycie.
- XML: xml.etree.ElementTree z jawnym schematem elementów (scenario, map, terrain, weapons, units, model), kodami terenu o/f/w, wymaganymi atrybutami i odrzucaniem nieznanych elementów. Brak automatycznego uzupełniania brakujących sekcji.
- Round-trip: scenario -> JSON/XML -> scenario musi zwrócić identyczny model_dump(). Przykłady w tactical_sim/data/ są generowane jednym skryptem i testowane w obu formatach.
- Teren: lista rows × cols w kolejności południe→północ; otwarty, las, woda. Woda nieprzejezdna i nie blokuje LOS; las przejezdny, blokuje LOS i ogranicza prędkość do 0,25*v0.
- LOS: superpokrycie DDA; las w każdym dotkniętym kwadracie (także narożniku) blokuje widoczność.
- A*: koszt czasu, 8 kierunków, teren otwarty v_max, las 0,25*v0, woda nieprzejezdna; brak trasy jest jawnym błędem.

## Alternatywy

1. Pickle — szybki, ale nieprzenośny i niebezpieczny; odrzucone.
2. YAML — wygodny ręcznie, ale dodatkowa zależność i słabsze typowanie; odrzucone.
3. SQLite — dobry dla wielu scenariuszy, ale nie spełnia wymagania plików JSON/XML; odrzucone.
4. Pełna macierz XML — większa i trudniejsza w walidacji; odrzucone.
5. LOS przez rasteryzację punktów — szybsza, ale niestabilna na skosach; odrzucone po review.

## Konsekwencje

- Schemat ma wersję 1.0; zmiana pól wymaga migracji i nowego ADR.
- XML jest celowo węższy niż JSON (kody terenu, brak nieznanych elementów); użytkownik dostaje komunikat po polsku.
- Pow(j) w wykrywaniu jest nadal przybliżeniem W*H (bez rzutu zależnego od kierunku); jawnie w DOMAIN_SPEC §9.
- Testy serializacji, LOS i A* są obowiązkowe przy każdej zmianie formatu lub terenu.
