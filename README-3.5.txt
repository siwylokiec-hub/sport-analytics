SPORT ANALYTICS 3.5 — aktualizacja z 3.4.2
1. Rozpakuj ZIP. W repozytorium sport-analytics na gałęzi main wgraj wszystkie pliki z ZIP, na główny poziom repozytorium, zastępując istniejące pliki o tych samych nazwach.
2. Commit changes. Nie zmieniaj main.yml ani plików danych.
3. Actions -> uruchom obecny workflow Sport Analytics (Run workflow). Poczekaj na zielony wynik aktualizacji oraz publikacji Pages.
4. Odśwież stronę Ctrl+F5. Sprawdź Mecze -> wybrany mecz -> Statystyki, Analizy, zakładki dyscyplin oraz Łamaki.
Zmiany: panel boczny wyboru profilu, nowe rozmieszczenie statystyk i porównywarki, odrębna zakładka Analizy, osadzone laboratorium trójkątów, statystyki potwierdzone zapisane w kalendarzu oraz porównanie maksymalnie 15 wcześniejszych spotkań dla każdej strony. Istniejące bazy pozostają bez zmian. Brak danych nie jest zerem.
Testy: 98 testów Python, 7 testów Trend Core, test DOM kalendarza (także symulowana niedostępność archiwum trójkątów), pełna lokalna kompilacja na danych testowych i walidacja odnośników. Przeglądarka lokalna nie uruchomiła się; wygląd na docelowym GitHub Pages należy zweryfikować po wdrożeniu.
