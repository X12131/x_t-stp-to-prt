Option Explicit
' =====================================================================
'  自选版本转换.vbs —— 右键菜单/双击入口：先选转换方向，再选细节
'  ---------------------------------------------------------------------
'  为什么用 VBS 而不是直接 bat：
'    1) cmd.exe 的 ANSI 命令行会打烂中文/泰文路径 —— VBS 是 Unicode，
'       接收原始路径后写 UTF-16 列表文件，绕开 ANSI 限制。
'    2) 菜单用 VBS 的 InputBox 搞定，bat 做菜单很啰嗦。
'
'  第一层：1 = 转 PRT（再选输出 NX 版本）
'          2 = 转 X_T（固定 Parasolid V27，最兼容）
'          3 = 转 STP（x_t -> stp）
'  第二层（仅转 PRT）：1=NX10 / 2=NX12 / 3=NX2306 / 4=兼容
'
'  用法：
'    - 双击本文件 → 弹菜单 → 提示拖入文件
'    - 右键菜单/命令行带参数 → 弹菜单 → 直接转换这些文件
' =====================================================================

Dim fso, sh, toolDir, batPath, xtBatPath, stpBatPath, listPath, f, i, arg, n
Dim choice, vFlag, prompt, msg, isToXt, isToStp

Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")

toolDir = fso.GetParentFolderName(WScript.ScriptFullName)

' --- 找 bat（ASCII 子串匹配，不硬编码中文名）--------------------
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

' --- 第一层：选转换方向 -----------------------------------------------
prompt = "Convert to:" & vbCrLf & vbCrLf & _
         "  1 = PRT   (x_t / step / stp -> prt, choose NX version)" & vbCrLf & _
         "  2 = X_T   (prt / step -> x_t, Parasolid V27, all versions)" & vbCrLf & _
         "  3 = STP   (x_t -> stp)" & vbCrLf & vbCrLf & _
         "Enter 1 / 2 / 3 (default 1):"

choice = Trim(InputBox(prompt, "Convert", "1"))
If choice = "" Then WScript.Quit 0   ' 取消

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
ElseIf choice = "1" Or choice = "" Then
    isToXt = False
Else
    MsgBox "Invalid choice: " & choice & vbCrLf & "Please enter 1 / 2 / 3.", vbExclamation, "Convert"
    WScript.Quit 1
End If

' --- 第二层：转 PRT 时选输出版本 -------------------------------------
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

' --- 参数：无参数时提示 -----------------------------------------------
n = WScript.Arguments.Count
If n = 0 Then
    If isToStp Then
        MsgBox "Mode: X_T -> STP" & vbCrLf & vbCrLf & _
               "Now drag x_t files onto:" & vbCrLf & _
               "  XT转STP.bat" & vbCrLf & vbCrLf & _
               "Or right-click a file and use the context menu.", _
               vbInformation, "Convert"
    ElseIf isToXt Then
        MsgBox "Mode: PRT/STEP -> X_T (V27)" & vbCrLf & vbCrLf & _
               "Now drag prt / step / stp files onto:" & vbCrLf & _
               "  PRT转X_T.bat" & vbCrLf & vbCrLf & _
               "Or right-click a file and use the context menu.", _
               vbInformation, "Convert"
    Else
        MsgBox "Mode: XT/STEP -> PRT" & vbCrLf & vbCrLf & _
               "Now drag x_t / step / stp files onto:" & vbCrLf & _
               "  XT转PRT_NX10.bat" & vbCrLf & vbCrLf & _
               "Or right-click a file and use the context menu.", _
               vbInformation, "Convert"
    End If
    WScript.Quit 0
End If

' --- 写 UTF-16 列表文件 -----------------------------------------------
listPath = sh.ExpandEnvironmentStrings("%TEMP%") & "\xt2prt_ver_list.txt"
Set f = fso.CreateTextFile(listPath, True, True)
For i = 0 To n - 1
    arg = WScript.Arguments(i)
    If Len(arg) > 0 Then f.WriteLine arg
Next
f.Close

' --- 调对应 bat -------------------------------------------------------
If isToStp Then
    sh.Run """" & stpBatPath & """ -list """ & listPath & """", 1, True
ElseIf isToXt Then
    sh.Run """" & xtBatPath & """ -list """ & listPath & """", 1, True
Else
    sh.Run """" & batPath & """ -list """ & listPath & """" & vFlag, 1, True
End If
