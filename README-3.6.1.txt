SPORT ANALYTICS 3.6.1

1. Rozpakuj ZIP. W repozytorium sport-analytics: Add file > Upload files.
2. Przeciągnij bezpośrednio wszystkie 12 plików kodu (README opcjonalny).
3. Commit changes na main.
4. Actions > Sport Analytics - dane i publikacja > Run workflow > main.
5. Gdy workflow będzie zielony, otwórz stronę i Ctrl+F5.
Nie zmieniaj workflow ani nie usuwaj istniejących danych.

ŁAMAKI: na górze zakładki Łamaki pojawia się sekcja Ostatnie łamaki.
Wyświetla potwierdzone zdarzenia HT/FT, WFB i oba w jednym meczu:
data, kraj, liga, kluby, wynik HT (jeśli znany), FT, kierunek 1/2 lub 2/1,
zwycięzca, źródło i link do kalendarza dnia. Filtry zakresu 7/30/90 dni,
kraju, ligi, typu, kierunku i nazwy drużyny. Najnowsze na górze, pierwsze 30;
dodatkowo maksymalnie 200 starszych zdarzeń do podglądu historycznego.
Lista nie obejmuje wszystkich rzeczywistych wydarzeń, tylko dostępne,
potwierdzone rekordy. Nie uzupełniamy braków fikcyjnymi wynikami.

DANE: poprawa integracji wyniku z nowszych pełnych źródeł, ponowna próba
pobrania archiwów bieżących przy ręcznym workflow, fallback do plików
OpenFootball -full, aktualny sezon pełnych szczegółów en.1/de.1/at.1,
zachowanie zweryfikowanych informacji o bramkach i wyniku do przerwy,
brak zbędnych zapytań o nieaktywne kluby NBA/NHL, próba odświeżenia
bieżącego archiwum ATP/WTA. Bez płatnych API. WFB wymaga potwierdzenia
pierwszej bramki lub jednoznacznego wynikania z rezultatu HT.
Codzienny harmonogram 09:00 pozostaje bez zmian. Część publicznych źródeł
ma opóźnienia lub zwraca błędy 404; najnowsza publikacja nie gwarantuje
pełnego pokrycia. Nie uruchomiono zewnętrznej aktualizacji w tym środowisku.

Testy: 109 unittest OK, lokalna budowa strony OK, symulacja listy łamaków
i filtrów OK. Pliki bazowe zweryfikowane względem repozytorium.
