# XT2PRT —— NX 图纸批量格式转换工具

把供应商发来的 `.x_t` / `.step` / `.stp` 转成 **NX10 格式的 `.prt`**（旧版本 NX 也能打开），
以及把 `.prt` 反向导出成 `.stp`。全部是**拖放式操作**，不需要打开 NX 图形界面。

---

## 为什么固定用 NX10 出 prt

NX 的 `.prt` **只向下兼容**：高版本保存的 prt，低版本打不开。
所以最终输出固定走 NX10；而 `prt → stp` 没有这个顾虑，
自动挑本机**最新版** NX（NX2306 → NX12 → NX10），因为 NX10 打不开新版 prt。

### STEP 导入优先用 NX2306（2026-11-20 新增）

NX10 自带的 STEP 转换器（ST-DEVELOPER v16 / 2014）缝不上某些 CATIA AP214 闭合壳，
会把每个面留成独立片体。所以现在 **STEP / STP 源优先走 NX2306 导入**：

```
STEP → NX2306 子进程导入（得到完整实体）
     → ParasolidExporter 导出 V27 x_t（Parasolid V27 = NX10 内核）
     → NX10 ImportData → 输出 prt
```

实测同一个问题文件：**NX2306 通道 43 实体 / 0 片体**（NX10 直转是 40 实体 + 552 片体，
缝合后仍剩 22 片体）。

- 本机**装了 NX2306**：自动走这条通道，输出的是干净实体；
- **没装 NX2306**：自动降级到原来的 NX10 通道（含散面缝合），工具照样能用；
- `x_t` 源本来就不需要 NX2306，始终直接由 NX10 导入；
- 如果只想强制某一种，用 `-no2306`（强制 NX10）或 `-2306`（只走 NX2306，不可用就报错）。

NX2306 的探测顺序：环境变量 `NX2306_BASE_DIR` / `UGII_NX2306_BASE` →
常见安装位置（`D:` / `C:` / `E:` / `F:` 盘的 `Program Files\Siemens\NX2306\NXBIN`）。
子进程日志在 `out/nx2306_child_log.txt`。

---

## 文件清单

| 文件 | 作用 |
| --- | --- |
| `XT2PRT/x_t_to_prt.py` | 核心转换脚本，由 NX10 自带的 journal 解释器执行 |
| `XT2PRT/step2306_to_x_t.py` | NX2306 子进程脚本：STEP → 完整实体 → Parasolid V27 x_t（STEP 优先通道用） |
| `XT2PRT/XT转PRT_NX10.bat` | 主入口：把 `.x_t` / `.step` / `.stp` 文件或文件夹拖到这里 |
| `XT2PRT/拖到这里转换.vbs`、`DragToConvert.vbs` | 路径含中文 / 泰文 / 日文等 Unicode 字符时，改用这个拖放入口 |
| `XT2PRT/PRT转STP.bat` | 反向转换：拖 `.prt` 文件或文件夹，旁边生成同名 `.stp` |
| `XT2PRT/XT转STP.bat` | 拖 `.x_t` 文件或文件夹，旁边生成同名 `.stp`（x_t → 临时 prt → STEP214 转换器） |
| `XT2PRT/xt_to_stp.py` | 转 STP 的 NX10 journal 脚本（导入 x_t + 散面缝合 → step214ug → stp） |
| `XT2PRT/PRT转X_T.bat` | 拖 `.prt` / `.step` / `.stp` 文件或文件夹，旁边生成同名 `.x_t`（Parasolid V27，最兼容） |
| `XT2PRT/prt_step_to_xt.py`、`prt_step_stage1.py` | 转 X_T 的两段式脚本（NX2306 打开源 → NX10 导出 V27） |
| `XT2PRT/整理旧版PRT.bat` | 把历史的 `名称_时分秒.prt` 收进 `_旧版本\` |
| `XT2PRT/清理STEP组件.bat` | 把 NX 拆出来的 `1.prt` / `Assem1.prt` 等收进 `_旧版本\` |
| `XT2PRT/自选版本转换.vbs` | 双击/右键入口：先选转 PRT 还是转 X_T，转 PRT 再选输出 NX 版本（10/12/2306） |
| `XT2PRT/quick_convert.vbs` | 右键级联菜单调用的无弹窗转换脚本（带模式参数直接转） |
| `XT2PRT/安装右键菜单.vbs`、`卸载右键菜单.vbs` | 给资源管理器文件右键加/删「XT2PRT 转换」级联菜单 |
| `XT2PRT/_test_*.py` | 单元测试，普通 Python 3 即可运行，不依赖 NXOpen |
| `XT2PRT/verify_prt.py` | NX10 回读验证，统计转换产物的实体数与包围盒 |

---

## 用法

1. **普通转换**：把一个或多个 `.x_t` / `.step` / `.stp` 拖到 `XT转PRT_NX10.bat`。
   拖**文件夹**会递归转换里面全部 3D 文件。
2. **路径带中文 / 泰文 / 日文**：改拖到 `拖到这里转换.vbs`。
   `cmd.exe` 的 ANSI 命令行无法表示这些字符，直接拖 bat 会报「缺少输入参数」；
   VBS 用 UTF-16 列表文件把原始路径安全传进去。
3. **输出位置**：默认就是各源文件所在目录。单文件默认按模号命名，
   文件夹批量默认按文件本名命名。
4. **同名重复转换**：默认把旧的 `.prt` **归档**到 `<目录>\_旧版本\<时间戳>\`，
   工作目录始终只留最新一个，不覆盖、不堆积。
5. **反向转换**：把 `.prt` 拖到 `PRT转STP.bat`，同名 `.stp` 直接覆盖。
6. **转 X_T**（2026-12-19）：把 `.prt` / `.step` / `.stp` 拖到 `PRT转X_T.bat`，
   旁边出同名 `.x_t`。**固定 Parasolid V27，所有 NX 版本都能读**。
   实测 NX2306 直接导会写 V35（NX10 读不了），所以走两段式：
   NX2306 打开源（能读所有版本 prt）→ NX10 导出 V27。
7. **自选输出版本**（2026-12-07）：双击 `自选版本转换.vbs` 弹菜单，先选转 PRT、转 X_T 还是转 STP。
   转 PRT 时再选 NX10/NX12/NX2306。**prt 只向下兼容**：NX10 存的所有版本能开，
   NX12 存的 NX12+ 能开，NX2306 存的只有 NX2306 能开。命令行可用 `-v 12` / `-v 2306` 指定。
8. **右键菜单**（级联，点一下直接转，不弹窗）：右键任意 3D 文件 →「XT2PRT 转换」→ 直接选
   「转 PRT（NX10 · 通用）」「转 PRT（NX12）」「转 PRT（NX2306）」「转 X_T（V27 · 最兼容）」
   「转 STP（x_t → stp）」或「自定义版本（弹菜单）」。转换完自动关窗。安装双击 `安装右键菜单.vbs`
   （当前用户，无需管理员）；卸载用 `卸载右键菜单.vbs`。
   ⚠️ 装过旧版单条菜单的，重新运行一次安装脚本即可自动替换。
9. **x_t 转 STP**（2026-12-21）：把 `.x_t` 拖到 `XT转STP.bat`，旁边出同名 `.stp`（同名直接覆盖）。
   两段链路：NX10 导入 x_t（自动散面缝合）→ 临时 prt → NX 自带 STEP214 转换器 → stp
   （`step214ug.exe` 只认 prt，不能直接吃 x_t）。

命令行参数（可选）：

```
XT转PRT_NX10.bat -args <源文件或目录...> [-n 名字|self] [-o 输出目录]
                 [-keep] [-purge] [-cleanup] [-cleanstep] [-nosew]
                 [-v 10|12|2306]
```

| 参数 | 含义 |
| --- | --- |
| `-n <值>` | 指定输出名；批量时作为前缀。`-n self` = 用文件本名 |
| `-o <目录>` | 集中输出到指定目录 |
| `-keep` | 保留旧行为：同名时加时间戳，不归档 |
| `-purge` | 同名直接删旧覆盖 |
| `-cleanup` | 只整理历史时间戳 prt，不启动 NX |
| `-cleanstep` | 只归档 STEP 组件 prt，不启动 NX |
| `-nosew` | 关闭导入后的自动散面缝合（只在降级到 NX10 通道时生效） |
| `-no2306` | 强制走 NX10 通道，不用 NX2306 |
| `-2306` | 只走 NX2306 通道，找不到就报错、不降级 |
| `-v <10\|12\|2306>` | 选输出 prt 版本（用该版本 NX 直接转换）。省略=NX10 最兼容 |

---

## 便携化：请复制整个文件夹

**只复制 bat 是不够的**，要把 `XT2PRT` 整个文件夹拷到目标电脑。

- bat 用 `%~dp0` 定位同目录的 `x_t_to_prt.py`；
- NX10 安装位置自动探测：bat 旁的 `NX10路径.txt`（人工兜底） → 扫盘 → `UGII_BASE_DIR` 环境变量；
- 许可只在机器**未配置**时才写默认值，不改动已有配置。

---

## 环境要求

- Windows，且已安装 **Siemens NX 10.0**（出 `.prt` 必需）；
- 有效的 NX 许可（机器级许可变量已配置时脚本不干预）；
  单座许可下交互式 NX 与后台转换可能要排队；
- **不需要**额外装 Python：转换走 NX 自带解释器；只有跑 `_test_*.py` 才需要普通 Python 3；
- NX Journal Python 版本较老（NX10 为 3.3），改代码时避免 f-string、walrus 等新语法。

---

## 关于「一次 STEP 转出上百个 prt」

TopSolid 等软件导出的 AP203 STEP 里可能存在上百个 `PRODUCT` 却**没有装配关系**。
NX 打开时会把每个 PRODUCT 拆成独立 part 写到源文件旁边，于是刷出 `1.prt` … `132.prt` + `Assem1.prt`。

本工具的两道处理：

1. **隔离转换**：STEP 源先复制到 `%TEMP%\xt2prt\job_<时间戳>_<序号>\`，
   NX 拆出来的组件 prt 和日志全留在临时目录，转完删除，用户目录零污染；
2. **合并成单个 prt**：遍历组件树收集实体，用 Parasolid 中转导出再导入，
   最终只输出一个 prt（实测 132 个实体合并成 1 个 18.9 MB 文件）。

老版本残留的组件 prt 用 `清理STEP组件.bat` 归档，只搬不删。

---

## 关于「板件的每个面单独一个实体」

NX10 自带的 STEP 转换器（ST-DEVELOPER v16，2014 年）在**某些 CATIA AP214 导出的闭合壳**上会缝合失败，
把每个 `ADVANCED_FACE` 留成独立单面片体。

实测样本（3.5 MB，23 个 PRODUCT）：

| 导入方式 | 结果 |
| --- | --- |
| NX10 | 592 个 body = 40 实体 + **552 个单面片体** |
| NX2306 | 43 个 body = **43 实体**，0 片体 |

本工具有**两道处理**（按顺序自动选）：

1. **首选：NX2306 通道**（装了 NX2306 时）—— 直接得到 **43 实体 / 0 片体**，
   经 Parasolid V27 中转后由 NX10 存 prt，干净、无需缝合；
2. **降级：NX10 + 自动 Sew**（没装 NX2306 时）—— 导入合并后自动做一次 Sew（容差 0.01）：
   - 实测 552 个片体 → 22 个，其中一块板 301 个面合成整体，不再是"每个面一个实体"；
   - 但两个大板仍有 12 / 21 个面缝不上（容差从 0.01 调到 0.3 结果完全一致），
     **无法 100% 还原成实体** —— 这是 NX10 导入的几何缺陷，只能缓解；
   - 日志会明确报出「散面缝合：片体 552 → 22 / 仍有 N 个片体缝不上」。

用 `-no2306` 可强制走降级通道，`-nosew` 可在降级通道里关掉缝合，用于对比或排查。

> NX10 缝合 API 的坑（改代码时注意）：builder 必须传 `NXOpen.Features.Feature.Null`
> （传 `None` 报类型错）；`TargetBodies` 是 `SelectObjectList`，要逐个 `Add`，
> 塞 list 会被静默忽略；`Tolerance` 是 float 不是表达式；提交要用 `CommitFeature()`
> 而不是 `Commit()`；UF 的缝合在 `ufs.Modeling`（不在 `ufs.Modl`），
> 且 `type_body=1(Solid)` 只接受实体的面。

---

## 改代码时必须注意的编码约定

- **`.bat` 必须是 GBK(ANSI 936) + CRLF**，存成 UTF-8 会让 `cmd.exe` 中文乱码、直接跑不起来；
- `.vbs` 保持纯 ASCII；`.py` 为 UTF-8；
- 仓库里的 `.gitattributes` 已把 `.bat` / `.vbs` 设为 `-text`，
  `git clone` 下来不会被 `core.autocrlf` 改坏；
- bat 里不要用 `timeout /t`（stdin 被重定向时会报错且不休眠），延时用 `ping -n`。

---

## 隐私说明 / 本仓库不包含什么

本仓库**只放工具源码**。`.gitignore` 已排除：

- 所有 `.prt` / `.step` / `.stp` / `.x_t` / `.igs` / `.dwg` 等客户模型与图纸；
- 运行日志、`out/`、`_旧版本\` 归档、备份与缓存；
- 本地工作数据目录 `.workbuddy/`，以及开发期一次性探测脚本。

**请勿把客户模具图档、现场目录路径或日志 commit 进来**，公开仓库尤其要注意。

---

## 常见问题

| 现象 | 原因 / 处理 |
| --- | --- |
| 报「缺少输入参数」 | 路径含 cmd.exe 无法表示的 Unicode 字符 → 改用 VBS 拖放入口 |
| 一直卡住、CPU/IO 为 0 | 上一轮 `run_journal.exe` 没退出、占着单座许可 → 结束残留进程后重试 |
| `failed to initialize UFUN 949885` | 当前 shell 没配许可变量，在 bat 里已兜底；手动调 run_journal 时需自己 export |
| 同名 prt 越堆越多 | 默认已改为归档；用 `整理旧版PRT.bat` 清理历史残留 |
| 一次刷出上百个 prt | 见上文；新版本已隔离+合并，残留用 `清理STEP组件.bat` 归档 |
| 超大装配体 STEP 挂死 | 老版本转换器处理不了时，改用较新 NX 版本单独处理该文件 |

---

## 跑测试

```bash
cd XT2PRT
python _test_cleanup_archive.py
python _test_step_junk.py
python _test_list_read.py
```

三个测试都通过会输出「全部通过」。
