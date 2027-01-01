SPORT ANALYTICS 4.1 — NOWY UKŁAD I DANE
Aktualizacja istniejącej wersji 4.0, nie kompletna instalacja od zera.

INSTALACJA
1. Rozpakuj ZIP.
2. W repozytorium siwylokiec-hub/sport-analytics, w gałęzi main, wybierz Add file > Upload files.
3. Umieść wszystkie 20 plików w głównym katalogu, bez dodatkowego folderu.
4. Commit changes. Actions > istniejący workflow > Run workflow > main.
5. Gdy workflow będzie zielony, odśwież stronę Ctrl+F5.
Nie usuwaj istniejących danych, workflow, historii ani wcześniejszych modułów.

ZMIANY UKŁADU
- Na komputerze stałe boczne menu pogrupowane w Przegląd, Dyscypliny, Prognozy i łamaki, Baza.
- Na telefonie przewijane, kompaktowe menu, bez zasłaniania treści.
- Kalendarz i Analizy: filtry po lewej i wyniki po prawej na większym ekranie.
- Studio: kraj przed ligą, także dla ELO i sieci łamaków; flaga przy wybranym kraju; osobna kolumna narzędzi na szerokim ekranie.
- Kontrola jakości według ligi, kraju, sportu: ostatni wynik, szczegółowe statystyki, pokrycie, terminarze, konflikty.
- Dotychczasowa kolorystyka, funkcje, dzienniki i istniejące automatyzacje zachowane.

DANE
- OpenFootball World CC0: dodane wskazane katalogi Egiptu, Maroka, Algierii, Izraela, Tunezji i Nigerii. Daty niejednoznaczne odrzucane.
- Na siedmiu rzeczywistych plikach z pięciu krajów odczytano 1449 rekordów (sezony 2024/25, 2025/26), przed deduplikacją z istniejącą bazą. Nie oznacza to 1449 nowych meczów. Nigeryjski plik 2024/25 nie przeszedł walidacji dat.
- Zachowanie istniejącej kopii sezonu przy częściowym pobraniu.
- Archiwum Football Charts CC BY 4.0: tygodniowy refresh zamiast jednorazowego cache; dynamiczny limit sezonu; poprawione strefy czasowe dla jednoznacznych państw; minuty goli bez przypisywania ich do zespołu.
- NHL: obecny sezon sprawdzany codziennie, maks. dwa starsze sezony w rotacji, od 2010/11.
- Tenis: styczeń odświeża również poprzedni rok. Daty turniejowe nadal oznaczane jako przybliżone.
- Studio wykorzystuje do 8 lat dokładnie datowanych rekordów (maks. 250 występów na profil). Brak nowego źródła NBA, darta lub PlusLigi; istniejące aktualizacje działają jak wcześniej.
- Źródła: https://github.com/openfootball/world ; https://github.com/ddevetak/football-results-dataset
- Żadne nowe płatne API, żadne klucze, brak źródeł z ograniczeniami kopiowania. Nie pobieramy bezpośrednio danych Football-Data.co.uk, którego regulamin ogranicza automatyzację i publiczne wykorzystanie.

TESTY
152 testy Python w zestawie CI; testy JS Studio Core, Studio DOM, Trend Core, kalendarza; pełna kompilacja na danych testowych + lokalne odnośniki. Nie testowano renderowania w rzeczywistej przeglądarce ani produkcyjnego workflow w tej wersji.
Aktualizacje zależą od dat i zakresu faktycznie dostępnych publicznych plików; nie są gwarancją aktualności wszystkich rozgrywek na dzień wdrożenia.
