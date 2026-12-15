' Starta_Parmetikett.vbs — Pärmetikett Generator UTAN terminalfönster
' © Copyright Tokke2 - All rights reserved
'
' Dubbelklicka på denna fil så startar appen med pythonw.exe / pyw.exe
' (dolt fönster, stil 0) — INGET terminalfönster visas. Fungerar även om
' Python installerats utan PATH (provar .venv, pythonw, pyw -3 och
' %LOCALAPPDATA%\Programs\Python\Python*\pythonw.exe).

Option Explicit
Dim sh, fso, katalog, startad, venv1, venv2, localPyRoot, subDir

Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
katalog = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = katalog
startad = False

venv1 = katalog & "\.venv\Scripts\pythonw.exe"
venv2 = katalog & "\venv\Scripts\pythonw.exe"

On Error Resume Next
If fso.FileExists(venv1) Then
    Err.Clear
    sh.Run """" & venv1 & """ """ & katalog & "\folder.py""", 0, False
    If Err.Number = 0 Then startad = True
End If

If Not startad And fso.FileExists(venv2) Then
    Err.Clear
    sh.Run """" & venv2 & """ """ & katalog & "\folder.py""", 0, False
    If Err.Number = 0 Then startad = True
End If

If Not startad Then
    Err.Clear
    sh.Run "pythonw.exe """ & katalog & "\folder.py""", 0, False
    If Err.Number = 0 Then startad = True
End If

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
On Error GoTo 0

If Not startad Then
    MsgBox "Python hittades inte. Installera Python 3 (python.org) och forsok igen.", 48, "Parmetikett Generator"
    WScript.Quit 1
End If
