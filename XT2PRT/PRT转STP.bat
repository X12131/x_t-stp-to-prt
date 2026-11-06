@echo off
rem ★ PATH 表 System32：chcp/findstr/more/tasklist 在 System32，
rem   现 PATH 不完时时（关后任务　部后起之关本考效，更根了内天手，本贽公所、
if not defined SystemRoot set "SystemRoot=C:\Windows"
set "PATH=%SystemRoot%\System32;%SystemRoot%;%PATH%"
title PRT 转 STP（批量）
rem ============================================================
rem  PRT 转 STP（STEP AP214）批量版
rem  把 .prt 文件（可一次拖多个）或含 prt 的文件夹拖到本文件图标上
rem  ★ stp 是中立格式，任何 CAD / 旧版本 NX 都能读，不存在版本兼容问题
rem  ★ 自动用本机最新版的 NX 独立转换器（NX2306 优先，其次 NX12、NX10）
rem    —— 所以 NX2306 存的 prt 也能转（这点和 XT转PRT 用 NX10 不同）
rem  ★ 输出 = 每个 prt 旁边的同名 .stp（同名直接覆盖）
rem  依赖：本机装了 NX（转换器 STEP214UG\step214ug.exe 随 NX 安装）
rem ============================================================
chcp 936 >nul
setlocal
set "TOOLDIR=%~dp0"
set /a CNT=0
set /a FAIL=0

rem ---------- 1. 找 NX（人工指定优先 → 最新版优先）----------
set "NXDIR="
if exist "%TOOLDIR%NX路径.txt" set /p NXDIR=<"%TOOLDIR%NX路径.txt"
if defined NXDIR set NXDIR=%NXDIR:"=%
if not defined NXDIR for %%D in (C D E F G H) do if exist "%%D:\Program Files\Siemens\NX2306\STEP214UG\step214ug.exe" set "NXDIR=%%D:\Program Files\Siemens\NX2306"
if not defined NXDIR for %%D in (C D E F G H) do if exist "%%D:\Program Files\Siemens\NX 12.0\STEP214UG\step214ug.exe" set "NXDIR=%%D:\Program Files\Siemens\NX 12.0"
if not defined NXDIR for %%D in (C D E F G H) do if exist "%%D:\Program Files\Siemens\NX 10.0\STEP214UG\step214ug.exe" set "NXDIR=%%D:\Program Files\Siemens\NX 10.0"
set "STEPEXE=%NXDIR%\STEP214UG\step214ug.exe"
if not exist "%STEPEXE%" (
  echo [错误] 本机没找到 NX 的 STEP 转换器（step214ug.exe）。
  echo 解决：新建"NX路径.txt"，第一行写 NX 安装根目录，放到本 bat 旁边再试。
  pause
  exit /b 1
)

rem ---------- 2. 环境许可（不覆盖机器已有配置）----------
if not defined SPLM_LICENSE_SERVER if exist "C:\Program Files (x86)\CAP NX License Servers Lite\licence.dat" set "SPLM_LICENSE_SERVER=C:\Program Files (x86)\CAP NX License Servers Lite\licence.dat"
if not defined SPLM_LICENSE_SERVER if exist "D:\Program Files (x86)\CAP NX License Servers Lite\licence.dat" set "SPLM_LICENSE_SERVER=D:\Program Files (x86)\CAP NX License Servers Lite\licence.dat"
set "UGII_BASE_DIR=%NXDIR%"
set "UGII_ROOT_DIR=%NXDIR%\UGII"
set "PATH=%NXDIR%\STEP214UG;%NXDIR%\NXBIN;%NXDIR%\UGII;%PATH%"
set "WORKDIR=%TEMP%\xt2stp_work"
if not exist "%WORKDIR%" mkdir "%WORKDIR%"

echo.
echo 使用 NX 转换器: %STEPEXE%
if "%~1"=="" goto noprompt
:argloop
if "%~1"=="" goto summary
call :process "%~1"
shift
goto argloop
:noprompt
set /p SRC=请输入或拖入 prt 文件（可多个）或文件夹:
call :process "%SRC%"
goto summary

:process
if "%~1"=="" goto :eof
if exist "%~1\*" (
  echo.
  echo ====== 批量目录: %~1 ======
  for /r "%~1" %%f in (*.prt) do call :conv "%%f"
) else (
  call :conv "%~1"
)
goto :eof

:conv
if not exist "%~1" goto :eof
if /i not "%~x1"==".prt" goto :eof
set "FDIR=%~dp1"
set "FNAME=%~n1"
set /a CNT+=1
echo [%CNT%] %~nx1 转换中 ...
if not exist "%WORKDIR%" mkdir "%WORKDIR%"
pushd "%WORKDIR%"
"%STEPEXE%" "%~1" o="%FNAME%.stp" l="%WORKDIR%\last_step.log" >nul 2>&1
popd
if exist "%WORKDIR%\%FNAME%.stp" (
  move /y "%WORKDIR%\%FNAME%.stp" "%FDIR%" >nul
  echo     完成: %FNAME%.stp
) else (
  echo     [失败] %FNAME% —— 详细日志: %WORKDIR%\last_step.log
  set /a FAIL+=1
)
rem 清理转换器落在工作目录里的杂项日志
if exist "%WORKDIR%\step214ug.log" del "%WORKDIR%\step214ug.log" >nul 2>&1
if exist "%WORKDIR%\ugstep214.log" del "%WORKDIR%\ugstep214.log" >nul 2>&1
goto :eof

:summary
echo.
echo ====== 汇总: 共 %CNT% 个，失败 %FAIL% 个 ======
echo 输出位置 = 各 prt 旁边的同名 .stp
pause
