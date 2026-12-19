# -*- coding: utf-8 -*-
r"""
验证修复产物：回位针/螺丝是否分散到正确位置（不再挤在原点）。
对比诊断里的 occurrence 期望值：
  RETURN_PIN 第一个 X[-82,-52] Y[190,220] Z[-165,-50]
  SOCKET_HEAD_CAP_SCREW 第一个 X[-106,-90] Y[205,221] Z[-189.2,-149.2]
产出：out/verify_occfix.txt (utf-8)
"""
import os
import NXOpen
import NXOpen.UF

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "out", "verify_occfix.txt")
_f = open(LOG, "w", encoding="utf-8", errors="replace")


def w(m):
    _f.write(str(m) + "\n")
    _f.flush()


s = NXOpen.Session.GetSession()
u = NXOpen.UF.UFSession.GetUFSession()
path = os.path.join(HERE, "out", "fix_out", "occfix.prt")
r = s.Parts.OpenBaseDisplay(path)
part = r[0] if isinstance(r, tuple) else r
w("打开=%s" % (part is not None))
if part is None:
    w("==== DONE ====")
    _f.close()
    raise SystemExit

bs = list(part.Bodies)
sol = sum(1 for b in bs if bool(b.IsSolidBody))
w("bodies=%d solid=%d" % (len(bs), sol))

# 按名字分组统计
groups = {}
for b in bs:
    nm = b.Name
    base = nm.split(".")[0]
    try:
        v = [float(t) for t in u.ModlGeneral.AskBoundingBox(b.Tag)]
    except Exception:
        continue
    groups.setdefault(base, []).append((nm, v))

w("")
w("==== 关键件位置核对（occurrence 修复后应分散）====")
for key in ("RETURN_PIN_M-RPN", "SOCKET_HEAD_CAP_SCREW", "EPJ-L_STRAIGHT_EJECTOR_PINS#1", "ES_PLATE", "FS_PLATE"):
    items = groups.get(key, [])
    w("")
    w("%s: %d 个" % (key, len(items)))
    for nm, v in items[:6]:
        w("  %-38s X[%7.1f,%7.1f] Y[%7.1f,%7.1f] Z[%7.1f,%7.1f]"
          % (nm[:38], v[0], v[3], v[1], v[4], v[2], v[5]))

# 判断"是否挤在原点"：统计 X 中心落在 [-15,15] 且 Y 中心落在 [-15,15] 的实体数
near_origin = 0
for b in bs:
    try:
        v = [float(t) for t in u.ModlGeneral.AskBoundingBox(b.Tag)]
        cx = (v[0] + v[3]) / 2
        cy = (v[1] + v[4]) / 2
        if abs(cx) < 15 and abs(cy) < 15:
            near_origin += 1
    except Exception:
        pass
w("")
w("中心落在原点 ±15mm 内的实体数 = %d / %d" % (near_origin, len(bs)))
w("（旧 bug 版本大量零件会挤这里；修复后应很少）")
w("")
w("==== 全部 82 实体包围盒（前 30）====")
allb=[]
for b in bs:
    try:
        v=[float(t) for t in u.ModlGeneral.AskBoundingBox(b.Tag)]
        allb.append(v)
    except Exception: pass
allb.sort(key=lambda v:(v[2],v[0],v[1]))
for v in allb[:30]:
    w("  X[%7.1f,%7.1f] Y[%7.1f,%7.1f] Z[%7.1f,%7.1f]" % (v[0],v[3],v[1],v[4],v[2],v[5]))
w("")
w("==== DONE ====")
_f.close()
