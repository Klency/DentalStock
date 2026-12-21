@echo off
REM ============================================================
REM  Diagnostic de l'installation Python pour DentalStock
REM  A lancer si lancer_dentalstock.vbs ne demarre plus.
REM ============================================================
setlocal EnableDelayedExpansion

cd /d "%~dp0"

echo.
echo ============================================================
echo  DentalStock - Diagnostic Python
echo ============================================================
echo  Dossier projet : %CD%
echo ============================================================
echo.

REM --- 1. Verifier python_embed ---
echo [1/4] Verification de python_embed\
echo --------------------------------------------------------
if exist "python_embed\python.exe" (
    echo   OK - python_embed\python.exe trouve
    if exist "python_embed\pythonw.exe" (
        echo   OK - python_embed\pythonw.exe trouve
    ) else (
        echo   MANQUE - pythonw.exe absent ! Le VBS basculera sur venv.
    )
    REM Tester que Python demarre
    "python_embed\python.exe" --version 2>nul
    if errorlevel 1 (
        echo   ECHEC - python.exe ne peut pas s'executer.
    )
) else (
    echo   ABSENT - python_embed\ n'est pas installe.
)
echo.

REM --- 2. Verifier venv ---
echo [2/4] Verification de venv\
echo --------------------------------------------------------
if exist "venv\Scripts\python.exe" (
    echo   OK - venv\Scripts\python.exe trouve
    if exist "venv\Scripts\pythonw.exe" (
        echo   OK - venv\Scripts\pythonw.exe trouve
    ) else (
        echo   MANQUE - venv\Scripts\pythonw.exe absent.
    )
    "venv\Scripts\python.exe" --version 2>nul
    if errorlevel 1 (
        echo   ECHEC - venv python.exe ne peut pas s'executer.
    )
) else (
    echo   ABSENT - venv\ n'est pas installe.
)
echo.

REM --- 3. Tester les imports dans le Python qui sera utilise ---
echo [3/4] Test des imports Python
echo --------------------------------------------------------
set "TEST_PYTHON="
if exist "python_embed\python.exe" set "TEST_PYTHON=python_embed\python.exe"
if "!TEST_PYTHON!"=="" if exist "venv\Scripts\python.exe" set "TEST_PYTHON=venv\Scripts\python.exe"

if "!TEST_PYTHON!"=="" (
    echo   AUCUN Python disponible pour tester.
) else (
    echo   Python utilise : !TEST_PYTHON!
    echo.
    REM On teste juste si l'import marche, sans s'occuper du numero de version
    REM (certains paquets comme waitress n'exposent pas __version__)
    "!TEST_PYTHON!" -c "import flask" 2>nul && (echo   flask           : OK) || echo   flask           : MANQUE
    "!TEST_PYTHON!" -c "import flask_sqlalchemy" 2>nul && (echo   flask_sqlalchemy: OK) || echo   flask_sqlalchemy: MANQUE
    "!TEST_PYTHON!" -c "from waitress import serve" 2>nul && (echo   waitress        : OK) || echo   waitress        : MANQUE
    "!TEST_PYTHON!" -c "import pystray" 2>nul && (echo   pystray         : OK) || echo   pystray         : MANQUE
    "!TEST_PYTHON!" -c "from PIL import Image, ImageDraw" 2>nul && (echo   Pillow          : OK) || echo   Pillow          : MANQUE
    "!TEST_PYTHON!" -c "import openpyxl" 2>nul && (echo   openpyxl        : OK) || echo   openpyxl        : MANQUE
    "!TEST_PYTHON!" -c "from app import create_app" 2>nul && (echo   app.create_app  : OK) || echo   app.create_app  : ERREUR
)
echo.

REM --- 4. Tester que tray.py peut etre importe ---
echo [4/4] Test de chargement de tray.py
echo --------------------------------------------------------
if not "!TEST_PYTHON!"=="" if exist "tray.py" (
    "!TEST_PYTHON!" -c "import ast; ast.parse(open('tray.py', encoding='utf-8').read()); print('  tray.py syntaxe : OK')" 2>nul || echo   tray.py syntaxe : ERREUR
    echo.
    echo   Pour voir d'eventuelles erreurs au lancement, lancez :
    echo     !TEST_PYTHON! tray.py
    echo   (avec python.exe, pas pythonw.exe, pour voir les messages)
) else (
    echo   tray.py absent ou Python non disponible.
)
echo.

echo ============================================================
echo  Que faire selon le resultat :
echo  - 'MANQUE' sur une lib  : refaire setup_python_embed.bat
echo                            (ou supprimer python_embed et relancer)
echo  - 'ECHEC' python.exe    : reinstaller setup_python_embed.bat
echo  - python_embed absent   : double-cliquer setup_python_embed.bat
echo  - Tout OK mais le VBS   : lancer la commande de la section [4]
echo    ne demarre pas         pour voir les erreurs python
echo ============================================================
echo.
pause
endlocal
