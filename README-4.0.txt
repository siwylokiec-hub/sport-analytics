SPORT ANALYTICS 4.0 — STUDIO
Aktualizacja istniejącej wersji 3.9 (nie kompletna instalacja od zera).

INSTALACJA
1. Rozpakuj ZIP.
2. W repozytorium siwylokiec-hub/sport-analytics, w gałęzi main, wybierz Add file > Upload files.
3. Wgraj wszystkie 18 plików z ZIP do głównego katalogu (bez dodatkowego folderu).
4. Potwierdź nadpisanie istniejących plików i Commit changes.
5. Actions > Aktualizacja statystyk sportowych (istniejący workflow) > Run workflow > main.
6. Po zakończeniu sprawdź zakładkę Studio oraz datę danych. Odśwież stronę Ctrl+F5.
Nie usuwaj istniejących plików, danych, historii ani workflow.
Nie są wymagane klucze API ani nowe sekrety. Aktualizacja dzienna korzysta z istniejącego harmonogramu 09:00 Europe/Warsaw.

NOWOŚCI
- Studio: globalna wyszukiwarka, porównywarka profili, filtry okresu i kontekstu, własny próg i skaner, wykresy, korelacja, CSV.
- Próbki do 250 występów na profil; archiwum pozostaje osobne.
- Porównanie modeli na wcześniejszych dniach: częstość, świeżość i kontekst; wskaźnik Brier i kalibracja.
- Ranking ELO w obrębie ligi, zmiany formy, sieć historycznych trójkątów, jakość danych i dzienniki.
- Integracja dodatkowych publicznych plików OpenFootball World (CC0), zależna od dostępności konkretnych plików.
- NBA, NHL i pozostałe sporty korzystają z danych już posiadanych; dodatkowe metryki tylko gdy dane źródłowe pozwalają je policzyć.
- Przetwarzanie w tle w przeglądarce z wariantem awaryjnym; dane profili dzielone na części.

OGRANICZENIA
Nie jest to transmisja live ani nowy feed kursów bukmacherskich. Nie uzupełniamy braków fikcyjnymi wynikami.
Eksperymentalne modele nie zastępują automatycznie dotychczasowych prognoz.
Graf historycznych trójkątów nie dowodzi przewidywalności meczów.
Nie dodano nowych źródeł szczegółowych statystyk wszystkich zawodników i lig ani aplikacji natywnej/push.
Rzeczywista kompletność i aktualność danych zależy od następnego wykonania workflow.
Testy lokalne i symulacja DOM nie zastępują weryfikacji wizualnej na faktycznej stronie.

Źródło dodatkowego archiwum: https://github.com/openfootball/world (public domain / CC0).
