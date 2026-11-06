# -*- coding: utf-8 -*-
"""
_test_list_read.py —— 单元测试：x_t_to_prt.py 里的 read_path_list 是否能正确读回 Unicode 路径
（把 py 里的真实函数源码抽出来 exec，避免整个脚本 import 依赖 NXOpen）

测试数据均为通用占位名，不含任何客户件号或现场目录。
"""
import io
import os
import re
import tempfile

PY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "x_t_to_prt.py")
src = io.open(PY, encoding="utf-8").read()

# 抽取 read_path_list 函数源码
m = re.search(r"def read_path_list\(path\):.*?(?=\n\nif LIST_OPT:)", src, re.S)
assert m, "没找到 read_path_list 函数"
code = m.group(0)

ns = {}
exec(compile(code, "read_path_list_extracted", "exec"), ns)
read_path_list = ns["read_path_list"]

BASE = os.path.join("X:\\", "sample")
# 泰文 + 空格：模拟 cmd.exe GBK 命令行无法表示的非 ASCII 路径
THAI = os.path.join(BASE, "\u0e41\u0e1a\u0e1a\u0e17\u0e14\u0e2a\u0e2d\u0e1a 1 Kg.step")
SPACE = os.path.join(BASE, "带 空格 的 文件.step")
ASCII = os.path.join(BASE, "sample_001.x_t")

tmp = tempfile.gettempdir()
cases = [
    ("utf-16-le + BOM", THAI, "utf-16"),
    ("utf-8", SPACE, "utf-8"),
    ("gbk", ASCII, "gbk"),
]

ok = True
for label, path, enc in cases:
    lst = os.path.join(tmp, "_lst_test.txt")
    with io.open(lst, "w", encoding=enc) as f:
        f.write(path + "\r\n")
    got = read_path_list(lst)
    # 判定：条数正确 + 内容逐字符一致（存在性只对真实存在的文件检查）
    good = (len(got) == 1 and got[0] == path)
    if good and os.path.exists(path):
        good = os.path.exists(got[0])
    ok = ok and good
    print("[%s] %-16s -> %s" % ("PASS" if good else "FAIL", label,
                                got[0] if got else "(empty)"))
    if not good:
        print("    期望: %s" % path)
    os.remove(lst)

# 多行 + 引号 + 空行
lst = os.path.join(tmp, "_lst_multi.txt")
with io.open(lst, "w", encoding="utf-16") as f:
    f.write('"%s"\r\n\r\n%s\r\n' % (THAI, ASCII))
got = read_path_list(lst)
good = (len(got) == 2 and got[0] == THAI and got[1] == ASCII)
ok = ok and good
print("[%s] 多行/引号/空行 -> %d 条" % ("PASS" if good else "FAIL", len(got)))
os.remove(lst)

print("\n结论:", "全部通过" if ok else "存在失败")
