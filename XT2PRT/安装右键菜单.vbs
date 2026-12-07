Option Explicit
' =====================================================================
'  安装右键菜单.vbs —— 把"自选版本转换"加到文件右键菜单（当前用户，无需管理员）
'  ---------------------------------------------------------------------
'  注册位置：HKEY_CURRENT_USER\Software\Classes\*\shell\XT2PRT自选版本
'  作用范围：所有文件的右键菜单（菜单项只在点 x_t/step/stp 时才有意义）
'
'  运行：双击本文件即可。卸载用"卸载右键菜单.vbs"。
' =====================================================================

Dim fso, sh, toolDir, vbsPath, key, cmd
Dim menuName, menuText

Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")

toolDir = fso.GetParentFolderName(WScript.ScriptFullName)
vbsPath = toolDir & "\自选版本转换.vbs"

If Not fso.FileExists(vbsPath) Then
    MsgBox "Cannot find:" & vbCrLf & vbsPath, vbCritical, "Install"
    WScript.Quit 1
End If

' 菜单内部名（ASCII，避免注册表编码问题）
menuName = "XT2PRT_Convert_Version"
menuText = "Convert to PRT (choose NX version)"

key = "HKCU\Software\Classes\*\shell\" & menuName
cmd = "wscript.exe """ & vbsPath & """ ""%1"""

On Error Resume Next
sh.RegWrite key & "\", menuText, "REG_SZ"
sh.RegWrite key & "\command\", cmd, "REG_SZ"
If Err.Number <> 0 Then
    MsgBox "Failed to write registry:" & vbCrLf & Err.Description, vbCritical, "Install"
    WScript.Quit 1
End If
On Error GoTo 0

MsgBox "Context menu installed." & vbCrLf & vbCrLf & _
       "Right-click any x_t / step / stp file to convert." & vbCrLf & _
       "Menu text: " & menuText & vbCrLf & vbCrLf & _
       "Launcher: " & vbsPath, vbInformation, "Install"
