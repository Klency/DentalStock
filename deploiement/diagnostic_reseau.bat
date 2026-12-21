@echo off
REM ============================================================
REM  Diagnostic reseau pour DentalStock
REM  A lancer sur le PC du cabinet quand les tablettes ne peuvent
REM  pas joindre l'application.
REM ============================================================
setlocal

echo.
echo ============================================================
echo  DentalStock - Diagnostic reseau
echo ============================================================
echo  Astuce : clic droit ^> "Executer en tant qu'administrateur"
echo  pour avoir tous les details du pare-feu.
echo ============================================================
echo.

REM --- 1. Le serveur ecoute-t-il sur le port 5000 ? ---
echo [1/5] Le serveur est-il en ecoute sur le port 5000 ?
echo --------------------------------------------------------
netstat -an | findstr ":5000 " | findstr "LISTENING"
if errorlevel 1 (
    echo   AUCUN processus n'ecoute sur le port 5000.
    echo   --^> Lancez d'abord run.bat ou lancer_dentalstock.vbs.
) else (
    echo   OK - le serveur ecoute. Verifiez que l'adresse est 0.0.0.0:5000
    echo        ^(et NON 127.0.0.1:5000^). Si c'est 127.0.0.1, il n'est
    echo        accessible que depuis ce PC.
)
echo.

REM --- 2. Adresses IP du PC ---
echo [2/5] Adresses IPv4 de ce PC ^(a donner aux tablettes^) :
echo --------------------------------------------------------
ipconfig | findstr /c:"IPv4" | findstr /v "169.254"
echo.

REM --- 3. Profil reseau Windows ---
echo [3/5] Profil reseau actif ^(doit etre Private/Prive^) :
echo --------------------------------------------------------
powershell -NoProfile -Command "Get-NetConnectionProfile | Select-Object Name, InterfaceAlias, NetworkCategory | Format-Table -AutoSize"
echo.
echo   Si NetworkCategory = Public, le pare-feu bloque tout.
echo   Correction dans PowerShell admin :
echo     Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private
echo.

REM --- 4. Regles pare-feu (filtre par nom DentalStock ou port 5000) ---
echo [4/5] Regles pare-feu liees a DentalStock / port 5000 :
echo --------------------------------------------------------
powershell -NoProfile -Command "$rules = Get-NetFirewallRule -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -match 'DentalStock|5000' }; if ($rules) { $rules | Select-Object DisplayName, Enabled, Direction, Action, Profile | Format-Table -AutoSize } else { Write-Host '  Aucune regle trouvee avec DentalStock ou 5000 dans son nom.'; Write-Host '  Verifiez avec : wf.msc (interface graphique du pare-feu).' }"
echo.

REM --- 5. Test de connexion locale ---
echo [5/5] Test connexion locale sur le port 5000 :
echo --------------------------------------------------------
powershell -NoProfile -Command "$r = Test-NetConnection -ComputerName localhost -Port 5000 -InformationLevel Quiet -WarningAction SilentlyContinue; if ($r) { Write-Host '  OK - connexion locale reussie sur localhost:5000' } else { Write-Host '  ECHEC - le serveur ne repond pas localement.' }"
echo.

echo ============================================================
echo  Que faire ensuite
echo ============================================================
echo.
echo  - Depuis une autre machine du reseau, testez :
echo      ping ^<IP-du-PC^>
echo      ^(si Windows^) : Test-NetConnection ^<IP^> -Port 5000
echo.
echo  - Si tout est OK ici mais que la tablette n'arrive pas a se
echo    connecter :
echo      * Verifier qu'elle est sur le MEME reseau Wi-Fi
echo      * Verifier que la box n'isole pas les clients Wi-Fi
echo        ^(option AP isolation / isolement clients dans les
echo         parametres de la box^)
echo      * Tester sans antivirus tiers actif
echo.
pause
endlocal
