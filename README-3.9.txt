SPORT ANALYTICS 3.9 – aktualizacja istniejącej aplikacji
=====================================================
1. Rozpakuj ZIP. W repozytorium sport-analytics, na gałęzi main, wybierz Add file > Upload files.
2. Przeciągnij 25 rozpakowanych plików (nie ZIP i nie jego folder) do głównego katalogu repozytorium. Zatwierdź Commit changes.
3. Wejdź w Actions i uruchom dotychczasowy workflow aktualizacji statystyk (Run workflow, main).
4. Po ukończeniu sprawdź zakładki Piłka nożna > Ekstraklasa, Typy dnia > Piłka nożna > Drużyna oraz Typy dnia > NBA > Zawodnik. Wybierz przyszłą datę i konkretną statystykę.
Nie usuwaj istniejących danych, katalogów ani workflow. Nie podawaj żadnego klucza API.

Co zmieniono:
- Prognozy 14 dni, osobne listy do 10 na sport oraz poszczególne statystyki. Piłka: np. rożne konkretnego klubu; NBA: punkty, zbiórki, asysty, 3PM, przechwyty, bloki i kombinacje.
- Linie modelowe są obliczane z historii, NIE są potwierdzonymi ofertami bukmacherów. Prognozy wyłącznie przy wystarczających danych. Brak danych nie jest zerem. Udział zawodnika w przyszłym meczu nie jest potwierdzony.
- Dziennik zachowuje wcześniejsze prognozy. Rozliczenia NBA na podstawie kompletnych zgodnych statystyk końcowych. Brak potwierdzenia pozostawia prognozę nierozliczoną. Nie dopisujemy historycznych prognoz po meczu.
- Ekstraklasa: historyczne wyniki, HT, zarejestrowane gole, strzelcy, kartki, zmiany, sędziowie i inne dostępne dane, osobny widok sezonów i drużyn, pokrycie źródeł. Dane o incydentach nie są pełnymi statystykami kartkowym.
- Źródła: https://github.com/schochastics/football-data (ODC-BY 1.0; archiwum Ekstraklasy 2014/15–2024/25), https://github.com/openfootball/europe (CC0), https://github.com/ddevetak/football-results-dataset (CC BY 4.0; Polska 2023/24–2025/26). Rzeczywiste pokrycie zależy od wyników synchronizacji. Bieżące TXT pobierane, jeżeli są dostępne. Nie gwarantujemy kompletu sezonu 2026/27.
- Dodatkowe archiwa zdarzeń innych lig są pobierane stopniowo. Zdarzenia uzgadniane z istniejącymi meczami.
- Opcjonalny przykładowy CSV ma tylko nagłówki. Jeżeli pozyskasz dane dozwolone do publicznego rozpowszechniania, możesz skopiować szablon jako ekstraklasa_authorized.csv i uzupełnić rzeczywiste wartości oraz source, license, attribution. Nie wpisuj zer zamiast brakujących danych. Bez pełnych danych nie można potwierdzić rożnych, xG, fauli, strzałów i innych statystyk w każdym spotkaniu.
- Testy lokalne: 154 wykonane testy Python (odkrywanie testów, w tym ponowne importy klas); 7 JS Trend Core; test DOM na danych przykładowych; kontrola składni. Porównano 306 rzeczywistych meczów Ekstraklasy sezonu 2024/25 z dwóch źródeł (zgodność dat, zespołów, FT). Pełny przebieg GitHub Actions i ostateczne pokrycie produkcyjne wymagają uruchomienia w repozytorium.

NOWOŚĆ 3.9 – osobna zakładka Typy ryzykowne
- Trzy sekcje, maksymalnie trzy różne spotkania w każdej: podwyższone (kurs modelowy 2–poniżej 3), wysokie (3–poniżej 5), bardzo wysokie (5+).
- Kurs modelowy to odwrotność wygładzonej częstości (trafienia + 0,5)/(liczba pomiarów + 1). Nie jest rzeczywistym kursem, nie uwzględnia marży i brak skalibrowanego prawdopodobieństwa dla tego modułu.
- Nie generujemy pozycji bez minimum 15 pomiarów i 2 obserwowanych trafień. Przy braku danych sekcja może być niepełna lub pusta.
- Osobny dziennik zapisanych prognoz, dzienne rozliczenia, podgląd 14 dni. Brak potwierdzonego wyniku pozostawia wpis oczekujący.
- Rzeczywiste kursy bukmacherów nie są dostępne bez zweryfikowanego źródła; zakładka działa całkowicie bez API.
- 6 nowych testów modułu (granice kategorii, limit, rozliczenie, rzadkie zdarzenie, nawigacja, zachowanie dziennika).
