# 岩样 CT 数据分析

`rock-ct-analysis` 是一个 Codex 技能，用于检查岩样微米 CT 重建体，并比较同一试样在处理前后的裂缝变化。

- **单期核验**。核对 RAW、VGL 或配套头文件中的读取参数，导出 XY、XZ 和 YZ 三向中心切片。
- **两期对比**。按同一物理坐标对齐两期体数据，评估共同有效域、灰度标定、表观开度变化和低灰度体素连通性。配准和三维体素统计按样品数据实施，仓库提供分析步骤与复核判据。

## 在 Codex 中使用

将整个仓库克隆或解压到用户技能目录，使 `SKILL.md` 位于 `~/.agents/skills/rock-ct-analysis/` 下。若只在当前项目使用，可将技能放在项目的 `.agents/skills/rock-ct-analysis/` 下。 [Codex 技能目录说明](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)

在 Codex 中调用 `$rock-ct-analysis`，并提供 CT 文件与对应的导出参数。处理前后对比时，注明哪份数据作为参考期。

> 用 $rock-ct-analysis 核对这两期岩样 CT 的尺寸、字节序和体素间距，导出三向切片，再比较配准后同一位置的裂缝表观开度。

## 单独运行脚本

在仓库根目录安装依赖。

~~~bash
python -m pip install numpy pillow
~~~

### 导出 RAW 三向切片

输入为未压缩、连续存储的单通道重建灰度体，存储顺序为 X 最快，其次是 Y 和 Z。按实际元数据填写 XYZ 体素数、数据类型、字节序、文件头偏移和体素间距。下例间距单位为 mm。

~~~bash
python scripts/preview_raw.py sample.raw --shape 128 128 256 --dtype u2 --endian little --spacing 0.02 0.02 0.03 --offset 0 --out preview
~~~

`--out` 指向一个新目录。输出为 `XY.png`、`XZ.png`、`YZ.png` 和 `read_parameters.json`。未知间距时可以省略 `--spacing`，先在像素坐标下检查图像。定量测量以原始灰度和已核实的物理尺度为准。 [RAW 读取与核验](references/raw-intake.md)

### 测量单条裂缝灰度剖面的表观开度

沿裂缝的局部法向从体数据取样，将采样位置和灰度保存为 `distance,gray` 两列。位置值须严格递增。下方是可直接保存为 `profile.csv` 的合成示例。

~~~csv
distance,gray
-8,100
-6,100
-5,100
-3,100
-2,80
-1,50
0,10
1,50
2,80
3,100
5,100
6,100
8,100
~~~

~~~bash
python scripts/measure_profile.py profile.csv --unit um --search -3 3 --left-flank -8 -5 --right-flank 5 8 --min-contrast 20 --min-ridge 20 --min-width 0.5
~~~

脚本向标准输出写入 JSON，记录两侧边缘和表观开度。合成剖面的半深度开度约为 `2.33 µm`。测得的宽度低于设定的分辨门槛或双壁无法辨认时，`width` 为 `null`，`status` 记录原因。实际参数按图像对比度和分辨率确定。 [两期 CT 配准与定量分析](references/paired-analysis.md)

## 技能入口

分析顺序和交付要求见 [SKILL.md](SKILL.md)。

## 许可证

[MITNC-1.1](LICENSE)
