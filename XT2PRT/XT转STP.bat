@echo off
rem ============================================================
rem  XT 转 STP（x_t -> stp）  输出 = 每个 x_t 旁边的同名 .stp
rem  每次运行独立日志、只回收本任务自己的 PID，可并发不互杀
rem ============================================================
if not defined SystemRoot set "SystemRoot=C:\Windows"
set "PATH=%SystemRoot%\System32;%SystemRoot%;%PATH%"
title XT 转 STP
chcp 936 >nul
setlocal
set "TOOLDIR=%~dp0"
set "SCRIPT=%TOOLDIR%xt_to_stp.py"

if not exist "%SCRIPT%" (
  echo [错误] 找不到 %SCRIPT%
  if not defined XT2PRT_NOPAUSE pause
  exit /b 1
)

rem ---------- 1. 找 NX10 ----------
set "NX10DIR="
for %%D in (D C E F) do if exist "%%D:\Program Files\Siemens\NX 10.0\UGII\run_journal.exe" set "NX10DIR=%%D:\Program Files\Siemens\NX 10.0"
if not defined NX10DIR (
  echo [错误] 找不到 NX10，无法导入 x_t。
  if not defined XT2PRT_NOPAUSE pause
  exit /b 1
)

rem ---------- 2. 许可 ----------
if not defined SPLM_LICENSE_SERVER if exist "C:\Program Files (x86)\CAP NX License Servers Lite\licence.dat" set "SPLM_LICENSE_SERVER=C:\Program Files (x86)\CAP NX License Servers Lite\licence.dat"
if not defined SPLM_LICENSE_SERVER if exist "D:\Program Files (x86)\CAP NX License Servers Lite\licence.dat" set "SPLM_LICENSE_SERVER=D:\Program Files (x86)\CAP NX License Servers Lite\licence.dat"

rem ---------- 3. 参数 ----------
if /i "%~1"=="-list" (
  set "PASSARGS=-list "%~2" %3 %4 %5 %6 %7 %8 %9"
  goto haveargs
)
if /i "%~1"=="-queue" (
  set "PASSARGS=-queue "%~2" %3 %4 %5 %6 %7 %8 %9"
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
set "PATH=%NX10DIR%\UGII;%SystemRoot%\System32;%SystemRoot%;%PATH%"
set "DISPLAY=LOCALPC:0.0"
cd /d "%NX10DIR%\UGII"

set "RUNID=%RANDOM%_%RANDOM%"
set "LOGDIR=%TOOLDIR%out\logs"
if not exist "%LOGDIR%" mkdir "%LOGDIR%" >nul 2>&1
set "LOGF=%LOGDIR%\xt_to_stp_%RUNID%.txt"
set "LOGC=%LOGDIR%\xt_to_stp_%RUNID%_console.txt"
set "XT2PRT_STP_LOG=%LOGF%"
set "XT2PRT_STP_LOGC=%LOGC%"
set "CHUNK=%TEMP%\xt2prt_chunk_%RUNID%.txt"
set "PIDF=%TEMP%\xt2prt_pid_%RUNID%.txt"
set "MYPID="
if exist "%PIDF%" del "%PIDF%" >nul 2>&1

echo 转换中...
set "RJ_EXE=%NX10DIR%\UGII\run_journal.exe"
set "RJ_ARGS="%SCRIPT%" -args %PASSARGS%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $p = Start-Process -FilePath $env:RJ_EXE -ArgumentList $env:RJ_ARGS -WindowStyle Hidden -PassThru; if ($p) { $p.Id | Out-File -FilePath $env:PIDF -Encoding ascii } } catch { }" >nul 2>&1
if exist "%PIDF%" set /p MYPID=<"%PIDF%"
if not defined MYPID start "" /b run_journal.exe "%SCRIPT%" -args %PASSARGS%

set /a SHOWN=0
:waitloop
ping -n 3 127.0.0.1 >nul
set /a TOTAL=0
if exist "%LOGC%" for /f %%C in ('type "%LOGC%" ^| find /c /v ""') do set /a TOTAL=%%C
if %TOTAL% GTR %SHOWN% (
  more +%SHOWN% "%LOGC%" > "%CHUNK%"
  type "%CHUNK%"
  set /a SHOWN=%TOTAL%
)
if not exist "%LOGC%" goto nodone
findstr /C:"DONE" "%LOGC%" >nul 2>&1
if not errorlevel 1 goto finish
:nodone
if defined MYPID (
  tasklist /FI "PID eq %MYPID%" 2>nul | find /I "%MYPID%" >nul 2>&1
  if errorlevel 1 goto finish
) else (
  tasklist /FI "IMAGENAME eq run_journal.exe" 2>nul | find /I "run_journal.exe" >nul 2>&1
  if errorlevel 1 goto finish
)
goto waitloop

:finish
ping -n 3 127.0.0.1 >nul
set /a TOTAL=0
if exist "%LOGC%" for /f %%C in ('type "%LOGC%" ^| find /c /v ""') do set /a TOTAL=%%C
if %TOTAL% GTR %SHOWN% more +%SHOWN% "%LOGC%" > "%CHUNK%"
if %TOTAL% GTR %SHOWN% type "%CHUNK%"
if defined MYPID taskkill /F /PID %MYPID% /T >nul 2>&1
if exist "%LOGF%" copy /y "%LOGF%" "%TOOLDIR%out\xt_to_stp_log.txt" >nul 2>&1
if exist "%CHUNK%" del "%CHUNK%" >nul 2>&1
if exist "%PIDF%" del "%PIDF%" >nul 2>&1

:summary
echo.
echo ====== 转换结束，详细日志: out\logs\ ======
if not defined XT2PRT_NOPAUSE pause
exit /b 0
