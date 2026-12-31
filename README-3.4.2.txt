SPORT ANALYTICS 3.4.2

1. Rozpakuj ZIP. Prześlij wszystkie 14 plików do głównego katalogu repozytorium (main) i zatwierdź.
2. Nie zmieniaj main.yml. Aktualny workflow wywołuje test_v32 oraz build_site.py, który przygotuje nową wersję i dane.
3. Actions -> Sport Analytics - dane i publikacja -> Run workflow -> main. Zaczekaj na zielony update i deploy.
4. Odśwież stronę przez Ctrl+F5.

Zmiany:
- Kompletność sezonów, liczby meczów oraz statystyk drużyn/zawodników NBA i NHL: w odpowiedniej zakładce. Tabela rozwijana. Stary adres przekierowuje do bazy wybranego sportu.
- Menu główne ograniczone do Mecze, dyscyplin, Typów dnia, Łamaków i Łamaków dnia. Pozostałe narzędzia dostępne z kontekstu dyscypliny i odnośników, bez usuwania danych.
- Brak opcji "Wszystkie" w wyborze dyscypliny na stronie Mecze. Domyślna piłka nożna. Okrągła graficzna flaga (lokalne PNG), pogrubiona biała nazwa kraju nad mniejszą nazwą ligi oraz większa przerwa każdej ligi.
- Delikatne niebieskie/fioletowe akcenty na czarnym tle. Bez zmiany kolorów wyników.
- Kalendarz: najnowsze 45 dni i wszystkie przyszłe dni w osobnych plikach dziennych; starsze daty w maksymalnie siedmiodniowych porcjach w obrębie miesiąca. Odczyt żądanej porcji zamiast całego miesiąca. Osobne migawki profili, statystyk i archiwum według sportu.
- Flagi: oryginalne grafiki PNG wyodrębnione z Noto Color Emoji (Google, SIL OFL 1.1), bez zewnętrznych żądań; licencja w country-flags-LICENSE.txt. Okrągłe wycięcie realizuje CSS. Flagi większości krajów w bazie; przy nieznanym kraju globus.
- Bez API i płatnych usług. Zakres statystyk i terminarzy bez zmian.
Testy: 94 Python, 7 Trend Core JS, lokalna budowa i walidacja odnośników, symulacja interakcji kalendarza. Nie mierzono wydajności produkcyjnej ani nie sprawdzono renderowania w rzeczywistej przeglądarce.
