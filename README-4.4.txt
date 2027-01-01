SPORT ANALYTICS 4.4 — TYPY TYLKO NA DZIŚ
Aktualizacja istniejącej wersji 4.3; nie jest to pełna instalacja.

1. Rozpakuj ZIP. Wszystkie 10 plików wgraj do głównego katalogu repozytorium
   siwylokiec-hub/sport-analytics (gałąź main). Zastąp pliki o tej samej nazwie.
2. Commit changes.
3. Actions > aktualizacja statystyk > Run workflow > main.
4. Po udanym wdrożeniu Pages odśwież stronę Ctrl+F5.
Nie usuwaj istniejących danych, workflow, layoutu ani innych modułów.

ZMIANY
- Zwykłe i ryzykowne typy: wyłącznie bieżący dzień według Europe/Warsaw.
  Poprzednie zapisane propozycje są w historii, nie w bieżącym rankingu.
- Bez generowania prognoz na 7/14 dni w tych zakładkach.
- Pierwszy niepusty ranking dnia zostaje zapisany; kolejne uruchomienia
  rozliczają jego wyniki zamiast zmieniać opublikowane zdarzenia.
  Jeśli nie ma kwalifikujących się danych, nie wypełniamy listy na siłę.
- Zapis obejmuje również rankingi sportów i poszczególnych statystyk.
- Wybrano 10 propozycji maksymalnie na widok zwykły oraz do 3 na kategorię
  ryzyka. Zachowano filtry, ulubione, modele, dziennik i formaty danych.
- Kalendarz nadal zawiera przyszłe mecze. Skaner i laboratorium łamaków
  nie są modyfikowane.
- Harmonogram istniejącego workflow: 09:00 Europe/Warsaw codziennie,
  również przy zamkniętej przeglądarce. Publikacja po sukcesie Actions/Pages,
  może nastąpić z opóźnieniem. Po zmianie daty strona nie pokazuje wczorajszych
  typów jako dzisiejszych; jeśli jest otwarta, ponawia pobieranie.
- Nie dodano automatycznego scrapingu Sofascore, Flashscore ani Superscore:
  nie potwierdzono uprawnień do automatycznego poboru i publikowania ich danych.
  Dodano odnośniki do ręcznej weryfikacji. Dotychczasowe otwarte źródła,
  bez nowych kluczy i abonamentów, pozostają bez zmian.

WERYFIKACJA LOKALNA
162 testy jednostkowe: OK. Składnia JS: OK. Budowa całej witryny na
danych testowych oraz symulacje DOM kalendarza, Studio i kreatora: OK.
Sprawdzono tylko jeden dzień w publicznych plikach rankingów i zachowanie
wcześniejszych zapisanych prognoz wraz z rozliczeniem w teście.
Aktualnych danych produkcyjnych i wdrożenia GitHub Actions nie zweryfikowano
na żywo. Brak danych nie jest zastępowany wymyślonymi wynikami.
