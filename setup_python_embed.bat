@echo off
REM ============================================================
REM  Installe un Python "embarque" autonome dans python_embed\
REM
REM  A executer une seule fois :
REM   - sur le PC du cabinet si vous ne voulez pas installer
REM     Python systeme (recommande)
REM   - sur le PC dev si vous voulez tester ou generer une archive
REM     "initiale" complete qui contiendra python_embed\
REM
REM  Necessite une connexion Internet (telecharge Python depuis
REM  python.org et pip depuis bootstrap.pypa.io, environ 30 Mo).
REM ============================================================
setlocal EnableDelayedExpansion

cd /d "%~dp0"

REM ----- Configuration -----
REM Version de Python a embarquer. A mettre a jour si necessaire.
REM Voir https://www.python.org/ftp/python/ pour les versions disponibles.
set "PYVERSION=3.13.0"
set "PYARCH=amd64"

set "EMBED_URL=https://www.python.org/ftp/python/!PYVERSION!/python-!PYVERSION!-embed-!PYARCH!.zip"
set "GETPIP_URL=https://bootstrap.pypa.io/get-pip.py"
set "TARGET=%~dp0python_embed"
set "TMPDIR=%TEMP%\dentalstock_pyembed_!RANDOM!"

echo.
echo ============================================================
echo  Installation de Python !PYVERSION! embarque
echo ============================================================
echo  Dossier cible : !TARGET!
echo ============================================================
echo.

if exist "!TARGET!" (
    echo Le dossier python_embed existe deja.
    echo Voulez-vous le recreer entierement ? [O/N]
    set /p REPLY=
    if /I "!REPLY!"=="O" (
        rmdir /S /Q "!TARGET!"
    ) else (
        echo Annule.
        goto :fin
    )
)

mkdir "!TMPDIR!"
mkdir "!TARGET!"

REM ----- 1. Telechargement du Python embeddable -----
echo [1/5] Telechargement de Python embeddable...
powershell -NoProfile -Command "Invoke-WebRequest -Uri '!EMBED_URL!' -OutFile '!TMPDIR!\python_embed.zip' -UseBasicParsing"
if not exist "!TMPDIR!\python_embed.zip" goto :erreur_dl

REM ----- 2. Extraction -----
echo [2/5] Extraction dans !TARGET!...
powershell -NoProfile -Command "Expand-Archive -Path '!TMPDIR!\python_embed.zip' -DestinationPath '!TARGET!' -Force"

REM ----- 3. Activer les site-packages + ajouter le dossier du projet a sys.path -----
echo [3/5] Configuration du Python embarque (site-packages + chemin projet)...
for %%f in ("!TARGET!\python*._pth") do (
    REM Decommente "import site" pour activer pip et site-packages
    powershell -NoProfile -Command "(Get-Content '%%f') -replace '#import site','import site' | Set-Content '%%f'"
    REM Ajoute ".." pour que le dossier du projet (parent de python_embed) soit
    REM dans sys.path, sinon "from app import create_app" echoue.
    powershell -NoProfile -Command "$lignes = Get-Content '%%f'; if ($lignes -notcontains '..') { Add-Content -Path '%%f' -Value '..' }"
)

REM ----- 4. Bootstrap pip -----
echo [4/5] Installation de pip...
powershell -NoProfile -Command "Invoke-WebRequest -Uri '!GETPIP_URL!' -OutFile '!TMPDIR!\get-pip.py' -UseBasicParsing"
"!TARGET!\python.exe" "!TMPDIR!\get-pip.py" --no-warn-script-location

REM ----- 5. Installation des dependances -----
echo [5/5] Installation des dependances du projet...
"!TARGET!\python.exe" -m pip install --no-warn-script-location -r "%~dp0requirements.txt"

REM ----- Nettoyage -----
rmdir /S /Q "!TMPDIR!"

echo.
echo ============================================================
echo  PYTHON EMBARQUE PRET
echo ============================================================
echo  python_embed\python.exe est utilisable directement.
echo.
echo  ETAPES SUIVANTES :
echo.
echo   1. (Premier deploiement sur ce PC uniquement)
echo      Double-cliquer sur configurer_parefeu.bat pour autoriser
echo      pythonw.exe dans le pare-feu Windows. Necessite les droits
echo      administrateur (UAC s'affichera).
echo.
echo   2. Double-cliquer sur lancer_dentalstock.vbs pour demarrer
echo      l'app en mode tray (icone dans la zone de notification).
echo.
echo  Si vous aviez un dossier venv\, vous pouvez le supprimer
echo  pour gagner de la place (optionnel).
echo ============================================================
echo.
goto :fin

:erreur_dl
echo ERREUR : telechargement de Python echoue.
echo Verifiez votre connexion Internet et l'URL ci-dessus.
goto :fin

:fin
if exist "!TMPDIR!" rmdir /S /Q "!TMPDIR!"
pause
endlocal
