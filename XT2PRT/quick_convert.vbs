Option Explicit
' =====================================================================
'  quick_convert.vbs -- context-menu direct converter (NO dialog)
'  Multi-file & concurrent safe (2026-12-24 rewrite):
'    Explorer invokes the verb once per selected file with "%1".
'    Instead of starting N competing conversions (which overwrote the
'    shared list file and killed each other's run_journal via taskkill),
'    every caller drops its OWN unique .req file into a per-mode queue
'    folder. The first caller becomes the single worker for that mode:
'    it merges all queued files into ONE batch list and runs the matching
'    .bat once. Files that arrive while converting are picked up by the
'    worker's next loop iteration. Non-worker callers exit immediately.
'
'  Usage: wscript.exe quick_convert.vbs "<file>" <MODE>
'    MODE: PRT10 | PRT12 | PRT2306 | XT | STP
' =====================================================================

Dim fso, sh, toolDir, batPath, xtBatPath, stpBatPath
Dim mode, arg, tempRoot, qDir, lockDir, reqPath, f
Dim lockAcquired, staleSecs, emptyChecks, rf, p, dict, items, listPath, vFlag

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

' --- 1) Write our own unique request file (UTF-16, Chinese safe) ------
reqPath = qDir & "\" & fso.GetTempName() & ".req"
Set f = fso.CreateTextFile(reqPath, True, True)
f.WriteLine arg
f.Close

' --- 2) Clean stale lock if a worker died hours ago -------------------
On Error Resume Next
If fso.FolderExists(lockDir) Then
    staleSecs = DateDiff("s", fso.GetFolder(lockDir).DateLastModified, Now)
    If staleSecs > 7200 Or staleSecs < -3600 Then
        fso.DeleteFolder lockDir, True
    End If
End If
Err.Clear

' --- 3) Atomically try to become the single worker for this mode ------
lockAcquired = False
fso.CreateFolder lockDir
If Err.Number = 0 Then lockAcquired = True
Err.Clear
On Error GoTo 0

If Not lockAcquired Then
    ' A worker is already active and will pick up our .req automatically.
    WScript.Quit 0
End If

' --- 4) Locate matching .bat files (ASCII substring match) -----------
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

' --- 5) Skip trailing bat pause (window auto-closes when done) --------
On Error Resume Next
Dim envProc
Set envProc = sh.Environment("PROCESS")
envProc("XT2PRT_NOPAUSE") = "1"
Err.Clear
On Error GoTo 0

' --- 6) Worker loop ---------------------------------------------------
Dim emptyChecks, ln, content, reqs, rpath
emptyChecks = 0
On Error Resume Next
Do
    ' Coalesce Explorer's burst of per-file launches; on later passes
    ' serves as an idle timeout before releasing the worker lock.
    WScript.Sleep 1500

    Set dict = CreateObject("Scripting.Dictionary")
    Set reqs = CreateObject("Scripting.Dictionary")
    For Each rf In fso.GetFolder(qDir).Files
        If LCase(fso.GetExtensionName(rf.Name)) = "req" Then reqs.Add rf.Path, 1
    Next
    For Each rpath In reqs.Keys
        content = ""
        ' -1 = TristateTrue (UTF-16); explicit so BOM/Unicode never read as ASCII
        Set f = fso.OpenTextFile(rpath, 1, False, -1)
        If Not f Is Nothing Then
            If Not f.AtEndOfStream Then content = f.ReadAll
            f.Close
        End If
        For Each ln In Split(content, vbLf)
            p = Trim(Replace(ln, vbCr, ""))
            If Len(p) > 0 Then
                If Not dict.Exists(p) Then dict.Add p, 1
            End If
        Next
        fso.DeleteFile rpath, True
    Next

    If dict.Count > 0 Then
        emptyChecks = 0
        listPath = qDir & "\" & fso.GetTempName() & ".txt"
        Set f = fso.CreateTextFile(listPath, True, True)
        items = dict.Keys
        For Each p In items
            f.WriteLine p
        Next
        f.Close

        If mode = "STP" Then
            If stpBatPath <> "" Then sh.Run """" & stpBatPath & """ -list """ & listPath & """", 1, True
        ElseIf mode = "XT" Then
            If xtBatPath <> "" Then sh.Run """" & xtBatPath & """ -list """ & listPath & """", 1, True
        Else
            vFlag = " -v 10"
            If mode = "PRT12" Then vFlag = " -v 12"
            If mode = "PRT2306" Then vFlag = " -v 2306"
            ' -n self: right-click conversion names prt after the file itself,
            ' not after the parent folder (two files in one folder used to
            ' collide into the exact same folder-name prt!).
            If batPath <> "" Then sh.Run """" & batPath & """ -list """ & listPath & """ -n self" & vFlag, 1, True
        End If

        fso.DeleteFile listPath, True
        Err.Clear
    Else
        emptyChecks = emptyChecks + 1
        If emptyChecks >= 2 Then Exit Do
    End If
Loop
On Error GoTo 0

fso.DeleteFolder lockDir, True
