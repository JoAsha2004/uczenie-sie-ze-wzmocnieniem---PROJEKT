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

Podstawowe środowisko znajduje się w `src/environment.py`. Plansza ma rozmiar
15x15; pizzeria leży w `(7, 7)`, a klienci w `(0, 7)`, `(7, 14)`, `(14, 7)`
i `(7, 0)`. Współrzędne mają format `(wiersz, kolumna)`. Budynki są statycznymi
przeszkodami. Cztery bramy na głównych alejach zamykają się po trzecim wejściu
(limit dwóch użyć) i ponownie otwierają po `reset()`.

`GridEnvironment.step(Action.RIGHT)` wykonuje jeden ruch. Zwraca `True`, jeśli
ruch się udał, albo `False`, gdy blokuje go budynek, zamknięta brama lub
krawędź planszy. Liczniki i statusy bram są dostępne przez `gate_usage` i
`gate_status`.

`src/pathfinding.py` zawiera wyszukiwanie najkrótszej trasy algorytmem A*.
`src/courier_env.py` udostępnia środowisko zgodne z Gymnasium: agent wybiera
klienta lub powrót do pizzerii, a środowisko wykonuje trasę A* pole po polu.
Każdy ruch zużywa energię i obniża napiwki aktywnych zamówień; dostawy,
anulowanie zamówień, wyczerpanie energii oraz limity epizodu wpływają na nagrodę
i zakończenie epizodu. Polityka ucząca się RL nie jest jeszcze częścią Etapu 1.

Zależności zainstaluj poleceniem `pip install -r requirements.txt`.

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

Wizualizacja pokazuje budynki, bramy (`G` otwarta, `X` zamknięta), klientów
C1–C4, pizzerię oraz początkową pozycję kuriera. Położenie i statusy bram są
pobierane z bieżącego stanu środowiska.

### Planowanie dostaw

W architekturze hierarchicznej RL wybiera kolejnego klienta do obsłużenia, a A*
wyznacza trasę do celu z uwzględnieniem budynków i aktualnie zamkniętych bram.
Warstwa `CourierEnv.step()` realizuje wybraną trasę automatycznie.

Testy można uruchomić z katalogu repozytorium poleceniem:

```powershell
pip install -r requirements.txt
pytest
```
