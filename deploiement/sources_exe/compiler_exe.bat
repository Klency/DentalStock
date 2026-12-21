@echo off
REM ============================================================
REM  Compile les deux executables clients de DentalStock :
REM
REM    DentalStock.exe                -> lanceur quotidien (sans console)
REM    "Installation DentalStock.exe" -> installation premier demarrage
REM
REM  Les deux sont generes A LA RACINE du projet, avec l'icone
REM  dentalstock.ico (disque bleu + croix blanche).
REM
REM  Utilise le compilateur C# fourni avec Windows (.NET Framework),
REM  donc AUCUN outil tiers a installer.
REM
REM  A relancer si on modifie Lanceur.cs ou Installateur.cs.
REM ============================================================
setlocal EnableDelayedExpansion

REM --- Dossiers ---
set "SRC=%~dp0"
set "RACINE=%~dp0..\.."
pushd "%RACINE%"
set "RACINE=%CD%"
popd

REM --- Localiser csc.exe (.NET Framework v4) ---
set "CSC="
if exist "%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe" set "CSC=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if not defined CSC if exist "%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe" set "CSC=%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe"

if not defined CSC (
    echo ERREUR : compilateur C# introuvable.
    echo Chemins testes :
    echo   %WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe
    echo   %WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe
    goto :fin
)
echo Compilateur : !CSC!
echo Racine      : %RACINE%
echo.

REM --- Generer l'icone si elle n'existe pas encore ---
if not exist "%RACINE%\dentalstock.ico" (
    echo Generation de l'icone dentalstock.ico...
    if exist "%RACINE%\python_embed\python.exe" (
        "%RACINE%\python_embed\python.exe" "%SRC%generer_icone.py"
    ) else if exist "%RACINE%\venv\Scripts\python.exe" (
        "%RACINE%\venv\Scripts\python.exe" "%SRC%generer_icone.py"
    ) else (
        echo   ^(Python introuvable : compilation sans icone personnalisee.^)
    )
    echo.
)

set "ICONOPT="
if exist "%RACINE%\dentalstock.ico" set "ICONOPT=/win32icon:"%RACINE%\dentalstock.ico""

REM --- 1) Lanceur : DentalStock.exe (winexe = pas de fenetre noire) ---
echo [1/3] Compilation de DentalStock.exe...
"!CSC!" /nologo /noconfig /target:winexe /optimize+ ^
    /reference:System.dll /reference:System.Windows.Forms.dll ^
    !ICONOPT! ^
    /out:"%RACINE%\DentalStock.exe" "%SRC%Lanceur.cs"
if errorlevel 1 goto :erreur_compil

REM --- 2) Installateur en dossier : "Installation DentalStock.exe" (console, reparation) ---
echo [2/3] Compilation de "Installation DentalStock.exe"...
"!CSC!" /nologo /noconfig /target:exe /optimize+ ^
    /reference:System.dll ^
    !ICONOPT! ^
    /out:"%RACINE%\Installation DentalStock.exe" "%SRC%Installateur.cs"
if errorlevel 1 goto :erreur_compil

REM --- 3) Installeur graphique autonome : DentalStock-Installateur.exe ---
REM     (celui que l'utilisateur telecharge depuis la Release GitHub ; winexe = sans console)
echo [3/3] Compilation de DentalStock-Installateur.exe...
"!CSC!" /nologo /noconfig /target:winexe /optimize+ ^
    /reference:System.dll /reference:System.Core.dll /reference:System.Drawing.dll ^
    /reference:System.Windows.Forms.dll ^
    /reference:System.IO.Compression.dll /reference:System.IO.Compression.FileSystem.dll ^
    !ICONOPT! ^
    /out:"%RACINE%\DentalStock-Installateur.exe" "%SRC%InstallateurGui.cs"
if errorlevel 1 goto :erreur_compil

echo.
echo ============================================================
echo  COMPILATION REUSSIE
echo ============================================================
echo  Generes a la racine du projet :
echo    DentalStock.exe                 (lanceur quotidien)
echo    Installation DentalStock.exe    (reparation en dossier)
echo    DentalStock-Installateur.exe    (installeur a publier sur la Release)
echo ============================================================
goto :fin

:erreur_compil
echo.
echo ERREUR : la compilation a echoue (voir messages ci-dessus).

:fin
echo.
if not defined DS_NOPAUSE pause
endlocal
