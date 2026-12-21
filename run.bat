@echo off
REM Lance DentalStock en mode production (serveur Waitress sur port 5000)
REM Utilise python_embed\ si present (mode autonome), sinon venv\ (mode Python systeme).
setlocal

cd /d "%~dp0"

REM --- Choix du Python : embarque (prioritaire) ou venv ---
if exist "python_embed\python.exe" (
    set "PYTHON=python_embed\python.exe"
    set "PYTHON_MODE=embarque"
) else if exist "venv\Scripts\python.exe" (
    set "PYTHON=venv\Scripts\python.exe"
    set "PYTHON_MODE=venv"
) else (
    echo Aucun Python detecte.
    echo.
    echo Deux options :
    echo  1. Recommande : double-cliquez sur setup_python_embed.bat
    echo     ^(installe un Python autonome dans python_embed\^)
    echo  2. Alternative : installez Python depuis python.org puis
    echo     relancez ce script
    echo.
    pause
    exit /b 1
)

REM --- Si venv et qu'il n'existe pas encore, le creer ---
if "%PYTHON_MODE%"=="venv" (
    if not exist "venv\Scripts\python.exe" (
        echo Creation de l'environnement Python...
        python -m venv venv
        call venv\Scripts\activate.bat
        pip install --upgrade pip
    ) else (
        call venv\Scripts\activate.bat
    )
)

REM --- Verification / mise a jour des dependances ---
%PYTHON% -m pip install --quiet --disable-pip-version-check -r requirements.txt

REM --- Affichage IP du PC ---
echo.
echo ============================================================
echo  DentalStock - serveur de production
echo  Python : %PYTHON_MODE% ^(%PYTHON%^)
echo ============================================================
echo  Acces sur ce PC : http://localhost:5000
echo  Acces depuis tablette / smartphone :
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4" ^| findstr /v "169.254"') do (
    for /f "tokens=* delims= " %%b in ("%%a") do echo                    http://%%b:5000
)
echo.
echo  Pour arreter : fermer cette fenetre ou Ctrl+C
echo ============================================================
echo.

%PYTHON% -m waitress --listen=0.0.0.0:5000 --threads=4 --ident=DentalStock wsgi:application
pause
endlocal
