"""Build Scheme C equipment plans and the west kitchen cabinet elevation.

All appliance footprints, counter segments, operation envelopes and service
checks come from the flattened Scheme C model. Unlocated service points remain
named targets and are never assigned invented coordinates.
"""

import argparse

from r04 import PAPER_UNIT, esc, fmt, label, line, load_plan, rect, write_outputs


STYLES = """
  text {font: 4.15px 'Microsoft YaHei','Noto Sans CJK SC','PingFang SC',sans-serif; fill:#253630}
  .paper {fill:#fcfbf7} .rule {stroke:#c7d1c7;stroke-width:.55}
  .title {font-size:12px;font-weight:700} .subtitle {font-size:5px;fill:#4a625a}
  .floor {fill:#f0eee4} .service {fill:#e5edf0} .public {fill:#edf1e6}
  .wet-zone {fill:#dceaf1;stroke:#8aabb8;stroke-width:.55;stroke-dasharray:2.2 1.4}
  .retain {fill:#34443e} .adjustable {fill:#62746b} .new {fill:#216e60}
  .remove {fill:#fff2ec;stroke:#b25038;stroke-width:.8;stroke-dasharray:2.6 1.6}
  .verify {fill:#ffe8b7;stroke:#9c681b;stroke-width:.75;stroke-dasharray:2.6 1.4}
  .feature {stroke:#9c681b;stroke-width:1.25;stroke-dasharray:3 2}
  .window {fill:#d5eaf2;stroke:#347790;stroke-width:.65} .glass {stroke:#41879c;stroke-width:.65}
  .appliance {fill:#f6fbfc;stroke:#3f7488;stroke-width:.7}
  .counter {fill:#e1edf0;stroke:#5e8997;stroke-width:.65}
  .storage {fill:#d9e5db;stroke:#678170;stroke-width:.62}
  .threshold {stroke:#42645b;stroke-width:.6;stroke-dasharray:1.5 1.1}
  .swing {fill:#b7d5c7;fill-opacity:.22}
  .leaf,.slide {fill:none;stroke:#356f61;stroke-width:1;stroke-linecap:round}
  .arc {fill:none;stroke:#597b70;stroke-width:.65;stroke-dasharray:2 1.3}
  .operation {fill:#eef4e9;fill-opacity:.78;stroke:#77956b;stroke-width:.55;stroke-dasharray:2.4 1.5}
  .door-zone {fill:#d8eee6;stroke:#397866}
  .operator-zone {fill:#fff0c8;stroke:#a87922}
  .service-zone {fill:#f4d8d1;stroke:#a45848}
  .maintenance-zone {fill:#dce7f3;stroke:#4c7198;stroke-dasharray:3 1.4}
  .cabinet-zone {fill:#e5dfd3;stroke:#826e53;stroke-dasharray:1.5 1.2}
  .operation {fill:#eef4e9;fill-opacity:.78;stroke:#77956b;stroke-width:.55;stroke-dasharray:2.4 1.5}
  .appliance-label {font-size:3.65px;text-anchor:middle;dominant-baseline:middle;paint-order:stroke;stroke:#fcfbf7;stroke-width:1.15}
  .room {font-size:6px;font-weight:700;text-anchor:middle;dominant-baseline:middle;paint-order:stroke;stroke:#fcfbf7;stroke-width:1.4}
  .tag,.measure {font-size:3.9px;text-anchor:middle;dominant-baseline:middle;paint-order:stroke;stroke:#fcfbf7;stroke-width:1.35}
  .tag {fill:#81551e;font-weight:700} .measure {fill:#714d26}
  .dim {stroke:#9b7d57;stroke-width:.55}
  .aside-title {font-size:5.2px;font-weight:700} .aside {font-size:4.15px}
  .table-head {font-size:3.8px;font-weight:700} .table {font-size:3.55px}
  .field {fill:#fffdf7;stroke:#c79e5b;stroke-width:.6} .field-line {stroke:#d4c3a5;stroke-width:.35}
  .panel {fill:none;stroke:#a8b8ac;stroke-width:.65} .clip {fill:none;stroke:none}
  .blank {fill:#a75b28} .small {font-size:3.55px;fill:#4e645c}
  .north {fill:#2e5f51} .foot {font-size:4.15px;fill:#4e645c}
"""


def sheet_start(title, description):
    return [
        '<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" '
        'viewBox="-28 -50 700 495" role="img" aria-labelledby="sheet-title sheet-desc">',
        f'<title id="sheet-title">{esc(title)}</title>',
        f'<desc id="sheet-desc">{esc(description)}</desc>',
        f"<style>{STYLES}</style>",
        '<path class="paper" d="M -28 -50 H 672 V 445 H -28 Z"/>',
        label((-8, -20), title, "title"),
        label((-8, -10), "162 户型 · 方案 C · 尺寸单位 mm · 设备占位为图面试排值", "subtitle"),
        line((-8, -5), (653, -5), "rule"),
    ]


def equipment_by_id(plan):
    return {item["id"]: item for item in plan.scheme.get("equipment", [])}


def draw_structure(plan, parts, room_ids, *, dimensions=True):
    for room in plan.rooms:
        if room["id"] not in room_ids:
            continue
        for box in room["floor"]:
            parts.append(rect(plan.box(box), f'floor {room.get("kind", "service")}'))
        for box in room.get("nonwalking", []):
            parts.append(rect(plan.box(box), "bay"))
        parts.append(label(plan.point(room["label_at"]), room["name"], "room"))
    for wall in plan.walls:
        parts.append(f'<g><title>{esc(wall["id"])}</title>{rect(plan.box(wall["box"]), wall["status"])}</g>')
        if "label_at" in wall:
            parts.append(label(plan.point(wall["label_at"]), wall["id"], "tag"))
    for window in plan.windows:
        parts.extend(plan.window(window))
    for door in plan.doors:
        if "span" not in door:
            if "label_at" in door:
                parts.append(label(plan.point(door["label_at"]), door["id"], "tag"))
            continue
        parts.extend(plan.door(door))
        if "label_at" in door:
            parts.append(label(plan.point(door["label_at"]), door["id"], "tag"))
    for feature in plan.features:
        parts.append(line(*(plan.point(point) for point in feature["span"]), "feature"))
        start, end = feature["span"]
        at = feature.get("label_at", ((start[0]+end[0])/2, (start[1]+end[1])/2+5))
        parts.append(label(plan.point(at), feature["id"], "tag"))
    if dimensions:
        for dimension in plan.scheme.get("dimensions", []):
            at = plan.point(dimension["label_at"]) if "label_at" in dimension else None
            parts.extend(plan.dimension(*(plan.point(point) for point in dimension["line"]),
                                        dimension["label"], at))


def draw_equipment(plan, parts, room_ids):
    equipment = {item["id"]: item for item in plan.scheme["equipment"] if item["room"] in room_ids}
    for counter in plan.scheme["counters"]:
        if counter["room"] in room_ids:
            for segment in counter["segments"]:
                shape = rect(plan.box(segment["box"]), "counter")
                parts.append(f'<g><title>{esc(segment["note"])}</title>{shape}</g>')
    for item in plan.furniture:
        if item["room"] in room_ids and item["kind"] == "storage":
            shape = rect(plan.box(item["box"]), "storage", 'rx=".55"')
            parts.append(f'<g><title>{esc(item["label"])}</title>{shape}</g>')
            x, y, width, height = plan.box(item["box"])
            parts.append(label((x+width/2, y+height/2), item["label"], "appliance-label"))
    styles = {
        "door": "operation door-zone", "operator": "operation operator-zone",
        "protrusion": "operation service-zone", "maintenance": "operation maintenance-zone",
        "cabinet": "operation cabinet-zone",
    }
    for opening in sorted(plan.scheme["equipment_openings"], key=lambda item: item["kind"] != "maintenance"):
        if opening["equipment_id"] in equipment:
            shape = rect(plan.box(opening["box"]), styles[opening["kind"]], 'rx=".55"')
            parts.append(f'<g><title>{esc(opening["note"])}</title>{shape}</g>')
    for item in equipment.values():
        if item.get("stacked_on"):
            continue
        x, y, width, height = plan.box(item["box"])
        shape = rect((x, y, width, height), "appliance", 'rx=".6"')
        parts.append(f'<g><title>{esc(item["label"])}</title>{shape}</g>')
        stacked = [entry["id"] for entry in equipment.values() if entry.get("stacked_on") == item["id"]]
        identifiers = [item["id"], *stacked]
        for index, identifier in enumerate(identifiers):
            dy = (index - (len(identifiers) - 1) / 2) * 4.1
            parts.append(label((x+width/2, y+height/2+dy), identifier, "appliance-label"))


def plan_panel(plan, parts, clip_id, source_box, frame, room_ids, *, dimensions=False):
    x, y, width, height = plan.box(source_box)
    left, top, frame_width, frame_height = frame
    scale = min(frame_width/width, frame_height/height)
    fitted = (left+(frame_width-width*scale)/2, top+(frame_height-height*scale)/2,
              width*scale, height*scale)
    clip_shape = rect(fitted, "clip")
    transform = (f"translate({fmt(fitted[0])} {fmt(fitted[1])}) scale({fmt(scale)}) "
                 f"translate({fmt(-x)} {fmt(-y)})")
    parts.extend([
        f'<defs><clipPath id="{clip_id}">{clip_shape}</clipPath></defs>',
        f'<g clip-path="url(#{clip_id})"><g transform="{transform}">',
    ])
    draw_structure(plan, parts, room_ids, dimensions=dimensions)
    draw_equipment(plan, parts, room_ids)
    parts.extend(["</g></g>", rect(fitted, "panel")])


def service_schedule(plan, parts, left, top, width, prefix):
    rows = [item for item in plan.scheme["service_points"] if item["id"].startswith(prefix)]
    headers = ("编号", "设备", "服务条件", "实测/实装", "照片")
    columns = (left, left+48, left+103, left+393, left+505)
    for index, header in enumerate(headers):
        parts.append(label((columns[index]+2, top), header, "table-head"))
    parts.append(line((left, top+3.5), (left+width, top+3.5), "rule"))
    for row_index, item in enumerate(rows):
        y = top + 11 + row_index*13
        values = (
            item["id"],
            item.get("equipment_id") or "—",
            f'{item.get("label", "")} · {item.get("note", "")}',
            "________",
            "P____",
        )
        for column, value in zip(columns, values):
            parts.append(label((column+2, y), value, "table"))
        parts.append(line((left, y+6), (left+width, y+6), "rule"))


def equipment_table(plan, parts, left, top, ids, columns):
    equipment = equipment_by_id(plan)
    headers = ("编号", "设备", "占位 mm", "位置", "服务 / 状态")
    for column, header in zip(columns, headers):
        parts.append(label((column+2, top), header, "table-head"))
    parts.append(line((left, top+3.5), (left+661, top+3.5), "rule"))
    for index, equipment_id in enumerate(ids):
        item = equipment[equipment_id]
        y = top + 12 + index*11
        location = {
            "A04": "餐区南侧干区",
            "B01": "东家政湿区",
        }.get(equipment_id, "西墙排柜")
        if item.get("stacked_on"):
            location = f'叠置 {item["stacked_on"]}'
        values = (
            item["id"], item["label"],
            f'{item["size_mm"][0]}×{item["size_mm"][1]}',
            location,
            f'{"、".join(item.get("service_point_ids", []))} · {item.get("status", "")}',
        )
        for column, value in zip(columns, values):
            parts.append(label((column+2, y), value, "table"))
        parts.append(line((left, y+5.5), (left+661, y+5.5), "rule"))


def elevation_panel(plan, parts, left, top, width, height):
    counter = next(item for item in plan.scheme["counters"] if item["id"] == "C-WK-COUNTER")
    counter_y = top + height * .48
    floor_y = top + height * .89
    parts.extend([
        label((left, top-7), "西墙排柜立面 · 北端在左", "aside-title"),
        rect((left, top, width, height), "field"),
        rect((left, counter_y, width, floor_y-counter_y), "counter"),
    ])
    cursor = left
    for segment in counter["segments"]:
        segment_width = width * segment["width_mm"] / counter["size_mm"][0]
        middle = cursor + segment_width / 2
        equipment_id = segment["equipment_id"]
        inset = segment_width * .10
        w = segment_width - inset * 2
        parts.append(line((cursor, counter_y), (cursor, floor_y), "rule"))
        if equipment_id == "A01":
            parts.append(rect((cursor+inset, counter_y-3, w, 6), "appliance", 'rx="1"'))
        elif equipment_id == "A05":
            parts.append(rect((cursor+inset, counter_y+4, w, floor_y-counter_y-8), "appliance", 'rx="1"'))
        elif equipment_id == "A03":
            hood_y = counter_y - 23
            oven_y = counter_y + 5
            parts.extend([
                rect((cursor+inset, hood_y, w, 12), "appliance", 'rx="1"'),
                label((middle, hood_y+6), "A06 烟机", "appliance-label"),
                line((cursor+inset, counter_y-1.5), (cursor+segment_width-inset, counter_y-1.5), "leaf"),
                rect((cursor+inset, oven_y, w, 14), "appliance", 'rx="1"'),
                label((middle, oven_y+7), "A02 烤箱位", "appliance-label"),
            ])
        segment_label = {
            "A01": "A01 水槽柜", "A05": "A05 洗碗机", "A03": "A03 电磁灶",
        }.get(equipment_id, "D03 侧落台")
        parts.extend([
            label((middle, top+9), segment_label, "appliance-label"),
            label((middle, floor_y+6), str(segment["width_mm"]), "measure"),
        ])
        cursor += segment_width
    segments = " + ".join(str(segment["width_mm"]) for segment in counter["segments"])
    counter_height = counter["elevation_mm"]
    parts.extend([
        line((left, counter_y), (cursor, counter_y), "leaf"),
        line((left, floor_y), (cursor, floor_y), "rule"),
        label((left, top+height+9), f"沿墙 {segments} = {counter['size_mm'][0]} · 台面高约 {counter_height}", "aside"),
        label((left, top+height+18), "A02 灶下位按电磁灶与烤箱两份产品安装图复核。", "aside"),
    ])


def west_sheet(plan):
    title = "R04 / C · 西厨排柜立面与设备点位"
    description = (
        "方案 C 西侧全电开放厨房。水槽、洗碗机、灶柜及 D03 侧落台沿西墙排列。"
        "烤箱试排在灶下，现场按两份产品安装图确认。"
    )
    parts = sheet_start(title, description)
    parts.extend([
        label((-8, 12), "西厨平面 · W49、开门和转角", "aside-title"),
        label((137, 12), "餐区南侧 · 冰箱开门位", "aside-title"),
    ])
    plan_panel(plan, parts, "west-plan", (274, 82, 50, 139), (-8, 20, 132, 201), {"kitchen-a"})
    d03 = next(door for door in plan.doors if door["id"] == "D03")
    parts.append(label((-8, 232), f"D03 原洞约 {d03['span_mm']}，退扇估算约 {d03['retracted_mm']}。", "aside"))
    plan_panel(plan, parts, "dining-plan", (168, 238, 84, 67), (137, 20, 195, 184), {"living"})
    parts.append(label((137, 218), "冰箱散热、抽屉和包装按产品图核验。", "aside"))
    elevation_panel(plan, parts, 347, 32, 294, 110)

    # Service targets are listed with their equipment, then given field blanks.
    west_services = [item for item in plan.scheme.get("service_points", [])
                     if item["id"].startswith("C-KT")]
    parts.append(label((347, 172), "西厨服务点确认", "aside-title"))
    for index, item in enumerate(west_services):
        y = 184 + index*13
        parts.append(label((347, y), f'{item["id"]} · {item["equipment_id"]} {item["label"]}', "aside"))
        parts.append(label((347, y+6), "墙面基准 ______  距完成面 ______  标高 ______  P____", "blank"))
    parts.append(label((347, 226), "给排水、排烟补风、同时负荷与分路由机电专业人员确认。", "aside"))

    equipment_table(plan, parts, -8, 245,
                    ("A01", "A05", "A03", "A02", "A06", "A04"),
                    (-8, 24, 83, 142, 263))
    service_schedule(plan, parts, -8, 325, 661, "C-KT")
    parts.extend([
        label((-8, 392), "先实测西墙可用长度、W49 底标高与落地范围、D03 转角。另计安装余量和收口。", "foot"),
        label((-8, 403), "若需独立烤箱柜，先核西墙可加长范围。", "foot"),
        label((-8, 414), "两种摆法均无法通过时，保留 600 mm 洗碗机需求，记录冲突并暂停相关柜体和设备下单。", "foot"),
        label((-8, 428), "R04-C 西厨排柜立面与设备点位 · 图面试排，现场复尺和产品安装图定版", "foot"),
        "</svg>",
    ])
    return "\n".join(parts) + "\n"


def east_sheet(plan):
    title = "R04 / C · 东家政设备点位"
    description = (
        "方案 C 东侧原厨 B 家政洗衣区。B01 洗衣机按约 650 × 650 mm 试排，"
        "旁设储藏柜。机门、柜门、操作站位、接口突出和检修空间共同放样。"
    )
    parts = sheet_start(title, description)
    room_ids = {"kitchen-b"}

    parts.append(label((-8, 18), "东家政平面 · E02 开门与设备检修", "aside-title"))
    plan_panel(plan, parts, "east-plan", (437, 80, 51, 92), (-8, 26, 250, 249), room_ids)
    legend = (
        ("door-zone", "机门开启"), ("operator-zone", "操作站位"), ("service-zone", "管路突出"),
        ("maintenance-zone", "拉出检修"), ("cabinet-zone", "柜门开启"),
    )
    for index, (style, name) in enumerate(legend):
        x = -8 + index * 65
        parts.extend([rect((x, 291, 12, 5), f"operation {style}"),
                      label((x+16, 295), name, "aside")])

    # Distinct front elevation with the adjacent storage cabinet. Overlays are
    # split from the model's operation envelope and the cabinet's actual plan
    # depth, so door, operator, protrusion and maintenance fields stay legible.
    front_left, front_top = 347, 39
    front_width, front_height = 294, 132
    laundry_opening = next(item for item in plan.scheme["equipment_openings"]
                           if item["equipment_id"] == "B01" and item["kind"] == "operator")
    cabinet = next(item for item in plan.furniture if item.get("id") == "C-STORAGE")
    cabinet_depth = plan.box(cabinet["box"])[2] * PAPER_UNIT
    operator_depth = plan.box(laundry_opening["box"])[2] * PAPER_UNIT
    parts.extend([
        label((front_left, 20), "东家政柜体与设备正面", "aside-title"),
        rect((front_left, front_top, front_width, front_height), "field"),
        rect((front_left+14, front_top+12, 128, 84), "appliance", 'rx=".6"'),
        label((front_left+78, front_top+49), "B01", "appliance-label"),
        label((front_left+78, front_top+63), "洗衣机 650×650", "small"),
        rect((front_left+152, front_top+12, 120, 84), "storage", 'rx=".55"'),
        label((front_left+212, front_top+49), "储藏柜", "appliance-label"),
        label((front_left+212, front_top+63), f"约 {round(cabinet_depth)} 深", "small"),
        # Door swing, operator standing band, service protrusion, and
        # maintenance clearance remain separate from the appliance footprint.
        f'<path d="M {fmt(front_left+142)} {fmt(front_top+96)} A 24 24 0 0 0 {fmt(front_left+118)} {fmt(front_top+72)}" class="arc"/>',
        rect((front_left+14, front_top+97, 128, 13), "operation", 'rx=".4"'),
        label((front_left+78, front_top+103), f"操作站位 ≈{round(operator_depth)} mm", "small"),
        line((front_left+14, front_top+114), (front_left+142, front_top+114), "feature"),
        label((front_left+78, front_top+120), "给排水突出 / 检修空间待复尺", "blank"),
        line((front_left+14, front_top+108), (front_left+272, front_top+108), "rule"),
        label((front_left, front_top+151), "机门开启方向 / 柜门 / 检修面板：________", "blank"),
        label((front_left, front_top+161), "B01 给排水 C-UT01：________  P____", "blank"),
        label((front_left, front_top+171), "B01 电源与通风 C-UT02：________  P____", "blank"),
    ])
    checks = (
        "□ E02 门洞实测净宽及开门站位",
        "□ B01 包装外廓经 D09 / E01 / E02 搬运",
        "□ 洗衣机门、储藏柜门和检修面板全开",
        "□ C-UT01 给水、排水、地漏及坡度确认",
        "□ C-UT02 分路、保护、通风及防潮确认",
        "□ 操作站位与过道通行分时安排",
    )
    parts.append(label((347, 231), "现场放行条件", "aside-title"))
    for index, item in enumerate(checks):
        parts.append(label((347, 243+index*11), item, "aside"))

    service_schedule(plan, parts, -8, 325, 661, "C-UT")
    parts.extend([
        label((-8, 404), "B01 按约 650×650 试排。记录选型成品、包装外廓、机门开启方向、操作与检修范围。", "foot"),
        label((-8, 414), "未实测接口不绘伪坐标。给排水、电源与通风由机电专业人员签字确认。", "foot"),
        label((-8, 428), "R04-C 东家政设备点位 · 图面试排，现场复尺与产品安装图定版", "foot"),
        "</svg>",
    ])
    return "\n".join(parts) + "\n"


def combined_sheet(plan):
    """Draw the west kitchen and east laundry equipment overview."""
    title = "R04 / C · 西厨与东家政设备点位"
    description = (
        "方案 C 设备点位总览。左上为西厨平面，右上为西墙排柜立面，"
        "左下为东家政平面放大，右下为家政柜体正面。专用 A3 图另行输出。"
    )
    parts = sheet_start(title, description)
    west_plan = {"kitchen-a"}
    east_plan = {"kitchen-b"}

    # Panel frames deliberately keep the west elevation, west points and east
    # points separated, so the canonical link stays useful as a quick handoff.
    for frame in ((-8, 2, 304, 191), (347, 2, 294, 191),
                  (-8, 204, 304, 191), (347, 204, 294, 191)):
        parts.append(rect(frame, "field"))
    parts.extend([
        label((-2, 13), "A · 西厨设备平面", "aside-title"),
        label((353, 13), "B · 西墙排柜立面", "aside-title"),
        label((-2, 215), "C · 东家政平面放大", "aside-title"),
        label((353, 215), "D · 东家政柜体正面", "aside-title"),
    ])

    plan_panel(plan, parts, "combined-west", (274, 82, 50, 139), (-2, 21, 290, 163), west_plan)
    elevation_panel(plan, parts, 355, 34, 278, 96)
    parts.extend([
        label((355, 163), "西墙可用长度、W49、D03 转角待复尺。", "blank"),
        label((355, 176), "安装余量与收口另计，接口按现场和产品图定位。", "aside"),
    ])
    plan_panel(plan, parts, "combined-east", (437, 80, 51, 92), (-2, 223, 290, 162), east_plan)
    parts.extend([
        rect((365, 232, 112, 78), "appliance", 'rx=".6"'),
        label((421, 262), "B01", "appliance-label"),
        label((421, 275), "洗衣机 650×650", "small"),
        rect((489, 232, 104, 78), "storage", 'rx=".55"'),
        label((541, 262), "储藏柜", "appliance-label"),
        label((541, 275), "约 600 深", "small"),
        label((355, 327), "机门 / 柜门 / 操作站位 / 检修面板待产品图确认", "blank"),
        label((355, 337), "C-UT01 给排水 ______  C-UT02 电源通风 ______", "blank"),
    ])
    parts.extend([
        label((-8, 407), "A01 水槽 · A02 烤箱 · A03 电磁灶 · A04 冰箱 · A05 洗碗机 · A06 烟机 · B01 洗衣机", "aside"),
        label((-8, 417), "设备、台面、操作包络与点位列均读取 data/r04-c.json。未实测接口不绘伪坐标。", "aside"),
        label((-8, 428), "R04-C 设备总览 · 图面试排，现场复尺后定版", "foot"),
        "</svg>",
    ])
    return "\n".join(parts) + "\n"


def outputs(plan):
    return {
        "drawings/r04-c-equipment.svg": combined_sheet(plan),
        "drawings/r04-c-west-kitchen.svg": west_sheet(plan),
        "drawings/r04-c-east-laundry.svg": east_sheet(plan),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check whether equipment sheets are current")
    args = parser.parse_args()
    write_outputs(parser, args.check, outputs(load_plan()))


if __name__ == "__main__":
    main()
