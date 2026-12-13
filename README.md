# uczenie-sie-ze-wzmocnieniem---PROJEKT

OPIS PROJEKTU:

Projekt ma na celu symulację trasy kuriera rozwożącego pizzę na dwuwymiarowej planszy
podzielonej na pola reprezentujące uproszczoną sieć miejskich ulic. Punktem startowym
dla agenta poruszającego się pomiędzy sąsiednimi polami planszy (każdy ruch wiąże się z
upływem czasu i zużyciem określonej ilości energii) jest pizzeria, z której odbiera określoną
liczbę zamówień, a punktami docelowymi są znajdujący się w różnych, oddalonych od
siebie lokalizacjach mapy klienci, do których musi dotrzeć przed powrotem do pizzerii
po kolejne przesyłki (nowy epizod). Agent omija trwale nieprzejezdne pola (budynki) oraz
bramy, które są początkowo otwarte, ale mogą zostać zamknięte do końca obecnego epizodu,
jeśli kurier przeszedł przez dane wyznaczone pole określoną wcześniej liczbę razy w czasie
obecnego epizodu. Im lokalizacja dostawy znajduje się dalej od pizzerii, tym oferuje wyższy
początkowy napiwek doliczany do stałej zapłaty, ale jego wartość zmniejsza się krokowo
wraz z wydłużającym się czasem dostawy, co wymusza decyzję o kolejności obsługi klientów.
Jeśli napiwek spadnie poniżej 0, klient anuluje zamówienie i kurier już go nie dostarcza (co
skutkuje mniejszym zarobkiem na koniec epizodu). W przypadku gdy energia spadła do
zera agent przenosi się do punktu startowego i rozpoczyna się kolejny epizod.

AKTUALNY STAN PRAC:

Zostały zrealizowane pierwsze 3 rozdziały raportu ("Informacje podstawowe", "Temat i cel projektu" oraz  "Formalizacja problemu RL/MDP")

## Podstawowe środowisko

Moduł `src/environment.py` zawiera statyczną planszę 15x15. Pizzeria znajduje się
w polu `(7, 7)`, a czterej klienci w stałych polach `(0, 7)`, `(7, 14)`,
`(14, 7)` i `(7, 0)`. Budynki tworzą nieruchome bloki, których nie można
przekroczyć. Współrzędne są zapisane jako `(wiersz, kolumna)`.

Kurier zaczyna w pizzerii. `GridEnvironment.step(Action.RIGHT)` wykonuje jeden
ruch i zwraca `True`, jeśli kurier przeszedł na sąsiednie pole; zwraca `False`,
gdy ruch blokuje budynek lub krawędź planszy. `reset()` ustawia kuriera z
powrotem w pizzerii, a `render()` zwraca tekstową mapę. Nagrody, energia,
zamówienia i zakończenie epizodu nie są jeszcze zaimplementowane.

### Wizualizacja

Graficzny podgląd planszy jest dostępny w `results/grid_environment.svg`.
Można go odtworzyć bez instalowania dodatkowych bibliotek:

```powershell
python src\visualize.py
```

W VS Code można uruchomić tę komendę bez otwartego pliku: wybierz
`Terminal > Run Task... > Generate grid visualization`. Analogicznie testy
uruchom przez `Terminal > Run Task... > Run environment tests`. Zadania używają
interpretera wybranego dla workspace, więc nie odwołują się do zmiennej `${file}`.

Wizualizacja pokazuje budynki, klientów C1–C4, pizzerię oraz początkową pozycję
kuriera. Położenie agenta jest pobierane z bieżącego stanu środowiska.

### Planowanie dostaw

Docelowo RL będzie wybierać kolejnego klienta do obsłużenia, a A* wyznaczy
trasę kuriera do wskazanego klienta z uwzględnieniem budynków. Te algorytmy
nie są jeszcze zaimplementowane; obecne środowisko udostępnia planszę i
podstawowe ruchy.

Testy można uruchomić z katalogu repozytorium poleceniem:

```powershell
python -m unittest discover -s tests
```
