# -*- coding: utf-8 -*-
r"""
xt_to_stp.py —— x_t → STP（NX10 journal 脚本，由 XT转STP.bat 调用）

链路（两段，2026-12-21 实测✓）：
  1) NX10 导入 x_t：NewDisplay(毫米) + ufs.Ps.ImportData + 散面缝合 + Save → 临时 prt
  2) step214ug.exe（NX 自带 STEP214 转换器）→ stp

★ 为什么两段：step214ug.exe 只认 .prt（实测给它 .x_t 报
  "Invalid STEP file name. File must have a '.step' or .stp' extension."），
  不能直接吃 x_t；必须先经 NX 导入转成 prt。

用法（由 XT转STP.bat 调）：
  run_journal.exe xt_to_stp.py -args <x_t 或目录> [更多...]
  run_journal.exe xt_to_stp.py -args -list <UTF-16 列表>
  ⚠️ -list 必须写在 -args 之后（run_journal 会把 -list 当自己的开关）
  ⚠️ 输出 = 每个 x_t 旁边的同名 .stp（同名直接覆盖）

产出：out/xt_to_stp_log.txt(utf-8 留档) + out/xt_to_stp_console.txt(gbk，bat 回显)
"""
import os
import sys
import time
import shutil
import traceback

import NXOpen
import NXOpen.UF
import NXOpen.Features

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
if not os.path.isdir(OUT):
    os.makedirs(OUT)
LOG = os.environ.get("XT2PRT_STP_LOG") or os.path.join(OUT, "xt_to_stp_log.txt")
LOGC = os.environ.get("XT2PRT_STP_LOGC") or os.path.join(OUT, "xt_to_stp_console.txt")
for _ld in (os.path.dirname(LOG), os.path.dirname(LOGC)):
    if _ld and not os.path.isdir(_ld):
        try:
            os.makedirs(_ld)
        except Exception:
            pass

_buf = []


def w(m):
    """整段重写日志（utf-8 留档 + gbk 给 bat 的 more 回显）"""
    _buf.append(str(m))
    for enc, path in (("utf-8", LOG), ("gbk", LOGC)):
        try:
            f = open(path, "w", encoding=enc, errors="replace")
            f.write("\n".join(_buf[-600:]) + "\n")
            f.close()
        except Exception:
            pass


# ---------------------------------------------------------------- 参数
ARGS = list(sys.argv)
if ARGS and str(ARGS[0]).lower().endswith(".py"):
    ARGS = ARGS[1:]
if ARGS and ARGS[0] == "-args":
    ARGS = ARGS[1:]

LIST_FILE = ""
QUEUE_DIR = ""
if ARGS and ARGS[0] == "-list" and len(ARGS) > 1:
    LIST_FILE = ARGS[1]
    ARGS = []
elif ARGS and ARGS[0] == "-queue" and len(ARGS) > 1:
    QUEUE_DIR = ARGS[1]
    ARGS = []

s = NXOpen.Session.GetSession()
ufs = NXOpen.UF.UFSession.GetUFSession()

_SEW_MIN_SHEETS = 20      # 与 x_t_to_prt.py 一致：少于这个数不缝（避免误焊正常片体）
_SEW_TOL = 0.01


def is_ascii(x):
    try:
        str(x).encode("ascii")
        return True
    except Exception:
        return False


def read_utf16_list(path):
    """读 VBS 写的 UTF-16 列表（带/不带 BOM 都兼容）"""
    out = []
    for enc in ("utf-16", "utf-16-le", "utf-8", "gbk"):
        try:
            with open(path, "r", encoding=enc) as f:
                out = [x.strip().strip('"') for x in f.read().splitlines() if x.strip()]
            if out:
                break
        except Exception:
            continue
    return out


def close_all():
    try:
        s.Parts.CloseAll(NXOpen.BasePart.CloseModified.CloseModified)
    except Exception:
        try:
            ufs.Part.CloseAll()
        except Exception:
            pass


def mm_units():
    """取毫米单位枚举（NX10 各版本枚举名不一致，逐个试）"""
    for nm in ("Millimeters", "Millimeter", "MM"):
        try:
            return getattr(NXOpen.Part.Units, nm)
        except Exception:
            pass
    raise RuntimeError("Part.Units 里找不到毫米单位")


def sew_sheets(part):
    """把散面片体缝合成整块（与 x_t_to_prt.py 同一实现）。
    返回 (缝合前片体数, 缝合后片体数, 缝后最大面数)"""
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
            builder.OutputMultipleSheets = True
        except Exception:
            pass
        builder.TargetBodies.Add(sheets[-1])
        for x in sheets[:-1]:
            try:
                builder.ToolBodies.Add(x)
            except Exception:
                pass
        builder.CommitFeature()
    except Exception as e:
        w("  ⚠️ 缝合失败（继续按散面导出）: %s" % str(e)[:140])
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


def find_step214ug():
    """找 NX 自带 STEP214 转换器（同 PRT转STP.bat 策略：最新版优先）"""
    for nx in ("NX2306", "NX 12.0", "NX 10.0"):
        for drv in ("D:", "C:", "E:", "F:"):
            p = os.path.join(drv + os.sep, "Program Files", "Siemens", nx,
                             "STEP214UG", "step214ug.exe")
            if os.path.isfile(p):
                return p
    return None


def collect_inputs(args):
    """把文件/目录参数展开成 x_t 文件列表（去重保序）"""
    out = []
    for a in args:
        if os.path.isdir(a):
            for root, dirs, files in os.walk(a):
                for fn in files:
                    if fn.lower().endswith(".x_t"):
                        out.append(os.path.join(root, fn))
        elif os.path.isfile(a):
            if a.lower().endswith(".x_t"):
                out.append(a)
            else:
                w("  [跳过] 不是 .x_t: %s" % a)
        else:
            w("  [跳过] 不存在: %s" % a)
    seen = set()
    res = []
    for p in out:
        k = os.path.normcase(os.path.abspath(p))
        if k not in seen:
            seen.add(k)
            res.append(p)
    return res


def convert_one(src, idx):
    """单个 x_t → stp。返回 True/False"""
    base = os.path.splitext(os.path.basename(src))[0]
    out_dir = os.path.dirname(src)
    out_stp = os.path.join(out_dir, base + ".stp")
    w("")
    w("---- [%d] %s ----" % (idx, os.path.basename(src)))

    # 全程在 ASCII 临时目录工作（UF/step214ug 都吃 char*，中文路径易出问题）
    work = os.path.join(os.environ.get("TEMP", "."), "xt2prt",
                        "xt2stp_%d_%d_%d" % (os.getpid(), int(time.time()), idx))
    if not os.path.isdir(work):
        os.makedirs(work)
    staged = os.path.join(work, "src.x_t")
    try:
        shutil.copy2(src, staged)
        try:
            os.chmod(staged, 0o666)
        except Exception:
            pass
    except Exception as e:
        w("  !! 复制源失败: %s" % str(e)[:120])
        return False

    work_prt = os.path.join(work, "work.prt")
    work_stp = os.path.join(work, "work.stp")

    # ---- 1) x_t → 临时 prt（NX10 导入 + 散面缝合）----
    try:
        p = s.Parts.NewDisplay(work_prt, mm_units())
        ufs.Ps.ImportData(staged)
        bs = list(p.Bodies)
        n0, n1, big = sew_sheets(p)
        if n0 >= _SEW_MIN_SHEETS:
            w("  · 散面缝合: 片体 %d → %d（最大一块 %d 面）" % (n0, n1, big))
        bs2 = list(p.Bodies)
        solid = 0
        for b in bs2:
            try:
                if bool(b.IsSolidBody):
                    solid += 1
            except Exception:
                pass
        w("  · x_t 导入: bodies=%d solid=%d" % (len(bs2), solid))
        if not bs2:
            w("  !! x_t 里没有实体/片体")
            close_all()
            return False
        p.Save(NXOpen.BasePart.SaveComponents.TrueValue,
               NXOpen.BasePart.CloseAfterSave.FalseValue)
        close_all()
    except Exception as e:
        w("  !! x_t 导入失败: %s: %s" % (type(e).__name__, str(e)[:160]))
        try:
            close_all()
        except Exception:
            pass
        return False

    # ---- 2) 临时 prt → stp（step214ug.exe）----
    exe = find_step214ug()
    if not exe:
        w("  !! 找不到 step214ug.exe（NX 的 STEP214UG 转换器）")
        return False
    nxroot = os.path.dirname(os.path.dirname(exe))
    env = dict(os.environ)
    env["UGII_BASE_DIR"] = nxroot
    env["UGII_ROOT_DIR"] = os.path.join(nxroot, "UGII")
    env["PATH"] = os.pathsep.join([
        os.path.join(nxroot, "STEP214UG"),
        os.path.join(nxroot, "NXBIN"),
        os.path.join(nxroot, "UGII"),
        env.get("PATH", ""),
    ])
    if not env.get("SPLM_LICENSE_SERVER"):
        env["SPLM_LICENSE_SERVER"] = (r"C:\Program Files (x86)\CAP NX License Servers Lite"
                                      r"\licence.dat")

    import subprocess
    t0 = time.time()
    try:
        proc = subprocess.Popen([exe, "work.prt", "o=work.stp", "l=step.log"],
                                cwd=work, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            proc.communicate(timeout=300)
        except subprocess.TimeoutExpired:
            proc.kill()
            w("  !! step214ug 超时 300s")
            return False
        w("  · step214ug %.1fs rc=%s" % (time.time() - t0, proc.returncode))
    except Exception as e:
        w("  !! 调 step214ug 失败: %s: %s" % (type(e).__name__, str(e)[:150]))
        return False

    if not os.path.isfile(work_stp):
        w("  !! 未生成 stp（看 %s\\step.log）" % work)
        return False

    # ---- 3) 搬到源文件旁边，同名覆盖 ----
    try:
        if os.path.isfile(out_stp):
            os.remove(out_stp)
        shutil.move(work_stp, out_stp)
    except Exception as e:
        w("  !! 输出 stp 失败: %s" % str(e)[:120])
        return False
    w("  OK → %s (%.2f MB)" % (os.path.basename(out_stp),
                              os.path.getsize(out_stp) / 1048576.0))
    try:
        shutil.rmtree(work, True)
    except Exception:
        pass
    return True


def main():
    w("=== x_t → STP ===")
    w("time: %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    try:
        w("NX=%s py=%s" % (s.GetEnvironmentVariableValue("UGII_VERSION"),
                           sys.version.split()[0]))
    except Exception:
        pass

    if QUEUE_DIR:
        # ★ 单窗口队列：同一进程持续消费 .req，批次小结不含 DONE，最后才写 DONE
        import glob
        if not os.path.isdir(QUEUE_DIR):
            try:
                os.makedirs(QUEUE_DIR)
            except Exception:
                pass
        w("队列模式启动: %s（空闲约 6 秒自动关窗）" % QUEUE_DIR)
        total_ok = 0
        idle_ticks = 0
        batch_no = 0
        while True:
            files = []
            for rp in sorted(glob.glob(os.path.join(QUEUE_DIR, "*.req"))):
                for p in read_utf16_list(rp):
                    if p not in files:
                        files.append(p)
                try:
                    os.remove(rp)
                except Exception:
                    pass
            inputs = collect_inputs(files) if files else []
            if inputs:
                batch_no += 1
                idle_ticks = 0
                ok = fail = 0
                for i, src in enumerate(inputs, 1):
                    if convert_one(src, i):
                        ok += 1
                    else:
                        fail += 1
                total_ok += ok
                w("==== 第%d批小结: 成功 %d / 失败 %d ====" % (batch_no, ok, fail))
            else:
                idle_ticks += 1
                if idle_ticks == 1:
                    w("· 等待追加任务（6 秒内无新文件自动关窗）...")
                if idle_ticks >= 4:
                    break
            time.sleep(1.5)
        w("==== 队列全部结束: 成功 %d ====" % total_ok)
        w("DONE" if total_ok else "DONE(FAIL)")
        return

    if LIST_FILE:
        w("list=%s" % LIST_FILE)
        files = read_utf16_list(LIST_FILE)
    else:
        files = ARGS

    inputs = collect_inputs(files)
    if not inputs:
        w("没有可转换的 x_t 输入")
        w("DONE(FAIL)")
        return

    w("待转换 %d 个" % len(inputs))
    ok = fail = 0
    for i, src in enumerate(inputs, 1):
        if convert_one(src, i):
            ok += 1
        else:
            fail += 1
    w("")
    w("==== 汇总: 成功 %d / 失败 %d / 共 %d ====" % (ok, fail, len(inputs)))
    w("DONE" if ok else "DONE(FAIL)")


try:
    main()
except Exception:
    w("!! 顶层异常:\n%s" % traceback.format_exc())
finally:
    w("")
    w("==== END ====")
