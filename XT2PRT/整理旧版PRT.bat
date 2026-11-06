@echo off
title 整理历史版本 PRT（归档到 _旧版本 文件夹）
rem ============================================================
rem  把 *_时分秒.prt 这类"历史时间戳"prt 归档到各自目录下的 _旧版本 文件夹
rem  适用场景：同一批 STEP 反复转换后，目录里堆了一堆 名称_143201.prt
rem
rem  用法：把模型文件夹（或多个文件夹）拖到本文件图标上
rem  效果：工作目录里每个模型只剩最新的那个 prt，旧的集中到 _旧版本\时间戳\
rem  说明：只是移动文件，不删除任何东西
rem ============================================================
chcp 936 >nul
setlocal
set "TOOLDIR=%~dp0"
set "MAINBAT=%TOOLDIR%XT转PRT_NX10.bat"
if not exist "%MAINBAT%" (
  echo [错误] 找不到 XT转PRT_NX10.bat（应与本文件在同一文件夹）
  pause
  exit /b 1
)

set "PASSARGS=%*"
if "%~1"=="" (
  set /p SRC=请输入要整理的模型目录:
  if defined SRC set "PASSARGS="%SRC%""
)
if not defined PASSARGS (
  echo [提示] 没有收到要整理的目录。
  echo 用法：把模型文件夹拖到本文件图标上松手即可。
  pause
  exit /b 1
)

rem 复用主 bat 的 NX 探测 / 许可 / 实时进度逻辑，只多加一个 -cleanup 旗标
call "%MAINBAT%" %PASSARGS% -cleanup
