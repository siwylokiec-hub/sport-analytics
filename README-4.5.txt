SPORT ANALYTICS 4.5 — DZIEŃ, ROZLICZENIA, KALENDARZ I ŹRÓDŁA
Aktualizacja istniejącej wersji 4.4. Nie jest pełną instalacją.

1. Rozpakuj ZIP. Wszystkie 22 pliki wgraj do katalogu głównego repo
   siwylokiec-hub/sport-analytics (main), zastępując pliki o tych samych nazwach.
2. Commit changes. Actions > aktualizacja statystyk > Run workflow > main.
3. Po zielonym workflow i wdrożeniu Pages odśwież Ctrl+F5.
Nie usuwaj istniejących baz, katalogów, workflow ani innych modułów.
Istniejący workflow codziennie aktualizuje dane i zapisuje nowe cache.

TYPY
- Tylko dzień bieżący, Europe/Warsaw. Przyszłe, przedwcześnie zapisane
  i niezgodne z dniem publikacji typy są wyłączane z publicznego dziennika.
  Ich kopie pozostają w źródłowym insights.json do audytu.
- Domyślna historia: wczoraj, maksymalnie TOP 10 w wybranym zakresie.
  Alternatywne warianty i przekrojowy raport są dostępne oddzielnie.
- Po 3 dniach bez wiarygodnych danych rozliczeniowych pokazujemy "Brak danych
  do rozliczenia", nie "przegrany". W kolejnych uruchomieniach rozliczanie
  jest nadal ponawiane na zachowanym zapisie.
- Typy ryzykowne: dziś + 7 minionych dni, każdy rozwijany osobno;
  maks. po 3 na kategorię. Nie generujemy przyszłych typów.
- Zachowujemy istniejący model oraz harmonogram.

KALENDARZ I DANE
- Wszystkie grupy lig obecne w danych danego dnia, nie jedynie pierwsze
  100 spotkań; do 12 wierszy w każdej lidze na początek, rozwijane,
  oraz możliwość pokazania wszystkich. Przy zmianie dnia reset kraju i ligi.
- Wykorzystanie dokładnie datowanych potwierdzonych wyników z istniejących
  cache football*.json. Przy scaleniu nowy potwierdzony wynik może uzupełnić
  wcześniejszy rekord UNKNOWN.
- OpenFootball Football.TXT (CC0), 10 repozytoriów krajowych, wyłącznie
  jednoznaczne pliki ligowe, wyniki do 3 sezonów oraz opublikowane terminarze.
- 11footy, https://github.com/fm-devlab/11footy-dataset (CC BY-NC 4.0,
  tylko niekomercyjnie). 10 lig, SHA256, pliki SQLite, filtrowanie i normalizacja,
  bramki, do przerwy, rożne, strzały, celne, faule, kartki z warstwy report.
  Stare wydanie nie dostarcza dzisiejszych terminarzy. Źródło nie jest API.
  https://creativecommons.org/licenses/by-nc/4.0/
- Nowe źródła mogą zwracać starsze dane lub być czasowo niedostępne.
  Zachowujemy poprzednie rekordy; nie deklarujemy kompletu światowych meczów.
  Nie dodano niedozwolonego scrapingu Sofascore / Flashscore / Superscore.
  Pozostałe źródła NBA, NHL, dart, tenis i siatkówka zachowane.

WERYFIKACJA
- 166 testów jednostkowych (w tym 4 nowe): OK.
- Budowanie na bazie testowej i symulacje DOM kalendarza, Studio i kreatora: OK.
- Aktualne publiczne data.json GitHub sprawdzone: na 2027-01-02 przed poprawką
  15 zapisanych spotkań piłki (Premier League i Ligue 1). Część starych URL 404.
- Źródłowe pliki TXT przykładowo sprawdzone z czterech lig, 11footy przetestowane
  na syntetycznej bazie zgodnej z opublikowanym schematem. Najnowsze wydanie
  11footy znalezione 2026-11-10; nie potwierdzono z niego wyników styczniowych.
- Pełnego pobrania nowych źródeł i produkcyjnego workflow nie wykonano lokalnie.
