' Uppdaterare.vbs — Pärmetikett Generator: updaterare när appen EJ startar
' © Copyright Rickard Längkvist - All rights reserved
'
' Dubbelklicka på denna fil om appen inte startar: updateraren
' (Script\updater.py — REQ-K4 filjämförelse mot Latest-release) körs
' utan terminalfönster (dolt fönster, stil 0), utdata sparas i
' Loggar\vbs_updaterare.log och vid lyckad uppdatering startas appen
' igen automatiskt (HÅRD regel: omstart efter alla uppdateringar).
' Misslyckas uppdateringen öppnas loggen i Notepad.
'
' OBS: alla strängliteraler är medvetet rena ASCII — wscript läser
' .vbs som ANSI, och åäö i texter blir då brutna tecken.

Option Explicit
Dim sh, fso, katalog, updaterare, loggDir, loggFil, pyCmd, cmd, exitKod
Dim kandidater, loggText, meddelande, ts

Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
katalog = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = katalog
updaterare = katalog & "\Script\updater.py"

If Not fso.FileExists(updaterare) Then
    MsgBox "Hittar inte Script\updater.py - kopiera denna fil till appmappen.", 48, "Uppdaterare"
    WScript.Quit 1
End If

loggDir = katalog & "\Loggar"
If Not fso.FolderExists(loggDir) Then fso.CreateFolder(loggDir)
loggFil = loggDir & "\vbs_updaterare.log"

' Hitta Python: testar "python" först, sedan "py -3" (launcher utan PATH).
' MS Store-stubben ("Python was not found") ger kod 9009 -> nasta kandidat.
kandidater = Array("python", "py -3")
exitKod = 1
For Each pyCmd In kandidater
    cmd = "cmd.exe /c """"" & pyCmd & """ """ & updaterare & _
          """ --heal > """ & loggFil & """ 2>&1"""
    exitKod = sh.Run(cmd, 0, True)
    If exitKod = 0 Then Exit For
Next

' Läser loggen för diagnostik (ANSI — updateraren skriver med systemtecken).
loggText = ""
If fso.FileExists(loggFil) Then
    Set ts = fso.OpenTextFile(loggFil, 1, False, -2)
    If Not ts.AtEndOfStream Then loggText = ts.ReadAll
    ts.Close
End If

If exitKod = 0 Then
    ' Lyckad uppdatering — startar appen igen (pythonw, inget terminalfönster)
    sh.Run "pythonw.exe """ & katalog & "\folder.py""", 0, False
    MsgBox "Uppdatering klar!" & vbCrLf & vbCrLf & _
           "Appen startar nu. Logg: Loggar\vbs_updaterare.log", _
           64, "Uppdaterare"
Else
    meddelande = "Uppdatering misslyckades (kod " & exitKod & ")."
    If InStr(loggText, "Python was not found") > 0 _
        Or InStr(loggText, "not recognized") > 0 Then
        meddelande = meddelande & vbCrLf & vbCrLf & _
            "Python hittades inte. Installera Python (python.org) och testa igen."
    ElseIf InStr(loggText, "ModuleNotFoundError") > 0 _
        Or InStr(loggText, "ImportError") > 0 Then
        meddelande = meddelande & vbCrLf & vbCrLf & _
            "Python-modul saknas. Skriv i kommandotolken:" & vbCrLf & _
            "python -m pip install -r requirements.txt"
    Else
        meddelande = meddelande & vbCrLf & vbCrLf & _
            "Loggen visas i Notepad."
    End If
    sh.Run "notepad.exe """ & loggFil & """", 1, False
    MsgBox meddelande, 48, "Uppdaterare"
End If
