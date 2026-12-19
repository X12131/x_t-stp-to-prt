Option Explicit
' Ð¶ÔØÓÒ¼ü²Ëµ¥£ºÉ¾³ý HKCU\Software\Classes\*\shell\XT2PRT_Convert_Version
Dim sh, key
Set sh = CreateObject("WScript.Shell")
key = "HKCU\Software\Classes\*\shell\XT2PRT_Convert_Version"

On Error Resume Next
sh.RegDelete key & "\command\"
sh.RegDelete key & "\"
On Error GoTo 0

MsgBox "Context menu entry removed (if it existed).", vbInformation, "Uninstall"
