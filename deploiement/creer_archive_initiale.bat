@echo off
REM ============================================================
REM  Cree une archive ZIP du projet DentalStock pour le PREMIER
REM  deploiement sur le PC du cabinet. Inclut stock.db et les
REM  images uploadees.
REM ============================================================
setlocal EnableDelayedExpansion

REM --- Se placer dans le dossier du projet (parent de ce script) ---
set "SCRIPT_DIR=%~dp0"
set "PROJECT_DIR=%SCRIPT_DIR%.."
cd /d "%PROJECT_DIR%"
if errorlevel 1 goto :erreur_cd

REM --- Timestamp via PowerShell (independant de la locale Windows) ---
for /f "delims=" %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set "DATESTAMP=%%i"

set "ARCHIVE=%USERPROFILE%\Desktop\DentalStock_initiale_!DATESTAMP!.zip"
set "STAGING=%TEMP%\DentalStock_staging_!RANDOM!"

echo.
echo ============================================================
echo  Creation de l'archive de deploiement initial
echo ============================================================
echo  Projet  : !CD!
echo  Archive : !ARCHIVE!
echo  Staging : !STAGING!
echo ============================================================
echo.

REM --- Nettoyage du staging precedent ---
if exist "!STAGING!" rmdir /S /Q "!STAGING!"
mkdir "!STAGING!"
if not exist "!STAGING!" goto :erreur_staging

REM --- Copie des fichiers via robocopy (tout sur une seule ligne pour eviter les soucis de ^) ---
echo [1/2] Copie des fichiers du projet...
robocopy . "!STAGING!" /E /XD venv __pycache__ sauvegardes .git .vscode .idea .claude /XF *.pyc *.log .DS_Store Thumbs.db import_data.json import_preview.txt /NFL /NDL /NJH /NJS /NC /NS /NP > nul

REM Robocopy : exit code 0-7 = succes, 8+ = erreur
if errorlevel 8 goto :erreur_robocopy

REM --- Compression via PowerShell ---
echo [2/2] Compression dans le ZIP...
powershell -NoProfile -Command "try { Compress-Archive -Path '!STAGING!\*' -DestinationPath '!ARCHIVE!' -Force -ErrorAction Stop } catch { Write-Host ('ERREUR : ' + $_.Exception.Message); exit 1 }"

if not exist "!ARCHIVE!" goto :erreur_zip

REM --- Succes ---
echo.
echo ============================================================
echo  ARCHIVE CREEE AVEC SUCCES
echo ============================================================
echo  !ARCHIVE!
echo ============================================================
echo.
echo Etapes suivantes (sur le PC du cabinet) :
echo   1. Transferer le ZIP sur le PC du cabinet (USB, mail, Drive...)
echo   2. Decompresser dans C:\Apps\DentalStock\
echo      (on doit voir "DentalStock.exe" directement dans le dossier)
echo   3. Double-cliquer UNE FOIS sur "Installation DentalStock.exe"
echo      (Python est deja inclus dans cette archive : l'assistant
echo       fera surtout le pare-feu et le raccourci Bureau)
echo   4. Au quotidien : double-cliquer sur "DentalStock" (Bureau)
echo.
echo  Le client n'a besoin que du fichier LISEZMOI.txt et des deux
echo  fichiers .exe. Le reste est de la maintenance.
echo.
goto :fin

:erreur_cd
echo ERREUR : impossible d'acceder au dossier du projet "!PROJECT_DIR!"
goto :fin

:erreur_staging
echo ERREUR : impossible de creer le dossier temporaire "!STAGING!"
goto :fin

:erreur_robocopy
echo ERREUR : robocopy a echoue (code !errorlevel!).
goto :fin

:erreur_zip
echo ERREUR : la compression a echoue, l'archive n'existe pas.
echo Verifiez que PowerShell est accessible et que le Bureau est ecrivable.
goto :fin

:fin
if exist "!STAGING!" rmdir /S /Q "!STAGING!"
echo.
echo Appuyez sur une touche pour fermer cette fenetre...
pause > nul
endlocal
