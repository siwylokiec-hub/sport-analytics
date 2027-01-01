SPORT ANALYTICS 4.2 – ANALYTICAL WORKSPACE
Aktualizacja istniejącej wersji 4.1, nie pełna instalacja od zera.

WDROŻENIE
1. Rozpakuj ZIP. Wszystkie 15 plików są w katalogu głównym.
2. Otwórz https://github.com/siwylokiec-hub/sport-analytics (main).
3. Add file > Upload files; przeciągnij wszystkie 15 plików, bez folderu ZIP.
4. Commit changes. Actions > istniejący workflow > Run workflow > main.
5. Po zielonym statusie odśwież stronę Ctrl+F5.
Nie usuwaj istniejących plików, danych ani workflow. Nie podmieniaj index.html ręcznie:
build_site.py tworzy stronę z matches_home.html, tak jak wcześniej.

NOWY WYGLĄD
- Oryginalny czarno-granatowy układ, zielone i turkusowe akcenty.
- Zamiast stałego szerokiego panelu: kompaktowe górne menu z grupami.
- Strona główna: rzeczywiste liczby wybranego dnia i dyscypliny, lista meczów,
  odrębne grupy krajów z okrągłymi flagami, panel 7 dni z liczebnością danych,
  ulubione, data ostatnich danych, odnośniki do narzędzi.
- Szczegóły: porównanie średnich i formy obok siebie, W/R/P kolorami, H2H
  z wyborem 5/10/20/50/100; rozkład bramek według minut tylko przy kompletnych
  dostępnych minutach zgodnych z wynikiem. Brak podziału na zespoły, jeśli
  źródło nie dostarcza wiarygodnego przypisania.
- Studio i profile: filtry w poziomie, pełniejsza powierzchnia robocza.
- Responsywny CSS; bez kopiowania cudzej aplikacji.

KREATOR ZALEŻNOŚCI – nowa osobna zakładka
- Sport > kraj > liga/klub > drużyna/zawodnik. Do 6 warunków AND/OR.
- 5/10/15/20/50/100/250 ostatnich występów, rywal/H2H, miejsce/nawierzchnia,
  przedziały dat, porównanie dwóch przedziałów czasu (w dostępnym wycinku).
- Liczba zdarzeń, procent, kompletność, najdłuższa i bieżąca seria,
  dolna granica Wilsona, ranking profili z >=15 kompletnymi pomiarami.
- W AND i OR wspólna próba: rekord musi zawierać wszystkie wymagane wartości.
  Brak danych nie jest zerem. Serię przerywa brak potwierdzenia.
- Lista konkretnych dat, rywali, wyników, wartości; filtr tylko spełnionych.
- CSV zabezpieczony przed formułami arkusza, druk/PDF przez przeglądarkę.
- Do 30 zapisanych konfiguracji w lokalnej przeglądarce (nie konto w chmurze).
- Proste polecenia po polsku, np. "ostatnie 20 meczów, rożne powyżej 8,5".
  Parser rozpoznaje wybrane szablony; nie jest generatywną AI.
- Gotowe reguły m.in. HT/FT, gole+rożne, gol w obu połowach, serie,
  punkty+zbiórki (gdy dane są dostępne).

DANE
- Dodatkowe pola z potwierdzonych wyników HT/FT, statystyk graczy i dat:
  stracone w połowach, wygrane połowy, gole w obu połowach drużyny i meczu,
  zwycięstwo gospodarza/gościa, remis, triple-double przy pełnym boxscore,
  odstęp dni od poprzedniego znanego meczu w danej lidze (nie realne zmęczenie).
- Aktualizacja pozostaje w dotychczasowym GitHub Actions. Nie dodano płatnych
  API, tokenów, płatnej bazy/hostingu ani usług AI.
- Dane kreatora: do 250 występów na profil z dotychczasowych shardów.
  Nie jest to cała historia ligi; osobne archiwum i H2H zachowano.
- Nie dodano nowych zewnętrznych źródeł, NFL/baseball/piłki ręcznej, pełnego
  live, kontuzji, powiadomień w tle ani wersji angielskiej. Potrzeba sprawdzonych
  legalnych danych lub innej infrastruktury. Nie generujemy brakujących wyników.
- Wszystkie wcześniejsze zakładki, typy dnia, łamaki, trójkąty i dzienniki
  pozostają, bez zmiany ich modeli i rozliczeń w tej aktualizacji.

TESTY
155 testów Pythona, testy JS kreatora i symulacje DOM (kalendarz, analizy,
Studio, kreator); pełen build na syntetycznej bazie i kontrola odnośników.
Nie uruchomiono produkcyjnego workflow ani rzeczywistego renderowania
w przeglądarce – środowisko nie miało działającego Chromium.
