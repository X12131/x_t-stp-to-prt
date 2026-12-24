Option Explicit
' Drag-to-Convert launcher (Unicode safe, per-run unique UTF-16 list)
Dim fso, sh, toolDir, batPath, listPath, f, i, arg, n
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
toolDir = fso.GetParentFolderName(WScript.ScriptFullName)
batPath = ""
For Each f In fso.GetFolder(toolDir).Files
    If LCase(fso.GetExtensionName(f.Name)) = "bat" Then
        If InStr(1, f.Name, "PRT", vbTextCompare) > 0 And InStr(1, f.Name, "STP", vbTextCompare) = 0 Then
            If InStr(1, f.Name, "NX10", vbTextCompare) > 0 Then batPath = f.Path
        End If
    End If
Next
If batPath = "" Then
    MsgBox "Cannot find XT2PRT_NX10.bat in:" & vbCrLf & toolDir, vbCritical, "Convert"
    WScript.Quit 1
End If
n = WScript.Arguments.Count
If n = 0 Then
    MsgBox "Drag x_t / step / stp files (or a folder) onto this file.", vbInformation, "Convert"
    WScript.Quit 0
End If
Dim tmpDir
tmpDir = sh.ExpandEnvironmentStrings("%TEMP%") & "\xt2prt_q"
If Not fso.FolderExists(tmpDir) Then fso.CreateFolder(tmpDir)
listPath = tmpDir & "\" & fso.GetTempName()
Set f = fso.CreateTextFile(listPath, True, True)
For i = 0 To n - 1
    arg = WScript.Arguments(i)
    If Len(arg) > 0 Then f.WriteLine arg
Next
f.Close
sh.Run """" & batPath & """ -list """ & listPath & """", 1, True
If fso.FileExists(listPath) Then fso.DeleteFile listPath, True
