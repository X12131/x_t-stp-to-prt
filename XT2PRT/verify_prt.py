# -*- coding: utf-8 -*-
"""
verify_prt.py —— 闭环验证：用 NX10 重新打开转换产物，统计实体数
================================================================
目的：证明 x_t_to_prt.py 转出的 prt 是合法、可读的 NX10 部件。
      （NX10 存的 prt = NX10 格式，NX11/12/2306 向下兼容可开；
        这正是"让旧版本也能打开"的核心保证。）
"""
import sys
import os

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()
OUT = os.path.join(HERE, "out", "verify_report.txt")
if not os.path.isdir(os.path.dirname(OUT)):
    os.makedirs(os.path.dirname(OUT))

_lines = []


def w(x):
    _lines.append(str(x))
    try:
        f = open(OUT, "w", encoding="utf-8")
        f.write("\n".join(_lines) + "\n")
        f.close()
    except Exception:
        pass


import NXOpen
import NXOpen.UF

s = NXOpen.Session.GetSession()
ufs = NXOpen.UF.UFSession.GetUFSession()
w("==== NX10 回读验证 ====")
try:
    w("NX 版本: %s" % s.GetEnvironmentVariableValue("UGII_VERSION"))
except Exception:
    pass

TARGETS = [
    os.path.join(HERE, "out", "test", "TEST_XT_S1.prt"),
    os.path.join(HERE, "out", "test", "TEST_DIR_SAMPLE.prt"),
    os.path.join(HERE, "out", "test", "TEST_STP_SAMPLE.prt"),
]

ok = 0
for t in TARGETS:
    if not os.path.exists(t):
        w("SKIP | %s | 文件不存在" % os.path.basename(t))
        continue
    try:
        # ⚠️ Parts.Open 返回 (part, loadStatus) 元组
        p, st = s.Parts.Open(t)
        n = len(list(p.Bodies))
        bb = None
        for b in p.Bodies:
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
        w("OK   | %-24s | %d 实体 | 包围盒 %s" %
          (os.path.basename(t), n, [round(v, 1) for v in bb] if bb else None))
        ok += 1
    except Exception as e:
        w("FAIL | %-24s | %s: %s" % (os.path.basename(t), type(e).__name__, str(e)[:180]))

w("")
w("回读成功 %d / %d" % (ok, len(TARGETS)))
w("==== DONE ====")
