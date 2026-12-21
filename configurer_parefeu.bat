@echo off
REM ============================================================
REM  Configure le pare-feu Windows pour autoriser pythonw.exe
REM  embarque a recevoir des connexions sur le port 5000.
REM
REM  A executer UNE FOIS apres setup_python_embed.bat sur un
REM  nouveau PC. Auto-eleve les droits admin via UAC.
REM ============================================================
setlocal EnableDelayedExpansion

cd /d "%~dp0"

REM --- Auto-elevation si pas admin ---
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo Cette action requiert les droits administrateur.
    echo Acceptez l'invite UAC qui va apparaitre...
    powershell -NoProfile -Command "Start-Process -Verb RunAs -FilePath '%~f0'"
    exit /b
)

echo.
echo ============================================================
echo  Configuration du pare-feu pour DentalStock
echo ============================================================
echo.

set "PROG=%~dp0python_embed\pythonw.exe"

if not exist "!PROG!" (
    echo ERREUR : !PROG! introuvable.
    echo Lancez d'abord setup_python_embed.bat pour installer Python.
    pause
    exit /b 1
)

set "RULE_NAME=DentalStock (Python embarque)"

REM --- Suppression d'une eventuelle ancienne regle du meme nom ---
echo Verification d'une regle existante...
powershell -NoProfile -Command "$r = Get-NetFirewallRule -DisplayName '%RULE_NAME%' -ErrorAction SilentlyContinue; if ($r) { Write-Host '  Ancienne regle trouvee, suppression...'; $r | Remove-NetFirewallRule } else { Write-Host '  Aucune regle prealable.' }"

REM --- Creation de la regle ---
echo.
echo Creation de la regle pour : !PROG!
powershell -NoProfile -Command "New-NetFirewallRule -DisplayName '%RULE_NAME%' -Direction Inbound -Program '!PROG!' -Action Allow -Profile Domain,Private,Public -Protocol TCP -LocalPort 5000 | Out-Null; if ($?) { Write-Host '  OK - regle creee.' } else { Write-Host '  ECHEC.'; exit 1 }"

if %errorlevel% neq 0 goto :erreur

echo.
echo ============================================================
echo  REGLE PARE-FEU CREEE
echo ============================================================
echo  Nom       : %RULE_NAME%
echo  Programme : !PROG!
echo  Port      : TCP 5000
echo  Profils   : Domaine, Prive, Public
echo  Action    : Autoriser
echo ============================================================
echo.
echo  Les tablettes et autres postes du LAN peuvent maintenant
echo  acceder a l'application sur http://[IP-DU-PC]:5000
echo.
echo  Prochaine etape : double-cliquer sur lancer_dentalstock.vbs
echo ============================================================
echo.
pause
exit /b 0

:erreur
echo.
echo La creation de la regle a echoue.
echo Verifiez que vous etes bien en mode administrateur et que
echo le service Pare-feu Windows Defender est actif.
echo.
pause
exit /b 1
