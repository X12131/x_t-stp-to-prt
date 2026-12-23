@echo off
rem ★ PATH 表 System32：chcp/findstr/more/tasklist 在 System32，
rem   现 PATH 不完时时（关后任务　部后起之关本考效，更根了内天手，本贽公所、
if not defined SystemRoot set "SystemRoot=C:\Windows"
set "PATH=%SystemRoot%\System32;%SystemRoot%;%PATH%"
title XT/STP 转 PRT（STEP优先NX2306·便携·实时进度）
rem ============================================================
rem  XT/STP 转 PRT（STEP优先NX2306→V27→NX10，无则降级NX10+Sew）
rem  把 x_t / step / stp 文件（或一整个文件夹）拖到本文件图标上。
rem  · 拖文件夹 = 递归转里面全部 3D，默认按文件本名输出
rem  · 用 NX10 转换，转出的 prt 在 NX10 / NX11 / NX12 / NX2306 都能打开
rem  · ★ 本版带实时进度：转换中每 2 秒滚动显示日志新增行，
rem    不再等全部转完才出结果；进程中断会明确报错，不再静默卡住
rem  · 整个文件夹可复制到任何电脑：
rem      1) 自动探测本机 NX10 安装位置（C/D/E/F/G/H 盘常见目录）
rem      2) 找不到时，新建"NX10路径.txt"写入 NX 安装根目录（例如
rem         D:\Program Files\Siemens\NX 10.0），放在本 bat 旁边即可
rem  · 同名 prt 的处理：默认把旧版归档到 [目录]\_旧版本\[时间戳]\nrem    → 工作目录里每个模型只留最新的一个 prt（不会越堆越多）
rem    想要老行为（旧文件留着、新文件带时间戳）加 -keep；
rem    想要直接删旧覆盖（不留历史）加 -purge
rem  · 整理历史堆积：把文件夹拖到 [整理旧版PRT.bat]
rem  · x_t_to_prt.py 必须和本 bat 在同一文件夹
rem ============================================================
chcp 936 >nul
setlocal
set "TOOLDIR=%~dp0"
set "SCRIPT=%TOOLDIR%x_t_to_prt.py"
set "LOGC=%TOOLDIR%out\xt_to_prt_log_console.txt"
if not exist "%SCRIPT%" (
  echo [错误] 找不到 %SCRIPT%
  echo 请保持 x_t_to_prt.py 和本 bat 在同一个文件夹里。
if not defined XT2PRT_NOPAUSE pause
  exit /b 1
)

set "PASSARGS=%*"
set "SRC="
rem ★ 列表模式：路径含 cmd 代码页表示不了的字符（泰文等）时，拖到 bat 会被打烂，
rem   改由 VBS 启动器把 Unicode 路径写进列表文件，再用 -list 传进来
if /i "%~1"=="-list" (
  rem 其余参数（-keep / -purge 等）一并透传
  set "PASSARGS=-list "%~2" %3 %4 %5 %6 %7 %8 %9"
  goto haveargs
)
if "%~1"=="" set /p SRC=请输入要转换的 x_t/step 文件（可多个）或模型目录:
if not defined SRC set "SRC=%~1"
rem 手动输入的路径：去掉可能的引号，含空格时整体加引号再透传
if defined SRC set SRC=%SRC:"=%
if defined SRC if not defined PASSARGS set "PASSARGS="%SRC%""
if not defined PASSARGS (
  echo [提示] 没有收到要转换的文件。
  echo 用法：把 x_t / step / stp 文件（可多选）或整个文件夹，
  echo       拖到本 bat 的图标上松手即可；也可以双击后粘贴完整路径回车。
  echo 文件名含泰文等特殊字符时，请改拖到"拖到这里转换.vbs"。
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

rem ---------- 0. 清理模式短路（-cleanstep / -cleanup 不需要 NX）----------
rem   这两个动作只搬文件、不碰 NX。走正常流程会：探测校验 NX 安装（无意义）、
rem   taskkill 掉所有 run_journal（会把用户正在跑的转换杀掉）、等单座许可。
rem   所以在 :haveargs 之后立刻分流到 Python 清理分支，跑完退出。
rem   注意：本段用 goto 而非 if(...) 块 —— 块内 %VAR% 在解析期就固定了，
rem         会导致探测到 python 后依然判定"未找到"（踩过）。
echo %PASSARGS%| findstr /I /C:"-cleanstep" /C:"-cleanup" /C:"-stepclean" /C:"-clean" >nul
if errorlevel 1 goto not_cleanmode
echo 清理模式：只搬移文件，不启动 NX
where python.exe >nul 2>&1
if not errorlevel 1 goto clean_with_python
where py.exe >nul 2>&1
if not errorlevel 1 goto clean_with_py
echo [错误] 未找到 python.exe / py.exe，无法执行清理。
echo        可手工把 1.prt、2.prt、Assem1.prt 这类文件移到 _旧版本 文件夹。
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
rem 1a. 人工指定（优先：bat 旁放 NX10路径.txt，第一行写安装根目录）
if exist "%TOOLDIR%NX10路径.txt" set /p NXDIR=<"%TOOLDIR%NX10路径.txt"
if defined NXDIR set NXDIR=%NXDIR:"=%
rem 1b. 扫描常见安装位置
if not defined NXDIR for %%D in (C D E F G H) do (
  if exist "%%D:\Program Files\Siemens\NX 10.0\UGII\run_journal.exe" set "NXDIR=%%D:\Program Files\Siemens\NX 10.0"
  if exist "%%D:\Program Files\Siemens\NX10.0\UGII\run_journal.exe" set "NXDIR=%%D:\Program Files\Siemens\NX10.0"
  if exist "%%D:\Program Files\UGS\NX 10.0\UGII\run_journal.exe" set "NXDIR=%%D:\Program Files\UGS\NX 10.0"
)
rem 1c. 兜底（系统环境变量 UGII_BASE_DIR，如果不是本包版本会有警告提示）
if not defined NXDIR if defined UGII_BASE_DIR if exist "%UGII_BASE_DIR%\UGII\run_journal.exe" set "NXDIR=%UGII_BASE_DIR%"
if not defined NXDIR if defined UGII_BASE_DIR if exist "%UGII_BASE_DIR%\NXBIN\run_journal.exe" set "NXDIR=%UGII_BASE_DIR%"
if not defined NXDIR (
  echo [错误] 本机没有找到 NX10。
  echo 请新建"NX10路径.txt"，第一行写 NX10 安装根目录（例如
  echo D:\Program Files\Siemens\NX 10.0），放在本 bat 旁边即可。
if not defined XT2PRT_NOPAUSE pause
  exit /b 1
)

rem ---------- 2. 定位 run_journal（兼容老布局 UGII / 新布局 NXBIN）----------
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


rem ---------- 3. 许可证（仅供本机没配置时兜底，没参数才改默认）----------
if not defined SPLM_LICENSE_SERVER if exist "C:\Program Files (x86)\CAP NX License Servers Lite\licence.dat" set "SPLM_LICENSE_SERVER=C:\Program Files (x86)\CAP NX License Servers Lite\licence.dat"
if not defined SPLM_LICENSE_SERVER if exist "D:\Program Files (x86)\CAP NX License Servers Lite\licence.dat" set "SPLM_LICENSE_SERVER=D:\Program Files (x86)\CAP NX License Servers Lite\licence.dat"

rem ---------- 3.5 清理残留的 run_journal（占着单座许可会让新转换干等）----------
tasklist /FI "IMAGENAME eq run_journal.exe" 2>nul | find /I "run_journal.exe" >nul 2>&1
if not errorlevel 1 (
  echo [提示] 发现上次残留的 run_journal 进程，正在清理（它可能占着单座许可）...
  taskkill /F /IM run_journal.exe >nul 2>&1
  ping -n 3 127.0.0.1 >nul
)

rem ---------- 4. 运行（后台启动 + 每 2 秒滚动回显日志新增行）----------
rem 若选了输出版本，切换到那个 NX 的环境直接跑整个转换
if defined TARGET_NXDIR set "NXDIR=%TARGET_NXDIR%"
if defined TARGET_NXDIR if exist "%TARGET_NXDIR%\UGII\run_journal.exe" set "RJDIR=%TARGET_NXDIR%\UGII"
if defined TARGET_NXDIR if exist "%TARGET_NXDIR%\NXBIN\run_journal.exe" set "RJDIR=%TARGET_NXDIR%\NXBIN"
if defined TARGET_TAG echo 输出版本: NX%TARGET_TAG%
set "UGII_BASE_DIR=%NXDIR%"
set "UGII_ROOT_DIR=%RJDIR%"
set "PATH=%RJDIR%;%PATH%"
set "DISPLAY=LOCALPC:0.0"
cd /d "%RJDIR%"
echo.
echo 主控 NX: %NXDIR%（存 prt 用它）
rem ★ 先删旧日志，防止上一轮的 DONE 残留让进度循环提前退出
if exist "%LOGC%" del "%LOGC%" >nul 2>&1
if exist "%TOOLDIR%out\xt_to_prt_log.txt" del "%TOOLDIR%out\xt_to_prt_log.txt" >nul 2>&1
echo 转换中，下面是实时进度（结束会自动显示汇总）...
echo.
start "" /b run_journal.exe "%SCRIPT%" -args %PASSARGS%
set /a SHOWN=0
set /a STALL=0
:waitloop
ping -n 3 127.0.0.1 >nul
set /a TOTAL=0
if exist "%LOGC%" for /f %%C in ('type "%LOGC%" ^| find /c /v ""') do set /a TOTAL=%%C
if %TOTAL% GTR %SHOWN% (
  more +%SHOWN% "%LOGC%" > "%TEMP%\xt2prt_chunk.txt"
  type "%TEMP%\xt2prt_chunk.txt"
  set /a SHOWN=%TOTAL%
  set /a STALL=0
) else (
  set /a STALL+=1
)
rem 停滞检测：每轮约 2 秒；60 轮≈2 分钟无进展就提醒，300 轮≈10 分钟判定卡死
if %STALL% GEQ 60 if %STALL% LSS 300 echo [提示] 已有约 2 分钟没有新进度（大文件转换 / 等待许可都可能，请稍候）
if %STALL% GEQ 300 (
  echo.
  echo [超时] 10 分钟没有任何进展，判定为卡死，正在终止转换进程。
  echo 常见原因：单座许可被占 / 转换器对该文件不兼容。此文件建议改用 NX12 转换。
  taskkill /F /IM run_journal.exe >nul 2>&1
  goto showlog
)
if not exist "%LOGC%" goto nodone
findstr /C:"DONE" "%LOGC%" >nul 2>&1
if not errorlevel 1 goto finish
:nodone
tasklist /FI "IMAGENAME eq run_journal.exe" 2>nul | find /I "run_journal.exe" >nul 2>&1
if errorlevel 1 goto died
goto waitloop
:died
echo.
echo [异常] 转换进程中断且日志里没有完成标记。
echo 可能原因：被杀毒软件拦截 / 内存不足 / 转换器崩溃。详细日志见 out\ 文件夹。
goto showlog
:finish
rem 日志最后几行可能还没写完，再等一拍把尾部补显出来
ping -n 3 127.0.0.1 >nul
set /a TOTAL=0
for /f %%C in ('type "%LOGC%" ^| find /c /v ""') do set /a TOTAL=%%C
if %TOTAL% GTR %SHOWN% more +%SHOWN% "%LOGC%" > "%TEMP%\xt2prt_chunk.txt"
if %TOTAL% GTR %SHOWN% type "%TEMP%\xt2prt_chunk.txt"
rem ★ 收尾：journal 跑完后 run_journal 常常不自己退出（实测会挂住不放许可），这里强制回收
taskkill /F /IM run_journal.exe >nul 2>&1
:showlog
echo.
echo ====== 转换完成，详细日志: out\xt_to_prt_log.txt ======
echo 日志末尾是 DONE = 全部成功；DONE(FAIL) = 有失败项。
if not defined XT2PRT_NOPAUSE pause
