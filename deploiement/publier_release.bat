@echo off
REM ============================================================
REM  Publie une version de DentalStock sur GitHub en UNE commande.
REM
REM  Enchaine tout automatiquement :
REM    1. git push (envoi du code)
REM    2. fabrication du paquet "complet" pret-a-l'emploi
REM    3. creation (ou mise a jour) de la Release GitHub + envoi
REM       de l'installeur et du paquet en pieces jointes
REM
REM  PREREQUIS (une seule fois) :
REM    - Installer GitHub CLI :  winget install --id GitHub.cli
REM    - Se connecter         :  gh auth login   (via le navigateur)
REM
REM  USAGE :  publier_release.bat 1.1.0
REM ============================================================
setlocal EnableDelayedExpansion

cd /d "%~dp0.."
set "PROJECT_DIR=%CD%"

set "VERSION=%~1"
if "%VERSION%"=="" set /p VERSION=Numero de version (ex. 1.1.0) :
if "%VERSION%"=="" ( echo Numero de version requis. & goto :fin )

REM --- Ignorer un eventuel jeton limite present dans l'environnement ---
REM gh utilise GH_TOKEN / GITHUB_TOKEN en priorite s'ils existent. Si ce poste a
REM un jeton en lecture seule (il ne peut pas creer de release -> erreur 403), on
REM le neutralise ICI (uniquement pour ce script) afin d'utiliser la connexion
REM 'gh auth login' faite au navigateur, qui a les droits d'ecriture.
set "GH_TOKEN="
set "GITHUB_TOKEN="

REM --- GitHub CLI present ? ---
where gh >nul 2>&1
if errorlevel 1 (
    echo.
    echo ERREUR : GitHub CLI ^(gh^) est introuvable.
    echo   Installez-le une fois :  winget install --id GitHub.cli
    echo   Puis fermez / rouvrez cette fenetre.
    goto :fin
)

REM --- Connecte a GitHub ? ---
gh auth status >nul 2>&1
if errorlevel 1 (
    echo.
    echo ERREUR : pas de connexion GitHub utilisable pour publier.
    echo.
    echo   Connectez-vous une seule fois, dans cet ordre :
    echo     set "GH_TOKEN="
    echo     gh auth login
    echo   puis choisissez : GitHub.com  ^>  HTTPS  ^>  "Login with a web browser"
    echo   et autorisez dans le navigateur.
    echo.
    echo   Relancez ensuite :  deploiement\publier_release.bat %VERSION%
    goto :fin
)

REM --- Inscrire la version dans le fichier VERSION (lu par l'application) ---
REM Ainsi le code publie connait son numero, et l'auto-mise a jour peut comparer.
> "%PROJECT_DIR%\VERSION" echo !VERSION!
git add VERSION >nul 2>&1
git diff --cached --quiet
if errorlevel 1 (
    echo   Fichier VERSION mis a jour -> !VERSION!
    git commit -q -m "Version !VERSION!"
)

REM --- Modifs non validees ? (le paquet les inclurait, pas le depot) ---
set "DIRTY="
for /f "delims=" %%s in ('git status --porcelain') do set "DIRTY=1"
if defined DIRTY (
    echo.
    echo ATTENTION : des modifications ne sont pas encore validees ^(git commit^).
    echo Le paquet inclura ces modifications, mais le code pousse sur GitHub non.
    set /p OK=Continuer quand meme ? [O/N] :
    if /I not "!OK!"=="O" goto :fin
)

echo.
echo [1/3] Envoi du code sur GitHub...
git push

echo.
echo [2/3] Fabrication des paquets v!VERSION!...
echo   - paquet complet (nouvelle installation)...
set "DS_NOPAUSE=1"
call "%PROJECT_DIR%\deploiement\creer_bundle_complet.bat" !VERSION!
echo   - paquet de mise a jour leger (auto-maj dans l'application)...
call "%PROJECT_DIR%\deploiement\creer_archive_mise_a_jour.bat" !VERSION!
set "DS_NOPAUSE="

set "BUNDLE=%USERPROFILE%\Desktop\DentalStock-complet-v!VERSION!.zip"
set "MAJZIP=%USERPROFILE%\Desktop\DentalStock-maj-v!VERSION!.zip"
set "INSTALLEUR=%PROJECT_DIR%\DentalStock-Installateur.exe"
set "NOTES=%PROJECT_DIR%\deploiement\release_notes.md"
if not exist "!BUNDLE!"    ( echo ERREUR : paquet complet introuvable : !BUNDLE! & goto :fin )
if not exist "!MAJZIP!"    ( echo ERREUR : paquet de mise a jour introuvable : !MAJZIP! & goto :fin )
if not exist "!INSTALLEUR!" ( echo ERREUR : DentalStock-Installateur.exe introuvable. & echo Compilez-le d'abord : deploiement\sources_exe\compiler_exe.bat & goto :fin )

echo.
echo [3/3] Publication de la Release v!VERSION! sur GitHub...
gh release view v!VERSION! >nul 2>&1
if errorlevel 1 (
    echo   Creation de la release v!VERSION!...
    gh release create v!VERSION! --title "DentalStock v!VERSION!" --notes-file "!NOTES!" "!INSTALLEUR!" "!BUNDLE!" "!MAJZIP!"
) else (
    echo   La release v!VERSION! existe deja : mise a jour des fichiers joints...
    gh release upload v!VERSION! "!INSTALLEUR!" "!BUNDLE!" "!MAJZIP!" --clobber
    echo   Rafraichissement des notes de version...
    gh release edit v!VERSION! --notes-file "!NOTES!"
)
if errorlevel 1 ( echo. & echo ERREUR : la publication a echoue ^(voir messages ci-dessus^). & goto :fin )

echo.
echo ============================================================
echo  RELEASE v!VERSION! PUBLIEE AVEC SUCCES
echo ============================================================
echo  Telechargement pour les utilisateurs :
echo    https://github.com/Klency/DentalStock/releases/latest
echo  ^(ils telechargent DentalStock-Installateur.exe et cliquent Installer^)
echo ============================================================

:fin
echo.
pause
endlocal
