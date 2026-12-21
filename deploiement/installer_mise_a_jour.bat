@echo off
REM ============================================================
REM  Installer une mise a jour de DentalStock sur le PC du cabinet
REM
REM  Usage : glisser-deposer le ZIP de mise a jour sur ce fichier,
REM          OU double-clic puis coller le chemin du ZIP
REM ============================================================
setlocal EnableDelayedExpansion

set "SCRIPT_DIR=%~dp0"
set "PROJECT_DIR=%SCRIPT_DIR%.."
cd /d "%PROJECT_DIR%"

REM --- Mode auto (depuis l'UI de l'app) : pas de prompt ni de pause ---
set "MODE_AUTO="
if /I "%~2"=="auto" set "MODE_AUTO=1"
if /I "%~2"=="--auto" set "MODE_AUTO=1"

REM --- Recuperer le chemin du ZIP (argument ou prompt) ---
if "%~1"=="" (
    if defined MODE_AUTO goto :erreur_pas_de_zip
    echo.
    echo Glissez le fichier ZIP de mise a jour dans cette fenetre,
    echo puis appuyez sur Entree.
    echo.
    set /p ZIP_PATH=Chemin du ZIP :
) else (
    set "ZIP_PATH=%~1"
)

REM Enlever les guillemets eventuels
set ZIP_PATH=!ZIP_PATH:"=!

REM Fichier de log en mode auto, pour diagnostiquer si l'UI declenche bien
set "LOG=%PROJECT_DIR%\update.log"
if defined MODE_AUTO (
    echo [%date% %time%] === DEBUT INSTALLATION AUTO ===> "!LOG!"
    echo [%date% %time%] PROJECT_DIR = !CD!>> "!LOG!"
    echo [%date% %time%] ZIP_PATH    = !ZIP_PATH!>> "!LOG!"
)

if "!ZIP_PATH!"=="" goto :erreur_pas_de_zip
if not exist "!ZIP_PATH!" goto :erreur_zip_introuvable

echo.
echo ============================================================
echo  Installation de la mise a jour DentalStock
echo ============================================================
echo  Projet  : !CD!
echo  Archive : !ZIP_PATH!
echo ============================================================
echo.

REM --- Validation : le ZIP doit contenir au moins app.py ---
echo [1/6] Verification du contenu du ZIP...
if defined MODE_AUTO echo [%time%] [1/6] Validation ZIP>> "!LOG!"
powershell -NoProfile -Command "$ok = $false; Add-Type -AssemblyName System.IO.Compression.FileSystem; $z = [IO.Compression.ZipFile]::OpenRead('!ZIP_PATH!'); foreach ($e in $z.Entries) { if ($e.FullName -eq 'app.py' -or $e.FullName -eq 'wsgi.py') { $ok = $true; break } }; $z.Dispose(); if (-not $ok) { exit 1 }"
if errorlevel 1 goto :erreur_zip_invalide
echo   OK - le ZIP semble etre une archive DentalStock valide.
echo.

REM --- Arret du serveur DentalStock (uniquement les python.exe de ce projet) ---
echo [2/6] Arret du serveur DentalStock en cours...
if defined MODE_AUTO echo [%time%] [2/6] Arret des processus Python>> "!LOG!"
powershell -NoProfile -Command "$dir = (Resolve-Path '%PROJECT_DIR%').Path; $stopped = 0; Get-Process pythonw,python,waitress-serve -ErrorAction SilentlyContinue | Where-Object { try { $_.Path -and $_.Path.StartsWith($dir, [StringComparison]::OrdinalIgnoreCase) } catch { $false } } | ForEach-Object { Stop-Process -Id $_.Id -Force; $stopped++ }; Write-Host ('  ' + $stopped + ' processus arrete(s).'); Add-Content -Path '!LOG!' -Value ('[' + (Get-Date -Format HH:mm:ss) + '] ' + $stopped + ' processus tues')"
REM Laisser quelques secondes pour liberer les fichiers (5s, plus tolerant)
powershell -NoProfile -Command "Start-Sleep -Seconds 5"
echo.

REM --- Sauvegarde de stock.db + miroir uploads ---
echo [3/6] Sauvegarde de stock.db + miroir des uploads avant mise a jour...
if defined MODE_AUTO echo [%time%] [3/6] Sauvegarde stock.db + uploads>> "!LOG!"
if not exist "sauvegardes" mkdir "sauvegardes"
if exist "stock.db" (
    for /f "delims=" %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set "TS=%%i"
    set "BACKUP_NAME=stock_avant_maj_!TS!.db"
    copy /Y "stock.db" "sauvegardes\!BACKUP_NAME!" > nul
    echo   Base      : sauvegardes\!BACKUP_NAME!
) else (
    echo   Base      : ^(pas de stock.db existant^)
)
if exist "static\uploads" (
    robocopy "static\uploads" "sauvegardes\uploads_miroir" /MIR /NFL /NDL /NJH /NJS /NC /NS /NP /R:1 /W:1 > nul
    echo   Uploads   : sauvegardes\uploads_miroir\ ^(miroir mis a jour^)
    if defined MODE_AUTO echo [%time%] miroir uploads mis a jour>> "!LOG!"
) else (
    echo   Uploads   : ^(pas de dossier static\uploads existant^)
)
echo.

REM --- Extraction du ZIP dans un dossier temporaire ---
echo [4/6] Extraction du ZIP...
if defined MODE_AUTO echo [%time%] [4/6] Extraction ZIP>> "!LOG!"
set "EXTRACT_TMP=%TEMP%\DentalStock_maj_!RANDOM!"
if exist "!EXTRACT_TMP!" rmdir /S /Q "!EXTRACT_TMP!"
mkdir "!EXTRACT_TMP!"
powershell -NoProfile -Command "try { Expand-Archive -Path '!ZIP_PATH!' -DestinationPath '!EXTRACT_TMP!' -Force -ErrorAction Stop } catch { Write-Host ('ERREUR : ' + $_.Exception.Message); exit 1 }"
if errorlevel 1 goto :erreur_extraction

REM --- Copie vers le projet en excluant stock.db et les uploads existants ---
echo [5/6] Application des fichiers de mise a jour...
echo   ^(stock.db et static\uploads ne seront PAS ecrases^)
if defined MODE_AUTO echo [%time%] [5/6] Copie des fichiers>> "!LOG!"
robocopy "!EXTRACT_TMP!" "%PROJECT_DIR%" /E /XF stock.db /XD "%PROJECT_DIR%\static\uploads" "%PROJECT_DIR%\python_embed" "%PROJECT_DIR%\venv" /R:3 /W:2 /NFL /NDL /NJH /NJS /NC /NS /NP > nul
set "RC_ERRORLEVEL=!errorlevel!"
if defined MODE_AUTO echo [%time%] robocopy errorlevel = !RC_ERRORLEVEL!>> "!LOG!"
if !RC_ERRORLEVEL! GEQ 8 goto :erreur_copie

REM Nettoyer le temp
rmdir /S /Q "!EXTRACT_TMP!"
echo.

REM --- Mise a jour des dependances Python ---
echo [6/6] Mise a jour des dependances Python...
if defined MODE_AUTO echo [%time%] [6/6] Mise a jour des dependances>> "!LOG!"
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
    pip install --quiet --disable-pip-version-check -r requirements.txt
    call venv\Scripts\deactivate.bat 2> nul
    echo   OK - dependances a jour.
) else (
    echo   AVERTISSEMENT : pas de venv trouve. Lancez run.bat une fois pour creer le venv.
)
echo.

REM --- Redemarrage du serveur ---
echo Demarrage du serveur DentalStock...
if defined MODE_AUTO echo [%time%] [7/7] Redemarrage du serveur>> "!LOG!"
if exist "lancer_dentalstock.vbs" (
    wscript "lancer_dentalstock.vbs"
    echo   Demarre en mode silencieux ^(icone dans la barre des taches^).
    if defined MODE_AUTO echo [%time%] lancement via wscript lancer_dentalstock.vbs>> "!LOG!"
) else (
    start "DentalStock" run.bat
    echo   Demarre en mode console.
    if defined MODE_AUTO echo [%time%] run.bat demarre>> "!LOG!"
)
echo.

REM --- Verification que le service repond bien ---
echo Verification que le service est revenu (jusqu'a 30s)...
powershell -NoProfile -Command "$ok = $false; for ($i=0; $i -lt 15; $i++) { Start-Sleep -Seconds 2; try { $r = Test-NetConnection -ComputerName localhost -Port 5000 -InformationLevel Quiet -WarningAction SilentlyContinue; if ($r) { $ok = $true; break } } catch {} }; if ($ok) { Write-Host '  OK - service operationnel sur le port 5000.'; Add-Content -Path '%PROJECT_DIR%\update.log' -Value ('[' + (Get-Date -Format HH:mm:ss) + '] Service revenu OK sur :5000') } else { Write-Host '  ECHEC - le service ne repond toujours pas apres 30 secondes.'; Write-Host '  Consultez tray.log et lancer.log a la racine du projet pour identifier l erreur.'; Add-Content -Path '%PROJECT_DIR%\update.log' -Value ('[' + (Get-Date -Format HH:mm:ss) + '] ECHEC : service non revenu apres 30s. Voir tray.log et lancer.log.') }"
echo.

echo ============================================================
echo  MISE A JOUR INSTALLEE AVEC SUCCES
echo ============================================================
echo.
echo  Sauvegarde de la base avant maj :
echo    sauvegardes\!BACKUP_NAME!
echo.
echo  En cas de probleme, pour revenir en arriere :
echo    1. Fermer le serveur ^(icone tray ^> Quitter, ou fenetre^)
echo    2. Copier sauvegardes\!BACKUP_NAME! vers stock.db
echo    3. Relancer lancer_dentalstock.vbs
echo.
goto :fin

:erreur_pas_de_zip
echo ERREUR : vous n'avez fourni aucun fichier.
goto :fin

:erreur_zip_introuvable
echo ERREUR : le fichier "!ZIP_PATH!" n'existe pas.
goto :fin

:erreur_zip_invalide
echo ERREUR : le ZIP ne ressemble pas a une archive DentalStock.
echo ^(absence de app.py ou wsgi.py a la racine^)
goto :fin

:erreur_extraction
echo ERREUR : l'extraction du ZIP a echoue.
if exist "!EXTRACT_TMP!" rmdir /S /Q "!EXTRACT_TMP!"
goto :fin

:erreur_copie
echo ERREUR : la copie des fichiers a echoue (code !errorlevel!).
if exist "!EXTRACT_TMP!" rmdir /S /Q "!EXTRACT_TMP!"
goto :fin

:fin
echo.
if defined MODE_AUTO (
    echo [%date% %time%] === FIN INSTALLATION AUTO ===>> "!LOG!"
) else (
    echo Appuyez sur une touche pour fermer cette fenetre...
    pause > nul
)
endlocal
