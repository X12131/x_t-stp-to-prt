# -*- coding: utf-8 -*-
r"""
prt_step_stage1.py —— 第一阶段（NX2306 跑）：打开 prt/step，导出当前版本 x_t。

为什么需要：NX10 打不开高版本 NX 存的 prt，但 NX2306 能读所有版本。
所以先用 NX2306 打开任意 prt/step 导出 x_t，再交给 NX10 转 V27。

用法：run_journal.exe 本脚本 -args <源prt|step> <临时x_t>
产出：out/prt_step_stage1.txt + <临时x_t>.ok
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

s = NXOpen.Session.GetSession()
try:
    NXVER = str(s.GetEnvironmentVariableValue("UGII_VERSION"))
except Exception:
    NXVER = "?"
LOG = os.path.join(OUT, "prt_step_stage1.txt")
_f = open(LOG, "w", encoding="utf-8", errors="replace")


def w(m):
    _f.write(str(m) + "\n")
    _f.flush()


def collect(comp, depth, acc):
    """遍历组件树收 occurrence（带装配位置），用于多 PRODUCT STEP"""
    if comp is None or depth > 12:
        return
    try:
        proto = comp.Prototype
        if proto is not None:
            for b in list(proto.Bodies):
                try:
                    occ = comp.FindOccurrence(b)
                    acc.append(occ.Tag if occ is not None else b.Tag)
                except Exception:
                    acc.append(b.Tag)
    except Exception:
        pass
    try:
        for k in list(comp.GetChildren()):
            collect(k, depth + 1, acc)
    except Exception:
        pass


def main():
    w("=== stage1 NX2306 打开源 ===")
    w("NX=%s py=%s" % (NXVER, sys.version.split()[0]))
    if len(ARGS) < 2:
        w("!! 需要 <源prt|step> <临时x_t>")
        return
    src, dst = ARGS[0], ARGS[1]
    if not os.path.isfile(src):
        w("!! 源不存在")
        return
    ufs = NXOpen.UF.UFSession.GetUFSession()

    t0 = time.time()
    r = s.Parts.OpenBaseDisplay(src)
    part = r[0] if isinstance(r, tuple) else r
    if part is None:
        w("!! 打不开源")
        return
    try:
        s.Parts.SetWork(part)
        part = s.Parts.Work or s.Parts.Display
    except Exception:
        pass
    w("打开 %.1fs" % (time.time() - t0))

    bs = list(part.Bodies)
    tags = [b.Tag for b in bs]
    if not tags:
        try:
            tags = []
            collect(part.ComponentAssembly.RootComponent, 0, tags)
            w("组件树 tags=%d" % len(tags))
        except Exception as e:
            w("组件树失败: %s" % str(e)[:100])
    if not tags:
        w("!! 无实体")
        return
    solid = sum(1 for b in bs if bool(b.IsSolidBody))
    w("bodies=%d solid=%d export_tags=%d" % (len(bs), solid, len(tags)))

    if os.path.isfile(dst):
        os.remove(dst)
    t0 = time.time()
    ufs.Ps.ExportData(tags, dst)
    w("ExportData %.1fs" % (time.time() - t0))
    if not os.path.isfile(dst):
        w("!! 未产出")
        return
    w("产物 %.2f MB" % (os.path.getsize(dst) / 1048576.0))
    try:
        with open(dst + ".ok", "w") as f:
            f.write("OK %d tags by %s\n" % (len(tags), NXVER))
    except Exception:
        pass


try:
    main()
except Exception:
    w("!! 顶层:\n%s" % traceback.format_exc())
finally:
    w("")
    w("==== DONE ====")
    _f.close()
