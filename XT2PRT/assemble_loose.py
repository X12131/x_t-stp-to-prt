# -*- coding: utf-8 -*-
r"""
把 E:\2026\新建文件夹 的 x_t 散件按模架顺序组装成单个 prt（多实体）。

★ 先量后改（项目纪律8）：NX 的 TransformEntities 后立刻读几何是旧值，
  所以先量所有板的 bbox，算好平移量，再一次性变换。

Z 叠放规则（从下往上，动模→定模）：
  底板(008, 40) → 方铁(040/042, 98) → 顶针背板(006, 20) → 顶针板(007, 25)
  → B板(003, 103) → A板(002, 67) → 面板(001, 40)
每块板按 bbox 的 zmin 对齐到当前累计高度（即板的底面贴到下一层的顶面）。

⚠️ 这些 x_t 是同一装配坐标系导出的散件（XY 对称于原点，导柱孔已验证对齐），
   所以 XY 不动，只调 Z。翻转（A组翻180°）在这里【不做】——
   因为导柱孔已经在正确 XY 位置，翻转反而会破坏对位；摆正留给后续 CAM 工序。

产出：out/assembly_preview.txt + E:\2026\新建文件夹\副模一_组装预览.prt (NX2306格式)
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
LOG = os.path.join(OUT, "assembly_preview.txt")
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


def translation_matrix(dx, dy, dz):
    """4x4 行主序（UF TransformEntities 要 16 个 float）"""
    return [1.0, 0.0, 0.0, dx,
            0.0, 1.0, 0.0, dy,
            0.0, 0.0, 1.0, dz,
            0.0, 0.0, 0.0, 1.0]


def main():
    s = NXOpen.Session.GetSession()
    ufs = NXOpen.UF.UFSession.GetUFSession()
    w("=== 散件组装预览（副模一）===")
    w("time: %s" % time.strftime("%Y-%m-%d %H:%M:%S"))

    src_dir = r"E:\2026\新建文件夹"
    out_prt = os.path.join(src_dir, "副模一_组装预览.prt")
    if os.path.isfile(out_prt):
        os.remove(out_prt)

    # 副模一的件（按动模→定模顺序）
    # (文件名, 说明)
    stack = [
        ("008_placa_base_inferior_MODEL-56.x_t", "底板(动模座板)"),
        ("040_calço.x_t", "方铁1"),
        ("042_calço.x_t", "方铁2"),
        ("006_contra_placa_extratora_006_CONTRA_PLACA_EXTRATORA-NONE-C0-22.x_t", "顶针背板"),
        ("007_placa_extratora_MODEL-23.x_t", "顶针板"),
        ("003_porta_cavidade_inferior_MODEL-21.x_t", "B板(型芯)"),
        ("002_porta_cavidade_superior_MODEL-40.x_t", "A板(型腔)"),
        ("001_placa_base_superior_MODEL-26.x_t", "面板(定模座板)"),
    ]

    p = s.Parts.NewDisplay(out_prt, NXOpen.Part.Units.Millimeters)
    s.Parts.SetWork(p)
    z_cursor = 0.0
    w("")
    w("%-4s %-46s %-14s %-10s %-10s %-8s"
      % ("层", "零件", "说明", "原Zmin", "目标Zmin", "平移"))

    for i, (fn, desc) in enumerate(stack):
        src = os.path.join(src_dir, fn)
        if not os.path.isfile(src):
            w("!! 缺文件: %s" % fn)
            continue
        before = list(p.Bodies)
        before_tags = set(b.Tag for b in before)
        try:
            ufs.Ps.ImportData(src)
        except Exception as e:
            w("!! 导入失败 %s: %s" % (fn, str(e)[:120]))
            continue
        after = list(p.Bodies)
        new_bodies = [b for b in after if b.Tag not in before_tags]
        if not new_bodies:
            w("!! 没有新实体: %s" % fn)
            continue
        bb = bbox_of(new_bodies, ufs)
        if not bb:
            w("!! 无 bbox: %s" % fn)
            continue
        dz = z_cursor - bb[2]            # 把该件的 Zmin 抬到 z_cursor
        mat = translation_matrix(0.0, 0.0, dz)
        try:
            ufs.Modl.TransformEntities(len(new_bodies),
                                       [b.Tag for b in new_bodies], mat)
        except Exception as e:
            w("!! 变换失败 %s: %s" % (fn, str(e)[:120]))
            continue
        new_zmax = bb[5] + dz
        z_cursor = new_zmax
        w("%-4d %-46s %-14s %-10.1f %-10.1f %-8.1f"
          % (i+1, fn[:46], desc, bb[2], bb[2]+dz, dz))

    # 存盘
    p.Save(NXOpen.BasePart.SaveComponents.TrueValue,
           NXOpen.BasePart.CloseAfterSave.FalseValue)
    w("")
    w("输出: %s" % out_prt)
    w("输出大小: %.2f MB" % (os.path.getsize(out_prt)/1048576.0 if os.path.isfile(out_prt) else -1))
    w("总高度: %.1f mm" % z_cursor)

    # 回读核对：每个实体的 Z 范围
    w("")
    w("==== 装配后各实体 Z 范围（核对是否逐层贴合）====")
    for b in p.Bodies:
        try:
            v = [float(t) for t in ufs.ModlGeneral.AskBoundingBox(b.Tag)]
            w("  %-42s Z[%.1f, %.1f]  X[%.1f,%.1f] Y[%.1f,%.1f]"
              % (b.Name[:42], v[2], v[5], v[0], v[3], v[1], v[4]))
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
