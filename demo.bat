@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Brak srodowiska .venv. Utworz je i zainstaluj requirements.txt.
    pause
    exit /b 1
)

if "%~1"=="" goto run
if /i "%~1"=="reset" goto reset
echo Uzycie: demo.bat [reset]
pause
exit /b 1

:reset
echo Zamknij wszystkie okna trybu demo przed resetem.
choice /c TN /n /m "Odtworzyc dane demo? Usunie to zmiany w bazie demo. [T/N]: "
if errorlevel 2 exit /b 0
".venv\Scripts\python.exe" main.py --demo --reset-demo
goto result

:run
".venv\Scripts\python.exe" main.py --demo

:result
if not errorlevel 1 exit /b 0
echo.
echo Nie udalo sie uruchomic aplikacji demo. Sprawdz komunikat powyzej.
pause
exit /b 1
