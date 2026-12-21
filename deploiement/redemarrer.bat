@echo off
REM ============================================================
REM  Redemarre DentalStock : tue les processus Python du projet
REM  puis relance le serveur via lancer_dentalstock.vbs (ou run.bat).
REM
REM  Utilise par le bouton "Relancer" de l'UI, via le lanceur VBS
REM  pour etre detache du process Flask qu'il va tuer.
REM ============================================================
setlocal EnableDelayedExpansion

set "SCRIPT_DIR=%~dp0"
set "PROJECT_DIR=%SCRIPT_DIR%.."
cd /d "%PROJECT_DIR%"

REM Petite trace pour diagnostic (ecrasee a chaque redemarrage)
set "LOG=%PROJECT_DIR%\restart.log"
echo [%date% %time%] === DEBUT REDEMARRAGE === > "!LOG!"
echo [%date% %time%] PROJECT_DIR = !CD!>> "!LOG!"

REM --- Tuer les processus Python du projet ---
powershell -NoProfile -Command "$dir = (Resolve-Path '%PROJECT_DIR%').Path; $stopped = 0; Get-Process pythonw,python,waitress-serve -ErrorAction SilentlyContinue | Where-Object { try { $_.Path -and $_.Path.StartsWith($dir, [StringComparison]::OrdinalIgnoreCase) } catch { $false } } | ForEach-Object { Stop-Process -Id $_.Id -Force; $stopped++ }; Add-Content -Path '!LOG!' -Value ('[' + (Get-Date -Format HH:mm:ss) + '] ' + $stopped + ' processus tues')"

REM --- Attendre la liberation du port ---
powershell -NoProfile -Command "Start-Sleep -Seconds 3"
echo [%time%] processus tues, redemarrage>> "!LOG!"

REM --- Relancer ---
if exist "lancer_dentalstock.vbs" (
    wscript "lancer_dentalstock.vbs"
    echo [%time%] tray.py demarre via lancer_dentalstock.vbs>> "!LOG!"
) else (
    start "DentalStock" run.bat
    echo [%time%] run.bat demarre>> "!LOG!"
)

echo [%date% %time%] === FIN REDEMARRAGE ===>> "!LOG!"
endlocal
