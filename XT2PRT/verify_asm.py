# -*- coding: utf-8 -*-
import os
import NXOpen
import NXOpen.UF

LOG = r"C:\Users\Administrator\WorkBuddy\2026-09-15-15-08-43\XT2PRT\out\verify_asm.txt"
_f = open(LOG, "w", encoding="utf-8", errors="replace")
s = NXOpen.Session.GetSession()
u = NXOpen.UF.UFSession.GetUFSession()
path = r"E:\2026\新建文件夹\副模一_组装预览.prt"
r = s.Parts.OpenBaseDisplay(path)
part = r[0] if isinstance(r, tuple) else r
_f.write("打开=%s\n" % (part is not None))
if part is not None:
    bs = list(part.Bodies)
    sol = sum(1 for b in bs if bool(b.IsSolidBody))
    zmin, zmax = 1e30, -1e30
    for b in bs:
        bb = [float(t) for t in u.ModlGeneral.AskBoundingBox(b.Tag)]
        zmin = min(zmin, bb[2])
        zmax = max(zmax, bb[5])
    _f.write("bodies=%d solid=%d 总Z=%.1f..%.1f\n" % (len(bs), sol, zmin, zmax))
_f.write("==== DONE ====\n")
_f.close()
