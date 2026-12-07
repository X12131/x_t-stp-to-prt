Option Explicit
' =====================================================================
'  自选版本转换.vbs —— 弹菜单选输出 prt 的 NX 版本，再调用转换
'  ---------------------------------------------------------------------
'  为什么用 VBS 而不是直接 bat：
'    1) cmd.exe 的 ANSI 命令行会打烂中文/泰文路径 —— VBS 是 Unicode，
'       接收原始路径后写 UTF-16 列表文件，绕开 ANSI 限制。
'    2) 弹选择菜单用 VBS 一行 InputBox 搞定，bat 做菜单很啰嗦。
'
'  版本含义（prt 只向下兼容）：
'    1 = NX10   → 所有版本都能开（最通用，默认推荐）
'    2 = NX12   → NX12/2306 能开，NX10 打不开
'    3 = NX2306 → 只有 NX2306 能开
'    4 = 兼容   → 不传 -v，走 bat 默认（NX10 输出，所有版本能开）
'
'  用法：
'    - 双击本文件 → 弹菜单 → 选版本 → 提示拖入/输入路径
'    - 右键菜单/命令行带参数 → 弹菜单 → 选版本 → 直接转换这些文件
' =====================================================================

Dim fso, sh, toolDir, batPath, listPath, f, i, arg, n
Dim choice, vFlag, prompt, msg

Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")

toolDir = fso.GetParentFolderName(WScript.ScriptFullName)

' --- 找主 bat（按 ASCII 子串匹配，不硬编码中文名）--------------------
batPath = ""
For Each f In fso.GetFolder(toolDir).Files
    If LCase(fso.GetExtensionName(f.Name)) = "bat" Then
        If InStr(1, f.Name, "PRT", vbTextCompare) > 0 And _
           InStr(1, f.Name, "STP", vbTextCompare) = 0 And _
           InStr(1, f.Name, "NX10", vbTextCompare) > 0 Then
            batPath = f.Path
        End If
    End If
Next
If batPath = "" Then
    MsgBox "Cannot find XT2PRT_NX10.bat in:" & vbCrLf & toolDir, vbCritical, "Convert"
    WScript.Quit 1
End If

' --- 弹版本菜单 -------------------------------------------------------
prompt = "Select output prt version:" & vbCrLf & vbCrLf & _
         "  1 = NX10     (all NX versions can open, recommended)" & vbCrLf & _
         "  2 = NX12     (NX12 / NX2306 only)" & vbCrLf & _
         "  3 = NX2306   (NX2306 only)" & vbCrLf & _
         "  4 = NX10 compatible (same as 1, no -v flag)" & vbCrLf & vbCrLf & _
         "Enter 1 / 2 / 3 / 4 (default 1):"

choice = Trim(InputBox(prompt, "XT/STEP to PRT - version", "1"))
If choice = "" Then WScript.Quit 0   ' 取消

Select Case choice
    Case "1": vFlag = " -v 10"
    Case "2": vFlag = " -v 12"
    Case "3": vFlag = " -v 2306"
    Case "4": vFlag = ""
    Case Else
        MsgBox "Invalid choice: " & choice & vbCrLf & "Please enter 1 / 2 / 3 / 4.", vbExclamation, "Convert"
        WScript.Quit 1
End Select

' --- 参数：无参数时提示先准备文件 -------------------------------------
n = WScript.Arguments.Count
If n = 0 Then
    MsgBox "Version selected." & vbCrLf & vbCrLf & _
           "Now drag x_t / step / stp files onto:" & vbCrLf & _
           "  XT转PRT_NX10.bat" & vbCrLf & vbCrLf & _
           "Or right-click a file and use the context menu." & vbCrLf & vbCrLf & _
           "(If you want to pick files here, use the menu entry with arguments.)", _
           vbInformation, "Convert"
    WScript.Quit 0
End If

' --- 写 UTF-16 列表文件 -----------------------------------------------
listPath = sh.Environ("TEMP") & "\xt2prt_ver_list.txt"
Set f = fso.CreateTextFile(listPath, True, True)
For i = 0 To n - 1
    arg = WScript.Arguments(i)
    If Len(arg) > 0 Then f.WriteLine arg
Next
f.Close

' --- 调 bat：-list <列表> -v <版本> ------------------------------------
sh.Run """" & batPath & """ -list """ & listPath & """" & vFlag, 1, True
