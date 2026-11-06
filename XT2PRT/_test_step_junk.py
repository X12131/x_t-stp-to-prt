# -*- coding: utf-8 -*-
"""
_test_step_junk.py —— 单元测试：清理 NX 从 STEP 拆出来的组件 prt（cleanup_step_junk）

背景：多 PRODUCT 的 STEP（TopSolid / 部分 CATIA 导出）在 NX 里打开时，
每个 PRODUCT 被拆成一个独立 part 写到源文件旁边，文件名是纯数字
（1.prt / 2.prt / … / 132.prt）加 Assem1.prt。一次能刷出上百个。

验收点：
  1) 纯数字名 .prt  → 归档
  2) AssemN.prt      → 归档（Assem.prt 无数字也算）
  3) 真实模号 prt（MOLD-A01CF / A130D / 含中文）→ 必须保留
  4) 时间戳历史 prt（MOLD-A01_143201.prt）→ 本函数不动（交给 cleanup_stale）
  5) 幂等：再跑一次归档数 = 0
"""
import io
import os
import re
import shutil
import tempfile

PY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "x_t_to_prt.py")
src = io.open(PY, encoding="utf-8").read()

m = re.search(r"def cleanup_stale\(dirs\):.*?(?=\nif CLEANUP_STEP:)", src, re.S)
assert m, "没找到 cleanup_stale / cleanup_step_junk"
ns = {"os": os, "shutil": shutil, "time": __import__("time"), "re": re,
      "w": lambda x: None}          # 抽出的函数内部会调 w() 打日志，测试里空实现
exec(compile(m.group(0), "cleanup_extracted", "exec"), ns)
cleanup_step_junk = ns["cleanup_step_junk"]

root = os.path.join(tempfile.gettempdir(), "_step_junk_test")
if os.path.isdir(root):
    shutil.rmtree(root)
os.makedirs(root)

# (文件名, 是否应被归档) —— 全部为通用占位模号，非客户件号
samples = [
    ("1.prt", True),
    ("2.prt", True),
    ("132.prt", True),
    ("Assem1.prt", True),
    ("Assem.prt", True),
    # ---- 以下必须保留 ----
    ("MOLD-A01CF.prt", False),      # 真实模号
    ("A130D.prt", False),           # 数字结尾但前面有字母
    ("MOLD-A01_143201.prt", False), # 时间戳历史版（交给 cleanup_stale）
    ("A板.prt", False),             # 中文名
    ("M02-20260401.prt", False),    # 纯数字夹在中间
]
for fn, _ in samples:
    with open(os.path.join(root, fn), "wb") as f:
        f.write(b"x")

n = cleanup_step_junk([root])
print("归档数量 =", n, "(应为 5)")

ok = (n == 5)
for fn, should_move in samples:
    exists = os.path.exists(os.path.join(root, fn))
    if should_move and exists:
        ok = False
        print("[FAIL] 应被归档却还在原处:", fn)
    if (not should_move) and (not exists):
        ok = False
        print("[FAIL] 不应动却没了:", fn)

# 归档目录结构
arch_root = os.path.join(root, "_旧版本")
found = []
if os.path.isdir(arch_root):
    for r2, s2, f2 in os.walk(arch_root):
        for x in f2:
            found.append(x)
print("归档后剩在原目录:", sorted(x for x in os.listdir(root) if x != "_旧版本"))
print("归档文件:", sorted(found))
if len(found) != 5:
    ok = False
    print("[FAIL] 归档文件数不对")

# 幂等
n2 = cleanup_step_junk([root])
print("第二次运行归档数量 =", n2, "(应为 0)")
if n2 != 0:
    ok = False
    print("[FAIL] 不幂等")

# 不存在的目录不应崩
try:
    cleanup_step_junk([os.path.join(root, "not_exist")])
except Exception as e:
    ok = False
    print("[FAIL] 传不存在目录时崩溃:", e)

shutil.rmtree(root, ignore_errors=True)
print("\n结论:", "全部通过" if ok else "存在失败")
