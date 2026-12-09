# -*- coding: utf-8 -*-
"""验证缝合产物 iges_sewn.prt 能被 NX10 正常打开，统计实体/片体。"""
import os
import NXOpen
import NXOpen.UF

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "out", "verify_igessew.txt")
_f = open(LOG, "w", encoding="utf-8", errors="replace")
s = NXOpen.Session.GetSession()
u = NXOpen.UF.UFSession.GetUFSession()
path = os.path.join(HERE, "out", "igessew", "iges_sewn.prt")
r = s.Parts.OpenBaseDisplay(path)
part = r[0] if isinstance(r, tuple) else r
_f.write("打开=%s\n" % (part is not None))
if part is not None:
    bs = list(part.Bodies)
    solid = sum(1 for b in bs if bool(b.IsSolidBody))
    sheet = len(bs) - solid
    big = []
    for b in bs:
        try:
            big.append((len(list(b.GetFaces())), bool(b.IsSolidBody)))
        except Exception:
            pass
    big.sort(reverse=True)
    _f.write("bodies=%d solid=%d sheet=%d\n" % (len(bs), solid, sheet))
    _f.write("最大几块(面数,是否实体): %s\n" % big[:8])
_f.write("==== DONE ====\n")
_f.close()
