@echo off
rem ============================================================
rem  XT 转 STP（x_t -> stp）
rem  把 .x_t 文件（可一次拖多个）或含 x_t 的文件夹拖到本文件图标上
rem  ★ 输出 = 每个 x_t 旁边的同名 .stp（同名直接覆盖）
rem  ★ 两段链路：NX10 导入 x_t(+散面缝合) -> 临时 prt -> NX STEP214 转换器 -> stp
rem  依赖：本机装了 NX10（导入 x_t）和 NX（STEP214UG\step214ug.exe）
rem ============================================================
if not defined SystemRoot set "SystemRoot=C:\Windows"
set "PATH=%SystemRoot%\System32;%SystemRoot%;%PATH%"
title XT 转 STP
chcp 936 >nul
setlocal
set "TOOLDIR=%~dp0"
set "SCRIPT=%TOOLDIR%xt_to_stp.py"
set "LOGC=%TOOLDIR%out\xt_to_stp_console.txt"

if not exist "%SCRIPT%" (
  echo [错误] 找不到 %SCRIPT%
  if not defined XT2PRT_NOPAUSE pause
  exit /b 1
)

rem ---------- 1. 找 NX10（run_journal，用来导入 x_t）----------
set "NX10DIR="
for %%D in (D C E F) do if exist "%%D:\Program Files\Siemens\NX 10.0\UGII\run_journal.exe" set "NX10DIR=%%D:\Program Files\Siemens\NX 10.0"
if not defined NX10DIR (
  echo [错误] 找不到 NX10，无法导入 x_t。
  if not defined XT2PRT_NOPAUSE pause
  exit /b 1
)
set "RJ10=%NX10DIR%\UGII\run_journal.exe"

rem ---------- 2. 许可（没配置时才兜底）----------
if not defined SPLM_LICENSE_SERVER if exist "C:\Program Files (x86)\CAP NX License Servers Lite\licence.dat" set "SPLM_LICENSE_SERVER=C:\Program Files (x86)\CAP NX License Servers Lite\licence.dat"
if not defined SPLM_LICENSE_SERVER if exist "D:\Program Files (x86)\CAP NX License Servers Lite\licence.dat" set "SPLM_LICENSE_SERVER=D:\Program Files (x86)\CAP NX License Servers Lite\licence.dat"

rem ---------- 3. 清理残留的 run_journal（占着单座许可会让新转换干等）----------
tasklist /FI "IMAGENAME eq run_journal.exe" 2>nul | find /I "run_journal.exe" >nul 2>&1
if not errorlevel 1 (
  echo [提示] 发现上次残留的 run_journal 进程，正在清理（它可能占着单座许可）...
  taskkill /F /IM run_journal.exe >nul 2>&1
  ping -n 3 127.0.0.1 >nul
)

rem ---------- 4. 参数 ----------
if /i "%~1"=="-list" (
  rem 列表模式（VBS 写的 UTF-16 列表，交给 Python 自己读）
  set "PASSARGS=-list "%~2" %3 %4 %5 %6 %7 %8 %9"
  goto haveargs
)
if "%~1"=="" (
  set /p SRC=请输入或拖入 x_t 文件（可多个）或文件夹:
  if not defined SRC goto summary
  set "PASSARGS="%SRC%""
  goto haveargs
)
set "PASSARGS=%*"

:haveargs
set "UGII_BASE_DIR=%NX10DIR%"
set "UGII_ROOT_DIR=%NX10DIR%\UGII"
set "PATH=%NX10DIR%\UGII;%PATH%"
set "DISPLAY=LOCALPC:0.0"
cd /d "%NX10DIR%\UGII"
if exist "%LOGC%" del "%LOGC%" >nul 2>&1
echo 转换中...
start "" /b run_journal.exe "%SCRIPT%" -args %PASSARGS%
set /a SHOWN=0
:waitloop
ping -n 3 127.0.0.1 >nul
set /a TOTAL=0
if exist "%LOGC%" for /f %%C in ('type "%LOGC%" ^| find /c /v ""') do set /a TOTAL=%%C
if %TOTAL% GTR %SHOWN% (
  more +%SHOWN% "%LOGC%" > "%TEMP%\xt2prt_chunk.txt"
  type "%TEMP%\xt2prt_chunk.txt"
  set /a SHOWN=%TOTAL%
)
if not exist "%LOGC%" goto nodone
findstr /C:"DONE" "%LOGC%" >nul 2>&1
if not errorlevel 1 goto finish
:nodone
tasklist /FI "IMAGENAME eq run_journal.exe" 2>nul | find /I "run_journal.exe" >nul 2>&1
if errorlevel 1 goto finish
goto waitloop

:finish
ping -n 3 127.0.0.1 >nul
set /a TOTAL=0
if exist "%LOGC%" for /f %%C in ('type "%LOGC%" ^| find /c /v ""') do set /a TOTAL=%%C
if %TOTAL% GTR %SHOWN% more +%SHOWN% "%LOGC%" > "%TEMP%\xt2prt_chunk.txt"
if %TOTAL% GTR %SHOWN% type "%TEMP%\xt2prt_chunk.txt"
rem ★ 收尾：run_journal 跑完常常不自己退出，强制回收
taskkill /F /IM run_journal.exe >nul 2>&1

:summary
echo.
echo ====== 转换结束，详细日志: out\xt_to_stp_log.txt ======
if not defined XT2PRT_NOPAUSE pause
exit /b 0
