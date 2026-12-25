@echo off
rem ★ PATH 表 System32：chcp/findstr/more/tasklist 在 System32
if not defined SystemRoot set "SystemRoot=C:\Windows"
set "PATH=%SystemRoot%\System32;%SystemRoot%;%PATH%"
title XT/STP 转 PRT（STEP优先NX2306·便携·实时进度）
rem ============================================================
rem  XT/STP 转 PRT（STEP优先NX2306→V27→NX10，无则降级NX10+Sew）
rem  把 x_t / step / stp 文件（可一次拖多个）或整个文件夹拖到本 bat 上。
rem  · 每次运行独立日志、只回收本任务自己的进程树（PID），可并发不互杀
rem  · 右键单文件/多文件默认按文件本名输出（-n self）
rem ============================================================
chcp 936 >nul
setlocal
set "TOOLDIR=%~dp0"
set "SCRIPT=%TOOLDIR%x_t_to_prt.py"
if not exist "%SCRIPT%" (
  echo [错误] 找不到 %SCRIPT%
  echo 请保持 x_t_to_prt.py 和本 bat 在同一个文件夹里。
  if not defined XT2PRT_NOPAUSE pause
  exit /b 1
)

set "PASSARGS=%*"
set "SRC="
if /i "%~1"=="-list" (
  set "PASSARGS=-list "%~2" %3 %4 %5 %6 %7 %8 %9"
  goto haveargs
)
if /i "%~1"=="-queue" (
  set "PASSARGS=-queue "%~2" %3 %4 %5 %6 %7 %8 %9"
  goto haveargs
)
if "%~1"=="" set /p SRC=请输入要转换的 x_t/step 文件（可多个）或模型目录:
if not defined SRC set "SRC=%~1"
if defined SRC set SRC=%SRC:"=%
if defined SRC if not defined PASSARGS set "PASSARGS="%SRC%""
if not defined PASSARGS (
  echo [提示] 没有收到要转换的文件。
  echo 用法：把 x_t / step / stp 文件（可多选）或整个文件夹，拖到本 bat 图标上松手。
  if not defined XT2PRT_NOPAUSE pause
  exit /b 1
)
:haveargs
rem ---------- 自选输出版本 -v 10|12|2306（默认 10 保持兼容）----------
set "TARGET_NXDIR="
set "TARGET_RJDIR="
set "TARGET_TAG="
echo %PASSARGS%| findstr /I /C:"-v 12" >nul 2>&1
if not errorlevel 1 (
  set "TARGET_TAG=12"
  if exist "C:\Program Files\Siemens\NX 12.0\NXBIN\run_journal.exe" set "TARGET_NXDIR=C:\Program Files\Siemens\NX 12.0"
  if exist "D:\Program Files\Siemens\NX 12.0\NXBIN\run_journal.exe" set "TARGET_NXDIR=D:\Program Files\Siemens\NX 12.0"
)
echo %PASSARGS%| findstr /I /C:"-v 2306" >nul 2>&1
if not errorlevel 1 (
  set "TARGET_TAG=2306"
  if exist "D:\Program Files\Siemens\NX2306\NXBIN\run_journal.exe" set "TARGET_NXDIR=D:\Program Files\Siemens\NX2306"
)
if defined TARGET_TAG if not defined TARGET_NXDIR (
  echo [错误] 找不到 NX%TARGET_TAG%，无法按所选版本输出
  if not defined XT2PRT_NOPAUSE pause
  exit /b 1
)

rem ---------- 0. 清理模式短路 ----------
echo %PASSARGS%| findstr /I /C:"-cleanstep" /C:"-cleanup" /C:"-stepclean" /C:"-clean" >nul
if errorlevel 1 goto not_cleanmode
echo 清理模式：只搬移文件，不启动 NX
where python.exe >nul 2>&1
if not errorlevel 1 goto clean_with_python
where py.exe >nul 2>&1
if not errorlevel 1 goto clean_with_py
echo [错误] 未找到 python.exe / py.exe，无法执行清理。
if not defined XT2PRT_NOPAUSE pause
exit /b 1
:clean_with_python
python.exe "%SCRIPT%" %PASSARGS%
goto clean_done
:clean_with_py
py.exe "%SCRIPT%" %PASSARGS%
:clean_done
echo.
if not defined XT2PRT_NOPAUSE pause
exit /b 0
:not_cleanmode

rem ---------- 1. 找 NX10 安装目录 ----------
set "NXDIR="
if exist "%TOOLDIR%NX10路径.txt" set /p NXDIR=<"%TOOLDIR%NX10路径.txt"
if defined NXDIR set NXDIR=%NXDIR:"=%
if not defined NXDIR for %%D in (C D E F G H) do (
  if exist "%%D:\Program Files\Siemens\NX 10.0\UGII\run_journal.exe" set "NXDIR=%%D:\Program Files\Siemens\NX 10.0"
  if exist "%%D:\Program Files\Siemens\NX10.0\UGII\run_journal.exe" set "NXDIR=%%D:\Program Files\Siemens\NX10.0"
  if exist "%%D:\Program Files\UGS\NX 10.0\UGII\run_journal.exe" set "NXDIR=%%D:\Program Files\UGS\NX 10.0"
)
if not defined NXDIR if defined UGII_BASE_DIR if exist "%UGII_BASE_DIR%\UGII\run_journal.exe" set "NXDIR=%UGII_BASE_DIR%"
if not defined NXDIR if defined UGII_BASE_DIR if exist "%UGII_BASE_DIR%\NXBIN\run_journal.exe" set "NXDIR=%UGII_BASE_DIR%"
if not defined NXDIR (
  echo [错误] 本机没有找到 NX10。请在 bat 旁放 NX10路径.txt 指定安装根目录。
  if not defined XT2PRT_NOPAUSE pause
  exit /b 1
)

rem ---------- 2. 定位 run_journal ----------
set "RJDIR="
if exist "%NXDIR%\UGII\run_journal.exe" set "RJDIR=%NXDIR%\UGII"
if not defined RJDIR if exist "%NXDIR%\NXBIN\run_journal.exe" set "RJDIR=%NXDIR%\NXBIN"
if not defined RJDIR (
  echo [错误] 在 %NXDIR% 里没有找到 run_journal.exe
  if not defined XT2PRT_NOPAUSE pause
  exit /b 1
)
echo %RJDIR%| findstr /I /C:"NX 10.0" >nul || echo [警告] 本机没装 NX10，改用 %NXDIR% 转换，旧版本可能打不开结果。
echo.
echo [通道] STEP/STP 优先 NX2306 转出完整实体（找不到则自动降级 NX10+Sew）
set "NX2306RJ="
if exist "D:\Program Files\Siemens\NX2306\NXBIN\run_journal.exe" set "NX2306RJ=D:\Program Files\Siemens\NX2306\NXBIN\run_journal.exe"
if not defined NX2306RJ if exist "C:\Program Files\Siemens\NX2306\NXBIN\run_journal.exe" set "NX2306RJ=C:\Program Files\Siemens\NX2306\NXBIN\run_journal.exe"
if defined NX2306RJ (echo         检测到 NX2306: %NX2306RJ%) else (echo         未检测到 NX2306, 将走 NX10 降级通道)

rem ---------- 3. 许可证（没配置才兜底）----------
if not defined SPLM_LICENSE_SERVER if exist "C:\Program Files (x86)\CAP NX License Servers Lite\licence.dat" set "SPLM_LICENSE_SERVER=C:\Program Files (x86)\CAP NX License Servers Lite\licence.dat"
if not defined SPLM_LICENSE_SERVER if exist "D:\Program Files (x86)\CAP NX License Servers Lite\licence.dat" set "SPLM_LICENSE_SERVER=D:\Program Files (x86)\CAP NX License Servers Lite\licence.dat"

rem ---------- 3.5 不再全局 taskkill run_journal ----------
rem   以前这里 taskkill /F /IM run_journal.exe 会把同机正在跑的其他转换一起杀掉
rem   （同时转两个文件时互相残杀的主因之一）。现在只按本任务自己的 PID 管理。

rem ---------- 4. 运行（按 PID 精确管理 + 独立日志 + 实时进度）----------
if defined TARGET_NXDIR set "NXDIR=%TARGET_NXDIR%"
if defined TARGET_NXDIR if exist "%TARGET_NXDIR%\UGII\run_journal.exe" set "RJDIR=%TARGET_NXDIR%\UGII"
if defined TARGET_NXDIR if exist "%TARGET_NXDIR%\NXBIN\run_journal.exe" set "RJDIR=%TARGET_NXDIR%\NXBIN"
if defined TARGET_TAG echo 输出版本: NX%TARGET_TAG%
set "UGII_BASE_DIR=%NXDIR%"
set "UGII_ROOT_DIR=%RJDIR%"
set "PATH=%RJDIR%;%SystemRoot%\System32;%SystemRoot%;%PATH%"
set "DISPLAY=LOCALPC:0.0"
cd /d "%RJDIR%"
echo.
echo 主控 NX: %NXDIR%（存 prt 用它）

set "RUNID=%RANDOM%_%RANDOM%"
set "LOGDIR=%TOOLDIR%out\logs"
if not exist "%LOGDIR%" mkdir "%LOGDIR%" >nul 2>&1
set "LOGF=%LOGDIR%\xt_to_prt_%RUNID%.txt"
set "LOGC=%LOGDIR%\xt_to_prt_%RUNID%_console.txt"
set "XT2PRT_LOG=%LOGF%"
set "CHUNK=%TEMP%\xt2prt_chunk_%RUNID%.txt"
set "PIDF=%TEMP%\xt2prt_pid_%RUNID%.txt"
set "MYPID="
if exist "%PIDF%" del "%PIDF%" >nul 2>&1

echo 转换中，下面是实时进度（结束会自动显示汇总）...
echo.
set "RJ_EXE=%RJDIR%\run_journal.exe"
set "RJ_ARGS="%SCRIPT%" -args %PASSARGS%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $p = Start-Process -FilePath $env:RJ_EXE -ArgumentList $env:RJ_ARGS -WindowStyle Hidden -PassThru; if ($p) { $p.Id | Out-File -FilePath $env:PIDF -Encoding ascii } } catch { }" >nul 2>&1
if exist "%PIDF%" set /p MYPID=<"%PIDF%"
if not defined MYPID start "" /b run_journal.exe "%SCRIPT%" -args %PASSARGS%

set /a SHOWN=0
set /a STALL=0
:waitloop
ping -n 3 127.0.0.1 >nul
set /a TOTAL=0
if exist "%LOGC%" for /f %%C in ('type "%LOGC%" ^| find /c /v ""') do set /a TOTAL=%%C
if %TOTAL% GTR %SHOWN% (
  more +%SHOWN% "%LOGC%" > "%CHUNK%"
  type "%CHUNK%"
  set /a SHOWN=%TOTAL%
  set /a STALL=0
) else (
  set /a STALL+=1
)
if %STALL% GEQ 60 if %STALL% LSS 300 echo [提示] 已有约 2 分钟没有新进度（大文件转换 / 等待许可都可能，请稍候）
if %STALL% GEQ 300 (
  echo.
  echo [超时] 10 分钟没有任何进展，判定为卡死，正在终止本次转换进程。
  if defined MYPID taskkill /F /PID %MYPID% /T >nul 2>&1
  goto showlog
)
if not exist "%LOGC%" goto nodone
findstr /C:"DONE" "%LOGC%" >nul 2>&1
if not errorlevel 1 goto finish
:nodone
if defined MYPID (
  tasklist /FI "PID eq %MYPID%" 2>nul | find /I "%MYPID%" >nul 2>&1
  if errorlevel 1 goto checkdead
) else (
  tasklist /FI "IMAGENAME eq run_journal.exe" 2>nul | find /I "run_journal.exe" >nul 2>&1
  if errorlevel 1 goto died
)
goto waitloop

:checkdead
if exist "%LOGC%" findstr /C:"DONE" "%LOGC%" >nul 2>&1
if not errorlevel 1 goto finish
goto died

:died
echo.
echo [异常] 本次转换进程中断且日志里没有完成标记。
echo 可能原因：被杀毒软件拦截 / 内存不足 / 转换器崩溃。详细日志见 out\logs 文件夹。
goto showlog

:finish
ping -n 3 127.0.0.1 >nul
set /a TOTAL=0
if exist "%LOGC%" for /f %%C in ('type "%LOGC%" ^| find /c /v ""') do set /a TOTAL=%%C
if %TOTAL% GTR %SHOWN% more +%SHOWN% "%LOGC%" > "%CHUNK%"
if %TOTAL% GTR %SHOWN% type "%CHUNK%"
rem ★ 只回收本次任务自己的进程树（含它派生的子 NX 进程），绝不动别的转换
if defined MYPID taskkill /F /PID %MYPID% /T >nul 2>&1

:showlog
if exist "%LOGF%" copy /y "%LOGF%" "%TOOLDIR%out\xt_to_prt_log.txt" >nul 2>&1
if exist "%CHUNK%" del "%CHUNK%" >nul 2>&1
if exist "%PIDF%" del "%PIDF%" >nul 2>&1
echo.
echo ====== 转换完成，详细日志: out\logs\（最新已同步到 out\xt_to_prt_log.txt）======
echo 日志末尾是 DONE = 全部成功；DONE(FAIL) = 有失败项。
if not defined XT2PRT_NOPAUSE pause
