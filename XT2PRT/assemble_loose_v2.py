# -*- coding: utf-8 -*-
r"""
副模一组装 v2：修正方铁左右布局（真实模架结构）

★ 与 v1 的区别（v1 是简易堆叠，方铁叠在针板上下，错误）：
  v2 按模架规则：方铁在底板与B板之间，左右各一块；顶针板/背板夹在两块方铁之间，
  方铁顶面顶住B板底面，中间留出顶针活动空间。

实测尺寸（来自 bbox）：
  底板 008     X[-350,350] Y[-485,485] Z[-40,0]    厚40
  方铁 040/042 X[-60,55]   Y[-485,485] Z[0,98.1]   厚98.1
  顶针背板006  X[-47,47]   Y[-370,370] Z[-20,0]    厚20
  顶针板007    X[-47,47]   Y[-467,467] Z[-25,0]    厚25
  B板003       X[-310,310] Y[-485,485] Z[-102.9,0] 厚102.9
  A板002       X[-310,310] Y[-485,485] Z[-67.3,0]  厚67.3
  面板001      X[-350,350] Y[-485,485] Z[-40,0]    厚40

目标 Z 布局（从下往上）：
  底板     [0, 40]
  方铁左右 [40, 138.1]      ← 98.1 高
  顶针背板 [40, 60]         ← 夹在方铁之间，贴底板
  顶针板   [60, 85]         ← 贴背板上方，与方铁同层
  B板      [138.1, 241]     ← 压在方铁顶面
  A板      [241, 308.3]
  面板     [308.3, 348.3]

方铁 X 布局：顶针板 X[-47,47] 宽94；方铁宽115 →
  左方铁 [-162,-47]（平移 -102），右方铁 [47,162]（平移 +107）

产出：E:\2026\新建文件夹\副模一_组装.prt（NX2306格式）
日志：out/assembly_v2.txt
"""
import os
import time
import traceback

import NXOpen
import NXOpen.UF

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
if not os.path.isdir(OUT):
    os.makedirs(OUT)
LOG = os.path.join(OUT, "assembly_v2.txt")
_f = open(LOG, "w", encoding="utf-8", errors="replace")


def w(msg):
    _f.write(str(msg) + "\n")
    _f.flush()


def bbox_of(bodies, ufs):
    xmin = ymin = zmin = 1e30
    xmax = ymax = zmax = -1e30
    ok = 0
    for b in bodies:
        try:
            v = [float(t) for t in ufs.ModlGeneral.AskBoundingBox(b.Tag)]
            xmin = min(xmin, v[0]); ymin = min(ymin, v[1]); zmin = min(zmin, v[2])
            xmax = max(xmax, v[3]); ymax = max(ymax, v[4]); zmax = max(zmax, v[5])
            ok += 1
        except Exception:
            pass
    return [xmin, ymin, zmin, xmax, ymax, zmax] if ok else None


def mat4(dx, dy, dz):
    """4x4 行主序平移矩阵（UF TransformEntities 要 16 个 float）"""
    return [1.0, 0.0, 0.0, dx,
            0.0, 1.0, 0.0, dy,
            0.0, 0.0, 1.0, dz,
            0.0, 0.0, 0.0, 1.0]


def main():
    s = NXOpen.Session.GetSession()
    ufs = NXOpen.UF.UFSession.GetUFSession()
    w("=== 副模一组装 v2（方铁左右布局）===")
    w("time: %s" % time.strftime("%Y-%m-%d %H:%M:%S"))

    src_dir = r"E:\2026\新建文件夹"
    out_prt = os.path.join(src_dir, "副模一_组装.prt")
    if os.path.isfile(out_prt):
        os.remove(out_prt)

    # (文件, 说明, dx, dz目标Zmin)
    # dx/dz 由实测 bbox 算出，见模块 docstring
    stack = [
        ("008_placa_base_inferior_MODEL-56.x_t", "底板(动模座板)", 0.0, 0.0),
        ("040_calço.x_t", "方铁L", -102.0, 40.0),
        ("042_calço.x_t", "方铁R", 107.0, 40.0),
        ("006_contra_placa_extratora_006_CONTRA_PLACA_EXTRATORA-NONE-C0-22.x_t", "顶针背板", 0.0, 40.0),
        ("007_placa_extratora_MODEL-23.x_t", "顶针板", 0.0, 60.0),
        ("003_porta_cavidade_inferior_MODEL-21.x_t", "B板(型芯)", 0.0, 138.1),
        ("002_porta_cavidade_superior_MODEL-40.x_t", "A板(型腔)", 0.0, 241.0),
        ("001_placa_base_superior_MODEL-26.x_t", "面板(定模座板)", 0.0, 308.3),
    ]

    p = s.Parts.NewDisplay(out_prt, NXOpen.Part.Units.Millimeters)
    s.Parts.SetWork(p)
    w("")
    w("%-4s %-14s %-26s %-9s %-9s"
      % ("层", "说明", "原Z[min,max]", "平移X", "平移Z"))

    for i, (fn, desc, dx, target_zmin) in enumerate(stack):
        src = os.path.join(src_dir, fn)
        if not os.path.isfile(src):
            w("!! 缺: %s" % fn)
            continue
        before_tags = set(b.Tag for b in p.Bodies)
        try:
            ufs.Ps.ImportData(src)
        except Exception as e:
            w("!! 导入失败 %s: %s" % (fn, str(e)[:100]))
            continue
        new_bodies = [b for b in p.Bodies if b.Tag not in before_tags]
        if not new_bodies:
            w("!! 无新实体: %s" % fn)
            continue
        bb = bbox_of(new_bodies, ufs)
        if not bb:
            continue
        dz = target_zmin - bb[2]
        try:
            ufs.Modl.TransformEntities(len(new_bodies),
                                       [b.Tag for b in new_bodies], mat4(dx, 0.0, dz))
        except Exception as e:
            w("!! 变换失败 %s: %s" % (fn, str(e)[:100]))
            continue
        w("%-4d %-14s [%7.1f,%7.1f] %-9.1f %-9.1f"
          % (i+1, desc, bb[2], bb[5], dx, dz))

    p.Save(NXOpen.BasePart.SaveComponents.TrueValue,
           NXOpen.BasePart.CloseAfterSave.FalseValue)
    w("")
    w("输出: %s" % out_prt)
    w("大小: %.2f MB" % (os.path.getsize(out_prt)/1048576.0 if os.path.isfile(out_prt) else -1))

    # 回读装配后各实体的 XYZ 范围（注意：TransformEntities 是异步的，
    # 这里在同一 session 里紧接着读可能还是旧值，仅作参考）
    w("")
    w("==== 装配后各实体范围（同 session 回读，仅参考）====")
    for b in p.Bodies:
        try:
            v = [float(t) for t in ufs.ModlGeneral.AskBoundingBox(b.Tag)]
            w("  X[%7.1f,%7.1f] Y[%7.1f,%7.1f] Z[%6.1f,%6.1f]"
              % (v[0], v[3], v[1], v[4], v[2], v[5]))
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
