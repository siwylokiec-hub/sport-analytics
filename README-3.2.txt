SPORT ANALYTICS 3.2 — instrukcja

1. Rozpakuj ZIP. Wgraj wszystkie pliki do głównego katalogu repozytorium (main), zastępując pliki o tych samych nazwach. Zatwierdź commit.
2. Następnie zastąp zawartość .github/workflows/main.yml nowym workflow 3.2 (osobny plik/instrukcja).
3. Actions -> Sport Analytics - dane i publikacja -> Run workflow -> main.
4. Sprawdź logi: Football deep (openfootball, south, pddl-stats), Deep football integrated, NHL static season, Historical NBA player boxes, Triangle lab, GitHub Pages deploy.

Nowe pliki źródłowe są publicznymi CSV, JSON, TXT i Parquet; nie wymagają API ani klucza. Zachowane są wcześniejsze źródła i dane, przy konflikcie wyników importer nie wybiera losowego wyniku. Nie gwarantujemy kompletnego dostępu u dostawcy. Nie uzupełniamy xG zmyślonymi danymi. Poszerzone globalne archiwum piłkarskie linkowane jest z profili, analizy i archiwum; ostatnie trzy lata z wybranych źródeł trafiają także do dotychczasowych widoków. Nie powielamy całego archiwum w pojedynczym JSON. Harmonogram: codziennie 09:00 Europe/Warsaw.

Źródła:
- OpenFootball football.json i south-america — public domain / CC0.
- datasets/football-datasets — ODC PDDL 1.0; dane Football-Data.co.uk, normalizacja i łączenie.
- schochastics/football-data — ODC BY 1.0; David Schoch.
- NocturneBear/NBA-Data-2010-2024 — MIT dla repozytorium; prawa lig i pierwotnych dostawców pozostają zastrzeżone.
- SportsDataverse fastRhockey-nhl-data — CC BY 4.0, przetworzone dane NHL; prawa pierwotnego dostawcy pozostają zastrzeżone.

Testy lokalne: 88 Python, 7 Trend Core JS; sprawdzenie budowy strony i lokalnych odnośników. Pobranie całych żywych zbiorów i końcowy deploy należy sprawdzić w GitHub Actions.
