# 162furnish · R03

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
