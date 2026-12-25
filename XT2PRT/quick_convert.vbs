Option Explicit
' =====================================================================
'  quick_convert.vbs -- context-menu direct converter (NO dialog)
'  Single-window queue per mode (2026-12-25):
'    Every right-click writes its own unique UTF-16 .req into
'    %TEMP%\xt2prt_q\<MODE>\. The first caller starts ONE bat in -queue
'    mode (Python polls and drains all .req inside ONE window, including
'    files added while it is converting). Later callers only drop their
'    .req and exit -> never pop a second window.
'  Usage: wscript.exe quick_convert.vbs "<file>" <MODE>
'    MODE: PRT10 | PRT12 | PRT2306 | XT | STP
' =====================================================================

Dim fso, sh, toolDir, batPath, xtBatPath, stpBatPath
Dim mode, arg, tempRoot, qDir, lockDir, reqPath, f
Dim lockAcquired, staleSecs, runCmd, envProc, vFlag, leftover

Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")

If WScript.Arguments.Count < 2 Then WScript.Quit 1
arg = Trim(WScript.Arguments(0))
mode = UCase(Trim(WScript.Arguments(1)))
If Len(arg) = 0 Then WScript.Quit 1

toolDir = fso.GetParentFolderName(WScript.ScriptFullName)
tempRoot = sh.ExpandEnvironmentStrings("%TEMP%") & "\xt2prt_q"
If Not fso.FolderExists(tempRoot) Then fso.CreateFolder(tempRoot)
qDir = tempRoot & "\" & mode
If Not fso.FolderExists(qDir) Then fso.CreateFolder(qDir)
lockDir = tempRoot & "\" & mode & ".lock"

' 1) Drop unique request file (UTF-16)
reqPath = qDir & "\" & fso.GetTempName() & ".req"
Set f = fso.CreateTextFile(reqPath, True, True)
f.WriteLine arg
f.Close

' 2) Clean stale lock (>2h) and try to become worker
On Error Resume Next
If fso.FolderExists(lockDir) Then
    staleSecs = DateDiff("s", fso.GetFolder(lockDir).DateLastModified, Now)
    If staleSecs > 7200 Or staleSecs < -3600 Then fso.DeleteFolder lockDir, True
End If
Err.Clear
lockAcquired = False
fso.CreateFolder lockDir
If Err.Number = 0 Then lockAcquired = True
Err.Clear
On Error GoTo 0

If Not lockAcquired Then WScript.Quit 0

' 3) Find matching bat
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

On Error Resume Next
Set envProc = sh.Environment("PROCESS")
envProc("XT2PRT_NOPAUSE") = "1"
Err.Clear
On Error GoTo 0

' 4) Run ONE queue-mode bat window until no .req remains
runCmd = ""
If mode = "STP" Then
    If stpBatPath <> "" Then runCmd = """" & stpBatPath & """ -queue """ & qDir & """"
ElseIf mode = "XT" Then
    If xtBatPath <> "" Then runCmd = """" & xtBatPath & """ -queue """ & qDir & """"
Else
    vFlag = " -v 10"
    If mode = "PRT12" Then vFlag = " -v 12"
    If mode = "PRT2306" Then vFlag = " -v 2306"
    If batPath <> "" Then runCmd = """" & batPath & """ -queue """ & qDir & """ -n self" & vFlag
End If

If runCmd <> "" Then
    Do
        sh.Run runCmd, 1, True
        leftover = False
        For Each f In fso.GetFolder(qDir).Files
            If LCase(fso.GetExtensionName(f.Name)) = "req" Then leftover = True
        Next
        If Not leftover Then Exit Do
    Loop
End If

fso.DeleteFolder lockDir, True
