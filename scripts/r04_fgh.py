"""Assemble the selected H drawings, dimension schedule and booklet."""

from r04 import PAPER_UNIT, Plan, esc, fmt, read_data
from r04_d import csv_sheet
from r04_d_booklet import STYLES
from r04_fgh_drawings import outputs as drawing_outputs
from r04_fgh_layout import apply_common_layout
from r04_fgh_records import outputs as record_outputs


BOOKLET = "docs/R04-H方案册.html"
DIMENSIONS = "tables/r04-h-dimensions.csv"
WEST_LIVING_DRAWING = "drawings/r04-h-west-living.svg"
REGULATION_LINKS = (
    ("燃气工程项目规范 GB 55009-2021",
     "https://www.jingtai.gov.cn/zfxxgk/bmhxzxxgk/xzfzcbmzsjgml/xzjj/fdzdgknr/lzyj/zcfg/art/2025/art_3d1bfff86a94436483c1dcd3d14cba3d.html"),
    ("住宅室内装饰装修管理办法",
     "https://www.mohurd.gov.cn/gongkai/zc/wjk/art/2023/art_17339_775528.html"),
)
GAS_REGULATION = (
    "《城镇燃气管理条例》",
    "https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/bgt/art/2023/art_335c4cbf82244ad1be861b5d21260bc2.html",
)


def millimetres(value):
    return f"{fmt(value)} mm" if value is not None else "待复尺"


def size_text(size):
    return " × ".join(fmt(value) for value in size) + " mm" if size else ""


def passage_depth(base, variant):
    passage = next(room for room in variant["rooms"] if room["id"] == "passage")
    return round(base.box(passage["floor"][0])[3] * PAPER_UNIT)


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
    for item in variant["dimensions"]:
        yield row("试排尺寸", item, item["drawing_estimate"], name=item.get("name"))
    study = variant["study_trial"]
    for desk in study["dual"]["desks"]:
        yield row("书房双工位局部比选", desk | {"note": "标称按沿墙长 × 进深，图面按东西 × 南北。"},
                  footprint(desk["box"]), requirement="1100 × 550 mm")
    for key, identifier, label, note in (
        ("occupied_clear_mm", "H-STUDY-DUAL-SEATED", "双工位两人就坐侧边余量",
         "按 650 mm 椅后使用带估算，靠门工位需起身收椅让行。"),
        ("tucked_clear_mm", "H-STUDY-DUAL-TUCKED", "双工位收椅让行净宽",
         "收椅后椅背超出桌前缘最多 300 mm。室内连续放样，D03 既有净口另量。"),
    ):
        yield row("书房使用状态", {"id": identifier, "label": label, "note": note}, millimetres(study[key]),
                  requirement=millimetres(study["entrance_target_mm"]) if key == "tucked_clear_mm" else "")
    yield row("通道净宽", {"id": "H-EAST-PASSAGE", "label": "东过道南北向净深",
                         "note": "地面净空，复核 E01、E02、D08 交接及洗衣机转角。"},
              millimetres(passage_depth(base, variant)))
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
    for item in variant["routes"]:
        if item["kind"] == "fridge-walk":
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
    for walk in variant["fridge_trial"]["walks"]:
        status = "图面达到目标，待实测" if walk["fits"] else "图面受阻，待实测"
        estimate = f'{millimetres(walk["model_clear_mm"])}，{template_difference(walk)}'
        blockers = "、".join(walk["blockers"])
        yield row("D09 至 E01 模板连续试走", walk | {"status": status, "note": blockers or walk["note"]},
                  estimate, requirement="900 × 900 mm")
    west = variant["west_living"]
    for key, identifier, label in (
        ("sofa_north_mm", "L01-NORTH", "L01 沙发背至北墙"),
        ("sofa_west_mm", "L01-WEST", "L01 沙发西端至西侧完成面"),
        ("tv_rear_mm", "L04-REAR", "L04 柜后至南墙"),
        ("table_gap_mm", "L03-SOFA", "L03 至沙发前缘"),
        ("table_service_shift_mm", "L03-SERVICE-SHIFT", "L03 检修时向沙发侧移"),
        ("storage_access_mm", "WEST-STORAGE-ACCESS", "南墙两柜取物带"),
    ):
        measure = millimetres(west[key])
        yield row("西客厅放样", {"id": identifier, "label": label}, measure, requirement=measure)
    yield row("西客厅放样", {"id": "L04-SERVICE-AVAILABLE", "label": "L04 柜前检修可用深度",
                            "note": "茶几移位后测抽屉全开、检修所需深度和最窄剩余净距。"},
              millimetres(west["service_available_mm"]))
    for condition in west["conditions"]:
        for item in condition["envelopes"] + condition["furniture_overrides"]:
            yield row("西客厅操作外廓", item, footprint(item["box"]),
                      name=f'{condition["label"]} · {item["label"]}')
    yield row("沙发搬入试走", west["delivery"], "实际包装或拆分最大外廓待复尺")
    for walk in west["walks"]:
        status = "图面达到目标，待实测" if walk["fits"] else "图面受阻，待实测"
        estimate = f'{millimetres(walk["model_clear_mm"])}，{template_difference(walk)}'
        target = walk["target_mm"]
        yield row("西客厅厅内分支", walk | {"status": status}, estimate,
                  requirement=f"{target} × {target} mm")
    washer = variant["laundry_trials"]["primary"]
    estimate = (f'机身宽 × 深 {size_text(washer["size_mm"])}，机门朝西，'
                f'机门试排 {footprint(washer["door_box"])}，检修试排 {footprint(washer["maintenance_box"])}')
    yield row("洗衣落位 · B01", washer, estimate, requirement=size_text(washer["size_mm"]))
    for check in washer["checks"]:
        yield row("洗衣复核 · B01", check, check["drawing_estimate"])
    for check in variant["checks"]:
        yield row("现场复核", check, check["drawing_estimate"])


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
        '<table><caption>四椅各外拉 450 mm · D09 门内至 E01 · 900 × 900 mm 方形模板</caption>'
        '<thead><tr><th scope="col">冰箱开启状态</th><th scope="col">图面连续净宽</th>'
        '<th scope="col">距目标</th><th scope="col">图面阻点</th><th scope="col">现场实测</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
    )


def west_living_summary(h):
    west = h["west_living"]
    furniture = {item["id"]: item for item in h["furniture"]}
    sofa, table, tv, cabinet, low = (size_text(furniture[key]["size_mm"])
                                      for key in ("L01", "L03", "L04", "C-SIDEBOARD", "F-SOUTH-LOW"))
    doors = {item["id"]: item for item in h["doors"]}
    d10, d12 = (millimetres(doors[key]["clear_mm"]) for key in ("D10", "D12"))
    return f"""<ul>
      <li>L01 三人沙发 {sofa} 朝南，背距北墙 {millimetres(west["sofa_north_mm"])}，西端距西侧完成面 {millimetres(west["sofa_west_mm"])}。L04 电视柜 {tv} 沿南墙与沙发中轴对齐，柜后按 {millimetres(west["tv_rear_mm"])} 试排。L03 茶几 {table} 同轴摆放，距沙发前缘约 {millimetres(west["table_gap_mm"])}。</li>
      <li>{esc(west["av_note"])}检修时将茶几向沙发移 {millimetres(west["table_service_shift_mm"])}，柜前图面可用深度约 {millimetres(west["service_available_mm"])}。按拟选柜体复核抽屉全开和检修外廓。</li>
      <li>南墙保留 {cabinet} 推拉柜和 {low} 续接矮柜，柜前留 {millimetres(west["storage_access_mm"])} 取物带。{esc(west["inventory_note"])}</li>
      <li>由 D10 门扇扫掠区以西起步，模板试走至各门的厅内侧。D01 次卧与 D04 阳台 A 沿沙发背后通过，保留沙发西端转身空间。D02 主卧、D03 书房和 D12 西卫在客厅东侧分流。D10 图面净口约 {d10}，D12 约 {d12}，两处既有门洞各自实测。</li>
      <li>搬入路线为 {esc(west["delivery"]["label"])}。{esc(west["delivery_note"])}</li>
    </ul>"""


def west_living_walk_table(walks):
    rows = []
    for walk in walks:
        target = walk["target_mm"]
        rows.append(f'<tr><th scope="row">{esc(walk["label"])}</th><td>{target} × {target} mm</td>'
                    f'<td>{millimetres(walk["model_clear_mm"])}</td><td>{template_difference(walk)}</td>'
                    '<td>待实测</td></tr>')
    return (
        '<div class="table-scroll" tabindex="0" role="region" aria-label="西客厅厅内分支净宽">'
        '<table><caption>西客厅五条厅内分支 · 三种使用工况</caption>'
        '<thead><tr><th scope="col">分支与工况</th><th scope="col">方形模板</th>'
        '<th scope="col">图面连续净宽</th><th scope="col">距目标</th><th scope="col">现场实测</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
    )


def figure(drawing, title, caption):
    return f"""<figure class="sheet">
  <h3>{esc(title)}</h3>
  <a href="../{drawing}"><img src="../{drawing}" alt="{esc(title)}"></a>
  <figcaption>{esc(caption)} <a class="print-hide" href="../{drawing}">打开原图</a></figcaption>
</figure>"""


def booklet(base, h):
    full = figure("drawings/r04-h-full.svg", "A3 全户图 · 1∶50", h["description"])
    kitchen = figure("drawings/r04-h-kitchen.svg", "东厨房 B 与阳台 C 放样图",
                     "核对灶位、水槽、门窗、设备开启和操作区。")
    details = figure("drawings/r04-h-details.svg", "餐厅及多功能房放样图",
                     "复核餐厅、多功能房办公与留宿、西客厅封闭收纳和阳台 A 窗前通行。")
    study = h["study_trial"]
    study_drawing = figure("drawings/r04-h-study.svg", "原西厨房改书房",
                           "单人工位为全户图落位。双工位分两人就坐及收椅让行放样。")
    west_living_drawing = figure(WEST_LIVING_DRAWING, "西客厅动线放样图",
                                 "五条厅内分支分别按日常摆位、封闭柜取物和电视柜检修校核。")
    h_washer = h["laundry_trials"]["primary"]
    washer_width, washer_depth = h_washer["size_mm"]
    washer_route = " → ".join(h_washer["opening_ids"])
    d08_clear = next(item["clear_mm"] for item in h["opening_refs"] if item["id"] == "D08")
    laundry = figure("drawings/r04-h-laundry.svg", "东卫 B01 搬入及开门检修放样",
                       f'机身宽 × 深 {size_text(h_washer["size_mm"])}，东南侧落位，机门朝西。'
                       "图面试排，待现场与产品安装图复核。")
    regulation = " · ".join(f'<a href="{url}">{esc(title)}</a>' for title, url in REGULATION_LINKS)
    gas_title, gas_url = GAS_REGULATION
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>162 户型 · H 方案册</title>
  <style>{STYLES}</style>
</head>
<body>
<header class="masthead">
  <div class="masthead-inner">
    <small>162 户型 · R04</small>
    <h1>H 方案册</h1>
    <p>阳台 C 燃气、东厨房 B 洗切及东卫洗衣。原西厨房改为书房，西客厅沙发朝南，餐厅布置四人桌、餐边柜和冰箱。</p>
  </div>
</header>
<nav aria-label="方案册章节">
  <a href="#plans">全户图</a>
  <a href="#details">局部放样</a>
  <a href="#west-living">西客厅动线</a>
  <a href="#study">书房工位</a>
  <a href="#dining">餐厅通行</a>
  <a href="#kitchens">东厨放大图</a>
  <a href="#laundry">洗衣落位</a>
  <a href="#field">复尺与核验</a>
</nav>
<main>
  <section class="section" id="plans" aria-labelledby="plans-title">
    <h2 id="plans-title">全户图</h2>
    <p class="section-intro">打开原图，按 A3、实际大小或 100% 打印得到 1∶50 图纸。先核图上比例尺。</p>
    {full}
  </section>
  <section class="section" id="details" aria-labelledby="details-title">
    <h2 id="details-title">局部放样</h2>
    <p class="section-intro">核对餐厅、多功能房办公与留宿、西客厅封闭柜和阳台 A。图面估算与现场实测分列。</p>
    {details}
  </section>
  <section class="section" id="west-living" aria-labelledby="west-living-title">
    <h2 id="west-living-title">西客厅家具、电器与动线</h2>
    {west_living_drawing}
    {west_living_summary(h)}
    {west_living_walk_table(h["west_living"]["walks"])}
  </section>
  <section class="section" id="study" aria-labelledby="study-title">
    <h2 id="study-title">书房工位</h2>
    {study_drawing}
    <ul>
      <li>主图按北侧 1200 × 600 mm 单人桌放样，原餐厅书柜移至书房西墙。核 X4 窗扇、屏幕反光、拉椅、取书和 D03 进出。</li>
      <li>东墙双工位各为 1100 × 550 mm。两人就坐时侧边约 {millimetres(study["occupied_clear_mm"])}。靠门工位起身收椅后图面约 {millimetres(study["tucked_clear_mm"])}，室内连续试走目标 {millimetres(study["entrance_target_mm"])}，D03 既有净口单列。</li>
      <li>家政物品移出书房，先盘点西客厅封闭柜可用容量，单列缺口。现场记录电源、网口、走线和原厨给排水及燃气点位，由相应专业人员确认处置条件。</li>
    </ul>
  </section>
  <section class="section" id="dining" aria-labelledby="dining-title">
    <h2 id="dining-title">餐厅通行</h2>
    <p>1190 × 700 mm 四人桌南北向布置，桌西边距西墙 1350 mm，北端落菜。西墙北段布置 1200 × 350 mm 餐边浅柜，柜前保留 450 mm 取物带。</p>
    <p>冰箱设在餐厅东北角，取用面朝西。全开外伸按 500 mm 图面试排，按产品图核门扇、抽屉和散热。D09 净口约 700 mm，E01 净口约 950 mm，现场分别实测。</p>
    <p>东过道南北向净深图面约 {millimetres(passage_depth(base, h))}，保持地面净空。分别复走 E02 → E01 → 餐桌北端、餐厅至多功能房及 E01 → D08。</p>
    {fridge_walk_table(h["fridge_trial"]["walks"])}
  </section>
  <section class="section" id="kitchens" aria-labelledby="kitchens-title">
    <h2 id="kitchens-title">东厨房 B 与阳台 C</h2>
    <p class="section-intro">原图标注东厨约 5.5 m²、阳台 C 约 1.9 m²。模型估读阳台进深约 1020 mm，D06 图示洞宽约 735 mm。现场按完成面复尺。沿用 D06 洞口及墙垛并保留 E02。</p>
    <p>H 端菜路线为阳台 C → D06 → 室内热菜落台 → E02 → E01 → 餐桌北端。分别放样 D06 门槛、窗扇与灶前站位，以及 E02 门扇与烤箱门全开冲突。</p>
    {kitchen}
  </section>
  <section class="section" id="laundry" aria-labelledby="laundry-title">
    <h2 id="laundry-title">洗衣落位</h2>
    {laundry}
    <ul>
      <li>沿 {washer_route} 量最窄净口、门槛和转角，分别按包装与裸机最大外廓试走。D08 图面净口约 {millimetres(d08_clear)}，比 {millimetres(washer_width)} 机身宽度多 {millimetres(d08_clear - washer_width)}。重点实测 {millimetres(washer_depth)} 机深在东过道和入卫后的转向。</li>
      <li>按产品安装图核把手、接管、机门全开、洁具使用、排水、防水、电源和检修。进场或安装条件未通过时，记录阻点和差值，暂停该机型下单与相关柜体定尺。</li>
    </ul>
  </section>
  <section class="section" id="field" aria-labelledby="field-title">
    <h2 id="field-title">复尺与核验</h2>
    <ol>
      <li>四椅各外拉 450 mm，分别在冰箱关门和全开时，用 900 × 900 mm 模板从 D09 门内连续走至 E01。另走端菜、餐厅至多功能房和东卫路线。既有门洞净宽单列，多功能房推拉门成品目标为 800 mm。</li>
      <li>由燃气经营单位和物业核实灶位、隔断、补风、排烟路径及窗扇开启条件，记录确认结果。通过现场核验后确定灶位和相关柜体。<a href="{gas_url}">{gas_title}</a> · {regulation}</li>
    </ol>
    <ul><li><a href="R04-H复尺记录.html">H 离线复尺记录</a></li><li><a href="../{DIMENSIONS}">H 尺寸表 CSV</a></li><li><a href="../reference/original-floor-plan.jpg">原始户型图</a></li></ul>
  </section>
</main>
</body>
</html>
"""


def outputs(source, variant):
    base = Plan(source, read_data("r04-c"))
    h = apply_common_layout(Plan(source, variant), variant)
    headers = ("方案", "类别", "编号", "项目", "标称或目标", "图面估算", "现场实测", "状态", "复核说明")
    return {
        **drawing_outputs(base, h),
        **record_outputs([h], source),
        DIMENSIONS: csv_sheet(headers, dimension_rows(base, h)),
        BOOKLET: booklet(base, h),
    }
