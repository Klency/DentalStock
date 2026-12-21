' Lance installer_mise_a_jour.bat en mode silencieux et completement detache.
' Utilise par l'app Flask pour declencher une mise a jour depuis l'UI.
'
' Usage : wscript lancer_installer_silencieux.vbs "C:\chemin\vers\update.zip"

If WScript.Arguments.Count = 0 Then
    WScript.Quit 1
End If

Set WshShell = CreateObject("WScript.Shell")
Set FSO = CreateObject("Scripting.FileSystemObject")

ScriptDir = FSO.GetParentFolderName(WScript.ScriptFullName)
batPath = ScriptDir & "\installer_mise_a_jour.bat"
zipPath = WScript.Arguments(0)

If Not FSO.FileExists(batPath) Then
    WScript.Quit 2
End If

' Commande a executer : cmd.exe /c "installer.bat" "zip.zip" auto
' Les guillemets en VBS sont doubles ("") pour echapper.
cmd = """" & batPath & """ """ & zipPath & """ auto"

' WshShell.Run avec :
'   - windowStyle = 0 : fenetre cachee
'   - waitOnReturn = False : ne pas attendre la fin
' Le processus lance est completement detache du wscript.exe parent.
WshShell.Run cmd, 0, False
