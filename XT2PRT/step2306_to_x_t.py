# -*- coding: utf-8 -*-
"""
step2306_to_x_t.py —— 由 x_t_to_prt.py 在 NX2306 进程内调用。
职责：STEP → 组件树收实体 → 当前版本 x_t → 合并到新 part → 导出 Parasolid V27 (Ps270Nx100) x_t。

⚠️ 只由主脚本调用，不单独使用。参数通过环境变量 XT2PRT_JOB_FILE 传递，
   该文件是纯 ASCII 两行：
     第 1 行：源 STEP 路径（必须在 ASCII 临时目录）
     第 2 行：输出 V27 x_t 路径（同上）

为何要两段中转：NX2306 直接导出的当前版本 x_t 是 V36+，NX10 读不了；
必须经 ParasolidExporter.ParasolidVersion = Ps270Nx100（= Parasolid V27 = NX10 内核）导出。

NX2306 API 实测铁律：
  · OpenBaseDisplay 返回单值 Part（不是 (part,status) 元组）
  · Part.Features.CreateSewBuilder 等缝合 API 在 NX2306 正常，但本脚本不需要
  · ParasolidExporter.ExportFrom = DisplayedPart
  · ExportSelectionBlock.SelectionScope = EntirePart
  · ObjectTypes.Solids = True（默认是 False，不设就报"没有有效导出对象"）
  · Enum 名是 DisplayedPart（不是 DisplayPart）
  · run_journal 退出码不可信（实测 3221226505 但产物正常），以标记文件为准
"""
import os
import sys
import time
import traceback

import NXOpen
import NXOpen.UF

_HERE = os.path.dirname(os.path.abspath(__file__))
_OUT = os.path.join(_HERE, "out")
if not os.path.isdir(_OUT):
    os.makedirs(_OUT)
_LOG = os.path.join(_OUT, "step2306_to_xt_log.txt")
_f = open(_LOG, "w")


def w(msg):
    _f.write(str(msg) + "\n")
    _f.flush()


def collect_component_bodies(root_comp, ufs, acc, depth=0, limit=20000):
    r"""
    递归收集组件树里所有【带装配位置】的实体 Tag。

    ⚠️ 2026-12-04 重大 bug 修复（用户反馈"建模全部挤在一块"）：
      旧代码直接收 comp.Prototype.Bodies —— 那是【原型/局部坐标】，
      所有同款零件（回位针/螺丝/顶针）都堆在原点 (X[-15,15] Y[-15,15])，
      完全丢失装配位置。
      正确做法：对每个原型 body 调 comp.FindOccurrence(b) 拿到【occurrence】，
      occurrence 才带组件的 Placement（平移+旋转）。

      实测（11-157 模架 STEP，82 个实体）：
        原型   RETURN_PIN X[-15,15]  Y[-15,15]   ← 全挤原点
        occ    RETURN_PIN X[-82,-52] Y[190,220]  ← 分散到四角，正确
    API 依据：NXOpen.Assemblies.Component.FindOccurrence(NXOpen.NXObject)
    """
    if root_comp is None or depth > 12 or len(acc) >= limit:
        return
    try:
        proto = root_comp.Prototype
        if proto is not None:
            for b in list(proto.Bodies):
                if len(acc) >= limit:
                    break
                # ★ 关键：收 occurrence（带装配位置），不是原型（局部坐标）
                try:
                    occ = root_comp.FindOccurrence(b)
                    tag = occ.Tag if occ is not None else b.Tag
                except Exception:
                    tag = b.Tag          # 找不到 occurrence 就退回原型（聊胜于无）
                acc.append(tag)
    except Exception:
        pass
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


def read_job():
    path = os.environ.get("XT2PRT_JOB_FILE", "")
    if not path or not os.path.isfile(path):
        raise RuntimeError("缺少 XT2PRT_JOB_FILE 或文件不存在: %s" % path)
    with open(path, "r") as f:
        lines = [x.strip() for x in f.read().splitlines() if x.strip()]
    if len(lines) < 2:
        raise RuntimeError("JOB 文件不足两行: %s" % lines)
    return lines[0], lines[1]


def main():
    s = NXOpen.Session.GetSession()
    ufs = NXOpen.UF.UFSession.GetUFSession()
    w("=== NX2306 -> V27 x_t ===")
    w("time: %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    try:
        w("NX=%s py=%s" % (s.GetEnvironmentVariableValue("UGII_VERSION"),
                           sys.version.split()[0]))
    except Exception:
        pass

    src, dst = read_job()
    w("src=%s" % src)
    w("dst=%s" % dst)

    # 1) 打开 STEP
    r = s.Parts.OpenBaseDisplay(src)
    part = r[0] if isinstance(r, tuple) else r
    if part is None:
        raise RuntimeError("OpenBaseDisplay 返回 None")
    s.Parts.SetWork(part)
    part = s.Parts.Work

    tags = [b.Tag for b in list(part.Bodies)]
    w("根 part 直属 body=%d" % len(tags))
    if not tags:
        try:
            root = part.ComponentAssembly.RootComponent
            collect_component_bodies(root, ufs, tags)
        except Exception as e:
            w("组件树失败: %s: %s" % (type(e).__name__, str(e)[:150]))
        w("组件树收到 tag=%d" % len(tags))
    if not tags:
        raise RuntimeError("STEP 里没有实体")

    # 2) 先导出当前版本 x_t，再导入新 part（把分散在组件里的实体合并）
    xt_tmp = dst + ".cur.x_t"
    if os.path.isfile(xt_tmp):
        os.remove(xt_tmp)
    t0 = time.time()
    ufs.Ps.ExportData(tags, xt_tmp)
    w("ExportData 当前版本 %.1fs (%.2f MB)" % (
        time.time() - t0, os.path.getsize(xt_tmp) / 1048576.0 if os.path.isfile(xt_tmp) else -1))

    merged = os.path.join(os.path.dirname(dst), "_merged2306.prt")
    if os.path.isfile(merged):
        os.remove(merged)
    newp = s.Parts.NewDisplay(merged, NXOpen.Part.Units.Millimeters)
    ufs.Ps.ImportData(xt_tmp)
    bodies = list(newp.Bodies)
    solid = sum(1 for b in bodies if bool(b.IsSolidBody))
    w("合并 part: bodies=%d solid=%d sheet=%d" % (len(bodies), solid, len(bodies) - solid))
    if solid == 0:
        raise RuntimeError("NX2306 合并后没有实体")
    s.Parts.SetWork(newp)

    # 3) ParasolidExporter 导出 V27
    if os.path.isfile(dst):
        os.remove(dst)
    ex = s.DexManager.CreateParasolidExporter()
    try:
        ex.OutputFile = dst
        ex.ParasolidVersion = NXOpen.ParasolidExporterParasolidVersionOption.Ps270Nx100
        ex.ExportFrom = NXOpen.ParasolidExporterExportFromOption.DisplayedPart
        ex.ExportSelectionBlock.SelectionScope = NXOpen.ObjectSelectorScope.EntirePart
        ex.ObjectTypes.Solids = True
        ex.FlattenAssembly = True
        t0 = time.time()
        ex.Commit()
        w("ParasolidExporter.Commit %.1fs" % (time.time() - t0))
    finally:
        try:
            ex.Destroy()
        except Exception:
            pass

    if not os.path.isfile(dst):
        raise RuntimeError("V27 x_t 未生成")
    w("产物: %.2f MB" % (os.path.getsize(dst) / 1048576.0))

    # 4) 清理中转文件（合并 prt 与当前版本 x_t）
    for p in (xt_tmp, merged):
        try:
            if os.path.isfile(p):
                os.remove(p)
        except Exception:
            pass

    # 5) 成功标记（主脚本以它为准，不看退出码）
    flag = dst + ".ok"
    with open(flag, "w") as f:
        f.write("OK %d solids\n" % solid)


try:
    main()
except Exception:
    w("!! 失败:\n%s" % traceback.format_exc())
finally:
    w("")
    w("==== DONE ====")
    _f.close()
