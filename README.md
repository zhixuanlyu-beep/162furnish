# 162furnish

## R04-C 现场复尺与设计交接

本套资料以已选 C 方案为基线。西侧为两间常住卧室与唯一的全电开放厨房，东侧为可关门的多功能房、家庭活动区和家政区。工作底图沿用概念转绘数据。实测数值、照片、试走结果与机电确认均待现场填写。

| 资料 | 用途 |
| --- | --- |
| [C 专用复尺记录](docs/R04-C复尺记录.html) · [照片索引 CSV](tables/r04-c-photo-index.csv) | 建立门厅固定墙基准，记录墙柱、窗和门槛，复核 U1、U2、W49、原门洞、搬运和设备条件 |
| [A3 实测定稿工作底图](drawings/r04-c-a3-measured.svg) · [U1 转角和 D03 门洞局部图](drawings/r04-c-details.svg) | 原尺寸打印，用于标注实测、放样 900 mm 绕行模板及复核旧洞口 |
| [西厨与东家政设备点位图](drawings/r04-c-equipment.svg) | 对照设备放样、现场管线与配电复核，记录接口位置和选型条件 |
| [门窗和主要家具尺寸表 CSV](tables/r04-c-dimensions.csv) | 对照图面估算、成品净宽目标和实测记录，记录家具与设备选型。家具图面外廓按东西向 × 南北向，台面另标沿墙长 × 进深 |

复尺与现场放样后，按以下四项结果定稿。

1. 按书柜和长凳前各留 450 mm 的放样走位，用 900 mm 方形模板连续绕过 U1。四把餐椅各外拉 450 mm 后复走西厅横穿段和 D03 至餐桌的端菜路线。
2. 核定多功能房推拉门可达到 800 mm 成品净宽，并试走沙发床展开后的进出路线。D03、D10、D08 等旧洞口分别记录实测最窄处和实际转角。
3. 按冰箱、洗衣机、床垫的运输外廓复核门厅转角及各自的进场路线。记录 D03、D09 保留原框退扇后的估算净口。
4. 由机电专业人员确认西厨用电负荷与分路、排水、排烟和补风，以及东家政的洗衣接口和排水。

发生通行冲突时，先试调餐桌、柜深或路线再复测。固定构件、搬运或机电条件仍有冲突时，把位置和可行调整记入复尺表，确认后再锁定相关布局。业主确认使用与收纳布置，设计师根据实测及确认记录定版。

C 工作底图和局部图由 `python scripts/r04-measured.py` 重建，设备点位图由 `python scripts/r04_equipment.py` 重建。命令加 `--check` 可核对生成文件。复尺表可离线填写、保存本机草稿、导出 JSON 或 CSV，也可打印。现场尺寸和照片按复尺编号关联，由设计师回填到实测图。

## R04 概念比选

[R04 概念方案册](docs/R04概念方案册.html) · [A 西侧客餐厅、东侧主卧](drawings/r04-a.svg) · [B 西侧两卧、东侧餐厨](drawings/r04-b.svg) · [C 西侧全电开放厨房、东侧家庭活动区](drawings/r04-c.svg)

三张 A3 图纸采用相同的 1∶50 比例。方案册包含底图重核、保留洞口净宽估算、同情景比较及现场复尺项。A 新设独立短廊，B 以东侧餐厅兼通行，C 以东侧家庭活动区兼通行。C 的唯一全电厨房设在原厨房 A，经去除门扇后的原洞口与西侧餐厅相通。

修改 `data/r04-source.json` 或 `data/r04-a.json`、`data/r04-b.json`、`data/r04-c.json` 后，运行 `python scripts/r04.py` 更新图纸和离线方案册，再用 `python scripts/r04.py --check` 核验生成文件。C 沿用 B 的卧室与多功能房分隔。

## R03 家具布置与通行复核

[原始户型图（JPEG）](reference/original-floor-plan.jpg)

依据原户型图人工转绘。R03 保留原墙体、洞口和厨卫用途，调开每侧两把餐椅的中心距，并复核厨房 A、两处窄门和卧室 B 的条件方案。

[家具总图](drawings/png/01-layout.png) · [连续路线](drawings/png/03-routes.png) · [门洞选项图](drawings/png/05-feasibility.png) · [现场复尺电子表](docs/现场测量表.html)

![162 户型 R03 家具布置总图](drawings/png/01-layout.png)

- **厨房 A**：东铰内开 90° 约 415 mm，低于 625 mm 目标。同洞口西铰内开 90° 的条件例约 655 mm。已有东铰大开度或独立活动端柜可退让，也有几何通过的条件例，须保留现有关闭与隔断功能。
- **D07、D08**：图示截面仍约 625 mm。原框条件的两门连续走线约 620 mm。兼容薄框和低突出门叶均成立的条件例约 660 mm，但每侧另减 12.5 mm 或开度只有 85° 时低于 650 mm。
- **餐区及卧室 B**：东西各两座，同侧中心距约 718 mm。35 比尺、四椅拉出时至卧室 B 的路径约 655 mm，33 比尺原门框条件约 615 mm。兼容薄框、低突出五金加每侧 12.5 mm 余量的 B07 条件例约 630 mm，仍须实测。极端同步起身与通行按场景分时。

| 资料 | 用途 |
| --- | --- |
| [中文离线方案册](docs/方案册.html) · [逐室说明](docs/notes.md) | 下载仓库后浏览图纸、布置与现场条件 |
| [选项通过／否决矩阵](reports/feasibility.md) · [空白测量表 CSV](tables/site-measurements.csv) | 对比候选、记录净宽与开度、现场核验顺序 |
| [布局数据](data/layout.json) · [路线配置](data/audit.json) · [选项配置](data/feasibility.json) | 编辑家具、走线、参数和量测判据 |
| [家具表](tables/furniture.csv) · [路线核验](reports/checks.md) · [方案试算 JSON](reports/feasibility.json) | 外廓、场景、门洞上限和搜索路径 |
| [总图 SVG](drawings/01-layout.svg) · [截面 SVG](drawings/02-clearances.svg) · [包络 SVG](drawings/04-operations.svg) · [门洞选项 SVG](drawings/05-feasibility.svg) | 可编辑、可放大的图纸 |

## 现场复尺

下载仓库后在浏览器打开 `docs/现场测量表.html`，即可离线填写 S00–S07。截面净宽和连续模板试走各自判读，需同时核验的条件都达到后才显示该段达标。门洞和走线的图纸估算值仍在方案资料中查阅。

浏览器允许本地存储时会自动保存一份草稿。同一份表通过本地文件与 HTTP 打开时，浏览器会分别保存。换浏览器或交接时先导出 JSON，在目标表中导入并确认替换。可另行导出实测记录 CSV 给 Excel 使用，也可按 A4 打印空白表或当前记录。

## 重建与验证

重建使用 Python 3.10+。验证现场表的判读与交接规则使用 Node.js 18+。修改数据或表单后运行以下命令。

```sh
python3 scripts/rebuild.py
python3 scripts/rebuild.py --check
python3 -m unittest discover -s tests
node --test tests/field_measurement.test.js
```

使用装有简体中文字体的 Inkscape 刷新 GitHub 的 PNG。PNG 随字体与 Inkscape 版本略有差异。

```sh
for figure in 01-layout 02-clearances 03-routes 04-operations 05-feasibility; do
    inkscape "drawings/$figure.svg" --export-width=1850 --export-filename="drawings/png/$figure.png"
done
```

下载仓库后可在浏览器打开 `docs/方案册.html`。若浏览器限制本地文件，在仓库根目录运行 `python3 -m http.server 3000`，访问 `http://localhost:3000/docs/方案册.html`。
