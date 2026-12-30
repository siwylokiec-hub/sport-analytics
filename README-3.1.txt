SPORT ANALYTICS — 3.1
Instalacja: wypakuj ZIP, w repozytorium main wybierz Add file / Upload files
i dodaj wszystkie pliki (bez tworzenia folderu). Commit changes.
Następnie zastąp cały .github/workflows/main.yml osobnym kodem 3.1
i uruchom Actions / Run workflow.
Nie usuwaj istniejących JSON, archiwów ani wcześniejszych modułów.

Nowe źródła: OpenFootball (CC0), OpenFootball South America (CC0),
David Schoch football-data (ODC Attribution 1.0, przetworzone dane),
NocturneBear NBA-Data-2010-2024 (MIT dla zbioru; prawa źródłowe lig
pozostają zastrzeżone), dotychczasowe publiczne pliki NHL i NBA.
Nie wymaga żadnego klucza ani subskrypcji. Workflow 3.1 wyłącza
zapytania do starego OpenLigaDB i zachowuje jego istniejące archiwa.
Wyscout korzysta z bezpośrednich plików Figshare. Dane do analiz
osobistych; należy respektować warunki każdego źródła.

Piłka nożna / Baza wszystkich lig — wybierz kraj, ligę, sezon i klub.
Trójkąty: wizualizacja, skaner 14 dni, archiwum, profile i testy modelu.
NBA i NHL: Kompletność archiwum pokazuje prawdziwe liczby i ostatnie daty.
Nowe archiwa są pobierane podczas pierwszego uruchomienia. Częściowe
źródła są oznaczone; brak HT, WFB, terminarza lub szczegółów nie jest zerem.
Stara baza i statystyki nadal dostępne; największe międzynarodowe
archiwum piłkarskie jest osobnym modułem, nie wszystkie ligi mają
bieżące terminy lub szczegółowe statystyki. Aktualizacja o 09:00
Europe/Warsaw; wykonanie może zacząć się z opóźnieniem.
