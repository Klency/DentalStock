' Lance redemarrer.bat completement detache du process appelant.
' Utilise par le bouton "Relancer" de l'UI.

Set WshShell = CreateObject("WScript.Shell")
Set FSO = CreateObject("Scripting.FileSystemObject")

ScriptDir = FSO.GetParentFolderName(WScript.ScriptFullName)
batPath = ScriptDir & "\redemarrer.bat"

If Not FSO.FileExists(batPath) Then
    WScript.Quit 2
End If

' WshShell.Run avec windowStyle=0 (cache) et waitOnReturn=False (detache)
WshShell.Run """" & batPath & """", 0, False
