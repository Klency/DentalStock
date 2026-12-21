@echo off
REM ============================================================
REM  Cree une archive ZIP du projet DentalStock pour une MISE
REM  A JOUR d'une installation existante au cabinet.
REM  Exclut stock.db ET les images uploadees pour ne pas ecraser
REM  les donnees du PC du cabinet.
REM ============================================================
setlocal EnableDelayedExpansion

set "SCRIPT_DIR=%~dp0"
set "PROJECT_DIR=%SCRIPT_DIR%.."
cd /d "%PROJECT_DIR%"
if errorlevel 1 goto :erreur_cd

for /f "delims=" %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set "DATESTAMP=%%i"

REM Nom de l'archive : versionne si un numero est passe en argument
REM (ex. "1.2.0" -> DentalStock-maj-v1.2.0.zip, nom attendu par l'auto-maj de
REM l'application), sinon horodate.
set "VERSION_ARG=%~1"
if not "!VERSION_ARG!"=="" (
    set "ARCHIVE=%USERPROFILE%\Desktop\DentalStock-maj-v!VERSION_ARG!.zip"
) else (
    set "ARCHIVE=%USERPROFILE%\Desktop\DentalStock_maj_!DATESTAMP!.zip"
)
set "STAGING=%TEMP%\DentalStock_staging_!RANDOM!"

echo.
echo ============================================================
echo  Creation d'une archive de MISE A JOUR
echo ============================================================
echo  Projet  : !CD!
echo  Archive : !ARCHIVE!
echo  Staging : !STAGING!
echo.
echo  NOTE : stock.db et static\uploads sont EXCLUS pour
echo         preserver les donnees du PC cible.
echo ============================================================
echo.

if exist "!STAGING!" rmdir /S /Q "!STAGING!"
mkdir "!STAGING!"
if not exist "!STAGING!" goto :erreur_staging

echo [1/2] Copie du code (sans donnees, config ni cle locale)...
REM On exclut aussi config.py et .secret_key : une mise a jour ne doit JAMAIS
REM ecraser la configuration locale d'un poste ni y copier une cle de session.
robocopy . "!STAGING!" /E /XD venv python_embed __pycache__ sauvegardes .git .vscode .idea .claude uploads /XF *.pyc *.log .DS_Store Thumbs.db import_data.json import_preview.txt stock.db *.db .secret_key config.py DentalStock-Installateur.exe /NFL /NDL /NJH /NJS /NC /NS /NP > nul
if errorlevel 8 goto :erreur_robocopy

echo [2/2] Compression dans le ZIP...
powershell -NoProfile -Command "try { Compress-Archive -Path '!STAGING!\*' -DestinationPath '!ARCHIVE!' -Force -ErrorAction Stop } catch { Write-Host ('ERREUR : ' + $_.Exception.Message); exit 1 }"

if not exist "!ARCHIVE!" goto :erreur_zip

echo.
echo ============================================================
echo  ARCHIVE DE MISE A JOUR CREEE
echo ============================================================
echo  !ARCHIVE!
echo ============================================================
echo.
echo Sur le PC du cabinet, methode recommandee (tout automatique) :
echo   - Dans l'application : menu Reglages ^> "Mettre a jour"
echo     puis selectionner ce ZIP. L'app s'arrete, se sauvegarde,
echo     s'actualise et redemarre toute seule.
echo.
echo   OU glisser-deposer ce ZIP sur :
echo     deploiement\installer_mise_a_jour.bat
echo.
echo   (stock.db et static\uploads ne sont PAS dans le ZIP : les
echo    donnees du cabinet sont preservees.)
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
if not defined DS_NOPAUSE (
    echo Appuyez sur une touche pour fermer cette fenetre...
    pause > nul
)
endlocal
