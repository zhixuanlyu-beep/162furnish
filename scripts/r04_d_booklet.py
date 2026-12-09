"""Build the offline C/D comparison booklet from the calibrated trial outputs."""

from base64 import b64encode

from r04 import esc
from r04_d import opening_length


STYLES = """
:root {
  --ink: #20352e;
  --muted: #4e625a;
  --paper: #f7f6ef;
  --surface: #fffef9;
  --line: #c9d4c9;
  --green: #265f51;
  --accent: #a65232;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  color: var(--ink);
  background: var(--paper);
  font: 16px/1.6 "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif;
}
main, nav, .masthead-inner { width: min(1240px, calc(100% - 48px)); margin-inline: auto; }
.masthead { background: #e7efe6; border-bottom: 1px solid var(--line); }
.masthead-inner { padding-block: clamp(30px, 7vw, 72px) clamp(24px, 5vw, 48px); }
h1, h2, h3, p, figure { margin: 0; }
h1 { font-size: clamp(32px, 6vw, 64px); letter-spacing: -.035em; line-height: 1.17; }
h2 { font-size: clamp(23px, 4vw, 34px); line-height: 1.3; }
h3 { font-size: 18px; line-height: 1.4; }
.masthead small { display: block; margin-bottom: 10px; color: var(--green); font-weight: 700; }
.masthead p { max-width: 62ch; margin-top: 12px; color: var(--muted); }
nav { display: flex; flex-wrap: wrap; gap: 8px 20px; padding-block: 15px; border-bottom: 1px solid var(--line); }
a { color: #1d6250; text-decoration-thickness: .08em; text-underline-offset: .18em; }
a:focus-visible { outline: 2px solid var(--accent); outline-offset: 3px; }
.section { padding-block: 32px; border-bottom: 1px solid var(--line); scroll-margin-top: 10px; }
.section > p, .section > ol { margin-top: 10px; }
.section-intro { max-width: 72ch; color: var(--muted); }
.decision {
  margin-top: 16px;
  padding: 14px 18px;
  border-left: 4px solid var(--green);
  background: #eaf1e8;
}
.table-scroll { overflow-x: auto; margin-top: 18px; border: 1px solid var(--line); }
table { width: 100%; border-collapse: collapse; background: var(--surface); }
caption { text-align: left; padding: 10px 13px; font-weight: 700; }
th, td { padding: 9px 13px; text-align: left; vertical-align: top; border-top: 1px solid var(--line); }
thead th { background: #edf2e9; }
tbody th { min-width: 8em; }
td { min-width: 8em; }
.table-note, figcaption { color: var(--muted); font-size: .9em; }
.sheets { display: grid; grid-template-columns: 1fr; gap: 14px; margin-top: 16px; }
.sheet { min-width: 0; background: var(--surface); border: 1px solid var(--line); padding: 13px; }
.sheet h3 { margin-bottom: 8px; }
.sheet img { display: block; width: 100%; height: auto; background: #fcfbf7; }
.sheet p { margin-top: 8px; }
figcaption { padding-top: 8px; }
li + li { margin-top: 8px; }
.resource-list { display: flex; flex-wrap: wrap; gap: 8px 22px; padding: 0; list-style: none; }
.resource-list li { margin: 0; }
@media (min-width: 1040px) {
  .sheets { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .sheets-extended { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 480px) {
  main, nav, .masthead-inner { width: calc(100% - 28px); }
  .section { padding-block: 24px; }
}
@page { size: A4 landscape; margin: 9mm 11mm; }
@media print {
  * { print-color-adjust: exact; -webkit-print-color-adjust: exact; }
  body { background: white; font-size: 10pt; line-height: 1.45; }
  main, .masthead-inner { width: 100%; }
  nav, .print-hide { display: none; }
  .masthead-inner { padding: 9mm 0 5mm; }
  .masthead { background: white; }
  h1 { font-size: 26pt; }
  h2 { font-size: 16pt; }
  h3 { font-size: 13pt; }
  .section { padding: 4mm 0; border: 0; }
  .decision { margin-top: 3mm; padding: 2mm 4mm; }
  .table-scroll { margin-top: 3mm; overflow: visible; }
  th, td { padding: 2mm 3mm; min-width: 0; }
  #plans { padding: 0; }
  #plans > h2, #plans > p { display: none; }
  .sheets { display: block; margin: 0; }
  .sheet { border: 0; padding: 0; break-before: page; break-inside: avoid; }
  .sheet img { width: auto; max-width: 100%; height: 157mm; margin-inline: auto; }
  #equipment .sheet, #island .sheet { break-before: auto; }
  #equipment, #island, #field { break-before: page; }
  #equipment img, #island img { height: 147mm; }
  figure { break-inside: avoid; }
}
"""


def sheet(drawing, title, caption, generated):
    encoded = b64encode(generated[drawing].encode("utf-8")).decode("ascii")
    return f"""<figure class="sheet">
  <h3>{esc(title)}</h3>
  <img src="data:image/svg+xml;base64,{encoded}" alt="{esc(title)}">
  <figcaption>{esc(caption)} <a class="print-hide" href="../{drawing}">打开原图</a></figcaption>
</figure>"""


def booklet(base, data, generated, island_trial=None):
    control, single, double = data["variants"]
    fallback = data["d_layout"]["fallback"]
    w32 = opening_length(base, single["openings"][0])
    w43 = opening_length(base, double["openings"][1])
    shown_w43 = double["decision"]["w43_drawn_route_mm"]
    d03 = next(door["retracted_mm"] for door in base.doors if door["id"] == "D03")
    d09 = next(route["min_clear_mm"] for route in control["route_trials"] if route["id"] == "C-NORTH")
    c_oven = next(point["clear_mm"] for route in control["route_trials"]
                  for point in route["bottlenecks"] if point["id"] == "C-B01")
    south_clear = next(route["min_clear_mm"] for route in fallback["route_trials"] if route["target_mm"])
    double_clear = next(route["min_clear_mm"] for route in double["route_trials"] if route["id"] == "D-D-SOUTH")
    schemes = "C／D／E" if island_trial else "C／D"
    decision = (f'<strong>先试 D 单段＋南侧烤箱。</strong> W37 烤箱全开取盘时占用 W32 北线。'
                f'将烤箱放在餐区南侧后，北线图面最窄约 {south_clear} mm。'
                f'D 双段也可达到约 {double_clear} mm，并为保留 W37 柜位提供一条南侧路线。')
    plans = (
        ("drawings/r04-c-comparison.svg", "C 原方案 · 原有动线", "两厅经门厅联系，A02 在西厨灶下试排。"),
        ("drawings/r04-d-single-comparison.svg", "D 单段 · W37 烤箱试排", "红色虚线标出 W37 烤箱操作包络阻断的北线。南侧备选摆法见烤箱柜位对照。"),
        ("drawings/r04-d-double-comparison.svg", "D 双段 · W37 烤箱试排", "青色线路穿过 W43 西段，经家庭活动区到 E01。"),
    )
    island_nav = island_row = island_section = island_link = island_check = ""
    if island_trial:
        e_w32 = opening_length(base, island_trial["openings"][0])
        island = next(item for item in island_trial["furniture_changes"]
                      if item["id"] == island_trial["island_id"])
        size = " × ".join(str(n) for n in island["size_mm"])
        decision = ('<strong>E 用南北向干式岛台接替 W32 南段原墙位。</strong> '
                    '岛台延续两厅分隔，日常通行经门厅与 D09。'
                    f'若希望两厅直接贯通，D 单段＋南侧烤箱的新增路线图面最窄约 {south_clear} mm。')
        plans += (("drawings/r04-e-comparison.svg", "E · W32 纵向岛台",
                   "岛台沿 W32 原线南北向布置。灰色虚线表示经门厅和 D09 的既有路线。"),)
        island_nav = '<a href="#island">W32 岛台</a>'
        island_nav += '<a href="#east-series">F／G／H 东厨系列</a>'
        island_row = (f'<tr><th scope="row">E<br>W32 纵向岛台</th><td>W32 原墙位约 {e_w32} mm 作柜位</td>'
                      f'<td>{size} mm 干式岛台沿原墙线布置。两厅仍经门厅联系。</td>'
                      '<td>沿用南侧烤箱和移桌方案，书柜北移。复核岛台两端收口及东侧取用。</td></tr>')
        detail = sheet("drawings/r04-e-island-detail.svg", "W32 纵向岛台与端头收口",
                       "沿原墙线放样，分别复核岛台两端完成面、东侧取物与门厅既有动线。", generated)
        island_section = f'''<section class="section" id="island" aria-labelledby="island-title">
    <h2 id="island-title">W32 岛台</h2>
    <p class="section-intro">岛台沿 W32 南北向布置，约 {size} mm，台高试排约 {island_trial["island_height_mm"]} mm。东侧长边作为取用面，北、南两端按柜体收口复尺。</p>
    {detail}
  </section>
  <section class="section" id="east-series" aria-labelledby="east-series-title">
    <h2 id="east-series-title">F／G／H 东厨系列</h2>
    <p class="section-intro">主厨移至东厨房 B 与阳台 C，四人桌放在家庭活动区，原西厨改为家政储藏。共用校准底图。</p>
    <p><a href="R04-F-G-H方案对比册.html">打开 F／G／H 对比册及复尺资料</a></p>
  </section>'''
        island_link = ('<li><a href="R04-E复尺记录.html">E 复尺记录</a></li>'
                       '<li><a href="../tables/r04-e-dimensions.csv">E 尺寸表 CSV</a></li>')
        island_check = ('<li><strong>E 岛台放样。</strong> 沿 W32 原线核两端留缝、台角及固定位置。'
                        '把东侧取用、D03 端菜和门厅既有绕行分开复核。</li>')
    plan_sheets = "\n".join(sheet(path, title, caption, generated) for path, title, caption in plans)
    plan_classes = "sheets sheets-extended" if island_trial else "sheets"
    cabinet_sheet = sheet(
        "drawings/r04-d-equipment.svg", "W37 柜位与餐区南墙柜位",
        "左右平面采用相同范围。图中方框表示 900 × 900 mm 模板，门扇与取盘站位分别绘制。",
        generated,
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="162 户型 R04 方案 {schemes} 动线、烤箱柜位与两厅开口对比。">
  <title>162 户型 · {schemes} 方案对比册</title>
  <style>{STYLES}</style>
</head>
<body>
<header class="masthead">
  <div class="masthead-inner">
    <small>162 户型 · R04</small>
    <h1>{schemes} 方案对比册</h1>
    <p>比较西厨烤箱位置、餐桌两侧的通行，以及 W32、W43 两段墙的候选开口范围。</p>
  </div>
</header>
<nav aria-label="方案册章节">
  <a href="#decision">方案比较</a>
  <a href="#plans">通行对照图</a>
  <a href="#equipment">烤箱柜位</a>
{island_nav}
  <a href="#field">现场复核</a>
</nav>
<main>
  <section class="section" id="decision" aria-labelledby="decision-title">
    <h2 id="decision-title">方案比较</h2>
    <p class="decision">{decision}</p>
    <div class="table-scroll" tabindex="0" role="region" aria-label="方案比较表">
      <table>
        <caption>同一四人桌与设备外廓下的试排结果</caption>
        <thead><tr><th scope="col">方案</th><th scope="col">候选开口</th><th scope="col">通行与烤箱使用</th><th scope="col">改动与复核</th></tr></thead>
        <tbody>
          <tr><th scope="row">C 原方案</th><td>保留两厅交界墙</td><td>经门厅绕行，D09 现状估算约 {d09} mm。烤箱开门后，灶前约余 {c_oven} mm。</td><td>拆改量最小。灶下烤箱须按电磁灶与烤箱两份安装图核对。</td></tr>
          <tr><th scope="row">D 单段<br>W37 烤箱</th><td>W32 约 {w32} mm</td><td>D03 旁有热盘落台。烤箱全开取盘时，北侧图示路线受阻。</td><td>复核外移电源、散热及检修，同时检查 D03 端菜转角。</td></tr>
          <tr><th scope="row">D 单段<br>南侧烤箱</th><td>W32 约 {w32} mm</td><td>北线至 E01，图面最窄约 {south_clear} mm。保留冰箱和干式备餐柜。</td><td>南侧局部加深，桌椅西移约 175 mm。复核冰箱抽拉及四椅外拉。</td></tr>
          <tr><th scope="row">D 双段<br>W37 烤箱</th><td>W32 约 {w32} mm<br>W43 候选上限约 {w43} mm</td><td>南线绕过开门、取盘站位和餐椅，图面最窄约 {double_clear} mm。</td><td>W43 西端至图示模板东缘约 {shown_w43} mm，实际开口范围待放样。</td></tr>
{island_row}
        </tbody>
      </table>
    </div>
    <p class="table-note">表内尺寸均为图面估算。各方案沿用 D03 原洞，退扇净口估算约 {d03} mm，现场单列实测。</p>
  </section>

  <section class="section" id="plans" aria-labelledby="plans-title">
    <h2 id="plans-title">通行对照图</h2>
    <p class="section-intro">各全户图采用同一校准底图。需要按比例放样时，打开原图并以 A3 原尺寸打印，比例为 1∶50。方案册可按 A4 横向打印。</p>
    <div class="{plan_classes}">
      {plan_sheets}
    </div>
  </section>

  <section class="section" id="equipment" aria-labelledby="equipment-title">
    <h2 id="equipment-title">烤箱柜位对照</h2>
    <p class="section-intro">D 的两种摆法沿用约 2100 × 600 mm 的西厨台面和约 875 mm 的静态台前净距。A02 操作空间随柜位外移。</p>
    {cabinet_sheet}
  </section>

{island_section}

  <section class="section" id="field" aria-labelledby="field-title">
    <h2 id="field-title">现场复核与选定</h2>
    <ol>
      <li><strong>核边界。</strong> 先复核 W32、W43 的墙体、梁柱、管线及收口，并记录 D03、D09、E01 的实测净口和 W49 外廓。</li>
      <li><strong>复走 D 单段。</strong> 先按南侧烤箱柜位试排，四椅各外拉 450 mm，冰箱全开抽拉，书柜及阅读座位保留各自的 450 mm 使用带。用 900 × 900 mm 模板从 W32 连续走到 E01，再单走 D03 端菜到桌边。</li>
{island_check}
      <li><strong>按实测选定。</strong> 调整桌位、烤箱柜和阅读座位后，单段能通过就选单段。若仍有具体冲突且双段能消除，记录阻点、两案净宽和所需最短 W43 开口。两案均受阻时保留 C 对照，暂停定柜与拆改。</li>
      <li><strong>核定设备与收口。</strong> 按拟选产品安装图确认烤箱柜散热、供电、检修、相邻开门空间及热盘落台。拆改后同步确认墙、地面与吊顶收口。</li>
    </ol>
    <ul class="resource-list print-hide">
      <li><a href="../drawings/r04-d-single-detail.svg">单段开口局部图</a></li>
      <li><a href="../drawings/r04-d-double-detail.svg">双段开口局部图</a></li>
      <li><a href="../drawings/r04-d-west-kitchen.svg">西厨与外延柜立面</a></li>
      <li><a href="../tables/r04-d-comparison.csv">对照表 CSV</a></li>
      <li><a href="../tables/r04-d-dimensions.csv">尺寸表 CSV</a></li>
      <li><a href="R04-D复尺记录.html">D 复尺记录</a></li>
      <li><a href="../tables/r04-d-photo-index.csv">D 照片索引</a></li>
{island_link}
    </ul>
  </section>
</main>
</body>
</html>
"""
