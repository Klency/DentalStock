@echo off
REM ============================================================
REM  Watchdog DentalStock : verifie que l'app repond sur le port
REM  5000. Si non, la relance via lancer_dentalstock.vbs.
REM
REM  A planifier dans le Planificateur de taches Windows pour
REM  s'executer toutes les 5 minutes (declencheur "Repeter tous
REM  les ... pendant ..." illimite).
REM
REM  Log : watchdog.log a la racine du projet.
REM ============================================================
setlocal EnableDelayedExpansion

cd /d "%~dp0"

REM Test si le port 5000 repond localement
powershell -NoProfile -Command "if (Test-NetConnection -ComputerName localhost -Port 5000 -InformationLevel Quiet -WarningAction SilentlyContinue) { exit 0 } else { exit 1 }"

if errorlevel 1 (
    REM Service mort -> on relance
    if exist "lancer_dentalstock.vbs" (
        wscript "lancer_dentalstock.vbs"
        powershell -NoProfile -Command "Add-Content -Path 'watchdog.log' -Value ('[' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss') + '] Service mort, relance via lancer_dentalstock.vbs')"
    ) else (
        powershell -NoProfile -Command "Add-Content -Path 'watchdog.log' -Value ('[' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss') + '] Service mort mais lancer_dentalstock.vbs introuvable !')"
    )
) else (
    REM Service OK, ne rien faire (pas de log pour eviter de spammer)
    rem echo Service OK
)

endlocal
