"""Assemble the east-kitchen drawings, dimension schedule and comparison booklet."""

from r04 import PAPER_UNIT, Plan, esc, fmt, read_data
from r04_d import csv_sheet
from r04_d_booklet import STYLES
from r04_fgh_drawings import outputs as drawing_outputs
from r04_fgh_layout import apply_common_layout
from r04_fgh_records import outputs as record_outputs


BOOKLET = "docs/R04-F-G-H方案对比册.html"
DIMENSIONS = "tables/r04-fgh-dimensions.csv"
COMPARISON = (
    ("layout", "共同布局"),
    ("dining", "东侧餐区与四椅"),
    ("fridge", "冰箱取用与阅读位"),
    ("multifunction", "多功能房两种使用状态"),
    ("serving", "端菜路线"),
    ("chairs", "四椅各拉开 450 mm 后净宽"),
    ("transport", "设备搬运"),
    ("gas", "燃气与排烟条件"),
    ("laundry", "洗衣与阳台 A"),
    ("changes", "改动量"),
    ("fallback", "候选受阻时保留的对照"),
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

    opening_refs = {item["id"]: item for item in variant["opening_refs"]}
    for door in variant["doors"]:
        opening_refs.setdefault(door["id"], door)
    for item in opening_refs.values():
        estimate = f'图示洞宽 {millimetres(item["span_mm"])}'
        estimate += f'，净口估算 {millimetres(item["clear_mm"])}' if item.get("clear_mm") is not None else "，净口待复尺"
        target = millimetres(item["target_mm"]) if item.get("target_mm") else ""
        yield row("门窗与洞口", item, estimate, requirement=target, name=item.get("label") or item.get("role"))
    for section, category in (("equipment", "设备"), ("counters", "柜台"), ("furniture", "家具")):
        for item in variant[section]:
            if item.get("omit") or (section == "equipment" and item["id"] == "B01"):
                continue
            yield row(category, item, footprint(item["box"]), requirement=size_text(item.get("size_mm")))
    alternate = variant["fridge_alternate"]
    yield row("设备备选", alternate, footprint(alternate["box"]), requirement=size_text(alternate["size_mm"]))
    for item in variant["dimensions"]:
        yield row("试排尺寸", item, item["drawing_estimate"], name=item.get("name"))
    states = variant["multifunction_states"]
    for key, name, note in (
        ("office", "办公状态家具间净距", "书椅外拉后到收拢沙发的横向净距。"),
        ("guest", "留宿状态床侧净距", "沙发床向西展开后到收拢书椅的横向净距。"),
    ):
        item = {"id": f"FLEX-{key.upper()}", "label": name, "note": note + "另核推拉门与 D05。"}
        yield row("多功能房使用状态", item, millimetres(states[key]["side_gap_mm"]))
    for section, category in (("operation_envelopes", "家具使用区"), ("equipment_openings", "设备启闭与操作")):
        for item in variant[section]:
            if item.get("box"):
                reference = item.get("furniture") or item.get("equipment_id") or item.get("equipment")
                yield row(category, item, footprint(item["box"]), name=item.get("label") or reference or item["id"])
    for item in variant["service_points"]:
        yield row("机电点位", item, item.get("drawing_estimate") or "图面候选，现场确认")
    walks = variant["fridge_trial"]["walks"]
    walk_ids = {walk["id"] for walk in walks}
    for item in variant["routes"]:
        if item["id"] in walk_ids:
            continue
        estimate = "路线净宽待放样"
        if item.get("model_clear_mm") is not None:
            estimate = f'路线图面净宽 {millimetres(item["model_clear_mm"])}'
        elif item.get("opening_estimate_mm") is not None:
            estimate = f'门洞净口估算 {millimetres(item["opening_estimate_mm"])}，路线待放样'
        if item.get("length_mm") is not None:
            estimate = f'路线长约 {millimetres(item["length_mm"])}，{estimate}'
        yield row("试走路线", item, estimate,
                  requirement=millimetres(item["target_mm"]) if item.get("target_mm") else "")
        for point in item.get("bottlenecks", []):
            yield row("路线净宽", point, millimetres(point.get("clear_mm")), name=item["label"])
    for walk in walks:
        status = "图面达到目标，待实测" if walk["fits"] else "图面受阻，待实测"
        estimate = f'{millimetres(walk["model_clear_mm"])}，{template_difference(walk)}'
        blockers = "、".join(walk["blockers"])
        yield row("D09 至 E01 模板连续试走", walk | {"status": status, "note": blockers or walk["note"]},
                  estimate, requirement="900 × 900 mm")
    placements = {item["room"]: item for item in variant["laundry"]["placements"]}
    laundry_status = {
        "balcony-a": "首选图面试排，待复尺",
        "bath-a": "条件备选，待复尺",
        "bath-b": "D08 图面进场受阻，待复尺",
    }
    for room, status in laundry_status.items():
        option = placements[room] | {"status": status}
        estimate = (f'机身 {footprint(option["box"])}，机门试排 {footprint(option["door_box"])}，'
                    f'检修试排 {footprint(option["maintenance_box"])}')
        yield row("洗衣候选 · B01", option, estimate, requirement=size_text(option["size_mm"]))
        for check in option["checks"]:
            yield row("洗衣复核 · B01", check, check["drawing_estimate"])
    for check in variant["checks"]:
        if check["id"] not in {"A04-IN", "A04-E01"}:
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


def template_difference(walk):
    difference = walk["model_clear_mm"] - walk["target_mm"]
    if difference < 0:
        return f"差 {millimetres(-difference)}"
    return f"余 {millimetres(difference)}"


def fridge_walk_table(walks):
    rows = []
    for walk in walks:
        location = "、".join(walk["blockers"]) or "全程达到图面目标"
        rows.append(f'<tr><th scope="row">{esc(walk["label"])}</th>'
                    f'<td>{millimetres(walk["model_clear_mm"])}</td>'
                    f'<td>{template_difference(walk)}</td><td>{esc(location)}</td><td>待实测</td></tr>')
    return (
        '<div class="table-scroll" tabindex="0" role="region" aria-label="D09 门内至 E01 连续试走">'
        '<table><caption>四椅各外拉 450 mm 后从 D09 门内至 E01 · 900 × 900 mm 方形模板</caption>'
        '<thead><tr><th scope="col">冰箱位置与状态</th><th scope="col">图面连续净宽</th>'
        '<th scope="col">距目标</th><th scope="col">图面阻点</th><th scope="col">现场实测</th></tr></thead>'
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
    details = []
    records = []
    for variant in variants:
        letter = variant["id"]
        slug = f"r04-{letter.lower()}"
        plans.append(figure(f"drawings/{slug}-full.svg", f"{letter} 全户图 · A3 1∶50",
                            variant["description"]))
        kitchens.append(figure(f"drawings/{slug}-kitchen.svg", f"{letter} 东厨房 B 与阳台 C",
                               "放大核对灶位、水槽、门窗、设备开启和操作区。"))
        details.append(figure(f"drawings/{slug}-details.svg", f"{letter} 局部放样",
                              "东侧餐区 · 多功能房 · 办公 · 多功能房 · 留宿 · 西客厅与家政 · 阳台 A · 洗衣机。"))
        records.append(f'<li><a href="R04-{letter}复尺记录.html">{letter} 离线复尺记录</a></li>')
    laundry = figure("drawings/r04-f-laundry.svg", "B01 三处落位",
                     "按相同 650 × 650 mm 机身比较西卫、东卫和阳台 A。")
    original = figure("drawings/r04-f-original.svg", "原 F／G／H 布局对照",
                      "按同一校准底图核对原餐桌、椅位及东南侧冰箱。")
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
  <a href="#details">局部放样</a>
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
    <p>四椅外拉后，模板从 D09 门内起步，连续走过 E01。D09 净口约 700 mm，E01 净口约 950 mm，均单列复尺。冰箱全开外伸按 500 mm 试排，按选型复核门扇、抽屉和散热。局部阻点为沿图面试走路线的模板接触位置。</p>
    {fridge_walk_table(variants[0]["fridge_trial"]["walks"])}
  </section>
  <section class="section" id="plans" aria-labelledby="plans-title">
    <h2 id="plans-title">全户图</h2>
    <p class="section-intro">打开原图，按 A3、实际大小或 100% 打印得到 1∶50 图纸。先核图上比例尺。</p>
    <div class="sheets">{"".join(plans)}</div>
  </section>
  <section class="section" id="details" aria-labelledby="details-title">
    <h2 id="details-title">局部放样</h2>
    <p class="section-intro">局部图分别核对东侧餐区、多功能房 · 办公、多功能房 · 留宿、西客厅与家政、阳台 A · 洗衣机。图面估算与现场实测分列。</p>
    {original}
    <div class="sheets">{"".join(details)}</div>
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
      <li>阳台 A 南段优先，机门朝北。核 D04 搬入、门槛、窗扇、给排水、防水和检修。</li>
      <li>阳台 A 条件不满足时转核西卫 D12、洁具和门扇。机门全开时，量取衣、检修和剩余通行空间。</li>
      <li>东卫 D08 净宽图面约 625 mm，比 650 mm 试排机身少 25 mm。用包装和裸机实际外廓分别核验门套及转角，再判定搬入可行性。</li>
    </ul>
  </section>
  <section class="section" id="field" aria-labelledby="field-title">
    <h2 id="field-title">复尺与核验</h2>
    <ol>
      <li>四椅各外拉 450 mm，实走端菜、E01／E02 转角及通往多功能房和东卫的路线。记录固定家具、椅背、设备门和抽屉占用后的最小净宽。</li>
      <li>实量包装外廓和门套。独立试排烤箱柜。从 D09 门内以 900 × 900 mm 模板连续试走至 E01，分别核冰箱关门与全开状态。再走 E02 至餐桌北端、餐区至多功能房及东卫。冰箱两处落位均受阻时，在对比册标出具体阻点和差值，保留原布置作对照。</li>
      <li>查原燃气点、原烟道、拟用排烟路径、补风、隔断、窗扇、D06 实际净口、门槛及阳台设计用途。阳台洗切单独核排水和防水，阳台燃气烹饪待燃气单位与物业确认。{regulation}</li>
    </ol>
    <ul>{"".join(records)}<li><a href="../{DIMENSIONS}">F／G／H 尺寸表 CSV</a></li><li><a href="../reference/original-floor-plan.jpg">原始户型图</a></li><li><a href="../drawings/r04-f-original.svg">原 F／G／H 布局对照</a></li></ul>
  </section>
</main>
</body>
</html>
"""


def outputs(source, variants):
    base = Plan(source, read_data("r04-c"))
    variants = [apply_common_layout(Plan(source, variant), variant) for variant in variants]
    by_id = {variant["id"]: variant for variant in variants}
    headers = ("方案", "类别", "编号", "项目", "标称或目标", "图面估算", "现场实测", "状态", "复核说明")
    rows = [row for variant in variants for row in dimension_rows(base, variant)]
    return {
        **drawing_outputs(base, by_id),
        **record_outputs(variants, source),
        DIMENSIONS: csv_sheet(headers, rows),
        BOOKLET: booklet(variants),
    }
