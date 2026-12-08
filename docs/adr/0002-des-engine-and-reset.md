# 0002. Dyskretno-zdarzeniowy silnik i reset procesu niszczenia

- Status: accepted
- Data: 2026-12-08
- Issue: 05, 09

## Kontekst

Model z `model_walki-projekt_2026.pdf` opisuje naprzemienne wykrywanie i strzelanie, zdarzenia o rozkładzie wykładniczym oraz obowiązkowy reset procesu niszczenia po zmianie położenia dowolnej jednostki. Potrzebny jest deterministyczny, testowalny przebieg z jednym ziarnem losowości.

## Decyzja

- Jeden `Simulation` z kolejką priorytetową `(time, seq, kind, payload)`; `step()` zwraca jedno zdarzenie.
- `epoch` rośnie przy każdym ruchu; wszystkie oczekujące zdarzenia detekcji/ognia z poprzedniej epoki są odrzucane, zbiory wykrytych celów są czyszczone, a detekcje planowane od nowa.
- `random.Random(seed)` jest jedynym źródłem losowości; kolejność zdarzeń jest deterministyczna.
- Intensywność ognia typu `i`: `lambda_s(i) * count_i / N`; każdy strzał zużywa 1 amunicję; cel wybierany równomiernie spośród wykrytych.
- Wykrywanie: `Exp(mu(j,r)/N)` na parę; `mu` z powierzchni celu i zasięgu.

## Alternatywy

1. **Symulacja krokowa o stałym `dt`** — prostsza, ale gubi dokładność zdarzeń wykładniczych i utrudnia odtworzenie resetu; odrzucone.
2. **Wiele procesów/workerów** — niepotrzebne dla skali scenariusza, psuje determinizm; odrzucone.
3. **Reset tylko dla poruszającej się jednostki** — sprzeczne z wymaganiem „dowolnej jednostki”; odrzucone.

## Konsekwencje

- Reset jest jawnym, testowalnym zdarzeniem; test regresyjny wymagany.
- Zdarzenia mogą być gęste przy dużym ogniu; UI ogranicza dziennik do 300 pozycji.
- Zmiana kolejności losowań zmienia przebieg — test determinizmu pilnuje kontraktu.
