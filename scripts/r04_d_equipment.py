"""Draw Scheme D west-kitchen and outboard oven-cabinet equipment sheets.

The plan records supplied by ``r04_d.comparison_outputs`` are the source of
truth for both the preferred and fallback placements.  Service interfaces
without a measured coordinate stay as named targets with field blanks.
"""

from r04 import PAPER_UNIT, esc, fmt, label, line, rect
from r04_d import TRIAL_STYLES, draw_trial
from r04_equipment import STYLES as EQUIPMENT_STYLES
from r04_measured import STYLES as PLAN_STYLES, crop_extent


D_STYLES = PLAN_STYLES + EQUIPMENT_STYLES + TRIAL_STYLES + """
  .d-cabinet {fill:#e6efe2;stroke:#2f725f;stroke-width:1.1}
  .d-oven {fill:#f6fbfc;stroke:#397f93;stroke-width:.85}
  .d-outline {fill:none;stroke:#1c735d;stroke-width:1.35;stroke-dasharray:2.2 1.2}
  .d-note {fill:#9a5c22;font-weight:700}
  .d-card {fill:#f8f5eb;stroke:#b8c5b7;stroke-width:.7}
  .d-wall {stroke:#536b60;stroke-width:1.1}
  .d-check {font-size:4px;fill:#344a40}
"""


def sheet_start(title, description, subtitle):
    return [
        '<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" '
        'viewBox="-28 -50 700 495" role="img" aria-labelledby="sheet-title sheet-desc">',
        f'<title id="sheet-title">{esc(title)}</title>',
        f'<desc id="sheet-desc">{esc(description)}</desc>',
        f"<style>{D_STYLES}</style>",
        '<path class="paper" d="M -28 -50 H 672 V 445 H -28 Z"/>',
        label((-8, -20), title, "title"),
        label((-8, -10), subtitle, "subtitle"),
        line((-8, -5), (653, -5), "rule"),
    ]


def records(plan, section):
    return plan.scheme.get(section, [])


def record(plan, section, identifier):
    for item in records(plan, section):
        if item.get("id") == identifier:
            return item
    raise ValueError(f"Scheme D {section} is missing {identifier}")


def physical_size(plan, box):
    _, _, width, depth = plan.box(box)
    return round(width * PAPER_UNIT), round(depth * PAPER_UNIT)


def dimension_h(parts, left, right, y, text):
    parts.extend([
        line((left, y), (right, y), "dim"),
        line((left, y-1.8), (left, y+1.8), "dim"),
        line((right, y-1.8), (right, y+1.8), "dim"),
        label(((left+right)/2, y-3), text, "measure"),
    ])


def dimension_v(parts, x, top, bottom, text):
    parts.extend([
        line((x, top), (x, bottom), "dim"),
        line((x-1.8, top), (x+1.8, top), "dim"),
        line((x-1.8, bottom), (x+1.8, bottom), "dim"),
        label((x+4, (top+bottom)/2), text, "measure"),
    ])


def plan_crop(plan, parts, clip_id, source_box, frame, trial):
    """Place a clipped, calibrated plan crop without changing its geometry."""
    x, y, width, height = crop_extent(plan, source_box)
    left, top, frame_width, frame_height = frame
    scale = min(frame_width / width, frame_height / height)
    fitted = (
        left + (frame_width - width * scale) / 2,
        top + (frame_height - height * scale) / 2,
        width * scale,
        height * scale,
    )
    clip_shape = rect(fitted, "clip")
    transform = (
        f"translate({fmt(fitted[0])} {fmt(fitted[1])}) scale({fmt(scale)}) "
        f"translate({fmt(-x)} {fmt(-y)})"
    )
    parts.extend([
        f'<defs><clipPath id="{clip_id}">{clip_shape}</clipPath></defs>',
        f'<g clip-path="url(#{clip_id})"><g transform="{transform}">',
    ])
    parts.extend(draw_trial(plan, trial))
    cabinet = record(plan, "counters", "D-OVEN-CABINET")
    parts.append(rect(plan.box(cabinet["box"]), "d-outline"))
    parts.extend(["</g></g>", rect(fitted, "panel")])


def variant_name(data, key, default):
    layout = data.get("d_layout", {})
    fallback = layout.get("fallback", {})
    return (layout.get(f"{key}_label") or fallback.get(f"{key}_label")
            or default)


def west_counter_elevation(plan, parts, left, top, width, height):
    counter = record(plan, "counters", "C-WK-COUNTER")
    total = counter["size_mm"][0]
    floor_y = top + height - 22
    counter_y = floor_y - 124
    counter_height = counter.get("elevation_mm", 900)
    scale = width / total
    cursor = left

    parts.extend([
        label((left, top), "西厨排柜立面 · 北端在左", "aside-title"),
        rect((left, top+8, width, height-8), "field"),
        line((left, floor_y), (left+width, floor_y), "d-wall"),
    ])
    for segment in counter["segments"]:
        segment_width = segment["width_mm"] * scale
        middle = cursor + segment_width / 2
        equipment_id = segment.get("equipment_id")
        parts.append(f'<g><title>{esc(segment["note"])}</title>'
                     f'{rect((cursor, counter_y, segment_width, floor_y-counter_y), "counter")}</g>')
        parts.append(line((cursor, counter_y), (cursor, floor_y), "rule"))

        if equipment_id == "A01":
            inset = segment_width * .12
            parts.append(rect((cursor+inset, counter_y-3.5, segment_width-2*inset, 5.5),
                              "appliance", 'rx=".8"'))
            parts.append(label((middle, counter_y+21), "A01 水槽", "appliance-label"))
        elif equipment_id == "A05":
            parts.append(rect((cursor+4, counter_y+8, segment_width-8, floor_y-counter_y-13),
                              "appliance", 'rx=".8"'))
            parts.append(label((middle, counter_y+36), "A05", "appliance-label"))
            parts.append(label((middle, counter_y+43), "600 洗碗机", "small"))
        elif equipment_id == "A03":
            inset = segment_width * .12
            parts.append(rect((cursor+inset, counter_y-3.5, segment_width-2*inset, 5.5),
                              "appliance", 'rx=".8"'))
            parts.append(label((middle, counter_y-9), "A03 电磁灶", "appliance-label"))
            hood_y = top + 14
            parts.extend([
                rect((cursor+inset, hood_y, segment_width-2*inset, 12), "appliance", 'rx=".8"'),
                label((middle, hood_y+6), "A06 烟机", "appliance-label"),
                line((middle, hood_y+12), (middle, counter_y-10), "feature"),
            ])
        else:
            parts.append(label((middle, counter_y+26), "300 落台", "small"))

        if equipment_id != "A03":
            parts.append(label((middle, floor_y+7), f'{segment["width_mm"]}', "measure"))
        else:
            parts.append(label((middle, floor_y+7), "600", "measure"))
        cursor += segment_width

    parts.extend([
        line((left, counter_y), (cursor, counter_y), "leaf"),
        line((left, floor_y), (cursor, floor_y), "d-wall"),
    ])
    dimension_h(parts, left, cursor, floor_y+15,
                " + ".join(str(segment["width_mm"]) for segment in counter["segments"]) + " = 2100")
    dimension_v(parts, left+7, counter_y, floor_y, f"≈{counter_height}")
    parts.append(label((left, top+height+15),
                       "A02 烤箱已外移，A03 灶下保持空置；台面下仍保留 600 洗碗机。", "d-note"))


def cabinet_front(parts, left, top, cabinet):
    width = 75
    height = 43
    body_top = top + 13
    body_bottom = body_top + height
    parts.extend([
        label((left, top+4), "烤箱柜正面", "aside-title"),
        rect((left, body_top-3, width, 3), "counter", 'rx=".4"'),
        rect((left, body_top, width, height), "d-cabinet", 'rx=".45"'),
        rect((left+8, body_top+11, width-16, 21), "d-oven", 'rx="1"'),
        label((left+width/2, body_top+21), "A02 烤箱", "appliance-label"),
        label((left+width/2, body_top+6), "柜顶热盘落台", "f-label"),
        label((left+width/2, body_bottom-5), "下柜／检修", "f-label"),
    ])
    dimension_h(parts, left, left+width, body_bottom+9, str(cabinet["size_mm"][0]))
    dimension_v(parts, left-7, body_top, body_bottom, f'≈{cabinet["elevation_mm"]}')


def a02_envelopes(plan):
    """Return door and standing records, supporting split or legacy schema."""
    openings = [item for item in records(plan, "equipment_openings")
                if item.get("equipment_id") == "A02"]
    door = next((item for item in openings if item.get("kind") == "door"), None)
    standing = next((item for item in openings if item.get("kind") == "operator"), None)
    return [item for item in (door, standing) if item is not None]


def clearance_diagram(plan, parts, left, top, cabinet, direction):
    width = 83
    scale = .034
    cabinet_depth = cabinet["size_mm"][1] * scale
    cabinet_y = top + (45 if direction == "north" else 10)
    parts.extend([
        label((left, top), f"开门 / 取盘包络 · 门朝{'北' if direction == 'north' else '南'}", "aside-title"),
        rect((left, cabinet_y, width, cabinet_depth), "d-cabinet", 'rx=".45"'),
        label((left+width/2, cabinet_y+cabinet_depth/2), f'柜体 {cabinet["size_mm"][1]} 深', "f-label"),
    ])
    labels = {"door": "门全开", "operator": "取盘站位"}
    cursor = cabinet_y if direction == "north" else cabinet_y+cabinet_depth
    for opening in a02_envelopes(plan):
        _, opening_depth = physical_size(plan, opening["box"])
        depth = opening_depth * scale
        if direction == "north":
            band_top = cursor-depth
        else:
            band_top = cursor
        parts.extend([
            rect((left, band_top, width, depth),
                 "trial-door" if opening["kind"] == "door" else "trial-operator",
                 'rx=".4"'),
            label((left+width/2, band_top+depth/2), f'{labels[opening["kind"]]} ≈{opening_depth} 深', "f-label"),
        ])
        cursor = band_top if direction == "north" else band_top+depth


def cabinet_card(plan, parts, left, top, width, title, direction, subtitle):
    cabinet = record(plan, "counters", "D-OVEN-CABINET")
    parts.extend([
        rect((left, top, width, 95), "d-card"),
        label((left+8, top+11), title, "aside-title"),
    ])
    cabinet_front(parts, left+13, top+18, cabinet)
    clearance_diagram(plan, parts, left+145, top+18, cabinet, direction)
    parts.append(label((left+8, top+91), subtitle, "small"))


def table(parts, left, top, columns, headers, rows, row_height=11):
    for column, header in zip(columns, headers):
        parts.append(label((column+2, top), header, "table-head"))
    parts.append(line((left, top+3.5), (653, top+3.5), "rule"))
    for index, values in enumerate(rows):
        y = top + 11 + index * row_height
        for column, value in zip(columns, values):
            parts.append(label((column+2, y), value, "table"))
        parts.append(line((left, y+4.5), (653, y+4.5), "rule"))


def placement_position(item, variant):
    identifier = item["id"]
    if identifier == "A02":
        return "W37 南侧外延柜" if variant == "preferred" else "餐区南墙局部加深柜"
    if identifier == "D-OVEN-CABINET":
        return "W37 南向面" if variant == "preferred" else "餐区南墙北向面"
    return {
        "A01": "西厨北端水槽柜",
        "A03": "西厨灶柜，A02 已外移",
        "A04": "餐区南侧干区",
        "A05": "西厨洗碗机",
        "A06": "A03 上方烟机",
        "B01": "东家政",
    }.get(identifier, "西墙排柜")


def equipment_rows(plan, variant):
    by_id = {item["id"]: item for item in records(plan, "equipment")}
    cabinet = record(plan, "counters", "D-OVEN-CABINET")
    ordered = [by_id[identifier] for identifier in
               ("A01", "A02", "A03", "A05", "A06", "A04")]
    rows = []
    for item in ordered:
        size = " × ".join(str(value) for value in item["size_mm"])
        services = "、".join(item.get("service_point_ids", [])) or "—"
        rows.append([
            item["id"], item["label"], size, placement_position(item, variant),
            f'{services} · {item.get("status", "")}', "________", "D-____",
        ])
    size = " × ".join(str(value) for value in cabinet["size_mm"])
    rows.append([
        cabinet["id"], "烤箱地柜", f"{size} · 高{cabinet.get('elevation_mm', 900)}",
        placement_position(cabinet, variant), f'{cabinet.get("record_id", "D-EQ03")} · 图面试排',
        "________", "D-____",
    ])
    return rows


def referenced_service_points(plan):
    identifiers = []
    for item in records(plan, "equipment"):
        if item["room"] in {"kitchen-a", "living"}:
            identifiers.extend(item.get("service_point_ids", []))
    available = {item["id"]: item for item in records(plan, "service_points")}
    return [available[identifier] for identifier in dict.fromkeys(identifiers)
            if identifier in available]


def service_rows(plan):
    rows = []
    for item in referenced_service_points(plan):
        rows.append([
            item["id"], item.get("equipment_id") or "—", item.get("label", ""),
            item.get("note", "")[:54], "________  P____",
        ])
    return rows


def check_lines():
    return (
        "□ W37 / 餐区南墙可拆边界、梁柱及管线",
        "□ 烤箱柜成品 600 宽 × 600 深 × 900 高",
        "□ 烤箱门全开、取盘站位与餐椅同时使用",
        "□ 柜顶热盘落台、散热、用电及检修",
        "□ D03 退扇净口约 700 与端菜转角",
        "□ 冰箱全开、四椅各外拉 450",
        "□ 给排水、排烟补风、同时负荷及分路",
        "□ 拆改后地面、吊顶与墙面收口",
    )


def west_sheet(data, preferred, fallback):
    title = "R04 / D · 西厨与外延烤箱柜立面及设备点位"
    description = (
        "方案 D 将 A02 烤箱从西厨灶下外移到餐区侧。首选 W37 南侧 600 × 600 地柜，"
        "备选餐区南墙局部加深柜。西厨保留 2100 × 600 台面和 600 洗碗机。"
    )
    parts = sheet_start(
        title, description,
        "162 户型 · 方案 D · A3 · 单位 mm · 立面目标尺寸为图面试排估算 · 现场复尺与产品图定版",
    )
    preferred_name = variant_name(data, "preferred", "首选 · W37 南侧")
    fallback_name = variant_name(data, "fallback", "备选 · 餐区南墙")

    west_counter_elevation(preferred, parts, -8, 17, 345, 177)
    cabinet_card(preferred, parts, 350, 17, 302, preferred_name, "south",
                 "柜体靠 W37，柜顶预留热盘落台。")
    cabinet_card(fallback, parts, 350, 119, 302, fallback_name, "north",
                 "柜体沿餐区南墙，餐桌和四椅西移约 175。")

    parts.append(label((-8, 227), "设备与柜体尺寸 · 首选 W37 摆法", "aside-title"))
    table(
        parts, -8, 237,
        (-8, 74, 143, 240, 407, 555, 618),
        ("编号", "项目", "图面占位 mm", "位置", "服务 / 状态", "实测 mm", "复尺"),
        equipment_rows(preferred, "preferred"), row_height=10.5,
    )

    parts.append(label((-8, 321), "设备点位与服务条件", "aside-title"))
    service_rows_data = service_rows(preferred)
    table(
        parts, -8, 331,
        (-8, 48, 91, 177, 495),
        ("编号", "设备", "服务条件", "现场条件 / 产品要求", "实测 / 标高 / 照片"),
        service_rows_data, row_height=10,
    )

    parts.append(label((-8, 388), "现场复核", "aside-title"))
    for index, item in enumerate(check_lines()):
        column = -8 if index < 4 else 335
        row = index if index < 4 else index-4
        parts.append(label((column, 398+row*8), item, "d-check"))

    parts.extend([
        line((-8, 430), (653, 430), "rule"),
        label((-8, 438), "西厨静态台前净距图面约 875。按现场复尺和产品安装图核定柜体及接口。", "foot"),
        "</svg>",
    ])
    return "\n".join(parts) + "\n"


def comparison_rows(preferred, fallback):
    p_cabinet = record(preferred, "counters", "D-OVEN-CABINET")
    f_cabinet = record(fallback, "counters", "D-OVEN-CABINET")
    p_door = record(preferred, "doors", "D03")
    p_fridge = record(preferred, "equipment_openings", "O-A04")
    p_fridge_size = physical_size(preferred, p_fridge["box"])
    p_cabinet_size = " × ".join(str(value) for value in p_cabinet["size_mm"])
    f_cabinet_size = " × ".join(str(value) for value in f_cabinet["size_mm"])
    d03 = f'原洞约 {p_door["span_mm"]} / 退扇约 {p_door["retracted_mm"]}'
    p_depths, f_depths = (" / ".join(str(physical_size(plan, zone["box"])[1])
                                      for zone in a02_envelopes(plan))
                          for plan in (preferred, fallback))
    return [
        ("烤箱柜占位", f"{p_cabinet_size} · 高{p_cabinet.get('elevation_mm', 900)}",
         f"{f_cabinet_size} · 高{f_cabinet.get('elevation_mm', 900)}", "________"),
        ("柜体位置", "W37 南向面", "餐区南墙北向面", "________"),
        ("门全开 / 取盘深度", p_depths, f_depths, "________"),
        ("柜顶热盘落台", "约 600 × 600", "约 600 × 600", "________"),
        ("西厨灶下", "A02 外移，留空", "A02 外移，留空", "________"),
        ("D03 端菜净口", d03, d03, "________"),
        ("A04 冰箱全开", f"约 {p_fridge_size[0]} × {p_fridge_size[1]}",
         f"约 {p_fridge_size[0]} × {p_fridge_size[1]}", "________"),
        ("机电条件", "D-EQ03 / D-KT03 待确认", "D-EQ03 / D-KT03 待确认", "________"),
    ]


def overview_sheet(data, preferred, fallback):
    title = "R04 / D · 西厨与外延烤箱柜点位对照"
    description = (
        "同一 D03、西厨台面、冰箱和四人桌条件下，对照 W37 首选烤箱柜与餐区南墙"
        "局部加深备选。平面按校准底图裁切，设备外廓与开门 / 取盘包络分开表达。"
    )
    parts = sheet_start(
        title, description,
        "162 户型 · 方案 D · A3 · 单位 mm · 平面为图面试排 · 现场实测另记",
    )
    preferred_name = variant_name(data, "preferred", "首选 · W37 南侧")
    fallback_name = variant_name(data, "fallback", "备选 · 餐区南墙")

    parts.extend([
        label((-8, 13), f"A · {preferred_name}", "aside-title"),
        label((330, 13), f"B · {fallback_name}", "aside-title"),
    ])
    source_box = (165, 107, 459, 306)
    single = next(trial for trial in data["variants"] if trial["id"] == "D-single")
    fallback_routes = data["d_layout"]["fallback"]["route_trials"]
    fallback_trial = single | {"route_trials": fallback_routes}
    plan_crop(preferred, parts, "d-preferred-plan", source_box, (-8, 20, 323, 201), single)
    plan_crop(fallback, parts, "d-fallback-plan", source_box, (330, 20, 323, 201), fallback_trial)
    parts.extend([
        label((-8, 230), "W37 设 600 × 600 烤箱柜，取盘包络与 W32 北线重叠。", "aside"),
        label((330, 230), "南侧柜门朝北，桌椅西移约 175。复核冰箱全开和四椅外拉。", "aside"),
        rect((-8, 239, 18, 5), "d-outline"), label((15, 242), "烤箱地柜／A02", "aside"),
        rect((132, 239, 18, 5), "trial-door"), label((155, 242), "设备全开占位", "aside"),
        rect((282, 239, 18, 5), "trial-operator"), label((305, 242), "取盘站位", "aside"),
        rect((455, 239, 18, 5), "template"), label((478, 242), "900 × 900 模板", "aside"),
    ])

    parts.append(label((-8, 258), "首选／备选逐项对照", "aside-title"))
    table(
        parts, -8, 268,
        (-8, 116, 329, 544),
        ("项目", "W37 首选", "餐区南墙备选", "现场实测"),
        comparison_rows(preferred, fallback), row_height=12,
    )

    parts.extend([
        label((-8, 380), "选择规则", "aside-title"),
        label((-8, 392), f'南侧备选单段图面最窄约 {fallback_routes[0]["min_clear_mm"]} mm，现场先复核开门、站位与转角。', "aside"),
        label((-8, 404), "单段经桌位、烤箱柜和长凳调整后通过即选单段。若双段可消除剩余冲突，现场放样确定所需 W43 范围。", "aside"),
        line((-8, 418), (653, 418), "rule"),
        label((-8, 430), "柜体散热、用电、设备检修及实际点位依据产品安装图与专业复尺。", "foot"),
        "</svg>",
    ])
    return "\n".join(parts) + "\n"


def outputs(d_data, preferred_plan, fallback_plan):
    """Return the two D equipment deliverables as path-to-SVG mappings."""
    for plan, label_name in ((preferred_plan, "preferred"), (fallback_plan, "fallback")):
        if record(plan, "equipment", "A02").get("stacked_on"):
            raise ValueError(f"A02 remains stacked on A03 in the {label_name} D plan")
        record(plan, "counters", "D-OVEN-CABINET")
        if not a02_envelopes(plan):
            raise ValueError(f"Scheme D {label_name} plan has no A02 door or standing envelope")
    return {
        "drawings/r04-d-equipment.svg": overview_sheet(d_data, preferred_plan, fallback_plan),
        "drawings/r04-d-west-kitchen.svg": west_sheet(d_data, preferred_plan, fallback_plan),
    }
