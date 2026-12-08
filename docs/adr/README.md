# Architektoniczne rekordy decyzji (ADR)

Każda zmiana architektury wymaga ADR. Bez ADR zmiana nie może być zmergowana.

## Format

Plik: `docs/adr/NNNN-krotki-tytul.md` (numer czterocyfrowy, rosnąco).

```markdown
# NNNN. Tytuł

- Status: proposed | accepted | superseded | rejected
- Data: RRRR-MM-DD
- Kontekst: ...
- Decyzja: ...
- Alternatywy: ...
- Konsekwencje: ...
```

## Kiedy

- nowy framework, biblioteka transportowa, baza danych, format pliku,
- zmiana granicy modułów lub protokołu (REST/WS),
- zmiana modelu matematycznego lub sposobu losowania,
- rezygnacja z wcześniejszej decyzji (nowy ADR + status `superseded`).

## Zasady

- ADR opisuje decyzję, nie instrukcję implementacji.
- Linkuj issue i plik, którego dotyczy.
- Nie edytuj zaakceptowanego ADR, żeby „poprawić” historię; dodaj nowy.
