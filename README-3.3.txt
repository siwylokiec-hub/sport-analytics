SPORT ANALYTICS 3.3 — MECZE JAKO STRONA STARTOWA

Wdrożenie:
1. Rozpakuj paczkę. Prześlij 8 plików do głównego katalogu repozytorium (main) i zatwierdź Commit changes.
2. Nie zmieniaj main.yml. Workflow wersji 3.2 uruchamia testy test_v32 oraz build_site.py, który buduje także nową stronę startową.
3. Actions -> Sport Analytics - dane i publikacja -> Run workflow -> main.
4. Sprawdź log "Match calendar:" z liczbą zapisanych spotkań i miesięcy. Poczekaj na zielony deploy. Wejdź na adres GitHub Pages; odśwież Ctrl+F5, jeśli pamięć podręczna pokazuje starszą wersję.

Wszystkie dotychczasowe zakładki zostały zachowane. Nowe wejście index.html wyświetla mecze bieżącego dnia (Europe/Warsaw); strzałki i pole daty pozwalają wybierać dowolną datę. Dane są grupowane według dat źródłowych, najczęściej lokalnych dla rozgrywek. Dostępne są tylko rzeczywiste daty, a przyszłe spotkania tylko wtedy, gdy są w publicznym terminarzu. Nie ma gwarancji kompletności ani wyników na żywo. W tenisie nie utożsamiamy daty rozpoczęcia turnieju z datą każdego meczu. W siatkówce wyniki bez daty pozostają w archiwum dyscypliny. Forma i H2H wyłącznie przed wybraną datą, w tej samej lidze. Szczegóły są ładowane na żądanie; brak wartości nie jest zerem. Ulubione są zapisywane lokalnie w przeglądarce.

Testy: 91 testów Python (w tym 3 nowe), 7 Trend Core JS, lokalna budowa i sprawdzenie odnośników, symulacja interakcji DOM z wygenerowanymi danymi. Nie zweryfikowano wyglądu w przeglądarce (brak działającego Chromium w środowisku testowym). Publikacja i objętość kompletnego archiwum wymagają weryfikacji w Actions.
