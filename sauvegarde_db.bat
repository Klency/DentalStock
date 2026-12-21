@echo off
REM ============================================================
REM  Sauvegarde quotidienne DentalStock :
REM   1. Copie horodatee de stock.db (60 derniers jours conserves)
REM   2. Mirroir continu de static\uploads\ (1 copie, toujours a jour)
REM   3. Archive ZIP hebdomadaire des uploads (90 derniers jours)
REM
REM  A planifier dans le Planificateur de taches Windows
REM  (1 fois par jour, ex: 12h00).
REM ============================================================
setlocal EnableDelayedExpansion

cd /d "%~dp0"

REM Dossier cible : modifiez ici pour pointer vers un disque externe / NAS
set "CIBLE=%~dp0sauvegardes"
if not exist "%CIBLE%" mkdir "%CIBLE%"

REM --- Timestamp via PowerShell (independant de la locale Windows) ---
for /f "delims=" %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd"') do set "DATESTAMP=%%i"

REM ============================================================
REM  1. Sauvegarde stock.db
REM ============================================================
if exist "stock.db" (
    copy /Y "stock.db" "%CIBLE%\stock_!DATESTAMP!.db" >nul
    echo Stock     : %CIBLE%\stock_!DATESTAMP!.db
) else (
    echo Stock     : ^(pas de stock.db a sauvegarder^)
)

REM Suppression des sauvegardes stock.db de plus de 60 jours
forfiles /p "%CIBLE%" /m stock_*.db /d -60 /c "cmd /c del @path" 2>nul

REM ============================================================
REM  2. Miroir des uploads (toujours a jour, 1 seule copie)
REM ============================================================
if exist "static\uploads" (
    robocopy "static\uploads" "%CIBLE%\uploads_miroir" /MIR /NFL /NDL /NJH /NJS /NC /NS /NP /R:1 /W:1 >nul
    echo Miroir    : %CIBLE%\uploads_miroir\
) else (
    echo Miroir    : ^(pas de dossier static\uploads a sauvegarder^)
)

REM ============================================================
REM  3. Archive ZIP hebdomadaire des uploads (le lundi)
REM ============================================================
for /f "delims=" %%i in ('powershell -NoProfile -Command "(Get-Date).DayOfWeek"') do set "JOUR=%%i"
if /I "!JOUR!"=="Monday" (
    if exist "static\uploads\*" (
        powershell -NoProfile -Command "try { Compress-Archive -Path 'static\uploads\*' -DestinationPath '%CIBLE%\uploads_!DATESTAMP!.zip' -Force -ErrorAction Stop } catch { exit 1 }" 2>nul
        if exist "%CIBLE%\uploads_!DATESTAMP!.zip" (
            echo Archive   : %CIBLE%\uploads_!DATESTAMP!.zip ^(snapshot hebdo^)
        )
        REM Suppression des ZIP uploads de plus de 90 jours
        forfiles /p "%CIBLE%" /m uploads_*.zip /d -90 /c "cmd /c del @path" 2>nul
    )
)

echo Termine.
endlocal
