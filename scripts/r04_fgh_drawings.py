"""Draw the approved F/G/H east-kitchen, balcony and laundry trials."""

from copy import deepcopy

from r04 import PAPER_UNIT, Plan, esc, fmt, label, line, rect
from r04_d import TRIAL_STYLES
from r04_measured import crop_extent, draw_plan, heading, sheet_start


SCHEME_IDS = ("F", "G", "H")

SCHEME_NAMES = {
    "F": "F · 室内燃气＋阳台干区",
    "G": "G · 室内燃气＋阳台洗切",
    "H": "H · 阳台燃气＋室内洗切",
}

FGH_STYLES = """
  .fgh-blocker {fill:#f8dfd7;fill-opacity:.76;stroke:#ad4f37;stroke-width:.8;stroke-dasharray:2 1.2}
  .fgh-verify {fill:#fff0ca;fill-opacity:.58;stroke:#a26b22;stroke-width:.75;stroke-dasharray:2 1.2}
  .fgh-pass {fill:#e4f2e7;fill-opacity:.65;stroke:#287a58;stroke-width:.72}
  .fgh-gas {fill:none;stroke:#a35232;stroke-width:1.15;stroke-dasharray:5 2}
  .fgh-water {fill:none;stroke:#28718a;stroke-width:1.15;stroke-dasharray:2.2 1.6}
  .fgh-serve {fill:none;stroke:#b77a2d;stroke-width:1.25;stroke-dasharray:1 1.8}
  .fgh-route {fill:none;stroke:#357c71;stroke-width:1.15;stroke-dasharray:5 2.2}
  .fgh-alt {fill:none;stroke:#8d5c82;stroke-width:1.1;stroke-dasharray:3 2}
  .fgh-callout {fill:#fffdf7;stroke:#a75b28;stroke-width:.7;stroke-dasharray:2 1.2}
  .fgh-callout-label {font-size:3.4px;font-weight:700;fill:#8c402a;text-anchor:middle;dominant-baseline:middle}
  .fgh-note {font-size:3.9px;fill:#3f554c}
  .fgh-small-note {font-size:3.5px;fill:#4f655c}
  .fgh-panel {fill:#f5f3ec;stroke:#c7d1c7;stroke-width:.6}
  .fgh-row {stroke:#d6d8cd;stroke-width:.4}
  .fgh-head {fill:#e7ede5;stroke:#9caf9f;stroke-width:.55}
  .fgh-bad {fill:#b34e37;font-weight:700}
  .fgh-warn {fill:#97621c;font-weight:700}
  .fgh-ok {fill:#256a50;font-weight:700}
  .fgh-scheme-tag {font-size:4.2px;font-weight:700;fill:#305c50}
  .fgh-alternate {fill:#f2e8f0;fill-opacity:.52;stroke:#8d5c82;stroke-width:.85;stroke-dasharray:3 1.7}
  .fgh-alternate-opening {fill:#f6edf4;stroke:#8d5c82;stroke-width:.8;stroke-dasharray:2 1.2}
  .fgh-chair-pull {fill:#e8dff0;fill-opacity:.33;stroke:#765d89;stroke-width:.65;stroke-dasharray:2.1 1.3}
  .fgh-laundry {fill:#d4e6ee;stroke:#286d83;stroke-width:.8}
  .fgh-laundry-door {fill:#f0cf98;fill-opacity:.56;stroke:#9b6426;stroke-width:.7;stroke-dasharray:2 1.2}
  .fgh-laundry-service {fill:#d8ecdf;fill-opacity:.48;stroke:#317557;stroke-width:.65;stroke-dasharray:1.7 1.1}
  .fgh-opening-label {font-size:3.25px;font-weight:700;fill:#8c402a;text-anchor:middle}
  .fgh-compact {font-size:3.55px;fill:#3f554c}
  .fgh-compact-title {font-size:4.5px;font-weight:700;fill:#305c50}
  .fgh-label-mask {fill:#fcfbf7;fill-opacity:.93;stroke:none}
"""


def scheme_from_data(data):
    """Build the renderer scheme from the canonical full top-level arrays."""
    scheme = deepcopy(data)
    for section in ("equipment", "furniture", "fixtures", "counters",
                    "operation_envelopes", "equipment_openings", "service_points"):
        scheme[section] = [item for item in data.get(section, []) if not item.get("omit")]
    return scheme


def sheet(title, description, subtitle):
    return (sheet_start(title, description)
            + [f"<style>{TRIAL_STYLES}</style>", f"<style>{FGH_STYLES}</style>"]
            + heading(title, subtitle))


def scale_bar(left, top, scale=1):
    segment = 1000 / PAPER_UNIT * scale
    parts = [rect((left, top, segment, 2.5), "retain"),
             rect((left+segment, top, segment, 2.5), "trial-panel")]
    for index, name in enumerate(("0", "1", "2 m")):
        parts.append(label((left+index*segment, top+6), name, "measure"))
    return parts


def text_lines(position, entries, width, step, css="aside"):
    """Wrap CJK text by character count without changing the source wording."""
    x, y = position
    parts = []
    for entry in entries:
        if not entry:
            continue
        for start in range(0, len(entry), width):
            parts.append(label((x, y), entry[start:start+width], css))
            y += step
    return parts


def route_points(plan, route):
    return " ".join(f"{fmt(x)},{fmt(y)}" for x, y in map(plan.point, route["points"]))


def route_css(route):
    kind = route.get("kind")
    if kind == "existing":
        return "trial-existing"
    if kind == "alternate":
        return "fgh-alt"
    if kind == "serving":
        return "fgh-serve"
    return "fgh-route"


def conditional_equipment(plan, item, css):
    """Draw a trial appliance body and its opening without duplicating its label."""
    parts = []
    for key in ("box", "opening_box"):
        if item.get(key):
            parts.append(f'<g><title>{esc(item.get("note", item["id"]))}</title>'
                         f'{rect(plan.box(item[key]), css)}</g>')
    return parts


def gas_blockers(plan):
    """Mark the unresolved gas conditions at D06 and X7 on the H plan."""
    if plan.scheme.get("id") != "H":
        return []
    sections = (("D06", {item["id"]: item for item in plan.doors}),
                ("X7", {item["id"]: item for item in plan.windows}))
    parts = []
    for identifier, records in sections:
        item = records.get(identifier)
        if not item:
            continue
        geometry = item.get("box") or item.get("threshold")
        if geometry:
            x, y, width, depth = plan.box(geometry)
        else:
            start, end = (plan.point(point) for point in item["span"])
            x, y = min(start[0], end[0]), min(start[1], end[1])
            width, depth = abs(end[0]-start[0]), abs(end[1]-start[1])
        box = (x, y-1.4, width, max(depth, 2.8)+1.4)
        parts += [f'<g><title>{identifier} · {esc(item.get("note", ""))}</title>',
                  rect(box, "fgh-blocker"), "</g>"]
    return parts


def trial_overlay(plan, *, detail=False):
    parts = gas_blockers(plan)
    window = next(item for item in plan.windows if item["id"] == "X7")
    x, y, width, depth = plan.box(window["box"])
    parts.append(label((x+width/2, y+depth+3.5), "X7", "tag"))
    for item in plan.scheme.get("equipment_openings", []):
        kind = item.get("kind")
        css = "trial-operator" if kind == "operator" else "trial-door"
        if kind == "protrusion":
            css = "fgh-verify"
        parts.append(f'<g><title>{esc(item.get("note", item["id"]))}</title>'
                     f'{rect(plan.box(item["box"]), css)}</g>')

    for item in plan.scheme.get("operation_envelopes", []):
        if item.get("kind") == "pull" and str(item.get("furniture", "")).startswith("F-CHAIR-"):
            parts.append(f'<g><title>{esc(item.get("note", item["id"]))}</title>'
                         f'{rect(plan.box(item["box"]), "fgh-chair-pull")}</g>')

    alternate = plan.scheme.get("fridge_alternate")
    if alternate and not detail:
        box = alternate.get("box")
        primary = next((item for item in plan.scheme.get("equipment", [])
                        if item.get("id") == "A04"), None)
        if box and not (primary and primary.get("box") == box):
            parts.extend(conditional_equipment(plan, alternate, "fgh-alternate"))
            x, y, width, depth = plan.box(box)
            parts.append(label((x+width/2, y+depth/2), "A04-ALT", "fgh-callout-label"))
        elif box:
            x, y, width, depth = plan.box(box)
            parts += [rect((x+width/2-6.4, y+depth/2-2.4, 12.8, 4.8), "fgh-label-mask"),
                      label((x+width/2, y+depth/2), "A04·ALT", "fgh-callout-label")]
    indoor = plan.scheme.get("fridge_indoor_trial")
    if indoor and detail:
        parts.extend(conditional_equipment(plan, indoor, "fgh-verify"))

    opening_ids = {door["id"] for door in plan.doors} | {"A04-ALT"}
    for route in plan.scheme.get("routes", []):
        points = route_points(plan, route)
        css = route_css(route)
        if route.get("target_mm") and route.get("template_at"):
            x, y = plan.point(route["template_at"])
            size = route["target_mm"] / PAPER_UNIT
            parts.append(f'<g><title>{route["target_mm"]} × {route["target_mm"]} mm</title>'
                         f'{rect((x-size/2, y-size/2, size, size), "template")}</g>')
        parts.append(f'<polyline points="{points}" class="{css}"><title>'
                     f'{esc(route.get("label", route["id"]))} · {esc(route.get("note", ""))}'
                     f'</title></polyline>')
        for bottleneck in route.get("bottlenecks", []):
            if bottleneck["id"] in opening_ids:
                continue
            x, y = plan.point(bottleneck["at"])
            parts += [f'<g><title>{esc(bottleneck.get("note", ""))}</title>',
                      f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="3.1" class="trial-bottleneck"/>',
                      label((x, y), bottleneck["id"], "trial-bottleneck-label"), "</g>"]

    for callout in plan.scheme.get("callouts", []):
        if callout["id"].endswith(("-D06", "-X7")):
            continue
        x, y = plan.point(callout["at"])
        parts += [f'<g><title>{esc(callout.get("note", ""))}</title>',
                  f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="3.4" class="fgh-callout"/>',
                  label((x, y), "热菜落台", "fgh-callout-label"), "</g>"]
    return parts


def draw_variant(plan, *, detail=False):
    return draw_plan(plan, dimensions=False) + trial_overlay(plan, detail=detail)


def mm(value):
    return f"{fmt(value)} mm" if value is not None else "待现场试走"


def opening_width(trial, identifier):
    item = next((record for record in trial.get("opening_refs", [])
                 if record.get("id") == identifier), None)
    if not item:
        return "待测"
    if item.get("clear_mm") is not None:
        return f"净 {mm(item['clear_mm'])}"
    return mm(item.get("span_mm"))


def full_sheet(plan, trial):
    title = f'R04 / {trial.get("label", SCHEME_NAMES.get(trial["id"], trial["id"]))}　A3 全户试排'
    parts = sheet(title, trial.get("description", ""),
                  "162 户型　/　A3 原尺寸打印 1∶50　/　单位 mm　/　图面试排")
    parts += draw_variant(plan)
    parts += [line((465, 4), (465, 310), "rule"), label((477, 13), "方案与动线", "aside-title")]
    parts += text_lines((477, 26), [trial.get("description", "")], 20, 6.5, "fgh-compact")
    parts += [label((477, 61), "局部净宽", "aside-title")]
    lines = [f"D06  {opening_width(trial, 'D06')}", f"E02  {opening_width(trial, 'E02')}",
             f"D08  {opening_width(trial, 'D08')}", "四椅各外拉 450 mm"]
    for row, entry in enumerate(lines):
        parts.append(label((477, 73 + row*8), entry, "fgh-compact"))
    parts += [label((477, 112), "试走路线", "aside-title")]
    route_labels = {"SERVING": "灶台到餐桌", "FLEX": "通往多功能房", "BATH": "通往东卫",
                    "FRIDGE-ALT": "冰箱餐区备选", "G-WASH": "阳台洗切站位"}
    for row, route in enumerate(plan.scheme.get("routes", [])):
        width = mm(route.get("min_clear_mm")) if route.get("min_clear_mm") else "条件路线"
        parts.append(label((477, 124 + row*9), f'{route_labels[route["id"]]}  {width}', "fgh-compact"))
    parts += [label((477, 210), "图例", "aside-title"),
              line((477, 226), (490, 226), "glass"), label((495, 226), "D06 保留原洞口", "aside"),
              rect((477, 234, 13, 4), "trial-door"), label((495, 236), "设备开门／拉出", "aside"),
              rect((477, 244, 13, 4), "fgh-chair-pull"), label((495, 246), "四椅外拉 450", "aside"),
              line((477, 257), (490, 257), "fgh-serve"), label((495, 257), "端菜路线", "aside"),
              line((477, 267), (490, 267), "fgh-route"), label((495, 267), "通行路线", "aside"),
              rect((477, 278, 13, 4), "fgh-alternate"), label((495, 280), "A04 餐区备选", "aside"),
              rect((477, 288, 13, 4), "fgh-blocker"), label((495, 290), "H 燃气条件阻点", "aside")]
    parts += scale_bar(477, 301)
    parts += [line((-8, 318), (553, 318), "rule"),
              label((-8, 330), trial.get("footer", "先核 D06 净口、E02 厨房门、燃气点、烟道和补风。图面估算与现场实测分别登记。"), "foot"),
              label((-8, 340), "A3 原尺寸打印 1∶50。家具、设备与操作外廓为图面试排，采购按产品安装图和完成面复尺。", "foot"),
              "</svg>", ""]
    return "\n".join(parts)


def inset(plan, source_box, position, scale, *, clip_id, detail=False):
    x, y, width, height = crop_extent(plan, source_box)
    left, top = position
    bounds = (left, top, width * scale, height * scale)
    transform = (f"translate({fmt(left)} {fmt(top)}) scale({fmt(scale)}) "
                 f"translate({fmt(-x)} {fmt(-y)})")
    return [f'<defs><clipPath id="{clip_id}">'
            f'{rect(bounds, "")}</clipPath></defs>',
            f'<g clip-path="url(#{clip_id})">'
            f'<g transform="{transform}">',
            *draw_variant(plan, detail=detail), "</g></g>", rect(bounds, "inset-frame")]


def kitchen_sheet(plan, trial):
    title = f'R04 / {trial["id"]}　东厨与阳台放大'
    parts = sheet(title, trial.get("description", ""),
                  "东厨 B 与阳台 C　/　A3 原尺寸打印 1∶25　/　单位 mm　/　图面试排")
    left, top = 74, 22
    scale = 2
    parts += [label((left, 14), "东厨 B · 阳台 C · D06 与 E02", "aside-title"),
              *inset(plan, (435, 39, 491, 172), (left, top), scale,
                     clip_id=f"fgh-{trial['id']}-kitchen", detail=True)]
    panel_x = 246
    parts += [rect((panel_x, 22, 303, 264), "fgh-panel"),
              label((panel_x+10, 34), "布置与核验", "aside-title")]
    checks = [item for item in trial.get("checks", [])
              if not str(item.get("id", "")).startswith(("LD-", "F-BAL-C"))][:5]
    row_top = 48
    for check in checks:
        parts += [label((panel_x+9, row_top), check.get("label", check["id"]), "fgh-compact-title"),
                  *text_lines((panel_x+9, row_top+9), [check["drawing_estimate"]], 76, 5.8,
                              "fgh-compact"),
                  *text_lines((panel_x+9, row_top+17), [check["note"]], 76, 5.8,
                              "fgh-compact")]
        row_top += 45
    parts += scale_bar(panel_x+9, 267, scale)
    parts += [label((4, 287), "黄色虚线为 A04-IN 东厨优先试排及开门占位。H 图另标 D06／X7 燃气条件阻点。", "aside"),
              label((4, 300), "D06 图示宽约 735 mm。阳台进深约 1.02 m，橱柜与站位均按成品外廓复核。", "aside"),
              line((-8, 318), (553, 318), "rule"),
              label((-8, 330), "阳台洗切与燃气烹饪分别判定。洗切站位受阻时采用 F 的阳台干区布置。", "foot"),
              label((-8, 340), "烟机、灶位、隔断、补风和排烟路径须经燃气单位及物业确认后再深化。", "foot"),
              "</svg>", ""]
    return "\n".join(parts)


def laundry_crop(room):
    if room == "bath-a":
        return (329, 298, 423, 355)
    if room == "bath-b":
        return (432, 194, 492, 262)
    return (39, 190, 86, 297)


def placement(plan, room):
    return next((item for item in plan.scheme.get("laundry", {}).get("placements", [])
                 if item.get("room") == room), None)


def laundry_overlay(plan, item):
    parts = []
    for key, css in (("maintenance_box", "fgh-laundry-service"), ("door_box", "fgh-laundry-door"),
                     ("box", "fgh-laundry")):
        if item.get(key):
            parts.append(f'<g><title>{esc(item.get("label", item["id"]))} · {key}</title>'
                         f'{rect(plan.box(item[key]), css)}</g>')
    x, y, width, depth = plan.box(item["box"])
    parts.append(label((x+width/2, y+depth/2), "B01", "f-label"))
    front = item.get("front")
    if front:
        if front in {"east", "west"}:
            edge = x + width if front == "east" else x
            parts.append(line((edge, y), (edge, y+depth), "leaf"))
        else:
            edge = y + depth if front == "south" else y
            parts.append(line((x, edge), (x+width, edge), "leaf"))
    for identifier in item.get("opening_ids", []):
        door = next((door for door in plan.doors if door["id"] == identifier), None)
        if door and door.get("threshold"):
            parts.append(f'<g><title>{esc(door.get("note", identifier))}</title>'
                         f'{rect(plan.box(door["threshold"]), "fgh-alternate-opening")}'
                         f'{label(tuple(a+b/2 for a,b in zip(plan.box(door["threshold"])[:2], plan.box(door["threshold"])[2:])), identifier, "fgh-opening-label")}</g>')
    return parts


def laundry_panel(plan, position, room, title):
    left, top = position
    item = placement(plan, room)
    parts = [rect((left, top, 179, 154), "fgh-panel"),
             label((left+5, top+10), title, "aside-title")]
    if not item:
        return parts + [label((left+5, top+20), "无试排数据", "fgh-small-note")]
    crop_x, crop_y, crop_w, crop_h = crop_extent(plan, laundry_crop(room))
    fit = min(167 / crop_w, 120 / crop_h) * .94
    scale = min(3.2, fit)
    bounds = (left+4, top+18, crop_w*scale, crop_h*scale)
    transform = (f"translate({fmt(left+4)} {fmt(top+18)}) scale({fmt(scale)}) "
                 f"translate({fmt(-crop_x)} {fmt(-crop_y)})")
    clip = f"fgh-laundry-{plan.scheme['id']}-{room}"
    parts += [f'<defs><clipPath id="{clip}">{rect(bounds, "")}</clipPath></defs>',
              f'<g clip-path="url(#{clip})"><g transform="{transform}">',
              *draw_plan(plan, dimensions=False), *laundry_overlay(plan, item), "</g></g>",
              rect(bounds, "inset-frame")]
    parts += scale_bar(left+5, top+145, scale)
    return parts


def laundry_sheet(plan, trial):
    title = f'R04 / {trial["id"]}　洗衣机三处落位'
    parts = sheet(title, "同一台约 650 × 650 mm 洗衣机分别试排西卫、东卫和阳台 A，记录搬入、机门、检修、给排水、电源与防水条件。",
                  "洗衣落位对照　/　A3 原尺寸打印　/　各面板独立比例尺　/　单位 mm")
    parts += [label((4, 14), "三处落位对照　/　B01 统一试排外廓　/　每格独立比例尺", "aside-title")]
    for column, (room, name) in enumerate((("bath-a", "西卫 · D12"),
                                           ("bath-b", "东卫 · D08"),
                                           ("balcony-a", "阳台 A · D04"))):
        parts += laundry_panel(plan, (4 + column*184, 22), room, name)
    y = 181
    parts += [rect((4, y, 548, 136), "fgh-panel"),
              label((14, y+12), "现场核验项目", "aside-title")]
    headers = ("位置", "图面状态", "搬入", "机门全开", "检修", "给排水／电源", "关键待核")
    widths = (58, 72, 47, 60, 47, 82, 168)
    x = 14
    for header, width in zip(headers, widths):
        parts += [rect((x, y+20, width, 12), "fgh-head"), label((x+3, y+26), header, "fgh-small-note")]
        x += width
    for row, item in enumerate(plan.scheme.get("laundry", {}).get("placements", [])):
        row_y = y+32 + row*30
        clearances = item.get("clearances_mm", {})
        values = (item.get("label", item.get("room", "")), item.get("status", ""),
                  *((f"{fmt(clearances[key])} mm" if clearances.get(key) is not None else "待测")
                    for key in ("packing", "door", "maintenance")),
                  "；".join(item.get("conditions", [])) or "待现场核验",
                  item.get("note", ""))
        x = 14
        for column, (value, width) in enumerate(zip(values, widths)):
            parts.append(line((x, row_y+28), (x+width, row_y+28), "fgh-row"))
            css = "fgh-small-note"
            if column == 1:
                css += " fgh-ok" if item.get("available") else " fgh-warn"
            parts += text_lines((x+3, row_y+7), [str(value)], int((width-6)/4), 5.5, css)
            x += width
    parts += [line((-8, 318), (553, 318), "rule"),
              label((-8, 330), "东卫按 D08 图面净宽约 625 mm 核进场瓶颈。西卫核洁具与 D12 门扇占位。阳台 A 核 D04、排水用途、防水与门槛。", "foot"),
              label((-8, 340), "包装外廓、设备重量、转角、检修与给排水均按现场实测和拟选产品安装图判定。可用落位按实测筛选。", "foot"),
              "</svg>", ""]
    return "\n".join(parts)


def outputs(base, data_by_id):
    """Return all nine F/G/H SVG files keyed by repository-relative path."""
    generated = {}
    for scheme_id in SCHEME_IDS:
        trial = data_by_id[scheme_id]
        plan = Plan(base.source, scheme_from_data(trial))
        stem = f"drawings/r04-{scheme_id.lower()}"
        generated[f"{stem}-full.svg"] = full_sheet(plan, trial)
        generated[f"{stem}-kitchen.svg"] = kitchen_sheet(plan, trial)
        generated[f"{stem}-laundry.svg"] = laundry_sheet(plan, trial)
    return generated
