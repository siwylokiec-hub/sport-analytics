SPORT ANALYTICS 4.3 — DARK ANALYTICS CONSOLE
Aktualizacja istniejącej wersji 4.2 (14 plików). Nie jest to pełna instalacja.

INSTALACJA
1. Rozpakuj archiwum ZIP i wgraj wszystkie 14 plików do głównego katalogu
   repozytorium siwylokiec-hub/sport-analytics, gałąź main.
2. Commit changes > Actions > Run workflow > main.
3. Po zielonym statusie odśwież Ctrl+F5.
Nie usuwaj istniejących baz, plików ani workflow. Nie podmieniaj index.html
ręcznie: build_site.py generuje stronę z szablonów.

PRZEBUDOWA
- Wąska nawigacja boczna (94 px) na komputerze, przewijany pasek na telefonie.
- Górny pasek kontekstowy, odnośnik wyszukiwania globalnego i kontroli źródeł.
- Czarno-granatowy układ paneli, od nowa rozplanowana siatka strony głównej.
- Prawdziwy kalendarz miesięczny z przechodzeniem między miesiącami,
  oznaczaniem dat z danymi i wyborem daty. Kafelki liczbowe i udział kategorii
  w wybranym dniu; panel ulubionych, aktywności 7 dni i stanu danych.
- Kompaktowe grupy ligowe z okrągłymi flagami. Dodatkowe kolumny w wierszach,
  gdy jest miejsce: w piłce HT, rożne i żółte kartki; w NBA zbiórki, asysty,
  trójki; w NHL strzały, hity, minuty kar, jeśli oba wyniki są dostępne.
- Szersze szczegóły meczu, turkusowo-zielone porównanie wartości obu stron,
  wykresy formy, dwa osobne odsetki wygranych z prób historycznych i mapa goli.
  Wykresy nie są prawdopodobieństwem spotkania ani transmisją na żywo.
- Boksowy układ profili piłkarskich, NBA, NHL i darta: kafelki, rzeczywiste
  linie wyników, bilans i forma. Tenis: oddzielne panele formy i serwisu.
- Porównywarka profili ma belki wyłącznie dla nieujemnych, dostępnych liczb.
- Typy dnia: bardziej zwarte karty i wizualizacja częstości historycznej.
- Studio, kreator, łamaki, ryzykowne typy i archiwa zachowują funkcje, dostają
  wspólny układ i kolorystykę.
- Brak zdjęć zawodników, logotypów klubów i sztucznie tworzonych wartości.

ŹRÓDŁA
Nie dodano integracji Flashscore ani Sofascore. W dotychczasowym kodzie są
m.in. OpenFootball, Football Charts, World Football Database, David Schoch,
publiczne zbiory NBA i NHL, SportsDataverse, Jeff Sackmann oraz Wikipedia.
Wersja 4.3 nie zmienia źródeł, modeli, zapisów typów dnia ani aktualizacji.
Brak nowych płatnych API, tokenów, płatnej bazy lub nowego hostingu.
Kursy, statystyki live, składy i inne braki nie są uzupełniane fikcyjnymi danymi.

TESTY
158 testów Python (w tym testy składni JS i struktury), pełny build na bazie
testowej, kontrola lokalnych plików, symulacje DOM kalendarza, analiz, Studio
i kreatora. Nie uruchomiono produkcyjnego workflow ani rzeczywistego
renderowania graficznego: zainstalowana komenda Chromium nie miała binarium.
Ostateczny wygląd trzeba sprawdzić w przeglądarce po wdrożeniu.
