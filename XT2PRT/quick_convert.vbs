Option Explicit
' =====================================================================
'  quick_convert.vbs -- context-menu direct converter (NO dialog)
'  ---------------------------------------------------------------------
'  Called by the cascading context menu: right-click a file -> pick an
'  item -> conversion starts immediately, no InputBox confirmation.
'
'  Usage: wscript.exe quick_convert.vbs "<file>" <MODE>
'    MODE: PRT10 | PRT12 | PRT2306 | XT | STP
'
'  It writes the UTF-16 list file (Unicode safe for Chinese/Thai paths)
'  then calls the matching .bat with -list. Sets XT2PRT_NOPAUSE=1 so
'  the bat closes the console window automatically when done.
' =====================================================================

Dim fso, sh, toolDir, batPath, xtBatPath, stpBatPath, listPath, f, n, mode, arg
Dim vFlag

Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")

n = WScript.Arguments.Count
If n < 2 Then WScript.Quit 1

arg = WScript.Arguments(0)
mode = UCase(Trim(WScript.Arguments(1)))

toolDir = fso.GetParentFolderName(WScript.ScriptFullName)

' --- locate the bat files in the same folder ------------------------
batPath = ""
xtBatPath = ""
stpBatPath = ""
For Each f In fso.GetFolder(toolDir).Files
    If LCase(fso.GetExtensionName(f.Name)) = "bat" Then
        If InStr(1, f.Name, "PRT", vbTextCompare) > 0 And _
           InStr(1, f.Name, "STP", vbTextCompare) = 0 And _
           InStr(1, f.Name, "NX10", vbTextCompare) > 0 Then
            batPath = f.Path
        End If
        If InStr(1, f.Name, "X_T", vbTextCompare) > 0 Then
            xtBatPath = f.Path
        End If
        If InStr(1, f.Name, "STP", vbTextCompare) > 0 And _
           InStr(1, f.Name, "XT", vbTextCompare) > 0 Then
            stpBatPath = f.Path
        End If
    End If
Next

' --- write UTF-16 list file -----------------------------------------
listPath = sh.ExpandEnvironmentStrings("%TEMP%") & "\xt2prt_quick_list.txt"
Set f = fso.CreateTextFile(listPath, True, True)
f.WriteLine arg
f.Close

' --- skip the trailing pause in the bat (auto close when done) ------
On Error Resume Next
Dim envProc
Set envProc = sh.Environment("PROCESS")
envProc("XT2PRT_NOPAUSE") = "1"
On Error GoTo 0

' --- run the matching bat -------------------------------------------
If mode = "STP" Then
    If stpBatPath = "" Then WScript.Quit 1
    sh.Run """" & stpBatPath & """ -list """ & listPath & """", 1, True
ElseIf mode = "XT" Then
    If xtBatPath = "" Then WScript.Quit 1
    sh.Run """" & xtBatPath & """ -list """ & listPath & """", 1, True
Else
    If batPath = "" Then WScript.Quit 1
    vFlag = " -v 10"
    If mode = "PRT12" Then vFlag = " -v 12"
    If mode = "PRT2306" Then vFlag = " -v 2306"
    sh.Run """" & batPath & """ -list """ & listPath & """" & vFlag, 1, True
End If
