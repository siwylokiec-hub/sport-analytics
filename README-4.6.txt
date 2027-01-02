SPORT ANALYTICS 4.6 — poprawka kalendarza i typów ryzykownych

Instalacja na istniejącej wersji 4.5:
1. Rozpakuj ZIP. Wgraj wszystkie 22 pliki do głównego katalogu repozytorium sport-analytics na GitHubie (nie do nowego folderu).
2. Commit changes.
3. Actions -> aktualizacja statystyk -> Run workflow -> main.
4. Po udanym workflow odśwież stronę Ctrl+F5.
Nie usuwaj istniejących danych, archiwów ani workflow. Nie potrzeba kluczy.

Kalendarz:
- Rozpoznawanie źródłowych dat kolejek, oznaczenie niepotwierdzonych dat i usuwanie duplikatów.
- Dołączono 51 zweryfikowanych spotkań 2–5 stycznia 2027, wraz ze źródłami.
- Nowy importer zbiorczego OpenFootball Europe (CC0), bez kluczy API.
- W teście na kopii danych z GitHub dla 02.01.2027: 41 meczów w 8 ligach zamiast 15 w 2.
- Uzupełnienia z oficjalnych terminarzy są ograniczone do wskazanych dat; nie są automatycznym źródłem wszystkich przyszłych kolejek. Darmowe źródła mogą mieć braki.

Typy ryzykowne:
- Wykluczenie spotkań występujących w zwykłych typach dnia, w tym dla zawodników i drużyn.
- Jeden mecz maksymalnie raz we wszystkich kategoriach ryzykownych.
- Jeżeli brakuje kandydatów, lista będzie krótsza zamiast powtarzać mecze.
- Archiwum poprzednich dni zachowane; wykluczone dzisiejsze duplikaty pozostają w zapisie audytowym.
- Nie oznacza to gwarancji większej trafności prognoz.

Testy: 173 testy Python, symulacje DOM kalendarza, studio, reguł i budowanie strony zakończone poprawnie lokalnie.
Workflow na GitHub należy uruchomić po wgraniu.
