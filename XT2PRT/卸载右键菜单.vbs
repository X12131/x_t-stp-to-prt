Option Explicit
' 卸载右键菜单：删除级联菜单 XT2PRT_Convert 及旧的单项 XT2PRT_Convert_Version
Dim sh, key, items, i
Set sh = CreateObject("WScript.Shell")

On Error Resume Next
key = "HKCU\Software\Classes\*\shell\XT2PRT_Convert"
items = Array("01_PRT_NX10", "02_PRT_NX12", "03_PRT_NX2306", "04_XT_V27", "05_STP_XT", "06_MENU")
For i = 0 To UBound(items)
    sh.RegDelete key & "\shell\" & items(i) & "\command\"
    sh.RegDelete key & "\shell\" & items(i) & "\"
Next
sh.RegDelete key & "\shell\"
sh.RegDelete key & "\"

' 旧的单项（弹窗版）也清掉
key = "HKCU\Software\Classes\*\shell\XT2PRT_Convert_Version"
sh.RegDelete key & "\command\"
sh.RegDelete key & "\"
On Error GoTo 0

MsgBox "Context menu removed.", vbInformation, "Uninstall"
