SPORT ANALYTICS 3.6 — AKTUALIZACJA Z 3.5.1

1. Rozpakuj ZIP. W repozytorium sport-analytics wybierz Add file > Upload files.
2. Przeciągnij bezpośrednio wszystkie 19 plików kodu z paczki (nie cały ZIP, nie podfolder).
   README jest opcjonalny. Nie usuwaj istniejących plików danych i workflow.
3. Commit changes na main.
4. Actions > Sport Analytics - dane i publikacja > Run workflow > main.
5. Po zielonym statusie odśwież stronę Ctrl+F5.
   Przy pierwszej aktualizacji dziennik 3.6 może być pusty, jeśli nie ma 15 potwierdzonych
   spotkań w próbie lub nie ma potwierdzonego terminarza. Nie wstawiamy prognoz wstecz.
6. Harmonogram pozostaje o 09:00 czasu polskiego w dotychczasowym main.yml.

NOWOŚCI:
- Ranking całych meczów oraz pojedynczych drużyn, po maks. 10 zdarzeń.
- Minimum 15, maks. 20 znanych spotkań na stronę (120 dni), ostatni wynik w 45 dniach.
- Chronologiczny test częstości vs wcześniejsza średnia ligowa (Brier), 60 dni testowych.
- Utrwalany dziennik, rozliczenia i raporty dzienne / tygodniowe / miesięczne.
- Wskaźniki kompletności i aktualności wszystkich sportów i lig.
- Profile 5/10/15/20/50, wykresy formy, porównanie dostępnych lat lub okresów lipiec–czerwiec.
- Wykrywanie zaobserwowanych zmian w logach zawodników, rozszerzenie metryk NBA.
- Test trójkątów na oddzielonych czasowo danych z widoczną próbą ze ścieżką i bez niej.
- Filtr ulubionych w rankingu i cache analizy historii w przeglądarce.
- Tenis: kontrola aktualnego rocznika w publicznym repozytorium Jeffa Sackmanna
  (CC BY-NC-SA 4.0, tylko niekomercyjnie); dotychczasowe archiwum zachowane.
- Siatkówka: rozszerzona próba pozyskania archiwum polskiej najwyższej ligi mężczyzn od 2010
  (Wikipedia, CC BY-SA 4.0), wyłącznie jawne pełne daty; maks. 2 starsze sezony na przebieg.

OGRANICZENIA:
Nie ma płatnego API, kluczy ani zależności od ChatGPT Plus. Nie oznacza to, że źródła
są kompletne, dostępne codziennie lub że dane są na żywo. Daty rozpoczęcia turniejów
tenisowych NIE są datami meczów. Nie dodano nieweryfikowalnych terminarzy tenisowych,
niepotwierdzonych składów ani kursów bukmacherskich. Dart pozostaje w statystykach,
bez automatycznych typów z niepotwierdzonych linii. Nie każdy mecz ma statystyki.
Dane sezonowe z archiwów nie mają być komercyjnie redystrybuowane bez uprawnień.
Testy: 103 testy unittest, lokalna budowa strony i symulacje DOM. Nie sprawdzono
live pobierania danych ze wszystkich źródeł w tym środowisku. Przepływ GitHub
Actions jest zachowany. Nie nadpisano żadnego istniejącego workflow ani bazy JSON.
