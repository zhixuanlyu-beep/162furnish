# 162 户型 · 方案 C／D／E 与 F／G／H

C／D／E 在西侧布置主卧、次卧、客餐厅和全电开放西厨，东侧布置可关门的多功能房、家庭活动区和东家政。F／G／H 改用东厨房 B 与阳台 C，四人桌移至家庭活动区。家具与电器尺寸用于图面试排，采购依据现场复尺和拟选产品安装图。

[C／D／E 方案对比册](docs/R04-C-D-E方案对比册.html)包含 W32 开口、烤箱布局和 E 岛台试排，可离线打开或按 A4 横向打印。

## 图纸与表格

| 资料 | 用途 |
| --- | --- |
| [C 离线设计册](docs/方案册.html) | 下载仓库后在浏览器直接打开 |
| [A3 家具定位与通行图](drawings/r04-c-a3-measured.svg) · [局部放样图](drawings/r04-c-details.svg) | 按 A3 原尺寸打印平面图，复核家具占位、家庭活动区至 E01 动线、D03 门洞以及多功能房展开情景 |
| [西厨排柜立面及设备点位图](drawings/r04-c-west-kitchen.svg) · [东家政设备点位图](drawings/r04-c-east-laundry.svg) | 复核洗碗机、烤箱与台面排布，以及开门、站位、给排水和检修空间 |
| [家具与电器选型尺寸表 CSV](tables/r04-c-dimensions.csv) | 按编号查图面占位、成品目标和实测记录。平面占位按东西向 × 南北向，台面另标沿墙长 × 进深 |
| [C 专用复尺记录](docs/R04-C复尺记录.html) · [照片索引 CSV](tables/r04-c-photo-index.csv) | 离线填表、打印、按复尺编号关联照片。可导入已有 C 草稿，另存 JSON 或 CSV |
| [原始户型图](reference/original-floor-plan.jpg) | 现场复核墙柱、门窗及固定基准 |

## 现场复尺与定版

原户型图的墙厚尺寸标注用于读图。早期复尺表曾把源图上的两处墙宽测量记号误当作障碍，现已按原图恢复为墙厚标注。通行校核按实体墙体、家具和设备开启外廓放样。

1. 以门厅两面固定墙为基准量 W49、原门洞及西厨可用台面长度。D03、D09 分记现状净宽与保留原框退扇后的估算净口。
2. 保留书柜和长凳前各 450 mm 使用带，用 900 × 900 mm 方形模板从 D09 内侧连续试走至 E01。核多功能房推拉门 800 mm 成品净宽，试走沙发床展开后的路线。四椅各外拉 450 mm 后复走西厅横穿段和 D03 端菜路线。用实际包装外廓核冰箱、洗碗机、洗衣机及两床床垫的进场转角。
3. 西厨试排 600 mm 水槽柜、600 mm 洗碗机、600 mm 灶柜及 300 mm 落台，总长约 2100 mm，安装余量和收口另计。两份安装图均允许时把烤箱设在灶下。若需独立烤箱柜，先核西墙可加长范围。两种摆法均受阻时，保留洗碗机 600 mm 需求，记录冲突并暂停相关柜体与设备下单。
4. 核对设备开门、操作及检修空间，由机电专业人员确认给排水、同时负荷与分路、排烟补风和东家政接口。试走受阻时先调桌位、可移动家具或柜深，再复测。现场核验通过后，业主确认使用和收纳布置，设计师据此定版。

## 重建

[方案 C 数据](data/r04-c.json)供家具平面、局部放样、设备点位和选型尺寸表共同读取。[底图校准数据](data/r04-source.json)提供原图分段尺寸。使用 Python 3.10 或更新版本重建和核验。

```sh
python scripts/rebuild.py
python scripts/rebuild.py --check
```

验收测试校对图纸与尺寸表编号，并验证旧版 C 复尺草稿导入。草稿测试使用 Node.js 18 或更新版本。

```sh
python -m unittest discover -s tests
node --test tests/r04_c_field_record.test.js
```

历史比选资料可通过 Git 查阅。

## 方案 D · 西厨外延与两厅贯通

西厨保留原台面和 D03 洞口，A02 烤箱首选移到 W37 餐区侧地柜，南侧局部加深柜作为备选。单段试排打开 W32 南段，双段再试开 W43 西段。三套对照图共用校准底图，按 A3 原尺寸打印为 1∶50。

| 资料 | 用途 |
| --- | --- |
| [C／D 方案对比册](docs/R04-C-D方案对比册.html) | 离线比较各方案利弊、通行及烤箱柜位，支持 A4 横向打印 |
| [C 对照](drawings/r04-c-comparison.svg) · [D 单段](drawings/r04-d-single-comparison.svg) · [D 双段](drawings/r04-d-double-comparison.svg) | 在相同家具外廓及设备操作状态下比较通行 |
| [单段开墙局部](drawings/r04-d-single-detail.svg) · [双段开墙局部](drawings/r04-d-double-detail.svg) | 核对 W32、W43 候选范围，以及试走转角和阻点 |
| [西厨与外延柜平立面](drawings/r04-d-west-kitchen.svg) · [设备点位图](drawings/r04-d-equipment.svg) | 复核 W37 首选柜、南侧备选柜及水电、排烟、散热和检修 |
| [尺寸表](tables/r04-d-dimensions.csv) · [C／D 对照表](tables/r04-d-comparison.csv) · [D 复尺记录](docs/R04-D复尺记录.html) · [D 照片索引](tables/r04-d-photo-index.csv) | 查图面占位及净宽估算，分开填记现场数据 |

现场先核 W32／W43 可拆边界、梁柱、管线、D03 转角及 W49。四椅各外拉 450 mm，按设备全开取用和阅读区有人使用的状态复走。新增路线用 900 × 900 mm 模板连续走至 E01，D03 等原洞口单列实测值。单段通过时选单段。若仅双段能解决明确阻点，记录两案净宽和所需最短开口，再确定 W43 范围。两案均受阻时保留 C 对照，暂停定柜与拆改。

[D 独立数据](data/r04-d.json)及 C 校准底图共同生成 D 资料。使用独立入口重建及核验。

```sh
python scripts/rebuild_d.py
python scripts/rebuild_d.py --check
```

## 方案 E · W32 岛台

E 以 W32 南段约 1550 mm 的原墙位置为柜位试排范围。约 1450 × 450 mm 的干式岛台沿原墙线南北向摆放，东侧长边用于取物，北、南两端按柜体收口复尺。W43 保留，两厅沿用门厅与 D09 的既有通行。烤箱沿用南侧柜位，书柜及阅读座位向北调整并保留各自的 450 mm 使用带。

[E 全户通行图](drawings/r04-e-comparison.svg) · [W32 岛台放样图](drawings/r04-e-island-detail.svg) · [尺寸表](tables/r04-e-dimensions.csv) · [E 复尺记录](docs/R04-E复尺记录.html) · [试排数据](data/r04-e.json)

```sh
python scripts/rebuild_e.py
python scripts/rebuild_e.py --check
```

## 方案 F／G／H · 东厨房 B 与阳台 C

保留 D06 洞口、两侧墙垛与 E02。F 在室内用燃气，阳台 C 作干区。G 试排阳台洗切。H 将阳台燃气灶位作为条件比选。三案共用东侧四人餐区、西厅封闭收纳及西家政干式储藏。洗衣优先复尺阳台 A，西卫为备选，东卫保留 D08 图面进场受阻记录。

| 资料 | 用途 |
| --- | --- |
| [F／G／H 方案对比册](docs/R04-F-G-H方案对比册.html) | 对照两处冰箱候选与原布置的试走结果、端菜、设备搬运和东厨布置 |
| [F 全户图](drawings/r04-f-full.svg) · [G 全户图](drawings/r04-g-full.svg) · [H 全户图](drawings/r04-h-full.svg) | 按 A3 实际大小打印 1∶50 |
| [F 共用布置放样图](drawings/r04-f-details.svg) · [G 共用布置放样图](drawings/r04-g-details.svg) · [H 共用布置放样图](drawings/r04-h-details.svg) | 复核东餐区、多功能房办公与留宿状态、西客厅、西家政和阳台 A |
| [原布置对照](drawings/r04-f-original.svg) | 在同一底图对照旧餐桌、椅位及东南侧冰箱 |
| [F 东厨放大图](drawings/r04-f-kitchen.svg) · [G 东厨放大图](drawings/r04-g-kitchen.svg) · [H 东厨放大图](drawings/r04-h-kitchen.svg) | 核对 D06、E02、设备开启和操作区 |
| [三处洗衣落位图](drawings/r04-f-laundry.svg) · [F／G／H 尺寸表](tables/r04-fgh-dimensions.csv) | 比较同一台洗衣机的三处落位，查试走估算和门洞净宽，另填现场实测 |
| [F 复尺记录](docs/R04-F复尺记录.html) · [G 复尺记录](docs/R04-G复尺记录.html) · [H 复尺记录](docs/R04-H复尺记录.html) | 离线填写，按方案保存与导入复尺草稿 |

[F 数据](data/r04-f.json)、[G 数据](data/r04-g.json)与[H 数据](data/r04-h.json)提供各案原布置及东厨房 B、阳台 C 布置。重建时在同一校准底图上应用共用布局，保留原位供对照。

四椅各外拉 450 mm 后，从 D09 门内分别按冰箱关闭和全开状态，使用 900 × 900 mm 模板试走至 E01。另核 E02 至餐桌北端、餐区至多功能房与东卫。既有洞口单列现场净宽，多功能房推拉门按 800 mm 成品净宽目标复尺。

```sh
python scripts/rebuild_fgh.py
python scripts/rebuild_fgh.py --check
node --test tests/r04_fgh_field_record.test.js
```
