@echo off
rem ============================================================
rem  PRT / STEP 转 X_T（Parasolid V27，最兼容）
rem  输出 = 每个源文件旁边的同名 .x_t；每次运行独立日志与中转文件
rem ============================================================
if not defined SystemRoot set "SystemRoot=C:\Windows"
set "PATH=%SystemRoot%\System32;%SystemRoot%;%PATH%"
title PRT/STEP 转 X_T（V27）
chcp 936 >nul
setlocal
set "TOOLDIR=%~dp0"
set "SCRIPT=%TOOLDIR%prt_step_to_xt.py"
set "NX10DIR="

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

if not defined SPLM_LICENSE_SERVER if exist "C:\Program Files (x86)\CAP NX License Servers Lite\licence.dat" set "SPLM_LICENSE_SERVER=C:\Program Files (x86)\CAP NX License Servers Lite\licence.dat"
if not defined SPLM_LICENSE_SERVER if exist "D:\Program Files (x86)\CAP NX License Servers Lite\licence.dat" set "SPLM_LICENSE_SERVER=D:\Program Files (x86)\CAP NX License Servers Lite\licence.dat"

set "RUNID=%RANDOM%_%RANDOM%"
set "LOGDIR=%TOOLDIR%out\logs"
if not exist "%LOGDIR%" mkdir "%LOGDIR%" >nul 2>&1
set "XT2PRT_XT_LOG=%LOGDIR%\prt_step_to_xt_%RUNID%.txt"

set "LISTFILE="
if /i "%~1"=="-list" (
  set "LISTFILE=%~2"
  goto haveargs
)
if /i "%~1"=="-queue" (
  set "QDIR=%~2"
  goto queueargs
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

:queueargs
if not exist "%QDIR%" mkdir "%QDIR%" >nul 2>&1
set "UGII_BASE_DIR=%NX10DIR%"
set "UGII_ROOT_DIR=%NX10DIR%\UGII"
set "PATH=%NX10DIR%\UGII;%SystemRoot%\System32;%SystemRoot%"
cd /d "%NX10DIR%\UGII"
echo 队列转换中（所有文件在同一个窗口转，空闲自动关窗）...
"%RJ10%" "%SCRIPT%" -args -queue "%QDIR%" >nul 2>&1
goto summary

:haveargs
if not exist "%LISTFILE%" (
  echo [错误] 列表文件不存在: %LISTFILE%
  if not defined XT2PRT_NOPAUSE pause
  exit /b 1
)
set "UGII_BASE_DIR=%NX10DIR%"
set "UGII_ROOT_DIR=%NX10DIR%\UGII"
set "PATH=%NX10DIR%\UGII;%SystemRoot%\System32;%SystemRoot%"
cd /d "%NX10DIR%\UGII"
echo 转换中（列表模式）...
"%RJ10%" "%SCRIPT%" -args -list "%LISTFILE%" >nul 2>&1
if exist "%XT2PRT_XT_LOG%" (
  type "%XT2PRT_XT_LOG%" | findstr /V /C:"time:" | findstr /V "stage1"
)
goto summary

:one
set "IN=%~1"
if not exist "%IN%" (
  echo [跳过] 不存在: %IN%
  goto :eof
)
if exist "%IN%\" (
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
if exist "%OUT%.ok" del "%OUT%.ok" >nul 2>&1
"%RJ10%" "%SCRIPT%" -args "%SRC%" "%OUT%" >nul 2>&1
if exist "%OUT%.ok" (
  echo   OK -^> %~n1.x_t
  del "%OUT%.ok" >nul 2>&1
) else (
  echo   [失败] 详见 out\logs\prt_step_to_xt_%RUNID%.txt
)

:summary
if exist "%XT2PRT_XT_LOG%" copy /y "%XT2PRT_XT_LOG%" "%TOOLDIR%out\prt_step_to_xt.txt" >nul 2>&1
echo.
echo ====== 转换结束 ======
if not defined XT2PRT_NOPAUSE pause
exit /b 0
