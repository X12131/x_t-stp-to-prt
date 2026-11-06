@echo off
title 清理 STEP 组件 PRT（NX 拆出来的 1.prt/2.prt/Assem1.prt）
rem ============================================================
rem  清理 NX 打开「多 PRODUCT 的 STEP」时自动拆出来的组件 prt
rem
rem  成因：TopSolid / 部分 CATIA 导出的 STEP 里一个 PRODUCT 就是一个零件，
rem        NX 打开时会把每个 PRODUCT 写成独立 prt 放在 STEP 旁边，
rem        文件名是纯数字（1.prt / 2.prt / ... / 132.prt）加 Assem1.prt。
rem        一个文件能刷出上百个，把工作目录塞满。
rem
rem  用法：把模具文件夹（或图档文件夹）拖到本 bat 上，可一次拖多个
rem  效果：这些组件 prt 全部移到 <目录>\_旧版本\STEP组件_<时间戳>\
rem        真实模号 prt（MOLD-A01CF.prt / A130D.prt / 含中文名）一律不动
rem  说明：只移动文件，不删除任何东西；确认没用后可整目录删掉 _旧版本
rem ============================================================
chcp 936 >nul
setlocal
set "TOOLDIR=%~dp0"
set "MAINBAT=%TOOLDIR%XT转PRT_NX10.bat"
if not exist "%MAINBAT%" (
  echo [错误] 找不到 XT转PRT_NX10.bat，应与本文件在同一文件夹。
  pause
  exit /b 1
)

set "PASSARGS=%*"
if "%~1"=="" (
  set /p SRC=请输入要清理的模具文件夹（可直接拖进来）:
  if defined SRC set "PASSARGS="%SRC%""
)
if not defined PASSARGS (
  echo [提示] 没有收到要清理的目录。
  echo 用法：把模具文件夹拖到本文件图标上，松手即可。
  pause
  exit /b 1
)

rem 复用主 bat 的 NX 探测 / 日志 / 实时进度逻辑，只把动作换成 -cleanstep
call "%MAINBAT%" %PASSARGS% -cleanstep
