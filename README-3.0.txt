SPORT ANALYTICS 3.0 — fundament trójkątów
Wgraj 7 plików kodu z ZIP do głównego katalogu repozytorium i zatwierdź.
Następnie zastąp .github/workflows/main.yml osobnym plikiem main-v30.yml.
Actions > Sport Analytics - dane i publikacja > Run workflow.
Nie usuwaj istniejących danych, poprzednich modułów ani requirements.txt.

Nowe archiwa są pobierane przez GitHub Actions (nie przez komputer użytkownika).
Źródła:
- Damir Devetak / Football Charts, 76 805 rekordów, 92 ligi, CC BY 4.0.
  https://github.com/ddevetak/football-results-dataset
- Matt Crawford / World Football Database v1.0.0, CC BY 4.0, dane upstream CC0.
  https://doi.org/10.5281/zenodo.24420784
  Wczytywane są udokumentowane, datowane mecze ligowe od 2010, nie cały zbiór.
- Istniejące uzgodnione archiwa Sport Analytics.
Dane CC BY zmieniono: filtr dat, normalizacja nazw i obliczenia.
Nieznane WFB pozostają nieznane. WFB jest zmianą zwycięzcy względem pierwszego gola.
Trójkąty liczone wyłącznie w granicach jednej ligi i sezonu, kierunek zwycięzca -> przegrany.
Cykl nie dowodzi manipulacji. Model nie wyświetla niezweryfikowanej przewagi.
Wyniki backtestu i prognozy zapisują się w osobnych plikach JSON.
Zakres 14 dni jest filtrem na istniejących terminarzach, nie gwarancją ich kompletności.
Przy niedostępnym źródle zachowany zostaje ostatni prawidłowy cache.
