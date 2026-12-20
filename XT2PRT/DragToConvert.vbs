Option Explicit
' =====================================================================
'  Drag-to-Convert launcher (Unicode safe)
'  ---------------------------------------------------------------------
'  WHY THIS FILE EXISTS
'    Dragging a file onto a .bat goes through cmd.exe, which converts the
'    command line using the console code page (936 / GBK on this PC).
'    Characters that GBK cannot represent (Thai, Japanese, Korean, ...)
'    are destroyed BEFORE the bat ever sees them -> the path no longer
'    exists -> the tool reports "missing input parameters".
'
'    wscript.exe is Unicode aware, so this launcher receives the original
'    path intact, writes it to a UTF-16 list file, and starts the bat with
'    "-list <file>".  The Python script then reads the path back from the
'    list file, completely bypassing the ANSI command line.
'
'  USAGE: drag x_t / step / stp files (or a folder) onto this file.
'  NOTE : keep this file in the same folder as XT2PRT_NX10.bat
' =====================================================================

Dim fso, sh, toolDir, batPath, listPath, f, i, arg, n

Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")

toolDir = fso.GetParentFolderName(WScript.ScriptFullName)

' --- locate the bat in the same folder ---------------------------------
' (match by ASCII substring so the Chinese file name is never hard-coded)
batPath = ""
For Each f In fso.GetFolder(toolDir).Files
    If LCase(fso.GetExtensionName(f.Name)) = "bat" Then
        If InStr(1, f.Name, "PRT", vbTextCompare) > 0 And InStr(1, f.Name, "STP", vbTextCompare) = 0 Then
            If InStr(1, f.Name, "NX10", vbTextCompare) > 0 Then
                batPath = f.Path
            End If
        End If
    End If
Next
If batPath = "" Then
    MsgBox "Cannot find XT2PRT_NX10.bat in:" & vbCrLf & toolDir, vbCritical, "Convert"
    WScript.Quit 1
End If

' --- no argument: show hint --------------------------------------------
n = WScript.Arguments.Count
If n = 0 Then
    MsgBox "Drag x_t / step / stp files (or a folder) onto this file." & vbCrLf & vbCrLf & _
           "Use this launcher instead of the .bat when the file name contains" & vbCrLf & _
           "Thai / Japanese / Korean characters.", vbInformation, "Convert"
    WScript.Quit 0
End If

' --- write the source list as UTF-16 (True = overwrite, True = Unicode) --
listPath = sh.ExpandEnvironmentStrings("%TEMP%") & "\xt2prt_list.txt"
Set f = fso.CreateTextFile(listPath, True, True)
For i = 0 To n - 1
    arg = WScript.Arguments(i)
    If Len(arg) > 0 Then
        f.WriteLine arg
    End If
Next
f.Close

' --- start the bat in the list mode --------------------------------------
sh.Run """" & batPath & """ -list """ & listPath & """", 1, True
