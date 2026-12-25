# -*- coding: utf-8 -*-
"""
x_t_to_prt.py —— 模架 3D 外部转换（NX 10.0 基准 · 支持批量）
=============================================================
用途：供应商发来的 3D（.x_t / .step / .stp），一键转成 prt，
      替代"新建prt → 导入 → 改名"的手工流程。

★ 为什么用 NX10 跑
  NX 的 .prt 只向下兼容、不向上兼容：高版本存的 prt，低版本打不开。
  · NX2306 转出的 prt → 只有 NX2306 及以上能开
  · NX10   转出的 prt → NX10 / NX11 / NX12 / NX2306 都能开  ★本脚本

用法（NX10 的 run_journal 在 **UGII\\** 下，不是 NXBIN\\）：
    run_journal.exe x_t_to_prt.py -args "X:\\图纸\\MOLD-A01"                    ← 目录=批量转里面全部 3D（文件本名）
    run_journal.exe x_t_to_prt.py -args "X:\\xxx\\模架.x_t" MOLD-A01            ← 单文件，指定模号名
    run_journal.exe x_t_to_prt.py -args "X:\\xxx\\模架.x_t" -n self          ← 单文件，用文件本名
    run_journal.exe x_t_to_prt.py -args "E:\\a.x_t" "E:\\b.stp"              ← 多个文件一起转（bat 多拖）
    run_journal.exe x_t_to_prt.py -args "X:\\图纸\\MOLD-A01" -o "X:\\输出"      ← 批量 + 集中输出目录

参数：
  源（可多个）：文件 → 只转它；目录 → 递归找全部 3D 批量转
  -n <名字|self>：省略 → 单文件=模号(目录名)、批量=文件本名；self/本名 → 文件本名；
                  其他值 → 单文件=该名字、批量="名字_文件本名" 前缀
  -o <输出目录>：省略 = 输出在各源文件旁边；批量可集中到一个目录
  ⚠️ run_journal 会丢掉空字符串参数，占位空参不可用，指定名字/目录必须用 -n/-o

逻辑：
  1. x_t  → 新建 prt（毫米）+ ufs.Ps.ImportData + 自动散面缝合（2026-12-09）+ 保存
     ★ x_t 散面缝合：IGES/CATIA 导出的 x_t 常把每个面留成独立片体
       （实测 CARCASSE D54：2572 片体、每个只 1 面），导入后自动 Sew
       （tol 0.01, Sheet 模式）→ 57 实体 + 53 片，面面相连。
       -nosew 可关闭。残留在日志报数。
     step → ★ 优先 NX2306 通道（2026-11-20 新增，默认开启）：
            子进程调 NX2306 导入 STEP（实体完整）→ ParasolidExporter 导出
            V27 x_t（Ps270Nx100 = NX10 内核）→ NX10 ImportData → 存 prt。
            实测问题件：43 实体 / 0 片体（NX10 直转是 40 实体 + 552 单面片体）。
            找不到 NX2306 → 自动降级到下面的 NX10 通道。
            -no2306 强制降级；-2306 只走 NX2306（不可用则报错）。
     ★ step 特例（2026-10-29 实测，降级通道）：多 PRODUCT 的 STEP（TopSolid /
       部分 CATIA 导出）会让 NX 把每个 PRODUCT 拆成一个独立 part 写盘，一次刷出
       上百个 prt，而根 part 自己实体为 0。脚本会自动遍历组件树收集实体 →
       合并成单个 prt。
  2. ★ 隔离转换：STEP 源一律先复制到 %TEMP%\\xt2prt\\job_<时间戳>_<序号>\\ 再打开，
     转完整个目录删掉 —— NX 拆出来的组件 prt / 日志全留在临时目录，用户目录干净
  2b.★ 散面缝合（降级通道专用，默认开启，-nosew 关闭）：NX10 自带的 STEP
     转换器（ST-DEVELOPER v16 / 2014）缝不上某些 CATIA AP214 的闭合壳，会把
     每个面留成独立片体（实测 552 个单面片体，板件"每个面单独一个实体"）。
     导入后自动做一次 Sew（容差 0.01）：552 → 22，301 面合成 1 块整板。
     缝不上的面在日志里报数 —— 这是 NX10 导入缺陷，只能缓解不能 100% 还原。
     NX2306 通道出来的已经是完整实体，不需要缝合。
  3. 非 ASCII 路径兜底：UF 函数吃 char* → 同样走 ASCII 临时目录，转完搬回
  4. 同名输出已存在 → 默认把旧版归档到 <目录>\\_旧版本\\<时间戳>\\（不覆盖、不堆积）
  5. 日志双份：out/xt_to_prt_log.txt(utf-8 留档) + xt_to_prt_log_console.txt(gbk 给 bat 回显)

清理模式（不启动 NX，只搬文件）：
  -cleanstep  NX 从 STEP 拆出来的数字名组件 prt（1.prt/2.prt/…/Assem1.prt）
              归档到 <目录>\\_旧版本\\STEP组件_<时间戳>\\；真实模号 prt 一律不动
  -cleanup    历史时间戳 prt（名称_143201.prt）归档到 <目录>\\_旧版本\\<时间戳>\\

⚠️ NX10 实测环境（本机验证✓）
  · Journal Python = 3.3.2 (64bit)：无 f-string / glob(recursive=) / subprocess.run
  · sys.argv 不含脚本名与 -args 开关（脚本对两种行为都兼容）
  · ufs.Ps.ImportData ✓ Parts.NewDisplay ✓ Parts.OpenBaseDisplay ✓（返回 (part, status) 元组）
  · ★ 多 PRODUCT STEP 实测：133 PRODUCT / 132 实体 → 根 part 实体 0，
    ComponentAssembly.RootComponent 可用，但它自己没有 GetChildren；
    组件对象上才有 GetChildren()，Prototype 属性可取回 part。
    合并通道 ufs.Ps.ExportData(bodyTags, x_t) + ImportData 实测把 132 个实体并成 1 个 prt。
  · ⚠️ 包围盒必须在 close_all() 之前算：part 一关，body Tag 全失效，bbox_of 会静默返回 None
  · ★ NX2306 子进程实测：可以！NX10 journal 里 subprocess.Popen 启动 NX2306
    run_journal，单座许可下不死锁（实测 20~30s 完成）。run_journal 退出码
    3221226505 是异常值但产物正常 → 以 .ok 标记文件为准，不看 exit code。
  · NX2306 导出 V27 的 API 铁律：ExportFrom = DisplayedPart（不是 DisplayPart）；
    ExportSelectionBlock.SelectionScope = EntirePart；ObjectTypes.Solids = True
    （默认全 False，不设就报"没有有效导出对象"）；版本枚举在
    NXOpen.ParasolidExporterParasolidVersionOption.Ps270Nx100。
"""
import sys
import os
import io
import re
import time
import shutil
import tempfile
import traceback

# ⚠️ 项目铁律：stdout 重包装必须幂等，否则被 import 时会崩 closed file
if getattr(sys.stdout, "encoding", None) and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass

# ---------------------------------------------------------------- 参数解析
# ⚠️ NX10 的 sys.argv 不含脚本名与 -args；NX2306 会带脚本名。两头兼容：
ARGS = list(sys.argv)
if ARGS and str(ARGS[0]).lower().endswith(".py"):
    ARGS = ARGS[1:]
if ARGS and ARGS[0] == "-args":
    ARGS = ARGS[1:]

# ⚠️⚠️ run_journal 会把【空字符串参数】直接丢掉（实测），所以"占位空名"不可用。
#     指定名字/输出目录必须用旗标：-n <名字|self>   -o <输出目录>
#     位置参数规则：存在的路径 → 源（可多个）；非路径参数 → 依次当作 输出名/输出目录（兼容旧用法）
NAME_OPT = None
OUTDIR_OPT = None
LIST_OPT = None
QUEUE_OPT = None
# ★ 同名输出的处理策略（2026-10-28 新增）
#   archive(默认)：旧文件移到 <目录>\_旧版本\<时间戳>\ → 工作目录只留最新一个同名 prt
#   keep  (-keep)  ：旧文件留着，新文件用 名称_时分秒.prt（老行为）
#   purge (-purge) ：旧文件直接删掉再写（不留历史）
OVERWRITE_MODE = "archive"
CLEANUP_ONLY = False
CLEANUP_STEP = False
# ★ 缝合开关（2026-11-20 新增）
#   成因：NX10 自带的 STEP 转换器（ST-DEVELOPER v16 / 2014）遇到某些 CATIA AP214
#        导出的闭合壳会缝合失败，把每个 ADVANCED_FACE 留成独立单面片体。
#        例：11-20.stp → 592 body = 40 实体 + 552 个单面片体（板件"每个面一片"）。
#   对策：导入后对片体统一做一次 Sew（容差 0.01）。实测 552 → 22，
#        301 面合成 1 块整板。无法 100% 还原成实体的部分在日志里明确报出。
#   -nosew 关闭该步骤（排查用）。
SEW_ENABLE = True
# ★ NX2306 优先通道（2026-11-20 新增，默认开启）
#   NX10 的 STEP 转换器缝不上某些 CATIA 闭合壳（552 单面片体），
#   NX2306 导入同一 STEP 得到 43 个完整实体。链路：
#     NX2306 子进程导入 STEP → 组件树收实体 → ParasolidExporter 导出 V27 x_t
#     → NX10 ImportData 该 x_t → SaveAs prt（V27 = NX10 内核，NX10 可读）
#   实测：43 实体 / 0 片体（对比 NX10 直转 40 实体 + 552 片体）
#   -no2306 关闭，强制走 NX10 通道（排查用）
USE_2306 = True
_FORCE_2306 = False          # -2306：只走 NX2306，找不到就失败，不降级
# ★ 自选输出版本（2026-12-07 新增）
#   -v 10 | 12 | 2306 ：转换完成后用指定版本的 NX 把 prt 转存成对应版本
#   默认 "" = 保持 NX10 输出（所有版本能开，最兼容）
#   ⚠️ prt 只向下兼容：选 12/2306 输出的 prt，NX10 打不开
OUT_VERSION = ""
_NX_RUNJOURNAL = {
    "10":   (r"D:\Program Files\Siemens\NX 10.0\UGII\run_journal.exe",
             r"C:\Program Files\Siemens\NX 10.0\UGII\run_journal.exe"),
    "12":   (r"C:\Program Files\Siemens\NX 12.0\NXBIN\run_journal.exe",
             r"D:\Program Files\Siemens\NX 12.0\NXBIN\run_journal.exe"),
    "2306": (r"D:\Program Files\Siemens\NX2306\NXBIN\run_journal.exe",
             r"C:\Program Files\Siemens\NX2306\NXBIN\run_journal.exe"),
}
_pos = []
_i = 0
while _i < len(ARGS):
    a = ARGS[_i]
    if a == "-n" and _i + 1 < len(ARGS):
        NAME_OPT = ARGS[_i + 1]
        _i += 2
    elif a == "-o" and _i + 1 < len(ARGS):
        OUTDIR_OPT = ARGS[_i + 1]
        _i += 2
    elif a == "-list" and _i + 1 < len(ARGS):
        # ★ 列表模式：源路径从文件读，绕开 cmd.exe 的 ANSI 命令行限制
        LIST_OPT = ARGS[_i + 1]
        _i += 2
    elif a == "-queue" and _i + 1 < len(ARGS):
        # ★ 队列目录模式：持续消费目录里的 *.req（UTF-16 路径列表），
        #   所有批次在同一进程/同一窗口里跑完，不反复弹新窗口
        QUEUE_OPT = ARGS[_i + 1]
        _i += 2
    elif a in ("-keep", "-keepold"):
        OVERWRITE_MODE = "keep"
        _i += 1
    elif a in ("-purge", "-overwrite"):
        OVERWRITE_MODE = "purge"
        _i += 1
    elif a in ("-cleanup", "-clean"):
        CLEANUP_ONLY = True
        _i += 1
    elif a in ("-cleanstep", "-stepclean"):
        # ★ 清理 NX 从多 PRODUCT STEP 拆出来的数字名组件 prt（1.prt / Assem1.prt …）
        CLEANUP_STEP = True
        _i += 1
    elif a in ("-nosew", "-nosaw"):
        # ★ 关闭导入后的自动缝合（默认开启）
        SEW_ENABLE = False
        _i += 1
    elif a in ("-no2306", "-nx10only"):
        # ★ 关闭 NX2306 优先通道，强制走 NX10（排查用）
        USE_2306 = False
        _i += 1
    elif a == "-2306":
        # ★ 显式只走 NX2306（找不到就失败，不降级）—— 保留给需要"必须实体"的场景
        USE_2306 = True
        _FORCE_2306 = True
        _i += 1
    elif a == "-v" and _i + 1 < len(ARGS):
        # ★ 自选输出 prt 版本：10 / 12 / 2306
        OUT_VERSION = str(ARGS[_i + 1]).strip()
        _i += 2
    else:
        _pos.append(a)
        _i += 1

SOURCES = []
EXTRAS = []
for a in _pos:
    if os.path.exists(a):
        SOURCES.append(a)
    else:
        EXTRAS.append(a)
if not SOURCES and os.environ.get("XT2PRT_SOURCE"):
    SOURCES.append(os.environ["XT2PRT_SOURCE"])

NAME = NAME_OPT if NAME_OPT is not None else (EXTRAS[0] if EXTRAS else os.environ.get("XT2PRT_NAME", ""))
OUTDIR_ARG = OUTDIR_OPT if OUTDIR_OPT is not None else (EXTRAS[1] if len(EXTRAS) > 1 else os.environ.get("XT2PRT_OUTDIR", ""))

# ---------------------------------------------------------------- 日志（双份落盘）
try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _HERE = os.getcwd()
_LOGDIR = os.path.join(_HERE, "out")
if not os.path.isdir(_LOGDIR):
    os.makedirs(_LOGDIR)
# ★ 并发隔离：bat 可为每次运行指定独立日志路径，避免多个任务互相覆盖/误判 DONE
LOG = os.environ.get("XT2PRT_LOG") or os.path.join(_LOGDIR, "xt_to_prt_log.txt")
if os.path.dirname(LOG) and not os.path.isdir(os.path.dirname(LOG)):
    try:
        os.makedirs(os.path.dirname(LOG))
    except Exception:
        pass

_buf = []


def w(x):
    """整段重写落盘（⚠️ 不能用 "a" 追加，否则每行重复 N 次）。
    utf-8 版留档；gbk 版给 bat 的 type 回显（GBK 控制台直接 type utf-8 会乱码）。"""
    _buf.append(str(x))
    for enc, path in (("utf-8", LOG),
                      ("gbk", os.path.splitext(LOG)[0] + "_console.txt")):
        try:
            f = open(path, "w", encoding=enc, errors="replace")
            f.write("\n".join(_buf[-600:]) + "\n")
            f.close()
        except Exception:
            pass


def fail(reason):
    w("!! %s" % reason)
    w("DONE(FAIL)")
    sys.exit(1)


# ---------------------------------------------------------------- 列表模式（-list）
# ⚠️ 为什么需要它：拖到 .bat 时，Explorer 把路径交给 cmd.exe，cmd.exe 按当前代码页
#    (936 GBK) 转换命令行 —— **GBK 里没有泰文等字符**，路径在进 bat 之前就被打烂，
#    bat 里的路径既不存在又有空格 → 被当成"输出名"而不是源 → 报"缺少输入参数"。
#    解决：VBS 启动器（Unicode 安全）把原始路径写进列表文件，这里再读回来。
def read_path_list(path):
    """读列表文件：每行一个源路径。自动判别 UTF-16(BOM) / UTF-8 / GBK。"""
    raw = b""
    try:
        f = open(path, "rb")
        raw = f.read()
        f.close()
    except Exception as e:
        w("  !! 列表文件读不到: %s" % str(e)[:160])
        return []
    text = None
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        cands = ("utf-16", "utf-8-sig", "gbk")
    else:
        cands = ("utf-8-sig", "utf-8", "gbk", "utf-16")
    for enc in cands:
        try:
            text = raw.decode(enc)
            break
        except Exception:
            pass
    if text is None:
        text = raw.decode("utf-8", "replace")
    out = []
    for line in text.splitlines():
        line = line.strip().strip('"').strip()
        if line:
            out.append(line)
    return out


if LIST_OPT:
    _lst = read_path_list(LIST_OPT)
    for _p in _lst:
        SOURCES.append(_p)
    w("列表模式: %s → 读到 %d 个源" % (LIST_OPT, len(_lst)))


# ---------------------------------------------------------------- 整理历史版本（-cleanup）
def cleanup_stale(dirs):
    """把 *_时分秒(.序号).prt 这类历史时间戳 prt 归档到各目录的 "_旧版本" 子文件夹。
    递归处理子目录；_旧版本 目录本身不再进去（避免二次搬运）。
    ⚠️ 目标目录可能含中文/泰文 → 用 shutil.move（Python 内部走 Unicode API，
       不像 cmd 那样受代码页限制）"""
    import re
    pat = re.compile(r"_\d{6}\d*\.prt$", re.I)   # 匹配 名称_143201.prt / 名称_1432011.prt
    moved = 0
    for d in dirs:
        if not os.path.isdir(d):
            continue
        for root, subdirs, files in os.walk(d):
            subdirs[:] = [x for x in subdirs if x != "_旧版本"]
            hits = [fn for fn in files if pat.search(fn)]
            if not hits:
                continue
            arch = os.path.join(root, "_旧版本", time.strftime("%Y%m%d_%H%M%S"))
            try:
                if not os.path.isdir(arch):
                    os.makedirs(arch)
            except Exception:
                continue
            for fn in hits:
                try:
                    shutil.move(os.path.join(root, fn), os.path.join(arch, fn))
                    moved += 1
                except Exception:
                    pass
    return moved


# ★ STEP 组件残留清理（2026-10-29 新增，-cleanstep）
#   成因：多 PRODUCT 的 STEP（TopSolid / 部分 CATIA 导出）在 NX 里打开时，
#   每个 PRODUCT 被拆成一个独立 part 写到源文件旁边，文件名是纯数字
#   （1.prt / 2.prt / … / 132.prt）加 Assem1.prt。一次能刷出上百个。
#   新版工具已改为"始终在临时目录转换"，不会再产生这些文件；
#   这里用于清理历史遗留。
_STEP_JUNK = re.compile(r"^(?:[0-9]+|Assem[0-9]*)\.prt$", re.I)


def cleanup_step_junk(dirs):
    """把 NX 从 STEP 拆出来的数字名组件 prt / AssemN.prt 归档到 _旧版本\\STEP组件_<时间戳>\\"""
    moved = 0
    kept = []
    for d in dirs:
        if not os.path.isdir(d):
            continue
        hits = []
        try:
            for fn in os.listdir(d):
                if _STEP_JUNK.match(fn):
                    hits.append(fn)
        except Exception:
            continue
        if not hits:
            continue
        arch = os.path.join(d, "_旧版本", "STEP组件_" + time.strftime("%Y%m%d_%H%M%S"))
        try:
            if not os.path.isdir(arch):
                os.makedirs(arch)
        except Exception:
            continue
        for fn in hits:
            try:
                shutil.move(os.path.join(d, fn), os.path.join(arch, fn))
                moved += 1
            except Exception:
                pass
        w("  · %s: 归档 %d 个 STEP 组件 prt" % (d, len(hits)))
    return moved


if CLEANUP_STEP:
    _n = cleanup_step_junk(SOURCES)
    w("清理完成：%d 个 STEP 组件 prt 已归档到 <目录>\\_旧版本\\STEP组件_<时间戳>\\" % _n)
    w("提示：这些是 NX 打开多 PRODUCT STEP 时自动拆出来的，可整目录删除。")
    w("DONE")
    sys.exit(0)


if CLEANUP_ONLY:
    _n = cleanup_stale(SOURCES)
    w("整理完成：归档 %d 个历史版本 prt 到各自的 _旧版本 文件夹" % _n)
    w("DONE")
    sys.exit(0)


if not SOURCES and not QUEUE_OPT:
    w("用法: run_journal.exe x_t_to_prt.py -args <文件|目录> [可多个源] [输出名|self] [输出目录]")
    fail("缺少输入参数")

# ---------------------------------------------------------------- 工具函数
def is_ascii(s):
    try:
        s.encode("ascii")
        return True
    except (UnicodeEncodeError, UnicodeDecodeError):
        return False


def has_cjk(s):
    try:
        s.encode("ascii")
        return False
    except (UnicodeEncodeError, UnicodeDecodeError):
        return True


def ascii_stage(path, idx, force=False):
    """把源文件复制到 %TEMP%\\xt2prt\\<唯一目录>\\ 的纯 ASCII 隔离目录，
    返回 (路径, 是否临时副本)。

    两种触发情形：
      1) force=True（STEP 源）：★ 必须隔离。NX 打开多 PRODUCT 的 STEP 时会把每个
         PRODUCT 写成独立 prt **放在源文件旁边** —— 用户目录瞬间多出上百个 prt。
         把源复制到临时目录再打开，产物就全落在临时目录，转完整个目录删掉。
      2) 路径含非 ASCII（中文/泰文）：UF 函数吃 char*，非 ASCII 路径容易出问题。

    ⚠️ 每次转换用独立子目录（时间戳+序号），转完 rmtree 删掉：
       既能连组件 prt/日志一起清干净，又不会误删别的任务的临时文件。"""
    need = force or not is_ascii(path)
    if not need:
        return path, False
    stage = os.path.join(tempfile.gettempdir(), "xt2prt",
                         "job_%d_%d_%d" % (os.getpid(), int(time.time()), idx))
    if not os.path.isdir(stage):
        os.makedirs(stage)
    dst = os.path.join(stage, "src%s" % os.path.splitext(path)[1])
    shutil.copy2(path, dst)
    # ⚠️ 供应商图纸常带只读属性，copy2 会一起复制 → 暂存副本也只读，
    #    后面 os.remove / rmtree 清理会 PermissionError；转成可写
    try:
        os.chmod(dst, 0o666)
    except Exception:
        pass
    if not is_ascii(path):
        w("  ⚠️ 源路径含中文/泰文 → 已复制到 ASCII 临时路径")
    return dst, True


def _mm_units():
    """取毫米单位枚举（NX10 各版本枚举名不一致，逐个试）"""
    for nm in ("Millimeters", "Millimeter", "MM"):
        try:
            return getattr(NXOpen.Part.Units, nm)
        except Exception:
            pass
    raise RuntimeError("Part.Units 里找不到毫米单位")


def collect_component_bodies(root_comp, ufs, acc, depth=0, limit=20000):
    """★ 递归遍历装配组件树，收集每个组件 Prototype part 里的实体 Tag。
    为什么需要：NX 打开多 PRODUCT 的 STEP（如 TopSolid 导出的 AP203）时，
    每个 PRODUCT 会被拆成一个独立 part 文件写盘（132 个就是 132 个 prt），
    而根 part 自己的 Bodies 是空的 —— 实体全在组件 part 里。
    实测 NX10：ComponentAssembly.RootComponent 可用，但它自己没有 GetChildren；
    组件对象上才有 GetChildren()，Prototype 属性可取回 part。"""
    if root_comp is None or depth > 12 or len(acc) >= limit:
        return
    # 取实体：★ 必须收 occurrence（带装配位置），不是 Prototype（局部坐标）
    # ⚠️ 2026-12-04 修复：旧代码收 Prototype.Bodies，导致装配体里所有同款零件
    #    回位针/螺丝/顶针全挤在原点。FindOccurrence 把原型 body 转成 occurrence。
    #    NX10/NX2306 均有此方法（实测 NX10 Component 含 FindOccurrence）。
    try:
        proto = getattr(root_comp, "Prototype")
        if proto is not None:
            for b in list(proto.Bodies):
                if len(acc) >= limit:
                    break
                try:
                    occ = root_comp.FindOccurrence(b)
                    tag = occ.Tag if occ is not None else b.Tag
                except Exception:
                    tag = b.Tag
                acc.append(tag)
    except Exception:
        pass
    # 递归子组件
    kids = []
    try:
        kids = list(root_comp.GetChildren())
    except Exception:
        try:
            kids = list(ufs.Assem.AskPartOccChildren(root_comp.Tag))
        except Exception:
            kids = []
    for k in kids:
        collect_component_bodies(k, ufs, acc, depth + 1, limit)


def step_component_count(p):
    """数一下打开 STEP 后组件树里有多少个叶子组件（判断是否被拆成多个 part）"""
    ca = None
    try:
        ca = p.ComponentAssembly
        root = ca.RootComponent
    except Exception:
        return 0
    acc = []
    collect_component_bodies(root, ufs, acc)
    return len(acc)


def bbox_of(bodies, ufs):
    """累计实体包围盒（AskBoundingBox 必须传 body.Tag）"""
    bb = None
    for b in bodies:
        try:
            bbi = [float(v) for v in ufs.ModlGeneral.AskBoundingBox(b.Tag)]
            if bb is None:
                bb = bbi[:]
            else:
                for i in range(3):
                    bb[i] = min(bb[i], bbi[i])
                    bb[i + 3] = max(bb[i + 3], bbi[i + 3])
        except Exception:
            pass
    return bb


def find_3d(where):
    """递归找 3D 文件，按修改时间倒序。
    ⚠️ 不能用 glob(recursive=True)——3.5+ 参数，NX10 是 Python 3.3.2"""
    exts = (".x_t", ".step", ".stp")
    hits = []
    for root, dirs, files in os.walk(where):
        for fn in files:
            if os.path.splitext(fn)[1].lower() in exts:
                hits.append(os.path.join(root, fn))
    hits = sorted(set(hits), key=os.path.getmtime, reverse=True)
    return hits


def guess_name(d):
    """模号命名：目录名含中文（9.10更新图/5月）→ 向父目录回溯找纯 ASCII 名（MOLD-A01）。
    ⚠️ 旧逻辑"首字符是数字就用目录名"对"9.10更新图"会取错，勿改回。"""
    cur = os.path.normpath(d)
    for _ in range(4):
        nm = os.path.basename(cur)
        if nm and not has_cjk(nm):
            return nm
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    nm = os.path.basename(os.path.normpath(d))
    if nm and not nm[0].isdigit():
        nm = os.path.basename(os.path.dirname(os.path.normpath(d)))
    return nm


# ---------------------------------------------------------------- NX 初始化
t0 = time.time()
w("")
w("=" * 62)
# ★ 版本横幅必须反映【本次任务实际走的通道】，不能写死"NX10 基准版"，
#   也不能无条件写"NX2306 优先"——x_t 源从来不走 NX2306（Parasolid 直接读入），
#   写错会让 CMD 窗口提示与实际转换对不上。
_exts = set(os.path.splitext(str(x))[1].lower() for x in SOURCES)
_has_step = bool(_exts & set((".step", ".stp")))
if not _has_step:
    _banner = "x_t → NX10 直接导入（本任务不涉及 NX2306）"
elif USE_2306:
    _banner = "STEP优先NX2306→V27→NX10 / 无NX2306降级NX10+Sew"
else:
    _banner = "STEP→NX10 通道（-no2306，含散面缝合）"
w("==== %s | %s ====" % (time.strftime("%Y-%m-%d %H:%M:%S"), _banner))
w("源: %s" % SOURCES)
if NAME:
    w("输出名参数: %s" % NAME)
if OUTDIR_ARG:
    w("输出目录参数: %s" % OUTDIR_ARG)

try:
    import NXOpen
    import NXOpen.UF
    import NXOpen.Features          # ★ 缝合要用 NXOpen.Features.SewBuilder
except Exception as e:
    fail("import NXOpen 失败: %s" % str(e)[:200])

s = NXOpen.Session.GetSession()
ufs = NXOpen.UF.UFSession.GetUFSession()

try:
    _nxver = s.GetEnvironmentVariableValue("UGII_VERSION")
except Exception:
    _nxver = "?"
w("NX 版本: %s    Python: %s" % (_nxver, sys.version.split()[0]))
if str(_nxver).lower() not in ("v10", "v11", "v12", "10", "nx10"):
    w("⚠️ 当前不是 NX10（%s），转出的 prt 低版本打不开！" % _nxver)


def close_all():
    try:
        s.Parts.CloseAll(NXOpen.BasePart.CloseModified.CloseModified)
    except Exception:
        try:
            ufs.Part.CloseAll()
        except Exception:
            pass


# ---------------------------------------------------------------- 散面缝合
# ★ 2026-11-20 新增：修补 NX10 STEP 转换器的缝合失败
#   实测（CARCASSE D54 MALE OK.stp，CATIA AP214，3.5MB）：
#     NX10   → 592 body = 40 实体 + 552 个单面片体
#     NX2306 →  43 实体（0 片体）
#   缝合后：552 → 22 个片体，301 面合成 1 块整板；但两个大板仍差 12/21 个面
#   缝不上（容差 0.01~0.3 结果完全一致）→ 只能缓解，不能 100% 还原
# ⚠️ NX10 API 铁律（踩过的坑）：
#   · 建 builder 必须传 NXOpen.Features.Feature.Null，不能传 None
#   · TargetBodies 是 SelectObjectList，必须逐个 Add，塞 list 会被静默忽略
#   · Tolerance 是 float 属性，不是表达式（没有 RightHandSide）
#   · 提交要用 CommitFeature()，用 Commit() 会报 Missing target body
#   · UF 的缝合在 ufs.Modeling（不是 ufs.Modl），且 type_body=1 只吃实体的面
_SEW_MIN_SHEETS = 20      # 少于这个数认为不是"导入散面"，不碰（避免误焊正常片体）
_SEW_TOL = 0.01


def count_solid(bodies):
    """数实体个数（片体不算）。失败返回 -1，调用方降级打印。"""
    try:
        n = 0
        for b in bodies:
            try:
                if bool(b.IsSolidBody):
                    n += 1
            except Exception:
                pass
        return n
    except Exception:
        return -1


# ---------------------------------------------------------------- NX2306 优先通道
# ★ 2026-11-20 新增：NX10 的 STEP 转换器缝不上某些 CATIA 闭合壳，
#   NX2306 能正确导入。链路：NX2306 子进程导入 STEP → 导出 V27 x_t →
#   NX10 ImportData → SaveAs prt。实测 43 实体 / 0 片体。
_NX2306_RJ = None           # None=还没探测；""=没装；路径=可用
_NX2306_RJ_CACHE = False


def find_nx2306_journal():
    """找 NX2306 的 run_journal.exe。返回路径或 None。只探测一次。"""
    global _NX2306_RJ, _NX2306_RJ_CACHE
    if _NX2306_RJ_CACHE:
        return _NX2306_RJ or None
    _NX2306_RJ_CACHE = True
    cands = []
    # 1) 环境变量（人工兜底）
    for key in ("NX2306_BASE_DIR", "UGII_NX2306_BASE"):
        v = os.environ.get(key, "")
        if v:
            cands.append(os.path.join(v, "NXBIN", "run_journal.exe"))
            cands.append(os.path.join(v, "UGII", "run_journal.exe"))
    # 2) 常见安装位置（NX2306 的 exe 在 NXBIN，实测）
    for drv in ("D:", "C:", "E:", "F:"):
        cands.append(os.path.join(drv + os.sep, "Program Files", "Siemens",
                                  "NX2306", "NXBIN", "run_journal.exe"))
        cands.append(os.path.join(drv + os.sep, "Program Files", "Siemens",
                                  "NX2306", "UGII", "run_journal.exe"))
    for c in cands:
        try:
            if os.path.isfile(c):
                _NX2306_RJ = c
                return c
        except Exception:
            pass
    _NX2306_RJ = ""
    return None


def convert_step_via_2306(step_path, stage_dir, idx):
    """
    调 NX2306 子进程把 STEP 转成 V27 x_t。
    返回 (x_t路径, 日志说明)；失败返回 (None, 原因)。
    ⚠️ 不依赖 exit code（NX run_journal 退出码不可信），以 .ok 标记文件 + x_t 存在为准。
    """
    rj = find_nx2306_journal()
    if not rj:
        return None, "未找到 NX2306"
    child = os.path.join(_HERE, "step2306_to_x_t.py")
    if not os.path.isfile(child):
        return None, "缺 step2306_to_x_t.py"

    work = stage_dir or tempfile.gettempdir()
    base = "v27_%d_%d_%d" % (os.getpid(), int(time.time()), idx)
    dst = os.path.join(work, base + ".x_t")
    job = os.path.join(work, base + ".job.txt")
    flag = dst + ".ok"
    for p in (dst, job, flag):
        try:
            if os.path.isfile(p):
                os.remove(p)
        except Exception:
            pass
    # JOB 文件必须纯 ASCII（路径已由 ascii_stage 保证）
    try:
        with open(job, "w") as f:
            f.write(step_path + "\n")
            f.write(dst + "\n")
    except Exception as e:
        return None, "写 JOB 失败: %s" % str(e)[:100]

    # ★★ 白名单最小环境：绝不继承 bat 主控 NX10 的 UGII_*
    _bindir = os.path.dirname(rj)
    _nxroot = os.path.dirname(_bindir)
    env = {}
    for _k in ("SystemRoot", "TEMP", "TMP", "USERPROFILE", "HOMEPATH",
               "COMPUTERNAME", "USERNAME", "NUMBER_OF_PROCESSORS",
               "SYSTEMDRIVE", "COMSPEC", "WINDIR"):
        if _k in os.environ:
            env[_k] = os.environ[_k]
    env["XT2PRT_JOB_FILE"] = job
    env["SPLM_LICENSE_SERVER"] = (r"C:\Program Files (x86)\CAP NX License Servers Lite"
                                  r"\licence.dat")
    # ★ 不设 UGII_*，让 NX2306 自己探测（设了反而加载错 DLL）
    env["PATH"] = (_bindir + os.pathsep + os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "System32")
                   + os.pathsep + os.path.join(os.environ.get("SystemRoot", "C:\\Windows")))
    child_log = os.path.join(_LOGDIR, "nx2306_child_log_%d.log" % os.getpid())

    try:
        import subprocess
        lf = open(child_log, "wb")
        try:
            t0 = time.time()
            proc = subprocess.Popen([rj, child], env=env, stdout=lf,
                                    stderr=subprocess.STDOUT)
            # 轮询等（timeout 600s；NX10 Python 3.3 没有 subprocess.run）
            rc = None
            for _ in range(600):
                rc = proc.poll()
                if rc is not None:
                    break
                time.sleep(1)
            if rc is None:
                try:
                    proc.kill()
                except Exception:
                    pass
                return None, "NX2306 子进程超时 600s"
            w("  · NX2306 子进程结束 rc=%s (%.1fs)" % (rc, time.time() - t0))
        finally:
            try:
                lf.close()
            except Exception:
                pass
    except Exception as e:
        return None, "启动 NX2306 失败: %s: %s" % (type(e).__name__, str(e)[:120])

    if not (os.path.isfile(flag) and os.path.isfile(dst) and os.path.getsize(dst) > 1000):
        return None, "NX2306 未产出 V27 x_t（看 out/nx2306_child_log.txt）"
    try:
        os.remove(flag)
    except Exception:
        pass
    try:
        os.remove(job)
    except Exception:
        pass
    return dst, "OK %.2f MB" % (os.path.getsize(dst) / 1048576.0)


def sew_sheets(part, tag=""):
    """把 part 里的散面片体缝合成整块。返回 (缝合前片体数, 缝合后片体数, 缝后最大面数)"""
    if not SEW_ENABLE:
        return 0, 0, 0
    try:
        sheets = [b for b in list(part.Bodies) if not bool(b.IsSolidBody)]
    except Exception:
        return 0, 0, 0
    n0 = len(sheets)
    if n0 < _SEW_MIN_SHEETS:
        return n0, n0, 0
    try:
        s.Parts.SetWork(part)
    except Exception:
        pass
    try:
        sheets.sort(key=lambda x: len(list(x.GetFaces())))
    except Exception:
        pass
    builder = None
    try:
        builder = part.Features.CreateSewBuilder(NXOpen.Features.Feature.Null)
        builder.Type = NXOpen.Features.SewBuilderTypes.Sheet
        builder.Tolerance = _SEW_TOL
        try:
            builder.OutputMultipleSheets = True    # 允许缝不成一整块（不整块报错）
        except Exception:
            pass
        builder.TargetBodies.Add(sheets[-1])      # 面数最多的当目标
        for x in sheets[:-1]:
            try:
                builder.ToolBodies.Add(x)
            except Exception:
                pass
        builder.CommitFeature()
    except Exception as e:
        w("  ⚠️ 缝合失败（prt 仍可用，只是散面还在）: %s" % str(e)[:140])
        return n0, n0, 0
    finally:
        if builder is not None:
            try:
                builder.Destroy()
            except Exception:
                pass
    try:
        left = [b for b in list(part.Bodies) if not bool(b.IsSolidBody)]
    except Exception:
        left = []
    big = 0
    for b in left:
        try:
            big = max(big, len(list(b.GetFaces())))
        except Exception:
            pass
    return n0, len(left), big


# ---------------------------------------------------------------- 单文件转换
def convert_one(src, out_name, out_dir, idx):
    """转单个文件 → True/False。x_t=NewDisplay+ImportData；step=OpenBaseDisplay+SaveAs"""
    try:
        ext = os.path.splitext(src)[1].lower()
        out_prt = os.path.join(out_dir, out_name + ".prt")
        if os.path.exists(out_prt):
            # ★ 同名输出策略（2026-10-28 新增，默认 archive）
            #   archive(默认)：旧版移到 <目录>\_旧版本\<时间戳>\ → 工作目录只留最新一个同名 prt
            #   keep  (-keep)  ：旧版留着，新文件用 名称_时分秒.prt（老行为）
            #   purge (-purge) ：旧版直接删掉再写（不留历史）
            if OVERWRITE_MODE == "keep":
                out_prt = os.path.join(out_dir, "%s_%s%d.prt"
                                       % (out_name, time.strftime("%H%M%S"), idx))
                w("  ⚠️ 已存在同名输出，改为: %s" % os.path.basename(out_prt))
            elif OVERWRITE_MODE == "purge":
                try:
                    os.remove(out_prt)
                    w("  · 旧版已删除，直接覆盖同名 prt")
                except Exception as e:
                    w("  ⚠️ 旧文件删不掉(%s)，改为时间戳命名" % str(e)[:60])
                    out_prt = os.path.join(out_dir, "%s_%s%d.prt"
                                           % (out_name, time.strftime("%H%M%S"), idx))
            else:
                # archive：同盘 rename，秒级完成；旧版集中到 _旧版本 文件夹，不丢数据
                arch_dir = os.path.join(out_dir, "_旧版本", time.strftime("%Y%m%d_%H%M%S"))
                try:
                    if not os.path.isdir(arch_dir):
                        os.makedirs(arch_dir)
                    shutil.move(out_prt, os.path.join(arch_dir, os.path.basename(out_prt)))
                    w("  · 旧版已归档到: %s" % arch_dir)
                except Exception as e:
                    w("  ⚠️ 归档失败(%s)，改为时间戳命名" % str(e)[:60])
                    out_prt = os.path.join(out_dir, "%s_%s%d.prt"
                                           % (out_name, time.strftime("%H%M%S"), idx))

        # 输出路径含中文 → 先存 ASCII 临时路径，转完搬回
        final_prt = out_prt
        need_move_back = not is_ascii(out_prt)
        if need_move_back:
            tmpdir = os.path.join(tempfile.gettempdir(), "xt2prt")
            if not os.path.isdir(tmpdir):
                os.makedirs(tmpdir)
            out_prt = os.path.join(tmpdir, "dst_%d_%d_%d.prt" % (os.getpid(), int(time.time()), idx))
            w("  ⚠️ 输出路径含中文 → 先存 ASCII 临时路径")

        # ★ STEP 用独立子目录隔离，产物和源都在里面，转完整个目录删掉。
        #   这样既不会污染用户目录，也不会误删 tmp 里其他任务的文件。
        import_path, staged = ascii_stage(src, idx, force=(ext != ".x_t"))
        stage_dir = None
        if staged:
            stage_dir = os.path.dirname(import_path)
        bb_cached = None      # ★ STEP 分支在 close_all 前算好包围盒缓存（Tag 失效问题）
        n_solid = -1          # ★ 实体个数（close_all 后 body Tag 失效，必须提前数）
        comp_tags = []
        try:
            if ext == ".x_t":
                units = None
                for nm in ("Millimeters", "Millimeter", "MM"):
                    try:
                        units = getattr(NXOpen.Part.Units, nm)
                        break
                    except Exception:
                        pass
                if units is None:
                    raise RuntimeError("Part.Units 里找不到毫米单位")
                newpart = s.Parts.NewDisplay(out_prt, units)
                ufs.Ps.ImportData(import_path)          # ★ Parasolid 导入
                # ★ 散面缝合（2026-12-09 新增）：IGES/CATIA 导出的 x_t 常把每个面
                #   留成独立片体（实测 CARCASSE D54：2572 片体、每个只 1 面）。
                #   缝合后 2572 → 57 实体 + 53 片，面面相连。
                _n0, _n1, _big = sew_sheets(newpart, "x_t")
                if _n0 >= _SEW_MIN_SHEETS:
                    w("  · x_t 散面缝合：片体 %d → %d（最大一块 %d 面）"
                      % (_n0, _n1, _big))
                    if _n1:
                        w("    ⚠️ 仍有 %d 个片体缝不上（源 IGES 裁剪面缺陷）" % _n1)
                bodies = list(newpart.Bodies)
                n_solid = count_solid(bodies)
                # ★ 包围盒必须在 close_all() 之前算（Tag 失效问题），x_t 分支以前漏了
                bb_cached = bbox_of(bodies, ufs)
                newpart.Save(NXOpen.BasePart.SaveComponents.TrueValue,
                             NXOpen.BasePart.CloseAfterSave.FalseValue)
                close_all()
            else:
                # ★★★ 优先通道（2026-11-20）：NX2306 导入 STEP 更可靠
                #   NX10 的转换器缝不上某些 CATIA 闭合壳 → 552 单面片体；
                #   NX2306 同一 STEP 得到 43 个完整实体。链路：
                #     NX2306 子进程 → V27 x_t → NX10 ImportData → prt
                #   V27 = NX10 内核，NX10 可读。找不到 NX2306 就降级到下面的 NX10 通道。
                v27_xt = None
                if USE_2306:
                    v27_xt, _msg = convert_step_via_2306(import_path, stage_dir, idx)
                    if v27_xt:
                        w("  · NX2306 优先通道成功: %s" % _msg)
                    else:
                        w("  · NX2306 通道跳过: %s" % _msg)
                        if _FORCE_2306:
                            raise RuntimeError("-2306 指定只走 NX2306，但不可用: %s" % _msg)

                if v27_xt:
                    # V27 x_t → NX10 prt（干净的实体，不需要 Sew）
                    if os.path.exists(out_prt):
                        os.remove(out_prt)
                    newpv = s.Parts.NewDisplay(out_prt, _mm_units())
                    ufs.Ps.ImportData(v27_xt)
                    bodies = list(newpv.Bodies)
                    n_solid = count_solid(bodies)
                    bb_cached = bbox_of(bodies, ufs)
                    w("  · NX2306 V27 通道: %d 实体 / %d 片体"
                      % (n_solid, len(bodies) - n_solid))
                    newpv.Save(NXOpen.BasePart.SaveComponents.TrueValue,
                               NXOpen.BasePart.CloseAfterSave.FalseValue)
                    close_all()
                    try:
                        os.remove(v27_xt)
                    except Exception:
                        pass
                else:
                    # ★★ STEP 双路径（2026-10-29 实测新增）
                    #   普通 STEP：根 part 直接带实体 → SaveAs 即可
                    #   多 PRODUCT STEP（TopSolid/部分 CATIA 导出）：NX 把每个 PRODUCT
                    #   拆成独立 part 写盘，根 part 实体为 0，全在组件里 →
                    #   必须遍历组件树收实体，合并成一个 prt，否则用户目录留上百个 prt
                    p, st = s.Parts.OpenBaseDisplay(import_path)
                    if p is None:
                        raise RuntimeError("OpenBaseDisplay 返回 None（STEP 转换器未装？）")
                    bodies = list(p.Bodies)
                    comp_tags = []
                    if not bodies:
                        try:
                            root = p.ComponentAssembly.RootComponent
                            collect_component_bodies(root, ufs, comp_tags)
                        except Exception as e:
                            w("  ⚠️ 组件树遍历失败: %s" % str(e)[:120])
                        if comp_tags:
                            w("  · 根 part 无实体，从组件里收到 %d 个实体 → 合并成单个 prt"
                              % len(comp_tags))
                    if os.path.exists(out_prt):
                        os.remove(out_prt)

                    if comp_tags:
                        # ⚠️ 顺序铁律：必须在 close_all() 之前导出！
                        #    close_all 会把组件 part 一起关掉，body Tag 立刻失效
                        xt_tmp = os.path.join(stage_dir or tempfile.gettempdir(),
                                              "merge_%d_%d_%d.x_t" % (os.getpid(), int(time.time()), idx))
                        ufs.Ps.ExportData(comp_tags, xt_tmp)
                        close_all()                       # 此时组件已导出，可安全关闭
                        newp2 = s.Parts.NewDisplay(out_prt, _mm_units())
                        ufs.Ps.ImportData(xt_tmp)
                        # ★ 导入后补一次缝合：NX10 的 STEP 转换器会把大板的每个面
                        #   留成独立片体，不缝就是"每个面一个实体"
                        _n0, _n1, _big = sew_sheets(newp2)
                        if _n0 >= _SEW_MIN_SHEETS:
                            w("  · 散面缝合：片体 %d → %d（最大一块 %d 面）"
                              % (_n0, _n1, _big))
                            if _n1:
                                w("    ⚠️ 仍有 %d 个片体缝不上（NX10 导入缺陷），"
                                  "如需实体请用高版本 NX 重转" % _n1)
                        bodies = list(newp2.Bodies)
                        n_solid = count_solid(bodies)
                        # ★ 包围盒必须在 close_all() 之前算：关掉 part 后 Tag 全部失效，
                        #   bbox_of 会静默返回 None（踩过：日志出现「包围盒 None」）
                        bb_cached = bbox_of(bodies, ufs)
                        newp2.Save(NXOpen.BasePart.SaveComponents.TrueValue,
                                   NXOpen.BasePart.CloseAfterSave.FalseValue)
                        try:
                            os.remove(xt_tmp)
                        except Exception:
                            pass
                    else:
                        # ★ 单 part 的 STEP 也可能被转换器拆成散面，导入后补缝
                        _n0, _n1, _big = sew_sheets(p)
                        if _n0 >= _SEW_MIN_SHEETS:
                            w("  · 散面缝合：片体 %d → %d（最大一块 %d 面）"
                              % (_n0, _n1, _big))
                        bodies = list(p.Bodies)
                        n_solid = count_solid(bodies)
                        p.SaveAs(out_prt)
                        bb_cached = bbox_of(bodies, ufs)
                    close_all()
        finally:
            if staged:
                # ★ 删除整个隔离目录（源副本 + NX 拆出来的全部组件 prt + 日志）
                #   目录名唯一（含时间戳+序号），不会碰到别的任务
                if stage_dir and os.path.isdir(stage_dir):
                    try:
                        shutil.rmtree(stage_dir, True)
                    except Exception:
                        pass
                else:
                    try:
                        os.remove(import_path)          # 清理临时源副本
                    except Exception:
                        pass

        # ★ STEP 分支已在 close_all() 之前算好并缓存到 bb_cached（Tag 失效问题）
        bb = bb_cached if bb_cached is not None else bbox_of(bodies, ufs)
        if n_solid >= 0:
            w("  结果 %d 个：实体 %d / 片体 %d | 包围盒 %s"
              % (len(bodies), n_solid, len(bodies) - n_solid,
                 [round(v, 1) for v in bb] if bb else None))
        else:
            w("  结果 %d 个 | 包围盒 %s"
              % (len(bodies), [round(v, 1) for v in bb] if bb else None))
        if len(bodies) == 0:
            w("  ⚠️ 实体数为 0，请人工确认源文件！")

        if need_move_back:
            if os.path.exists(final_prt):
                os.remove(final_prt)
            shutil.move(out_prt, final_prt)
            out_prt = final_prt
        if not os.path.exists(out_prt):
            raise RuntimeError("转换结束但没有生成 prt")

        # ★ 自选输出版本（2026-12-07）：
        #   版本由 bat 的 -v 参数决定【用哪个 NX 直接跑本脚本】，本脚本只记录标签。
        #   ⚠️ 不要试图在本进程内用子进程转存：NX10 持有单座许可，子进程会加载错 DLL 崩溃。
        w("  输出: %s (%d KB)" % (out_prt, os.path.getsize(out_prt) // 1024))
        return True
    except SystemExit:
        raise
    except Exception as e:
        w("  !! 失败: %s" % str(e)[:220])
        try:
            w(traceback.format_exc()[:600])
        except Exception:
            pass
        close_all()
        return False


# ---------------------------------------------------------------- 组装与执行
SELF_WORDS = ("self", "本名", "文件名", "filename", "-self")
self_mode = NAME.strip().lower() in SELF_WORDS


def collect_jobs(src_list):
    """把源文件/目录路径列表展开成 [(文件, 默认输出目录)]"""
    out_jobs = []
    for SOURCE in src_list:
        ext = os.path.splitext(SOURCE)[1].lower()
        if os.path.isfile(SOURCE) and ext in (".x_t", ".step", ".stp"):
            out_jobs.append((SOURCE, os.path.dirname(SOURCE)))
        elif os.path.isdir(SOURCE):
            found = find_3d(SOURCE)
            if not found:
                w("!! 目录里没有 .x_t/.step/.stp: %s" % SOURCE)
                continue
            w("目录 %s 递归找到 %d 个 3D 文件：" % (SOURCE, len(found)))
            for f in found[:15]:
                w("   %s  %s" % (time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(f))), f))
            if len(found) > 15:
                w("   ...（其余 %d 个略）" % (len(found) - 15))
            for f in found:
                out_jobs.append((f, os.path.dirname(f)))
        else:
            w("!! 跳过（不是 3D 文件或路径不存在）: %s" % SOURCE)
    return out_jobs


def run_batch(jobs, label=""):
    """转一批任务；只写批次小结（绝不含 DONE 字样），由最外层统一写 DONE"""
    batch = len(jobs) > 1
    w("待转换 %d 个%s | 命名模式: %s"
      % (len(jobs), ("（" + label + "）") if label else "",
         "文件本名" if (self_mode or batch) else "模号(目录名)"))
    ok_cnt = 0
    fail_cnt = 0
    for i, (src, sdir) in enumerate(jobs, 1):
        base = os.path.splitext(os.path.basename(src))[0]
        out_dir = OUTDIR_ARG if OUTDIR_ARG else sdir
        if OUTDIR_ARG and not os.path.isdir(out_dir):
            os.makedirs(out_dir)

        if self_mode:
            nm = base
        elif NAME:
            nm = NAME if not batch else "%s_%s" % (NAME, base)
        else:
            nm = base if batch else guess_name(sdir)

        w("---- [%d/%d] %s → %s.prt" % (i, len(jobs), os.path.basename(src), nm))
        if convert_one(src, nm, out_dir, i):
            ok_cnt += 1
        else:
            fail_cnt += 1
    w("==== 批次小结: 成功 %d / 失败 %d / 共 %d ====" % (ok_cnt, fail_cnt, len(jobs)))
    return ok_cnt, fail_cnt


def drain_req_dir(qdir):
    """读取并删除目录下所有 *.req（UTF-16 文本，每行一个路径），去重合并"""
    import glob
    paths = []
    for rp in sorted(glob.glob(os.path.join(qdir, "*.req"))):
        for p in read_path_list(rp):
            if p not in paths:
                paths.append(p)
        try:
            os.remove(rp)
        except Exception:
            pass
    return paths


if QUEUE_OPT:
    # ★ 单窗口队列模式：本进程一直在同一个 bat 窗口里循环消费 *.req，
    #   新右键触发只会往目录丢 .req，不会再弹第二个黑窗口。
    if not os.path.isdir(QUEUE_OPT):
        try:
            os.makedirs(QUEUE_OPT)
        except Exception:
            pass
    w("队列模式启动: %s（空闲约 6 秒自动收尾关闭）" % QUEUE_OPT)
    total_ok = 0
    total_fail = 0
    batch_no = 0
    idle_ticks = 0
    t_q0 = time.time()
    while True:
        paths = drain_req_dir(QUEUE_OPT)
        qjobs = collect_jobs(paths) if paths else []
        if qjobs:
            batch_no += 1
            idle_ticks = 0
            okc, flc = run_batch(qjobs, "队列第%d批" % batch_no)
            total_ok += okc
            total_fail += flc
        else:
            idle_ticks += 1
            if idle_ticks == 1:
                w("· 已转完当前文件，等待追加任务（6 秒内无新文件自动关窗）...")
            if idle_ticks >= 4:
                break
        time.sleep(1.5)
    w("==== 队列汇总: 成功 %d / 失败 %d | 总耗时 %.0fs ===="
      % (total_ok, total_fail, time.time() - t_q0))
    w("DONE" if total_ok else "DONE(FAIL)")
    if not total_ok:
        sys.exit(1)
else:
    jobs = collect_jobs(SOURCES)
    if not jobs:
        fail("没有可转换的输入")
    ok_cnt, fail_cnt = run_batch(jobs)
    w("==== 汇总: 成功 %d / 失败 %d / 共 %d | 总耗时 %.0fs ===="
      % (ok_cnt, fail_cnt, len(jobs), time.time() - t0))
    w("DONE" if ok_cnt else "DONE(FAIL)")
    if ok_cnt == 0:
        sys.exit(1)
