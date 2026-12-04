[![Testy](https://github.com/Vyroxes/workforce-management-system/actions/workflows/tests.yml/badge.svg)](https://github.com/Vyroxes/workforce-management-system/actions/workflows/tests.yml)

🇬🇧 [English version](README.md)

# Workforce Management System

Aplikacja desktopowa do zarządzania pracownikami, grafikami zmian, czasem pracy, zadaniami i nieobecnościami. Lokalny system z relacyjną bazą danych i osobnymi widokami dla administratora oraz pracownika.

---

## Funkcje

- **Konta i logowanie:** indywidualne konta, role `ADMIN` i `EMPLOYEE`, zmiana i resetowanie haseł, dezaktywacja kont oraz zapisywanie ostatniego logowania.
- **Zarządzanie pracownikami:** dane kontaktowe, daty urodzenia i zatrudnienia, działy, stanowiska oraz status aktywności. Dezaktywacja zachowuje dane historyczne.
- **Grafiki zmian:** miesięczne grafiki stanowisk, wybór dni tygodnia i godzin, edycja pojedynczych wpisów, zbiorcze zastępowanie i archiwizacja, zmiany nocne oraz wykrywanie kolizji.
- **Ewidencja czasu pracy:** rozpoczynanie i kończenie pracy, porównywanie godzin planowanych z rzeczywistymi oraz korekty wpisów przez administratora.
- **Zadania:** wspólne kolejki dla stanowisk, opisy, priorytety, statusy, szacowany czas wykonania i terminy realizacji. Pracownicy pobierają dostępne zadania; aktualny wykonawca jest widoczny dla osób na tym samym stanowisku.
- **Pomiar czasu zadań:** jedno aktywne zadanie na pracownika, licznik na żywo i potwierdzanie zakończenia. Zakładka Zakończone pokazuje administratorowi wszystkie zakończone zadania, a pracownikowi tylko jego własne; anulowanie zachowuje historię.
- **Nieobecności:** urlopy, zwolnienia chorobowe i inne nieobecności zarządzane przez administratora, z wykrywaniem konfliktów z grafikiem.
- **Panele i raporty:** statystyki pracowników, czasu pracy, zadań i nieobecności dla administratora; własny grafik, godziny i zadania dla pracownika.
- **Dziennik audytu:** rejestrowanie ważnych operacji dotyczących kont, pracowników, grafików i ewidencji czasu.

Godziny grafiku, faktyczny czas pracy i czas wykonywania zadań to osobne dane. Grafik miesięczny przypisuje godziny pracy aktywnym pracownikom wybranego stanowiska; zadania należą do wspólnej kolejki stanowiska.

---

## Role i uprawnienia

| Rola | Dostęp |
| --- | --- |
| `ADMIN` | Zarządzanie kontami, pracownikami, działami, stanowiskami, zmianami, grafikami, zadaniami i nieobecnościami; korekta ewidencji czasu pracy oraz raporty obejmujące wszystkich pracowników. |
| `EMPLOYEE` | Podgląd własnego grafiku i przypisanych zadań, rejestrowanie czasu pracy i zadań oraz zmiana własnego hasła. |

Uprawnienia są sprawdzane w logice aplikacji. Hasła są przechowywane jako hashe. Walidacja zapobiega nakładaniu się zmian, przypisywaniu zmian podczas nieobecności, tworzeniu kilku aktywnych sesji pracy oraz rozpoczynaniu cudzych zadań lub zadań poza aktywną sesją pracy.

---

## Technologie

| Technologia | Zastosowanie |
| --- | --- |
| Python | Kod aplikacji |
| PySide6 | Interfejs desktopowy |
| QtCharts (w pakiecie PySide6) | Wykresy na dashboardzie |
| SQLAlchemy | ORM i dostęp do bazy danych |
| SQLite | Lokalna relacyjna baza danych |

---

## Struktura projektu

```text
workforce-management-system/
├── main.py
├── requirements.txt
├── README.md
├── README_PL.md
├── LICENCE
├── .gitignore
├── app/
│   ├── __init__.py
│   ├── database/             # Konfiguracja bazy i dane początkowe
│   │   ├── __init__.py
│   │   ├── database.py
│   │   └── seed.py
│   ├── models/               # Modele ORM
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── employee.py
│   │   ├── department.py
│   │   ├── position.py
│   │   ├── shift.py
│   │   ├── schedule_entry.py
│   │   ├── work_time_entry.py
│   │   ├── task.py
│   │   ├── task_time_entry.py
│   │   ├── absence.py
│   │   └── audit_log.py
│   ├── logic/                # Uwierzytelnianie i reguły biznesowe
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── common.py
│   │   ├── login_window.py
│   │   ├── main_window.py
│   │   ├── pages/            # Panele i strony modułów
│   │   ├── dialogs/          # Formularze dodawania i edycji
│   │   └── widgets/          # Współdzielone elementy interfejsu
│   ├── security/             # Hashowanie i weryfikacja haseł
│   ├── utils/                # Walidacja oraz obsługa dat i czasu
│   └── resources/
│       ├── icons/
│       │   └── icon.ico
│       └── styles/
│           └── main.qss
├── data/
│   └── .gitkeep
└── tests/
    ├── conftest.py
    ├── test_auth.py
    ├── test_work_time.py
    ├── test_schedules.py
    ├── test_tasks.py
    └── test_ui.py
```

Przepływ danych to **interfejs → logika biznesowa → modele SQLAlchemy → SQLite**. Kod interfejsu wywołuje funkcje z `app/logic/`, które wykonują operacje i sprawdzają reguły biznesowe.

Przy uruchamianiu ze źródeł lokalna baza SQLite jest przechowywana w `data/workforce.db`. Spakowana aplikacja Windows zapisuje ją w `%LOCALAPPDATA%/WorkforceManagement/workforce.db`. Pliki baz danych, w tym pliki WAL, są wykluczone z kontroli wersji. Przed skopiowaniem bazy w celu wykonania kopii zapasowej zamknij wszystkie instancje aplikacji.

---

## Planowane ulepszenia

---

## Wymagania i instalacja

### Tryb demonstracyjny

Uruchom `demo.bat` dwuklikiem lub wpisz w terminalu:

```powershell
.\demo.bat
```

Alternatywnie: `python main.py --demo`. Dane powstają automatycznie przy pierwszym uruchomieniu w osobnej bazie `data/demo/workforce.db`. Zwykła baza pozostaje niezależna. Ponowne uruchomienie zachowuje zmiany demonstracyjne.

Hasło wszystkich kont demo: **adminadminadmin**

| Login | Zastosowanie |
| --- | --- |
| `admin` | Panel administratora, statystyki i zarządzanie |
| `pracownik01` | START pracy, pobranie zadania, zakończenie, STOP |
| `pracownik04` | Aktywna praca i rozpoczęte zadanie |
| `pracownik03` | Zwolnienie chorobowe i blokada START |
| `pracownik11` | Wymuszona zmiana hasła |
| `pracownik12` | Konto nieaktywne - logowanie odrzucone |

Dane obejmują 12 fikcyjnych pracowników, różne działy i stanowiska, grafiki trzech miesięcy, urlopy, zwolnienia, historię pracy, korektę czasu, zadania dostępne, zaległe, zakończone i anulowane oraz wpis audytu. Daty są wyliczane względem dnia utworzenia bazy. Pracownik01 i pracownik04 mają to samo stanowisko - można pokazać widoczność wykonawcy zadania.

Aby odtworzyć dane od początku, zamknij wszystkie okna trybu demo i uruchom `.\demo.bat reset` lub `python main.py --demo --reset-demo`. Reset usuwa zmiany wyłącznie w bazie demo. Zapamiętane logowanie i logi są osobne dla obu baz. Konta demo mają już ustawione hasła własne, poza pracownikiem11; zwykły tryb nadal tworzy konto admin/admin z obowiązkową zmianą hasła.

### Python

Zalecany jest Python 3.12.

### Instalacja zależności

Zainstaluj zależności z `requirements.txt`:

```bash
pip install -r requirements.txt
```

### Uruchomienie ze źródeł

```bash
python main.py
```

### Pierwsze logowanie i konfiguracja

Pierwsze uruchomienie tworzy konto administratora o ID **1** w bazie, loginie **admin** i haśle **admin**. Przed wejściem do modułów aplikacja wymaga zmiany hasła. Kolejne uruchomienia nie resetują tego konta.

1. Zaloguj się i ustaw hasło o długości 12–128 znaków.
2. Dodaj działy i stanowiska, a następnie pracowników z hasłami początkowymi.
3. W zakładce **Grafik** wygeneruj miesiąc dla stanowiska; wprowadź urlopy i zwolnienia w **Nieobecnościach**.
4. Utwórz zadania dla stanowisk. Pracownik rozpoczyna pracę w **Czasie pracy**, pobiera zadania w **Zadaniach** i potwierdza ich wykonanie przed zakończeniem pracy.

Pracownicy muszą zmienić hasło przy pierwszym logowaniu i po każdym resecie przez administratora. Przycisk wylogowania znajduje się w prawym górnym rogu. Zamknięcie okna lub wylogowanie nie zatrzymuje czasu pracy ani zadania; sesje zachowują się po ponownym uruchomieniu aplikacji.

Widoczna strona odświeża się automatycznie co sekundę, a odświeżanie wstrzymuje się, gdy otwarte jest okno modalne lub rozwijana lista. Pracownik widzi swoje dane w **Moim koncie**. Zarchiwizowane stanowiska i działy nie występują w polach przypisywania; dodanie archiwalnej nazwy przywraca istniejący wpis wraz z historią.

### Obsługa interfejsu

- Po zalogowaniu wybierz w górnym pasku motyw systemowy, jasny lub ciemny. Aplikacja zapamiętuje wybór.
- Na dashboardzie wybierz rok i miesiąc. Administrator może też filtrować podsumowania i wykres według pracownika, stanowiska lub działu. Najedź na słupek, aby zobaczyć jego wartość.
- Kliknij nagłówek kolumny, aby posortować tabelę. Wyszukiwanie i filtry obejmują wszystkie strony. Możesz wybrać 25, 50, 100 lub 200 wierszy na stronę.
- W zakładce **Czas pracy** rok i miesiąc określają zakres tabeli, a pole dnia wskazuje datę podsumowania dziennego.

### Logi tekstowe

Aplikacja zapisuje logi tekstowe UTF-8 do `data/logs/workforce.log` przy uruchamianiu ze źródeł lub `%LOCALAPPDATA%/WorkforceManagement/logs/workforce.log` w spakowanej aplikacji Windows. Pliki są rotowane po osiągnięciu 2 MB; zachowywane są trzy kopie. Log obejmuje uruchomienie i zamknięcie aplikacji, błędy techniczne oraz typy zatwierdzonych operacji audytu z ID konta. Hasła, treść formularzy i komunikaty wyjątków są pomijane. Szczegółowy audyt pozostaje w SQLite.

### Zasady ewidencji czasu i nieobecności

- Pracę można rozpocząć poza grafikiem, ale nie przed datą zatrudnienia ani podczas nieobecności.
- Nieobecności zmniejszają plan miesięczny. Istniejące wpisy grafiku pozostają widoczne z oznaczeniem nieobecności; generowanie zbiorcze pomija nieobecnych pracowników.
- Bilans miesięczny porównuje przepracowane godziny z całym planem miesiąca. Osobny bilans porównuje je z godzinami planu, które upłynęły do teraz. Jest to bilans operacyjny, nie kalkulacja wynagrodzenia.
- Zmiany nocne i sesje przekraczające północ są rozdzielane między dni i miesiące w raportach. Czas jest zapisywany w UTC i wyświetlany w lokalnej strefie czasowej komputera.
- Zatrzymanie pracy wymaga wcześniejszego zakończenia aktywnego zadania. Administrator może anulować zadanie i skorygować ewidencję pracy z obowiązkowym uzasadnieniem. Dezaktywacja zamyka aktywne sesje i zwraca niezakończone zadanie do kolejki.

### Zabezpieczenia

Hasła są hashowane przez PBKDF2-HMAC-SHA256 z 600 000 iteracji i losową solą. Pięć nieudanych prób logowania blokuje konto na 30 sekund. Reset hasła i dezaktywacja konta unieważniają wcześniejsze sesje. Każda operacja biznesowa sprawdza bieżące konto i uprawnienia; pracownik nie może odczytywać prywatnych danych innych osób. Transakcje i unikalne indeksy bazy zapobiegają podwójnym aktywnym sesjom oraz jednoczesnemu pobraniu tego samego zadania.

To lokalna aplikacja desktopowa. Pliki SQLite nie są szyfrowane, a uprawnienia aplikacji nie chronią przed osobą mogącą bezpośrednio edytować bazę lub kod Pythona. Dostęp do katalogu danych należy ograniczyć uprawnieniami systemu operacyjnego. Audyt rejestruje operacje aplikacji; nie jest odporny na manipulacje przez bezpośredni dostęp do bazy.

---

## Budowanie aplikacji dla Windows

Do utworzenia aplikacji dla Windows można użyć PyInstaller.

Przykładowe polecenia budowania, uruchamiane w katalogu głównym projektu:

```bash
python -m pip install pyinstaller
python -m PyInstaller --windowed --icon="app/resources/icons/icon.ico" --name "Workforce Management System" --add-data "app/resources;app/resources" main.py
```

---

## Testy

Katalog `tests/` zawiera moduły testów obejmujących uwierzytelnianie i ograniczenia dostępu, rozpoczynanie i kończenie pracy, kolizje grafiku i nieobecności oraz przypisanie zadań i pomiar ich czasu.

```bash
python -m pip install pytest
python -m pytest -q
```

Testy używają tymczasowych baz, obejmują współbieżność oraz interfejs PySide6 uruchamiany bez widocznych okien. Nie zmieniają roboczej bazy aplikacji.

---

## Licencja

Copyright © 2026 Michał Rusek (Vyroxes), Kacper Kwiatek (vitalyi11) i Aleksandra Tworek (abelxoo). Wszelkie prawa zastrzeżone.

O ile nie zaznaczono inaczej, kod źródłowy jest publicznie dostępny wyłącznie
do użytku prywatnego, niekomercyjnego oraz edukacyjnego.

Użycie komercyjne, redystrybucja, sublicencjonowanie oraz rozpowszechnianie
zmodyfikowanych wersji są zabronione bez uprzedniej pisemnej zgody autorów.

Komponenty zewnętrzne podlegają własnym licencjom.

Treść licencji projektu znajduje się w pliku [LICENCE](LICENCE).

---

**Autorzy:**

- Michał Rusek ([Vyroxes](https://github.com/Vyroxes))
- Kacper Kwiatek ([vitalyi11](https://github.com/vitalyi11))
- Aleksandra Tworek ([abelxoo](https://github.com/abelxoo))
