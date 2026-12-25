# -*- coding: utf-8 -*-
r"""
prt_step_to_xt.py —— 把 prt / step 快速转成 Parasolid V27 x_t（最兼容）。

★ 两段进程架构（实测 2026-12-19 定案）：
  1) NX2306 子进程打开源（prt/step 向下兼容都能读）→ 导出当前版本 x_t（临时）
  2) NX10 主进程读入临时 x_t → ufs.Ps.ExportData 导出 V27 x_t（最终）

⚠️ 为什么不用 ParasolidExporter 直接指定 V27（实测踩坑）：
  NX2306 的 ex.ParasolidVersion = Ps270Nx100 **设置不生效**——
  分别设 default / Ps270Nx100 / Ps240Nx80，产物全是 version 35011(V35)。
  唯一可靠拿到 V27 的办法：用 NX10 导出（实测 version 27001）。
  NX10 能读 V35 x_t（实测 82 实体完整），所以两段链路可行。

⚠️ 子进程环境：不继承 bat 主控的 UGII_*（会加载错 DLL），用白名单最小环境。
⚠️ 以 .ok 标记判成功，不看 exit code（NX run_journal 退出码不可信）。

用法：run_journal.exe 本脚本 -args <源prt|step> <输出x_t> [stage1临时x_t]
产出：out/prt_step_to_xt.txt（utf-8）+ <输出x_t>.ok
"""
import os
import sys
import time
import traceback

import NXOpen
import NXOpen.UF

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
if not os.path.isdir(OUT):
    os.makedirs(OUT)

ARGS = list(sys.argv)
if ARGS and str(ARGS[0]).lower().endswith(".py"):
    ARGS = ARGS[1:]
if ARGS and ARGS[0] == "-args":
    ARGS = ARGS[1:]
# ★ -list <UTF-16列表文件>：由 VBS 写入（Unicode 路径），Python 自己读，
#   ⚠️ 不能在 bat 层用 for /f 读 UTF-16（cmd 不支持）
#   ⚠️ run_journal 把 -list 当自己的开关 → 必须写成 -args -list <path>
LIST_FILE = ""
QUEUE_DIR = ""
if ARGS and ARGS[0] == "-list" and len(ARGS) > 1:
    LIST_FILE = ARGS[1]
    ARGS = []
elif ARGS and ARGS[0] == "-queue" and len(ARGS) > 1:
    QUEUE_DIR = ARGS[1]
    ARGS = []

s = NXOpen.Session.GetSession()
try:
    NXVER = str(s.GetEnvironmentVariableValue("UGII_VERSION"))
except Exception:
    NXVER = "?"
LOG = os.environ.get("XT2PRT_XT_LOG") or os.path.join(OUT, "prt_step_to_xt.txt")
if os.path.dirname(LOG) and not os.path.isdir(os.path.dirname(LOG)):
    try:
        os.makedirs(os.path.dirname(LOG))
    except Exception:
        pass
_f = open(LOG, "w", encoding="utf-8", errors="replace")


def close_all():
    try:
        s.Parts.CloseAll(NXOpen.BasePart.CloseModified.CloseModified)
    except Exception:
        try:
            NXOpen.UF.UFSession.GetUFSession().Part.CloseAll()
        except Exception:
            pass


def w(m):
    _f.write(str(m) + "\n")
    _f.flush()


def is_ascii(s):
    try:
        str(s).encode("ascii")
        return True
    except Exception:
        return False


def find_nx2306():
    for drv in ("D:", "C:", "E:", "F:"):
        p = os.path.join(drv + os.sep, "Program Files", "Siemens",
                         "NX2306", "NXBIN", "run_journal.exe")
        if os.path.isfile(p):
            return p
    return None


def stage1(src, tmp_xt):
    """NX2306 子进程：打开源 → 导出当前版本 x_t"""
    rj = find_nx2306()
    if not rj:
        w("!! 找不到 NX2306")
        return False
    script = os.path.join(HERE, "prt_step_stage1.py")
    if not os.path.isfile(script):
        w("!! 缺 prt_step_stage1.py")
        return False
    for p in (tmp_xt, tmp_xt + ".ok"):
        try:
            if os.path.isfile(p):
                os.remove(p)
        except Exception:
            pass

    # 白名单最小环境（不继承主控 UGII_*）
    bindir = os.path.dirname(rj)
    env = {}
    for k in ("SystemRoot", "TEMP", "TMP", "USERPROFILE", "HOMEPATH",
              "COMPUTERNAME", "USERNAME", "NUMBER_OF_PROCESSORS",
              "SYSTEMDRIVE", "COMSPEC", "WINDIR"):
        if k in os.environ:
            env[k] = os.environ[k]
    env["SPLM_LICENSE_SERVER"] = (r"C:\Program Files (x86)\CAP NX License Servers Lite"
                                  r"\licence.dat")
    env["PATH"] = (bindir + os.pathsep +
                   os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "System32") +
                   os.pathsep + os.environ.get("SystemRoot", "C:\\Windows"))

    import subprocess
    t0 = time.time()
    try:
        # ⚠️ cwd 必须设为目标 NX 的 bin 目录：bat 主控把 cwd 切到 NX10\UGII，
        #   子进程若继承该 cwd，NX2306 会从当前目录加载 NX10 的 ugxml.dll → 符号错误崩溃。
        proc = subprocess.Popen([rj, script, "-args", src, tmp_xt], env=env,
                                cwd=bindir,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            out, _ = proc.communicate(timeout=600)
        except subprocess.TimeoutExpired:
            proc.kill()
            w("!! stage1 超时")
            return False
        w("stage1 结束 %.1fs rc=%s" % (time.time() - t0, proc.returncode))
        if out:
            w("stage1 输出尾部: %s" % out.decode("gbk", "replace")[-200:])
    except Exception as e:
        w("!! stage1 启动失败: %s: %s" % (type(e).__name__, str(e)[:150]))
        return False
    if not (os.path.isfile(tmp_xt + ".ok") and os.path.isfile(tmp_xt)):
        w("!! stage1 未产出（看 out/prt_step_stage1.txt）")
        return False
    return True


def convert_one(src, dst):
    w("--- 转换: %s" % src)
    # ★ 先清旧 .ok 标记，避免上次残留让失败被误判成功
    try:
        if os.path.isfile(dst + ".ok"):
            os.remove(dst + ".ok")
    except Exception:
        pass
    if not os.path.isfile(src):
        w("!! 源不存在: %s" % src)
        return
    w("src %.2f MB" % (os.path.getsize(src) / 1048576.0))

    wd_tmp = os.path.join(os.environ.get("TEMP", "."), "xt2prt")
    if not os.path.isdir(wd_tmp):
        try:
            os.makedirs(wd_tmp)
        except Exception:
            pass
    tmp_xt = os.path.join(wd_tmp,
                          "stage1_%d_%d.x_t" % (os.getpid(), int(time.time() * 1000)))
    # ★ 按进程 PID 隔离中转 prt：批量连转或并发跑时，不能共用一个文件名且不关 part
    dst_prt = os.path.join(OUT, "_xt2xt_%d.prt" % os.getpid())
    dst_ok = False
    final_dst = dst
    try:
        # 阶段1
        if not stage1(src, tmp_xt):
            return

        # 阶段2：NX10 读入临时 x_t → 导出 V27
        ufs = NXOpen.UF.UFSession.GetUFSession()
        if os.path.isfile(dst_prt):
            os.remove(dst_prt)
        p = s.Parts.NewDisplay(dst_prt, NXOpen.Part.Units.Millimeters)
        ufs.Ps.ImportData(tmp_xt)
        bs = list(p.Bodies)
        solid = sum(1 for b in bs if bool(b.IsSolidBody))
        w("阶段2 读入 bodies=%d solid=%d" % (len(bs), solid))
        if not bs:
            w("!! 无实体")
            return

        # ⚠️ UF 吃 char*：输出路径含中文会报 "UTF8 data detected"，
        #    必须先存 ASCII 临时路径，再 shutil.move 回目标（同盘秒级）
        if not is_ascii(dst):
            import tempfile
            wd = os.path.join(tempfile.gettempdir(), "xt2prt")
            if not os.path.isdir(wd):
                os.makedirs(wd)
            dst = os.path.join(wd, "v27out_%d_%d.x_t" % (os.getpid(), int(time.time() * 1000)))
            w("输出路径含非ASCII → 先存临时: %s" % dst)
        if os.path.isfile(dst):
            os.remove(dst)
        t0 = time.time()
        ufs.Ps.ExportData([b.Tag for b in bs], dst)
        w("V27 ExportData %.1fs" % (time.time() - t0))
        # ★ 导出完立即关闭 part，下一批文件才能安全复用中转路径
        close_all()
        if not os.path.isfile(dst):
            w("!! 最终 x_t 未生成")
            return
        if dst != final_dst:
            try:
                if os.path.isfile(final_dst):
                    os.remove(final_dst)
                import shutil
                shutil.move(dst, final_dst)
                dst = final_dst
            except Exception as e:
                w("!! 搬回目标失败: %s" % str(e)[:120])
                return
        w("最终产物 %.2f MB" % (os.path.getsize(dst) / 1048576.0))
        import re
        with open(dst, "rb") as f:
            head = f.read(2000)
        m = re.search(rb"version\s+(\d+)", head)
        w("Parasolid version = %s" % (m.group(1).decode() if m else "?"))
        dst_ok = True
    except Exception as e:
        w("!! convert_one 异常: %s" % str(e)[:180])
        w(traceback.format_exc()[:600])
    finally:
        close_all()
        for pth in (tmp_xt, tmp_xt + ".ok", dst_prt):
            try:
                if os.path.isfile(pth):
                    os.remove(pth)
            except Exception:
                pass
    if dst_ok and os.path.isfile(dst):
        try:
            with open(dst + ".ok", "w") as f:
                f.write("OK %d solids V27 by NX10\n" % solid)
        except Exception:
            pass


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


def main():
    w("=== prt/step → V27 x_t ===")
    w("time: %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    w("NX=%s py=%s" % (NXVER, sys.version.split()[0]))
    if QUEUE_DIR:
        import glob
        if not os.path.isdir(QUEUE_DIR):
            try:
                os.makedirs(QUEUE_DIR)
            except Exception:
                pass
        w("队列模式启动: %s（空闲约 6 秒自动结束）" % QUEUE_DIR)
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
            valid = []
            for fp in files:
                if os.path.isfile(fp) and os.path.splitext(fp)[1].lower() in (".prt", ".step", ".stp"):
                    valid.append(fp)
            if valid:
                batch_no += 1
                idle_ticks = 0
                for fp in valid:
                    out_x = os.path.splitext(fp)[0] + ".x_t"
                    convert_one(fp, out_x)
                    if os.path.isfile(out_x + ".ok"):
                        try:
                            os.remove(out_x + ".ok")
                        except Exception:
                            pass
                w("第%d批完成（共 %d 个）" % (batch_no, len(valid)))
            else:
                idle_ticks += 1
                if idle_ticks >= 4:
                    break
            time.sleep(1.5)
        w("队列全部处理完毕")
        return
    if LIST_FILE:
        w("list=%s" % LIST_FILE)
        files = read_utf16_list(LIST_FILE)
        if not files:
            w("!! 列表为空或读不出")
            return
        ok = fail = 0
        for fp in files:
            if not os.path.isfile(fp):
                w("!! 跳过不存在: %s" % fp)
                fail += 1
                continue
            ext = os.path.splitext(fp)[1].lower()
            if ext not in (".prt", ".step", ".stp"):
                w("!! 跳过非 prt/step: %s" % fp)
                fail += 1
                continue
            out = os.path.splitext(fp)[0] + ".x_t"
            before = os.path.isfile(out)
            convert_one(fp, out)
            if os.path.isfile(out + ".ok"):
                ok += 1
                try:
                    os.remove(out + ".ok")
                except Exception:
                    pass
            else:
                fail += 1
        w("")
        w("==== 汇总: 成功 %d / 失败 %d / 共 %d ====" % (ok, fail, ok + fail))
        return
    if len(ARGS) < 2:
        w("!! 需要 <源prt|step> <输出x_t> 或 -list <列表>")
        return
    convert_one(ARGS[0], ARGS[1])


try:
    main()
except Exception:
    w("!! 顶层:\n%s" % traceback.format_exc())
finally:
    w("")
    w("==== DONE ====")
    _f.close()
