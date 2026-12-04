# Dashboard - przegląd i poprawa wyglądu

Platforma: Windows, PySide6 Widgets / QtCharts. Zakres: dashboard i wspólne style potrzebne do jego prezentacji. Kierunek: lekka korekta, istniejąca nawigacja, neutralne tła i niebieski akcent. Użytkownik zlecił wykonanie zmian.

## Diagnoza
Werdykt: siatka wykresu i jednakowo niebieskie liczby rywalizowały z właściwymi informacjami.
- Ciężkie pionowe i poziome linie utrudniały odczyt słupków.
- Wszystkie wartości KPI miały ten sam akcent; brakowało opisów zakresu.
- Przy 1050 px kontrolka miesiąca była zasłonięta przez filtry.
- Tabela statystyk miała ciężką siatkę i niewielkie odstępy w wierszach.

## Zmiany
- Neutralne, rozdzielone powierzchnie dark mode; wspólne promienie i bardziej subtelne granice.
- Większe białe wartości KPI; niebieski wyróżnia liczbę zakończonych zadań. Opisy zakresu bez zmiany metryk.
- Wyłączona pionowa siatka, delikatna kropkowana siatka pozioma; mocniejszy tytuł, większa legenda i wyraźniejsza druga seria słupków.
- Statystyki bez siatki komórek, wyższe wiersze, nagłówki wyrównane do lewej.
- Poprawiona szerokość grupy rok/miesiąc. Filtry zachowują miejsca, na wąskim oknie tekst może być skrócony; pełny tekst jest w tooltipie.

## Ocena wizualna (subiektywna, nie certyfikat dostępności)
Ścieżka zadania 3 -> 3; prawdziwość 3 -> 3; dopasowanie desktopowe 3 -> 3; stany i wprowadzanie ~3 -> ~3; dostępność ~2 -> ~3; specyfika 2 -> 3. Razem 16 -> 18 / 24.
Zachowano: sidebar na całą wysokość, header po prawej z tytułem, padding treści 20 px, kontrolki i uprawnienia, tooltip słupków, paginację.
Wyjątek zaakceptowany wcześniejszym zleceniem: brak ramek focusu. Nie zmieniano tego w przeglądzie wizualnym.

## Weryfikacja
- Aplikacja uruchomiona offscreen na osobnej, tymczasowej bazie demo.
- Przed/po: jasny i ciemny motyw, 1050x950 i 1400x950. PNG w tmp/before-*.png i tmp/final-*.png.
- Trzy testy interfejsu i paginacji zaliczone; przechodzą wszystkie zakładki, filtry i akcje zadania/czasu pracy.
- Niezależny przegląd zrzutów: wychwycił zasłonięty miesiąc i zbyt ciemne słupki; poprawiono. Potwierdzenie: brak widocznych blockerów na końcowych zrzutach.
- Detektor skillu nie obsługuje Python/QSS: 0 skanowanych plików; wynik nie jest potwierdzeniem braku problemów.
- Performance: nie profilowano ponownie w tym przeglądzie wizualnym. Brak zmian reguł biznesowych, uprawnień lub obliczania statystyk.
- Nie sprawdzono: czytnik ekranu, największa skala tekstu Windows i rzeczywista sesja interaktywna Windows. Renderowanie i testy Qt wykonano offscreen. Przy minimalnej szerokości tabela zachowuje przewijanie poziome.

## Samokontrola
Nawigacja pozostaje znajoma. Układ nadal jest panelem administracyjnym, a specyfikę nadają porównanie godzin i tabela rozliczeń pracowników. Liczba kart bez zmiany (4); pionowe linie wykresu oraz siatka tabeli usunięte. Kolor akcentu wyróżnia wybór, serię planu i zakończone zadania. Brak ozdobnych kropek, ikon i nowych zależności. Główne kontrolki pozostały na swoich miejscach.
