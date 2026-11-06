# -*- coding: utf-8 -*-
"""
_test_cleanup_archive.py —— 单元测试：整理历史 prt（cleanup_stale）
（抽取 x_t_to_prt.py 里的真实函数源码执行，避免 import 依赖 NXOpen）

测试数据均为通用占位模号，不含客户件号或现场目录。
"""
import io
import os
import re
import shutil
import tempfile

PY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "x_t_to_prt.py")
src = io.open(PY, encoding="utf-8").read()

m = re.search(r"def cleanup_stale\(dirs\):.*?(?=\nif CLEANUP_STEP:)", src, re.S)
assert m, "没找到 cleanup_stale"
code = m.group(0)

ns = {"os": os, "shutil": shutil, "time": __import__("time"), "re": re}
exec(compile(code, "cleanup_stale_extracted", "exec"), ns)
cleanup_stale = ns["cleanup_stale"]
cleanup_step_junk = ns["cleanup_step_junk"]

root = os.path.join(tempfile.gettempdir(), "_cleanup_test")
if os.path.isdir(root):
    shutil.rmtree(root)
os.makedirs(os.path.join(root, "MOLD-A01"))
os.makedirs(os.path.join(root, "sub", "MOLD-A02"))

# 造样本：正常 prt（不动）、历史时间戳 prt（要被归档）、子目录里的历史 prt
samples = [
    (os.path.join(root, "MOLD-A01"), "MOLD-A01.prt", False),            # 最新版 → 保留
    (os.path.join(root, "MOLD-A01"), "MOLD-A01_143201.prt", True),      # 历史 → 归档
    (os.path.join(root, "MOLD-A01"), "MOLD-A01_1432021.prt", True),     # 历史(带序号) → 归档
    (os.path.join(root, "sub", "MOLD-A02"), "MOLD-A02_101112.prt", True),
    (os.path.join(root, "sub", "MOLD-A02"), "MOLD-A02.prt", False),
]
for d, fn, _ in samples:
    with open(os.path.join(d, fn), "wb") as f:
        f.write(b"x")

n = cleanup_stale([root])
print("归档数量 =", n)

ok = (n == 3)
for d, fn, should_move in samples:
    exists = os.path.exists(os.path.join(d, fn))
    if should_move and exists:
        ok = False
        print("[FAIL] 应被归档却还在原处:", fn)
    if (not should_move) and (not exists):
        ok = False
        print("[FAIL] 不应动却没了:", fn)

# 归档目录结构检查（去重：同一目录在 samples 里可能出现多次）
arch_dirs = set()
for d, _, _ in samples:
    ad = os.path.join(d, "_旧版本")
    if os.path.isdir(ad):
        for root2, sub2, files2 in os.walk(ad):
            for f2 in files2:
                arch_dirs.add(os.path.join(root2, f2))
print("归档到 _旧版本 的文件:", sorted(os.path.basename(x) for x in arch_dirs))
if len(arch_dirs) != 3:
    ok = False
    print("[FAIL] 归档文件数不对")

# 幂等性：再跑一次不应再搬
n2 = cleanup_stale([root])
print("第二次运行归档数量 =", n2, "(应为 0)")
if n2 != 0:
    ok = False
    print("[FAIL] 不幂等")

shutil.rmtree(root, ignore_errors=True)
print("\n结论:", "全部通过" if ok else "存在失败")
