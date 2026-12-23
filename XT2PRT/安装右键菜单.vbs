Option Explicit
' =====================================================================
'  安装右键菜单.vbs —— 文件右键级联菜单（点一下直接转，不弹窗）
'  ---------------------------------------------------------------------
'  注册位置：HKCU\Software\Classes\*\shell\XT2PRT_Convert （级联菜单）
'    ├ 转 PRT（NX10 · 通用）      → quick_convert.vbs "%1" PRT10
'    ├ 转 PRT（NX12）             → quick_convert.vbs "%1" PRT12
'    ├ 转 PRT（NX2306）           → quick_convert.vbs "%1" PRT2306
'    ├ 转 X_T（V27 · 最兼容）     → quick_convert.vbs "%1" XT
'    └ 自定义版本（弹菜单）...     → 自选版本转换.vbs "%1"
'
'  运行：双击本文件即可（当前用户，无需管理员）。卸载用"卸载右键菜单.vbs"。
' =====================================================================

Dim fso, sh, toolDir, quickPath, menuPath, key
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")

toolDir = fso.GetParentFolderName(WScript.ScriptFullName)
quickPath = toolDir & "\quick_convert.vbs"
menuPath = toolDir & "\自选版本转换.vbs"

If Not fso.FileExists(quickPath) Then
    MsgBox "Cannot find:" & vbCrLf & quickPath, vbCritical, "Install"
    WScript.Quit 1
End If

key = "HKCU\Software\Classes\*\shell\XT2PRT_Convert"

On Error Resume Next
' 级联菜单要用 ExtendedSubCommandsKey（值=指向自身路径）；SubCommands 只认内置谓词
' 父项默认值必须为空（文档要求），先清掉旧版残留
sh.RegDelete key & "\SubCommands"
sh.RegDelete key & "\"
Err.Clear
sh.RegWrite key & "\MUIVerb", "XT2PRT 转换", "REG_SZ"
sh.RegWrite key & "\ExtendedSubCommandsKey", "*\shell\XT2PRT_Convert", "REG_SZ"
Err.Clear

AddItem "01_PRT_NX10", "转 PRT（NX10 · 通用）", quickPath, "PRT10"
AddItem "02_PRT_NX12", "转 PRT（NX12）", quickPath, "PRT12"
AddItem "03_PRT_NX2306", "转 PRT（NX2306）", quickPath, "PRT2306"
AddItem "04_XT_V27", "转 X_T（V27 · 最兼容）", quickPath, "XT"
AddItem "05_STP_XT", "转 STP（x_t → stp）", quickPath, "STP"
If fso.FileExists(menuPath) Then
    AddItem "06_MENU", "自定义版本（弹菜单）...", menuPath, ""
End If

If Err.Number <> 0 Then
    MsgBox "Failed to write registry:" & vbCrLf & Err.Description, vbCritical, "Install"
    WScript.Quit 1
End If
On Error GoTo 0

MsgBox "Context menu installed." & vbCrLf & vbCrLf & _
       "Right-click a 3D file -> XT2PRT 转换 -> pick an item." & vbCrLf & _
       "Direct items start immediately without any dialog.", vbInformation, "Install"

Sub AddItem(itemName, itemText, scriptPath, mode)
    Dim k, cmd
    k = key & "\shell\" & itemName
    cmd = "wscript.exe """ & scriptPath & """ ""%1"""
    If Len(mode) > 0 Then cmd = cmd & " " & mode
    sh.RegWrite k & "\", itemText, "REG_SZ"
    sh.RegWrite k & "\MUIVerb", itemText, "REG_SZ"
    sh.RegWrite k & "\command\", cmd, "REG_SZ"
End Sub
