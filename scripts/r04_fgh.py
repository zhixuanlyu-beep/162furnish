"""Assemble the east-kitchen drawings, dimension schedule and comparison booklet."""

from r04 import PAPER_UNIT, Plan, esc, fmt, read_data
from r04_d import csv_sheet
from r04_d_booklet import STYLES
from r04_fgh_drawings import outputs as drawing_outputs
from r04_fgh_records import outputs as record_outputs


BOOKLET = "docs/R04-F-G-H方案对比册.html"
DIMENSIONS = "tables/r04-fgh-dimensions.csv"
COMPARISON = (
    ("serving", "端菜路线"),
    ("chairs", "四椅各拉开 450 mm 后净宽"),
    ("transport", "设备搬运"),
    ("gas", "燃气与排烟条件"),
    ("changes", "改动量"),
)
REGULATION_LINKS = (
    ("燃气工程项目规范 GB 55009-2021",
     "https://www.jingtai.gov.cn/zfxxgk/bmhxzxxgk/xzfzcbmzsjgml/xzjj/fdzdgknr/lzyj/zcfg/art/2025/art_3d1bfff86a94436483c1dcd3d14cba3d.html"),
    ("住宅室内装饰装修管理办法",
     "https://www.mohurd.gov.cn/gongkai/zc/wjk/art/2023/art_17339_775528.html"),
)


def millimetres(value):
    return f"{fmt(value)} mm" if value is not None else "待复尺"


def size_text(size):
    return " × ".join(fmt(value) for value in size) + " mm" if size else ""


def dimension_rows(base, variant):
    """Yield source values and trial estimates, leaving the field column empty."""
    def row(category, item, estimate, *, requirement="", name=None):
        return (
            variant["id"], category, item["id"], name or item["label"], requirement,
            estimate, "", item.get("status", "待现场确认"), item.get("note", ""),
        )

    def footprint(box):
        return size_text([round(value * PAPER_UNIT) for value in base.box(box)[2:]])

    for item in variant["opening_refs"]:
        note = f'图示洞宽 {millimetres(item["span_mm"])}'
        if item.get("clear_mm") is not None:
            note += f'，净口估算 {millimetres(item["clear_mm"])}'
        yield row("门窗与洞口", item, note, name=item.get("label") or item["role"])
    for section, category in (("equipment", "设备"), ("counters", "柜台"), ("furniture", "家具")):
        for item in variant[section]:
            if item.get("omit") or (section == "equipment" and item["id"] == "B01"):
                continue
            yield row(category, item, footprint(item["box"]), requirement=size_text(item.get("size_mm")))
    alternate = variant["fridge_alternate"]
    yield row("设备备选", alternate, footprint(alternate["box"]), requirement=size_text(alternate["size_mm"]))
    for item in variant["dimensions"]:
        yield row("试排尺寸", item, item["drawing_estimate"], name=item.get("name"))
    for section, category in (("operation_envelopes", "家具使用区"), ("equipment_openings", "设备启闭与操作")):
        for item in variant[section]:
            if item.get("box"):
                reference = item.get("furniture") or item.get("equipment_id") or item.get("equipment")
                yield row(category, item, footprint(item["box"]), name=item.get("label") or reference or item["id"])
    for item in variant["service_points"]:
        yield row("机电点位", item, item.get("drawing_estimate") or "图面候选，现场确认")
    for item in variant["routes"]:
        estimate = f'路线长约 {millimetres(item["length_mm"])}，净宽 {millimetres(item["min_clear_mm"])}'
        yield row("试走路线", item, estimate,
                  requirement=millimetres(item["target_mm"]) if item.get("target_mm") else "")
        for point in item.get("bottlenecks", []):
            yield row("路线净宽", point, millimetres(point.get("clear_mm")), name=item["label"])
    for option in variant["laundry"]["placements"]:
        estimate = (f'机身 {footprint(option["box"])}，机门试排 {footprint(option["door_box"])}，'
                    f'检修试排 {footprint(option["maintenance_box"])}')
        yield row("洗衣候选 · B01", option, estimate, requirement=size_text(option["size_mm"]))
        for check in option["checks"]:
            yield row("洗衣复核 · B01", check, check["drawing_estimate"])
    for check in variant["checks"]:
        yield row("现场复核", check, check["drawing_estimate"])


def comparison_table(variants):
    headers = "".join(f'<th scope="col">{esc(variant["label"])}</th>' for variant in variants)
    rows = []
    for field, title in COMPARISON:
        cells = "".join(f'<td>{esc(variant["comparison"][field])}</td>' for variant in variants)
        rows.append(f'<tr><th scope="row">{esc(title)}</th>{cells}</tr>')
    return (
        '<div class="table-scroll" tabindex="0" role="region" aria-label="F／G／H 方案比较表">'
        '<table><caption>同一户型底图、设备外廓与四椅使用状态</caption>'
        f'<thead><tr><th scope="col">比较项目</th>{headers}</tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
    )


def figure(drawing, title, caption):
    return f"""<figure class="sheet">
  <h3>{esc(title)}</h3>
  <a href="../{drawing}"><img src="../{drawing}" alt="{esc(title)}"></a>
  <figcaption>{esc(caption)} <a class="print-hide" href="../{drawing}">打开原图</a></figcaption>
</figure>"""


def booklet(variants):
    plans = []
    kitchens = []
    records = []
    for variant in variants:
        letter = variant["id"]
        slug = f"r04-{letter.lower()}"
        plans.append(figure(f"drawings/{slug}-full.svg", f"{letter} 全户图 · A3 1∶50",
                            variant["description"]))
        kitchens.append(figure(f"drawings/{slug}-kitchen.svg", f"{letter} 东厨房 B 与阳台 C",
                               "放大核对灶位、水槽、门窗、设备开启和操作区。"))
        records.append(f'<li><a href="R04-{letter}复尺记录.html">{letter} 离线复尺记录</a></li>')
    laundry = figure("drawings/r04-f-laundry.svg", "B01 三处落位",
                     "按相同 650 × 650 mm 机身比较西卫、东卫和阳台 A。")
    regulation = " · ".join(f'<a href="{url}">{esc(title)}</a>' for title, url in REGULATION_LINKS)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>162 户型 · F／G／H 东厨方案对比册</title>
  <style>{STYLES}</style>
</head>
<body>
<header class="masthead">
  <div class="masthead-inner">
    <small>162 户型 · R04</small>
    <h1>F／G／H 东厨方案对比册</h1>
    <p>主厨试排在东厨房 B 及相连的阳台 C，四人餐桌移至家庭活动区西半部，原西厨改为家政储藏。</p>
  </div>
</header>
<nav aria-label="方案册章节">
  <a href="#decision">方案比较</a>
  <a href="#plans">全户图</a>
  <a href="#kitchens">东厨放大图</a>
  <a href="#laundry">洗衣落位</a>
  <a href="#field">复尺与核验</a>
  <a href="R04-C-D-E方案对比册.html">C／D／E 西厨系列</a>
</nav>
<main>
  <section class="section" id="decision" aria-labelledby="decision-title">
    <h2 id="decision-title">方案比较</h2>
    <p class="decision">以 F 的室内灶位与阳台干区为基准。G 的洗切站位受阻时采用 F 的干区布置。H 作为条件比选，保留室内灶位用于对照。</p>
    {comparison_table(variants)}
  </section>
  <section class="section" id="plans" aria-labelledby="plans-title">
    <h2 id="plans-title">全户图</h2>
    <p class="section-intro">打开原图，按 A3、实际大小或 100% 打印得到 1∶50 图纸。先核图上比例尺。</p>
    <div class="sheets">{"".join(plans)}</div>
  </section>
  <section class="section" id="kitchens" aria-labelledby="kitchens-title">
    <h2 id="kitchens-title">东厨房 B 与阳台 C</h2>
    <p class="section-intro">原图标注东厨约 5.5 m²、阳台 C 约 1.9 m²。模型估读阳台进深约 1020 mm，D06 图示洞宽约 735 mm。现场按完成面复尺。沿用 D06 洞口及墙垛并保留 E02。</p>
    <div class="sheets">{"".join(kitchens)}</div>
  </section>
  <section class="section" id="laundry" aria-labelledby="laundry-title">
    <h2 id="laundry-title">洗衣落位</h2>
    {laundry}
    <ul>
      <li>西卫核洁具和门扇。机门全开时，量取衣、检修及仍可通行的空间。</li>
      <li>东卫 D08 净宽图面约 625 mm，比 650 mm 试排机身少 25 mm。用包装和裸机实际外廓分别核验门套及转角，再判定搬入可行性。</li>
      <li>阳台 A 核原排水用途、防水和门槛。三个落位均记录进场、给排水、电源与检修条件。</li>
    </ul>
  </section>
  <section class="section" id="field" aria-labelledby="field-title">
    <h2 id="field-title">复尺与核验</h2>
    <ol>
      <li>四椅各外拉 450 mm，实走端菜、E01／E02 转角及通往多功能房和东卫的路线。记录固定家具、椅背、设备门和抽屉占用后的最小净宽。</li>
      <li>实量包装外廓和门套。独立试排烤箱柜。若冰箱与 E02 门扇或操作带冲突，试东侧餐区边缘，再复核 E01。</li>
      <li>查原燃气点、原烟道、拟用排烟路径、补风、隔断、窗扇、D06 实际净口、门槛及阳台设计用途。阳台洗切单独核排水和防水，阳台燃气烹饪待燃气单位与物业确认。{regulation}</li>
    </ol>
    <ul>{"".join(records)}<li><a href="../{DIMENSIONS}">F／G／H 尺寸表 CSV</a></li></ul>
  </section>
</main>
</body>
</html>
"""


def outputs(source, variants):
    base = Plan(source, read_data("r04-c"))
    by_id = {variant["id"]: variant for variant in variants}
    headers = ("方案", "类别", "编号", "项目", "标称或目标", "图面估算", "现场实测", "状态", "复核说明")
    rows = [row for variant in variants for row in dimension_rows(base, variant)]
    return {
        **drawing_outputs(base, by_id),
        **record_outputs(variants, source),
        DIMENSIONS: csv_sheet(headers, rows),
        BOOKLET: booklet(variants),
    }
