# 162furnish · R02

162 户型家具布置及使用复核。依据原户型图的人工转录，保留三卧、两厨、两卫、过道和三处阳台。原图尺寸链、转绘估算和现场待测条件各自记录。

[家具布置总图](drawings/png/01-layout.png) · [局部截面与门扇](drawings/png/02-clearances.png) · [连续路线](drawings/png/03-routes.png) · [家具使用包络](drawings/png/04-operations.png)

![162 户型 R02 家具布置总图](drawings/png/01-layout.png)

R02 把四人餐桌转为南北长轴，东西各两座。四把餐椅全部拉出时，至卧室 A、B 的指定路线仍能容纳约 715、645 mm 的模型方形包络。卧室 C 的套内路线绕过性质待核的虚线。厨房 B 前过道及卫生间 B 的两处图示截面仍约 625 mm，低于 650 mm 方案目标。厨房 A 若为图示假定东铰，门内转向台面的路径约 415 mm，西铰条件例约 625 mm，需复核实际门框与台面。

| 资料 | 用途 |
| --- | --- |
| [中文离线方案册](docs/方案册.html) · [逐室说明](docs/notes.md) | 下载仓库后浏览方案册、家具布置、使用限制和现场复尺顺序 |
| [布局 JSON](data/layout.json) · [核验配置 JSON](data/audit.json) | 编辑地面、家具、门槛、使用包络、走线和场景 |
| [总图 SVG](drawings/01-layout.svg) · [截面 SVG](drawings/02-clearances.svg) · [路线 SVG](drawings/03-routes.svg) · [包络 SVG](drawings/04-operations.svg) | 可编辑、可放大的图纸 |
| [家具表](tables/furniture.csv) · [核验报告](reports/checks.md) · [机器可读结果](reports/metrics.json) | 家具外廓、场景对照和不通过项目 |

## 重建与验证

使用 Python 3.10+。修改数据源后重建，再核验生成文件和回归用例。

```sh
python3 scripts/rebuild.py
python3 scripts/rebuild.py --check
python3 -m unittest discover -s tests
```

使用装有简体中文字体的 Inkscape 刷新供 GitHub 浏览的 PNG。PNG 随字体与 Inkscape 版本略有差异。

```sh
for figure in 01-layout 02-clearances 03-routes 04-operations; do
    inkscape "drawings/$figure.svg" --export-width=1850 --export-filename="drawings/png/$figure.png"
done
```

下载仓库后可在浏览器打开 `docs/方案册.html`。若浏览器限制本地文件，可在仓库根目录运行 `python3 -m http.server 3000`，再访问 `http://localhost:3000/docs/方案册.html`。
