' Uppdaterare.vbs — Pärmetikett Generator: updaterare när appen EJ startar
' © Copyright Tokke2 - All rights reserved
'
' Dubbelklicka på denna fil om appen inte startar: updateraren
' (Script\updater.py — REQ-K4 filjämförelse mot Latest-release) körs med
' SYSTEMETS Python utan terminalfönster (dolt fönster, stil 0), läker även
' saknade Python-tillägg och startar appen automatiskt efter uppdatering.
'
' OBS: alla kodrader är medvetet rena ASCII — wscript läser .vbs som ANSI.

Option Explicit
Dim sh, fso, procEnv, katalog, updaterare, loggDir, loggFil, pyCmd, cmd, exitKod
Dim kandidater, loggText, meddelande, ts
Dim localPyRoot, progPyRoot, subDir, startad

Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
Set procEnv = sh.Environment("PROCESS")
procEnv("VIRTUAL_ENV") = ""
procEnv("PYTHONHOME") = ""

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

exitKod = 1

' 1) Hitta SYSTEMETS Python via PATH eller Python Launcher (py -3).
' MS Store-stubben ("Python was not found") ger kod 9009 -> nasta kandidat.
kandidater = Array("python", "py -3")
For Each pyCmd In kandidater
    cmd = "cmd.exe /c """"" & pyCmd & """ """ & updaterare & _
          """ --heal > """ & loggFil & """ 2>&1"""
    exitKod = sh.Run(cmd, 0, True)
    If exitKod = 0 Then Exit For
Next

' 2) Fallback till systemkataloger (%LOCALAPPDATA%\Programs\Python & %ProgramFiles%)
localPyRoot = sh.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python"
If exitKod <> 0 And fso.FolderExists(localPyRoot) Then
    For Each subDir In fso.GetFolder(localPyRoot).SubFolders
        If fso.FileExists(subDir.Path & "\python.exe") Then
            cmd = "cmd.exe /c """"" & subDir.Path & "\python.exe"" """ & updaterare & _
                  """ --heal > """ & loggFil & """ 2>&1"""
            exitKod = sh.Run(cmd, 0, True)
            If exitKod = 0 Then Exit For
        End If
    Next
End If

progPyRoot = sh.ExpandEnvironmentStrings("%ProgramFiles%")
If exitKod <> 0 And fso.FolderExists(progPyRoot) Then
    For Each subDir In fso.GetFolder(progPyRoot).SubFolders
        If LCase(Left(subDir.Name, 6)) = "python" And fso.FileExists(subDir.Path & "\python.exe") Then
            cmd = "cmd.exe /c """"" & subDir.Path & "\python.exe"" """ & updaterare & _
                  """ --heal > """ & loggFil & """ 2>&1"""
            exitKod = sh.Run(cmd, 0, True)
            If exitKod = 0 Then Exit For
        End If
    Next
End If

' Läser loggen för diagnostik (ANSI — updateraren skriver med systemtecken).
loggText = ""
If fso.FileExists(loggFil) Then
    Set ts = fso.OpenTextFile(loggFil, 1, False, -2)
    If Not ts.AtEndOfStream Then loggText = ts.ReadAll
    ts.Close
End If

If exitKod = 0 Then
    ' Lyckad uppdatering — startar appen med SYSTEMETS Python utan terminal
    startad = False
    On Error Resume Next
    If Not startad Then
        Err.Clear
        sh.Run "pyw.exe -3 """ & katalog & "\folder.py"" --restarted-visible", 0, False
        If Err.Number = 0 Then startad = True
    End If
    If Not startad Then
        Err.Clear
        sh.Run "pythonw.exe """ & katalog & "\folder.py""", 0, False
        If Err.Number = 0 Then startad = True
    End If
    If Not startad And fso.FolderExists(localPyRoot) Then
        For Each subDir In fso.GetFolder(localPyRoot).SubFolders
            If fso.FileExists(subDir.Path & "\pythonw.exe") Then
                Err.Clear
                sh.Run """" & subDir.Path & "\pythonw.exe"" """ & katalog & "\folder.py"" --restarted-visible", 0, False
                If Err.Number = 0 Then
                    startad = True
                    Exit For
                End If
            End If
        Next
    End If
    On Error GoTo 0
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
