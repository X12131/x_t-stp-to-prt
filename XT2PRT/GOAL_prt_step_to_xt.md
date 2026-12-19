Goal: 在 feature/prt-step-to-xt 分支新增 prt/step → x_t 快捷转换工具，输出 Parasolid V27（最兼容），并并入现有右键菜单。

Completion criteria:
- [ ] 新增 `XT2PRT/prt_step_to_xt.py`：用 NX2306 打开源 prt/step，`ParasolidExporter` 设 `ParasolidVersion = Ps270Nx100` 导出 V27 x_t；结果写文件，成功标记 `.ok`
- [ ] 新增 `XT2PRT/PRT转X_T.bat`：拖 prt/step 文件或文件夹批量转换，输出同名 x_t 到源文件旁；Unicode 路径走 VBS 列表
- [ ] 实测：82 实体 prt → x_t 文件头含 `version 27001`（V27，实测✓），NX10 能读回
- [ ] 实测：step 源同样产出 V27 x_t
- [ ] 右键菜单：更新 `安装右键菜单.vbs` / `自选版本转换.vbs`，把「转 X_T」并到现有菜单；卸载脚本同步清理
- [ ] 3 个既有单测（`_test_*.py`）全过；VBS 文件 GBK+CRLF 校验通过
- [ ] 同步到 `E:\中转图纸\一键拖动转格式\`；README 更新；git 走分支提交并开 PR（不直接 commit main）

Constraints:
- 工作在分支 `feature/prt-step-to-xt`（已建，HEAD 需核对），不改 main
- 不修改现有 `x_t_to_prt.py` 的转换逻辑（只新增工具）
- 导出必须 V27：`ParasolidExporter.ParasolidVersion = NXOpen.ParasolidExporterParasolidVersionOption.Ps270Nx100`
- NX2306 API 铁律（实测✓）：`ExportFrom = DisplayedPart`；`SelectionScope = EntirePart`；`ObjectTypes.Solids = True`（默认全 False 会报"没有有效导出对象"）；`OutputFile` 设目标；以 `.ok` 标记判成功，不看 exit code
- 环境变量铁律：bash 调 NX 前必须 `export SPLM_LICENSE_SERVER='C:\Program Files (x86)\CAP NX License Servers Lite\licence.dat'`
- VBS/bat 必须 GBK+CRLF（wscript/cmd 按 ANSI 解读）；含 Windows 路径的文件用 Write 工具写，避开 Bash 反斜杠转义
- 右键菜单改动须可逆（卸载脚本能清干净）

Context:
- 实测数据（2026-12-19）：NX10 导出 x_t 头 `version 27001`=V27；NX2306 导出 `version 35011`=V35（NX10 读不了）
- `ufs.Ps.ExportData(tags, path)` 无版本参数（写当前内核版本）；`ParasolidExporter` 仅 NX2007+ 有，NX2306 可用
- 可复用链路：`XT2PRT/step2306_to_x_t.py`（已验证 V27 导出全流程）
- NX2306 打开 prt/step 单值返回；NX12/NX10 返回 tuple —— 用 `isinstance(r, tuple)` 分叉
- 测试源：`XT2PRT/out/xtexport/src.prt`（82 实体，实测✓）
- 现有右键菜单：`HKCU\Software\Classes\*\shell\XT2PRT_Convert_Version`，安装/卸载脚本在 XT2PRT/
