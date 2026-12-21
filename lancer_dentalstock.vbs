' Lance DentalStock en mode silencieux (icone systeme, pas de fenetre noire).
' Utilise python_embed\ en priorite (mode autonome) sinon venv\ (Python systeme).
'
' Les erreurs sont ecrites dans lancer.log a la racine du projet
' (PAS de MsgBox, qui bloquerait une execution headless en mode update auto).

On Error Resume Next

Set WshShell = CreateObject("WScript.Shell")
Set FSO = CreateObject("Scripting.FileSystemObject")

ProjectDir = FSO.GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = ProjectDir

LogPath = ProjectDir & "\lancer.log"

Sub Log(msg)
    Dim f
    Set f = FSO.OpenTextFile(LogPath, 8, True)  ' 8 = ForAppending, True = create if missing
    f.WriteLine Now() & " - " & msg
    f.Close
End Sub

Log "=== lancer_dentalstock.vbs ==="
Log "ProjectDir = " & ProjectDir

' --- Determination du chemin pythonw.exe ---
Dim PythonWPath
PythonWPath = ""

If FSO.FileExists(ProjectDir & "\python_embed\pythonw.exe") Then
    PythonWPath = ProjectDir & "\python_embed\pythonw.exe"
    Log "Mode: python_embed"
ElseIf FSO.FileExists(ProjectDir & "\venv\Scripts\pythonw.exe") Then
    PythonWPath = ProjectDir & "\venv\Scripts\pythonw.exe"
    Log "Mode: venv"
End If

If PythonWPath = "" Then
    Log "ERREUR: ni python_embed ni venv ne contient pythonw.exe."
    Log "Chemins testes :"
    Log "  " & ProjectDir & "\python_embed\pythonw.exe"
    Log "  " & ProjectDir & "\venv\Scripts\pythonw.exe"
    WScript.Quit 1
End If

If Not FSO.FileExists(ProjectDir & "\tray.py") Then
    Log "ERREUR: tray.py introuvable a " & ProjectDir
    WScript.Quit 2
End If

' --- Construction de la commande avec chemins absolus quotes ---
Dim cmd
cmd = """" & PythonWPath & """ """ & ProjectDir & "\tray.py"""
Log "Commande: " & cmd

' --- Lancement detache ---
Err.Clear
WshShell.Run cmd, 0, False

If Err.Number <> 0 Then
    Log "ERREUR au lancement : " & Err.Number & " - " & Err.Description
    WScript.Quit 3
End If

Log "Lancement reussi (PID detache, pas attendu)."
