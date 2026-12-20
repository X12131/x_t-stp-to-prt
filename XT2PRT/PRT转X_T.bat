@echo off
rem ============================================================
rem  PRT / STEP 转 X_T（Parasolid V27，最兼容）
rem  把 .prt / .step / .stp 文件或文件夹拖到本文件图标上
rem  ★ 输出 = 每个源文件旁边的同名 .x_t
rem  ★ V27 = 所有 NX 版本都能读（实测 NX10 导出 version 27001）
rem  ★ 两段链路：NX2306 打开源（向下兼容）-> NX10 导出 V27
rem  依赖：本机装了 NX10（主控）和 NX2306（打开高版本 prt）
rem ============================================================
if not defined SystemRoot set "SystemRoot=C:\Windows"
set "PATH=%SystemRoot%\System32;%SystemRoot%;%PATH%"
title PRT/STEP 转 X_T（V27）
chcp 936 >nul
setlocal
set "TOOLDIR=%~dp0"
set "SCRIPT=%TOOLDIR%prt_step_to_xt.py"
set "NX10DIR="
set "NX2306DIR="

rem ---------- 1. 找 NX10（主控）----------
for %%D in (D C E F) do if exist "%%D:\Program Files\Siemens\NX 10.0\UGII\run_journal.exe" set "NX10DIR=%%D:\Program Files\Siemens\NX 10.0"
if not defined NX10DIR (
  echo [错误] 找不到 NX10，无法导出 V27 x_t。
if not defined XT2PRT_NOPAUSE pause
  exit /b 1
)
set "RJ10=%NX10DIR%\UGII\run_journal.exe"
if not exist "%SCRIPT%" (
  echo [错误] 找不到 %SCRIPT%
if not defined XT2PRT_NOPAUSE pause
  exit /b 1
)

rem ---------- 2. 许可 ----------
if not defined SPLM_LICENSE_SERVER if exist "C:\Program Files (x86)\CAP NX License Servers Lite\licence.dat" set "SPLM_LICENSE_SERVER=C:\Program Files (x86)\CAP NX License Servers Lite\licence.dat"
if not defined SPLM_LICENSE_SERVER if exist "D:\Program Files (x86)\CAP NX License Servers Lite\licence.dat" set "SPLM_LICENSE_SERVER=D:\Program Files (x86)\CAP NX License Servers Lite\licence.dat"

rem ---------- 3. 参数：支持 -list <utf16列表> ----------
set "LISTFILE="
if /i "%~1"=="-list" (
  set "LISTFILE=%~2"
  goto haveargs
)
if "%~1"=="" (
  set /p SRC=请输入或拖入 prt/step 文件（可多个）或文件夹:
  call :one "%SRC%"
  goto summary
)
:argloop
if "%~1"=="" goto summary
call :one "%~1"
shift
goto argloop

:haveargs
if not exist "%LISTFILE%" (
  echo [错误] 列表文件不存在: %LISTFILE%
if not defined XT2PRT_NOPAUSE pause
  exit /b 1
)
rem ★ 列表交给 Python 自己读（UTF-16，cmd 的 for /f 读不了）
set "UGII_BASE_DIR=%NX10DIR%"
set "UGII_ROOT_DIR=%NX10DIR%\UGII"
set "PATH=%NX10DIR%\UGII;%SystemRoot%\System32;%SystemRoot%"
cd /d "%NX10DIR%\UGII"
"%RJ10%" "%SCRIPT%" -args -list "%LISTFILE%" >nul 2>&1
goto summary

rem ---------- 4. 转单个 ----------
:one
set "IN=%~1"
if not exist "%IN%" (
  echo [跳过] 不存在: %IN%
  goto :eof
)
if exist "%IN%\" (
  rem 文件夹：递归处理里面全部 prt/step/stp
  for /r "%IN%" %%F in (*.prt *.step *.stp) do call :convert "%%F"
  goto :eof
)
call :convert "%IN%"
goto :eof

:convert
set "SRC=%~1"
set "EXT=%~x1"
if /i not "%EXT%"==".prt" if /i not "%EXT%"==".step" if /i not "%EXT%"==".stp" (
  echo [跳过] 非 prt/step: %SRC%
  goto :eof
)
set "OUT=%~dpn1.x_t"
echo.
echo 转换: %~nx1
set "UGII_BASE_DIR=%NX10DIR%"
set "UGII_ROOT_DIR=%NX10DIR%\UGII"
set "PATH=%NX10DIR%\UGII;%SystemRoot%\System32;%SystemRoot%"
cd /d "%NX10DIR%\UGII"
"%RJ10%" "%SCRIPT%" -args "%SRC%" "%OUT%" >nul 2>&1
if exist "%OUT%.ok" (
  echo   OK -^> %~n1.x_t
  del "%OUT%.ok" >nul 2>&1
) else (
  echo   [失败] 详见 XT2PRT\out\prt_step_to_xt.txt
)

:summary
echo.
echo ====== 转换结束 ======
if not defined XT2PRT_NOPAUSE pause
exit /b 0
