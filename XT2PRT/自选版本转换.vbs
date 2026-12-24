Option Explicit
' =====================================================================
'  自选版本转换.vbs —— 右键菜单/双击入口：先选转换方向，再选细节
'    1 = 转 PRT（再选输出 NX 版本）  2 = 转 X_T（V27）  3 = 转 STP
'  每次运行用独立 UTF-16 列表，多任务同时跑不互相覆盖。
' =====================================================================

Dim fso, sh, toolDir, batPath, xtBatPath, stpBatPath, listPath, f, i, arg, n
Dim choice, vFlag, prompt, isToXt, isToStp

Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")

toolDir = fso.GetParentFolderName(WScript.ScriptFullName)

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
If batPath = "" Then
    MsgBox "Cannot find XT转PRT_NX10.bat in:" & vbCrLf & toolDir, vbCritical, "Convert"
    WScript.Quit 1
End If

prompt = "Convert to:" & vbCrLf & vbCrLf & _
         "  1 = PRT   (x_t / step / stp -> prt, choose NX version)" & vbCrLf & _
         "  2 = X_T   (prt / step -> x_t, Parasolid V27, all versions)" & vbCrLf & _
         "  3 = STP   (x_t -> stp)" & vbCrLf & vbCrLf & _
         "Enter 1 / 2 / 3 (default 1):"
choice = Trim(InputBox(prompt, "Convert", "1"))
If choice = "" Then WScript.Quit 0

isToXt = False
isToStp = False
If choice = "2" Then
    isToXt = True
    If xtBatPath = "" Then
        MsgBox "Cannot find PRT转X_T.bat in:" & vbCrLf & toolDir, vbCritical, "Convert"
        WScript.Quit 1
    End If
ElseIf choice = "3" Then
    isToStp = True
    If stpBatPath = "" Then
        MsgBox "Cannot find XT转STP.bat in:" & vbCrLf & toolDir, vbCritical, "Convert"
        WScript.Quit 1
    End If
ElseIf choice <> "1" Then
    MsgBox "Invalid choice: " & choice & vbCrLf & "Please enter 1 / 2 / 3.", vbExclamation, "Convert"
    WScript.Quit 1
End If

vFlag = ""
If Not isToXt And Not isToStp Then
    prompt = "Select output prt version:" & vbCrLf & vbCrLf & _
             "  1 = NX10     (all NX versions can open, recommended)" & vbCrLf & _
             "  2 = NX12     (NX12 / NX2306 only)" & vbCrLf & _
             "  3 = NX2306   (NX2306 only)" & vbCrLf & _
             "  4 = NX10 compatible (same as 1, no -v flag)" & vbCrLf & vbCrLf & _
             "Enter 1 / 2 / 3 / 4 (default 1):"
    choice = Trim(InputBox(prompt, "Output NX version", "1"))
    If choice = "" Then WScript.Quit 0
    Select Case choice
        Case "1": vFlag = " -v 10"
        Case "2": vFlag = " -v 12"
        Case "3": vFlag = " -v 2306"
        Case "4": vFlag = ""
        Case Else
            MsgBox "Invalid choice: " & choice & vbCrLf & "Please enter 1 / 2 / 3 / 4.", vbExclamation, "Convert"
            WScript.Quit 1
    End Select
End If

n = WScript.Arguments.Count
If n = 0 Then
    MsgBox "Now drag files onto the matching .bat, or right-click files and use the context menu.", vbInformation, "Convert"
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

If isToStp Then
    sh.Run """" & stpBatPath & """ -list """ & listPath & """", 1, True
ElseIf isToXt Then
    sh.Run """" & xtBatPath & """ -list """ & listPath & """", 1, True
Else
    sh.Run """" & batPath & """ -list """ & listPath & """ -n self" & vFlag, 1, True
End If
If fso.FileExists(listPath) Then fso.DeleteFile listPath, True
