' Starta_Parmetikett.vbs — Pärmetikett Generator UTAN terminalfönster
' © Copyright Tokke2 - All rights reserved
'
' Dubbelklicka på denna fil så startar appen med SYSTEMETS Python
' (pyw.exe -3 / pythonw.exe, dolt fönster, stil 0 — INGET terminalfönster
' och aldrig .venv). Saknade Python-tillägg installeras automatiskt vid start.

Option Explicit
Dim sh, fso, procEnv, katalog, startad, localPyRoot, progPyRoot, subDir

Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
Set procEnv = sh.Environment("PROCESS")
procEnv("VIRTUAL_ENV") = ""
procEnv("PYTHONHOME") = ""

katalog = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = katalog
startad = False

On Error Resume Next
If Not startad Then
    Err.Clear
    sh.Run "pyw.exe -3 """ & katalog & "\folder.py""", 0, False
    If Err.Number = 0 Then startad = True
End If

If Not startad Then
    localPyRoot = sh.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python"
    If fso.FolderExists(localPyRoot) Then
        For Each subDir In fso.GetFolder(localPyRoot).SubFolders
            If fso.FileExists(subDir.Path & "\pythonw.exe") Then
                Err.Clear
                sh.Run """" & subDir.Path & "\pythonw.exe"" """ & katalog & "\folder.py""", 0, False
                If Err.Number = 0 Then
                    startad = True
                    Exit For
                End If
            End If
        Next
    End If
End If

If Not startad Then
    progPyRoot = sh.ExpandEnvironmentStrings("%ProgramFiles%")
    If fso.FolderExists(progPyRoot) Then
        For Each subDir In fso.GetFolder(progPyRoot).SubFolders
            If LCase(Left(subDir.Name, 6)) = "python" And fso.FileExists(subDir.Path & "\pythonw.exe") Then
                Err.Clear
                sh.Run """" & subDir.Path & "\pythonw.exe"" """ & katalog & "\folder.py""", 0, False
                If Err.Number = 0 Then
                    startad = True
                    Exit For
                End If
            End If
        Next
    End If
End If

If Not startad Then
    Err.Clear
    sh.Run "pythonw.exe """ & katalog & "\folder.py""", 0, False
    If Err.Number = 0 Then startad = True
End If
On Error GoTo 0

If Not startad Then
    MsgBox "Systemets Python hittades inte. Installera Python 3 (python.org) och forsok igen.", 48, "Parmetikett Generator"
    WScript.Quit 1
End If
