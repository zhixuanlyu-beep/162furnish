# 162furnish · R01

首版家具布置，覆盖三间卧室、客厅、门厅、两厨、两卫、过道与三处阳台。以 162 户型图的人工转绘为底图。墙厚、门铰、窗型及净距需现场复尺，方案用于讨论与选型。

[家具总图（PNG）](drawings/png/01-layout.png) · [通行与开门图（PNG）](drawings/png/02-clearances.png) · [下载后打开离线方案册](docs/方案册.html)

![162 户型 R01 家具布置总图](drawings/png/01-layout.png)

| 资料 | 用途 |
| --- | --- |
| [方案说明](docs/notes.md) | 逐室布置、通行顺序、原图标注和待复尺条件 |
| [可编辑布局数据](data/layout.json) | 房间、墙、门窗、家具、核验区及原图名义轴段 |
| [总图 SVG](drawings/01-layout.svg) · [开门与通行 SVG](drawings/02-clearances.svg) | 可缩放及编辑图纸 |
| [家具表](tables/furniture.csv) · [核验报告](reports/checks.md) | 家具建议外廓和 21 处静态／操作检查 |

入户后向西进入客厅。客厅北侧通卧室 A、卧室 B 和厨房 A，客卫在客厅东翼南侧。厨房 B 和卫生间 B 经卧室 C 东侧过道进入。餐桌东侧留作主通道，北侧拉椅与去卧室的通道共享空间。厨房 B 前过道门与卫生间 B 门估算净宽约 625 mm，低于本轮 650 mm 方案目标。

## 重建

使用 Python 3.10+。编辑 `data/layout.json` 后运行以下命令。第二条逐字节检查两张 SVG、家具 CSV 和核验报告，并检查家具覆盖、占地重叠和已录入的门扇扇区。

```sh
python3 scripts/rebuild.py
python3 scripts/rebuild.py --check
```

如需刷新 GitHub 预览 PNG，使用装有简体中文字体的 Inkscape。PNG 随 Inkscape 版本与字体渲染设置而异。

```sh
for figure in 01-layout 02-clearances; do
    inkscape "drawings/$figure.svg" --export-width=1850 --export-filename="drawings/png/$figure.png"
done
```

下载仓库后用浏览器打开 `docs/方案册.html`。没有浏览器文件访问权限时可在仓库根目录运行 `python3 -m http.server 3000`，再访问 `http://localhost:3000/docs/方案册.html`。
