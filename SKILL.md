---
name: rock-ct-analysis
description: Inspect reconstructed rock micro-CT RAW volumes and compare same-specimen scans before and after treatment. Use for checking VGL or RAW metadata, exporting orthogonal slices, rigid registration, fracture apparent aperture, and low-gray voxel changes. 岩样微米 CT 数据读取、前后配准、裂缝表观开度及低灰度体素变化分析。
---

# 岩样 CT 数据分析

处理已经重建的三维灰度数据。单期任务交付读取参数、三向切片及核查结果。同一试样的两期任务可进一步交付同位切片、局部表观开度、沿缝变化分区或低灰度体素统计。根据用户要求选取阶段。

## 读取和试切片

1. 从 [RAW 文件读取与核验](references/raw-intake.md) 判断输入是重建体、重建切片序列还是角度投影。以只读方式访问原始文件，派生结果写入独立目录。投影数据需要实际角度和扫描几何，以及单独的重建流程。
2. 每期分别记录矩阵、类型、字节序、字节偏移、轴序、体素间距及依据。确认连续 RAW 以 X 为最快轴后，用 [preview_raw.py](scripts/preview_raw.py) 生成三向预览与读取参数 JSON。该脚本需 NumPy 和 Pillow。按参考说明核对真实全分辨率交线、方向和物理尺度，再开展测量。
3. 已重建的 RAW 可用 NumPy 直接读取。VGL 工程元数据可提供读取参数和工程保存软件，扫描、投影重建及后续定量分析的软件归属各自以原始记录为准。

## 同一试样前后对比

读 [两期 CT 配准与定量分析](references/paired-analysis.md)。依次确认装样方向、在物理坐标中做刚性配准、用独立标志物核查误差、建立共同有效域并核对灰度标尺。测量时使用原始体素灰度，同位图按同一物理范围和可比灰度窗输出。NumPy 和 SciPy 用于计算及插值，Matplotlib 用于绘图。

- **裂缝开度。** 沿原状裂缝局部三维法向在两期取样，确认可辨双壁后计算 CT 表观开度。用多阈值、邻层与位姿扰动核查变化方向。需要单条法向灰度线的测量示例时，查看 [measure_profile.py](scripts/measure_profile.py) 的 `--help`。批量分析应另外实现走向定位、法向拟合、体数据插值与敏感性循环。
- **裂缝体素。** 先界定裂缝走廊或局部分析范围，再做灰度分割和连通性复核。两期绝对体积按各自原生网格换算，空间类别变化在共同域比较。报告阈值、邻接规则、分母、分辨率与可复核的空间证据。
- **制图与数据。** 同位图标出方向、物理坐标、尺标和测点。点表保留两期开度、差值、有效性和缺测原因，区分增宽、收窄、变化较小、方向或幅度未定、开度未分辨及共同域外。物理解释与测量证据对应，观察到低灰度的区域先按成像特征记录。

复算材料应记录输入和各期读取参数、实际环境和命令、变换及其方向、验收误差、分析参数和输出索引。换样后重新确认尺度、稳定纹理、分析走廊及分类容差。
