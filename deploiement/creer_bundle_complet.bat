@echo off
REM ============================================================
REM  Cree le PAQUET COMPLET "pret-a-l'emploi" de DentalStock :
REM  l'application + python_embed (Python + dependances DEJA
REM  installees). C'est le ZIP a attacher a une Release GitHub ;
REM  l'installeur graphique (DentalStock-Installateur.exe) le
REM  telecharge et l'extrait => installation rapide, sans pip.
REM
REM  NE CONTIENT PAS les donnees du cabinet (stock.db, images,
REM  sauvegardes, cle .secret_key).
REM
REM  Usage :  creer_bundle_complet.bat [version]
REM     ex.  creer_bundle_complet.bat 1.0.0
REM ============================================================
setlocal EnableDelayedExpansion

set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%.."
if errorlevel 1 goto :erreur_cd
set "PROJECT_DIR=%CD%"

REM --- Numero de version (argument ou saisie) ---
set "VERSION=%~1"
if "%VERSION%"=="" set /p VERSION=Numero de version (ex. 1.0.0) :
if "%VERSION%"=="" set "VERSION=1.0.0"

echo.
echo ============================================================
echo  Fabrication du paquet COMPLET pret-a-l'emploi
echo  Projet  : %PROJECT_DIR%
echo  Version : !VERSION!
echo ============================================================
echo.

REM --- 1. S'assurer que python_embed existe AVEC les dependances ---
if not exist "%PROJECT_DIR%\python_embed\pythonw.exe" (
    echo [1/4] python_embed absent : installation du Python embarque...
    call "%PROJECT_DIR%\setup_python_embed.bat"
) else (
    echo [1/4] python_embed deja present.
)
if not exist "%PROJECT_DIR%\python_embed\pythonw.exe" goto :erreur_python

echo       Mise a jour des dependances dans python_embed...
"%PROJECT_DIR%\python_embed\python.exe" -m pip install --no-warn-script-location -r "%PROJECT_DIR%\requirements.txt"
if errorlevel 1 goto :erreur_pip

REM --- 2. Copie vers un dossier de staging (sans donnees ni fichiers dev) ---
set "ARCHIVE=%USERPROFILE%\Desktop\DentalStock-complet-v!VERSION!.zip"
set "STAGING=%TEMP%\DentalStock_bundle_!RANDOM!"
if exist "!STAGING!" rmdir /S /Q "!STAGING!"
mkdir "!STAGING!"
if not exist "!STAGING!" goto :erreur_staging

echo [2/4] Copie des fichiers (python_embed inclus, donnees exclues)...
robocopy "%PROJECT_DIR%" "!STAGING!" /E /XD venv __pycache__ sauvegardes .git .vscode .idea .claude "%PROJECT_DIR%\static\uploads" /XF *.pyc *.log .DS_Store Thumbs.db import_data.json import_preview.txt stock.db *.db .secret_key "DentalStock-Installateur.exe" /NFL /NDL /NJH /NJS /NC /NS /NP > nul
if errorlevel 8 goto :erreur_robocopy

REM --- 3. Compression dans le ZIP (sur le Bureau) ---
echo [3/4] Compression dans le ZIP...
if exist "!ARCHIVE!" del /q "!ARCHIVE!"
powershell -NoProfile -Command "try { Compress-Archive -Path '!STAGING!\*' -DestinationPath '!ARCHIVE!' -Force -ErrorAction Stop } catch { Write-Host ('ERREUR : ' + $_.Exception.Message); exit 1 }"
if not exist "!ARCHIVE!" goto :erreur_zip

echo [4/4] Termine.
echo.
echo ============================================================
echo  PAQUET CREE AVEC SUCCES
echo ============================================================
echo  !ARCHIVE!
echo ============================================================
echo.
echo  A faire ensuite sur GitHub :
echo    1. Ouvre (ou cree) la Release, ex. tag v!VERSION!
echo    2. Attache ce ZIP  (son nom contient bien "complet")
echo    3. Attache aussi   DentalStock-Installateur.exe
echo    4. Publie la Release
echo.
echo  L'utilisateur n'aura plus qu'a telecharger
echo  DentalStock-Installateur.exe et cliquer sur "Installer".
echo ============================================================
goto :fin

:erreur_cd
echo ERREUR : impossible d'acceder au dossier du projet.
goto :fin
:erreur_python
echo ERREUR : python_embed introuvable (l'installation de Python a echoue).
echo Verifiez votre connexion Internet puis relancez ce script.
goto :fin
:erreur_pip
echo ERREUR : l'installation des dependances (pip) a echoue.
goto :fin
:erreur_staging
echo ERREUR : impossible de creer le dossier temporaire "!STAGING!"
goto :fin
:erreur_robocopy
echo ERREUR : robocopy a echoue (code !errorlevel!).
goto :fin
:erreur_zip
echo ERREUR : la compression a echoue, l'archive n'existe pas.
goto :fin

:fin
if exist "!STAGING!" rmdir /S /Q "!STAGING!"
echo.
if not defined DS_NOPAUSE (
    echo Appuyez sur une touche pour fermer cette fenetre...
    pause > nul
)
endlocal
