"""Draw the A3 furniture and circulation plan and the field layout details."""

from r04 import PAPER_UNIT, esc, fmt, label, line, rect


STYLES = """
  text {font: 4.15px 'Microsoft YaHei','Noto Sans CJK SC','PingFang SC',sans-serif;fill:#24352f}
  .paper {fill:#fcfbf7} .rule {stroke:#c7d1c7;stroke-width:.55}
  .title {font-size:11.5px;font-weight:700} .subtitle {font-size:4.65px;fill:#4a625a}
  .floor {fill:#f0eee4} .private {fill:#ebe8f0} .public {fill:#edf1e6}
  .service {fill:#e5edf0} .outside {fill:#ecf3f1} .bay {fill:#dbe8e8}
  .retain {fill:#34443e} .adjustable {fill:#62746b}
  .new {fill:#216e60} .remove {fill:#fff2ec;stroke:#b25038;stroke-width:.8;stroke-dasharray:2.6 1.6}
  .verify {fill:#ffe8b7;stroke:#9c681b;stroke-width:.75;stroke-dasharray:2.6 1.4}
  .feature {stroke:#9c681b;stroke-width:1.25;stroke-dasharray:3 2}
  .window {fill:#d5eaf2;stroke:#347790;stroke-width:.65} .glass {stroke:#41879c;stroke-width:.65}
  .bed {fill:#ddd5e8;stroke:#796888} .storage {fill:#d9e5db;stroke:#678170}
  .living {fill:#ede0c8;stroke:#8d704b} .dining {fill:#f0dcc0;stroke:#93704e}
  .wet {fill:#d3e5ef;stroke:#608898} .fixture {fill:#f5fafb;stroke:#608898}
  .bed,.storage,.living,.dining,.wet,.fixture {stroke-width:.62}
  .use-band {fill:#efcf91;fill-opacity:.33;stroke:#976427;stroke-width:.58;stroke-dasharray:2.3 1.4}
  .operation {fill:#dbc3e5;fill-opacity:.35;stroke:#815b92;stroke-width:.7;stroke-dasharray:2.3 1.4}
  .fixture {fill:#f5fafb;stroke:#608898;stroke-width:.62}
  .counter {fill:#d3e5ef;stroke:#608898;stroke-width:.62}
  .pillow {fill:#f5f0f8;stroke:#9d89a9;stroke-width:.45}
  .threshold {stroke:#42645b;stroke-width:.6;stroke-dasharray:1.5 1.1}
  .swing {fill:#b7d5c7;fill-opacity:.19} .arc {fill:none;stroke:#597b70;stroke-width:.65;stroke-dasharray:2 1.3}
  .leaf,.slide {fill:none;stroke:#356f61;stroke-width:1;stroke-linecap:round}
  .route {fill:none;stroke:#458779;stroke-width:1.05;stroke-linejoin:round;stroke-linecap:round;stroke-dasharray:4 2.4}
  .restricted {fill:none;stroke:#a57526;stroke-width:1.05;stroke-linejoin:round;stroke-linecap:round;stroke-dasharray:4 2.4}
  .route-end {fill:#fcfbf7;stroke:#448173;stroke-width:.75}
  .room,.f-label,.measure,.tag {text-anchor:middle;dominant-baseline:middle}
  .room {font-size:5.5px;font-weight:700;paint-order:stroke;stroke:#fcfbf7;stroke-width:1.35;stroke-linejoin:round}
  .f-label {font-size:3.15px;paint-order:stroke;stroke:#fcfbf7;stroke-width:1} .measure,.tag {font-size:3.9px;paint-order:stroke;stroke:#fcfbf7;stroke-width:1.35}
  .measure {fill:#714d26} .tag {fill:#81551e;font-weight:700}
  .dim {stroke:#9b7d57;stroke-width:.55} .source-dim {stroke:#a9b4a8;stroke-width:.55}
  .aside-title {font-size:5.2px;font-weight:700} .aside {font-size:4.15px}
  .small {font-size:3.55px;fill:#4e645c} .blank {font-size:4.15px;fill:#a75b28}
  .north {fill:#2e5f51} .foot {font-size:4.1px;fill:#4e645c}
  .field {fill:#fffdf7;stroke:#c79e5b;stroke-width:.6}
  .field-line {stroke:#d4c3a5;stroke-width:.35} .confirm {fill:#fff3d9;stroke:#b27b2a;stroke-width:.65;stroke-dasharray:2 1.3}
  .inset-frame {fill:none;stroke:#a8b8ac;stroke-width:.65}
  .template {fill:#e9f7ff;fill-opacity:.70;stroke:#23648a;stroke-width:.9}
  .small,.aside-title,.aside,.blank,.unresolved {dominant-baseline:middle}
  .unresolved {fill:#b25038;font-weight:700}
"""


def sheet_start(title, description):
    return [
        '<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" '
        'viewBox="-28 -50 600 424.285714" role="img" aria-labelledby="sheet-title sheet-desc">',
        f'<title id="sheet-title">{esc(title)}</title>',
        f'<desc id="sheet-desc">{esc(description)}</desc>',
        f'<style>{STYLES}</style>',
        rect((-28, -50, 600, 424.285714), "paper"),
    ]


def heading(title, subtitle):
    return [label((-8, -30), title, "title"), label((-8, -20), subtitle, "subtitle"),
            line((-8, -15), (553, -15), "rule")]


def frame():
    return [line((470, 8), (470, 296), "rule"),
            line((-8, 318), (553, 318), "rule")]


def crop_extent(plan, source_box):
    """Convert a crop expressed in source pixels to drawing coordinates."""
    left, top, right, bottom = source_box
    x, y = plan.point((left, top))
    x2, y2 = plan.point((right, bottom))
    return x, y, x2 - x, y2 - y


def draw_plan(plan, *, dimensions=True):
    """Draw C's calibrated baseline geometry."""
    parts = []
    for room in plan.rooms:
        css = room.get("kind", plan.room_kind(room))
        parts.extend(rect(plan.box(box), f"floor {css}") for box in room["floor"])
        parts.extend(rect(plan.box(box), "bay") for box in room.get("nonwalking", []))
    for wall in plan.walls:
        parts.append(f'<g><title>{esc(wall["id"])}</title>{rect(plan.box(wall["box"]), wall["status"])}</g>')
        if "label_at" in wall:
            parts.append(label(plan.point(wall["label_at"]), wall["id"], "tag"))
    for window in plan.windows:
        parts.extend(plan.window(window))
        if dimensions:
            x, y, width, height = plan.box(window["box"])
            at = (x + width / 2, y + height + 4) if window["axis"] == 0 else (x + width + 5, y + height / 2)
            parts.append(label(at, window["id"], "tag"))
    for item in plan.scheme["operation_envelopes"]:
        css = "use-band" if item.get("kind") == "use_band" else "operation"
        parts.append(f'<g><title>{esc(item["note"])}</title>{rect(plan.box(item["box"]), css)}</g>')
    for counter in plan.scheme["counters"]:
        box = plan.box(counter["box"])
        symbol = rect(box, "counter")
        parts.append(f'<g><title>{esc(counter["id"])} · {esc(counter["note"])}</title>{symbol}</g>')
    for item in plan.furniture + plan.scheme["fixtures"]:
        parts.extend(plan.furniture_symbol(item))
    for item in plan.scheme["equipment"]:
        if item.get("stacked_on"):
            continue
        box = plan.box(item["box"])
        x, y, width, depth = box
        stack = [item["id"], *(child["id"] for child in plan.scheme["equipment"]
                                  if child.get("stacked_on") == item["id"])]
        parts.append(f'<g><title>{esc(item["label"])}</title>{rect(box, "wet", "rx=\".95\"")}</g>')
        for index, item_id in enumerate(stack):
            at = x + width / 2, y + depth / 2 + (index - (len(stack) - 1) / 2) * 4.2
            parts.append(label(at, item_id, "f-label"))
    for route in plan.scheme["routes"]:
        points = [plan.point(point) for point in route["points"]]
        path = " ".join(f"{fmt(px)},{fmt(py)}" for px, py in points)
        css = "restricted" if route.get("restricted") else "route"
        if route.get("bypass_trial"):
            css = "route bypass"
        parts.append(f'<polyline points="{path}" class="{css}"><title>{esc(route.get("label") or route.get("note") or route["id"])}</title></polyline>')
    for door in plan.doors:
        parts.extend(plan.door(door))
        at = door.get("label_at")
        if at is None and dimensions:
            (x1, y1), (x2, y2) = door["span"]
            at = ((x1 + x2) / 2, (y1 + y2) / 2 - 5)
        if at is not None:
            parts.append(label(plan.point(at), door["id"], "tag"))
    for feature in plan.features:
        parts.append(line(*(plan.point(point) for point in feature["span"]), "feature"))
        start, end = feature["span"]
        at = feature.get("label_at", ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 + 5))
        parts.append(label(plan.point(at), feature["id"], "tag"))
    for room in plan.rooms:
        parts.append(label(plan.point(room["label_at"]), room["name"], "room"))
    for dimension in plan.scheme["dimensions"] if dimensions else ():
        at = plan.point(dimension["label_at"]) if "label_at" in dimension else None
        parts.extend(plan.dimension(*(plan.point(point) for point in dimension["line"]), dimension["label"], at))
    return parts


def measured_plan(plan):
    title = "R04 / C　A3 家具定位与通行图"
    description = (
        "方案 C 家具、设备定位和使用占位。图中区分图面估算、成品目标和现场复尺记录。"
    )
    svg = sheet_start(title, description)
    svg += heading(title, "162 户型　/　A3 原尺寸打印 1∶50　/　单位 mm　/　图面试排")
    svg += draw_plan(plan)

    doors = {item["id"]: item for item in plan.doors}
    d03, d09, flex = (doors[key] for key in ("D03", "D09", "C门"))
    template_route = next(route for route in plan.scheme["routes"] if route.get("template_at"))
    square_mm = template_route["target_mm"]

    # Calibrated source axis chains, kept separate from scheme proposals.
    x_axis, y_axis = (plan.source["axes"][key] for key in ("x", "y"))
    x_marks = [plan.x(pixel) for pixel in x_axis["pixels"]]
    y_marks = [plan.y(pixel) for pixel in y_axis["pixels"]]
    for (first, last), millimetres in zip(zip(x_marks, x_marks[1:]), x_axis["segments_mm"]):
        svg.extend(plan.dimension((first, -5), (last, -5), str(millimetres), style="source-dim"))
    for (first, last), millimetres in zip(zip(y_marks, y_marks[1:]), y_axis["segments_mm"]):
        svg.extend(plan.dimension((451, first), (451, last), str(millimetres), style="source-dim"))

    svg += [
        label((483, 18), "关键复尺与净宽", "aside-title"),
        label((483, 28), "图面估算 ≈　成品目标 ≥", "aside"),
        rect((481, 36, 72, 92), "field"),
    ]
    rows = (
        f"D03 退扇估算 ≈{d03['retracted_mm']}", "现状 ______　退扇 ______",
        f"D09 退扇估算 ≈{d09['retracted_mm']}", "现状 ______　退扇 ______",
        f"多功能房成品净宽 ≥{flex['target_mm']}", "实测 ______　照片 ______",
        "西墙可用长度 ______", "W49 底标高／外廓 ______",
    )
    for index, text in enumerate(rows):
        y = 42 + index * 11.5
        svg.append(label((485, y), text, "blank" if "______" in text else "small"))
        if index < len(rows) - 1:
            svg.append(line((481, y + 6), (553, y + 6), "field-line"))
    svg += [
        label((483, 140), "连续试走与搬运", "aside-title"),
        label((483, 150), f"□ {square_mm} × {square_mm} 模板：D09 内侧→E01", "aside"),
        label((483, 159), "□ 四椅外拉 450，复走", "aside"),
        label((491, 167), "西厅横穿与 D03 端菜", "small"),
        label((483, 176), "□ 书椅拉出、沙发床展开", "aside"),
        label((483, 185), "□ 床垫与三台电器搬入", "aside"),
        label((483, 194), "□ 开门、取物、站位", "aside"),
        label((483, 207), "图例", "aside-title"),
        rect((483, 213, 12, 3.7), "retain"), label((500, 215), "保留墙", "aside"),
        rect((483, 222, 12, 3.7), "new"), label((500, 224), "新建隔墙", "aside"),
        rect((483, 231, 12, 3.7), "remove"), label((500, 233), "拟拆／退扇", "aside"),
        rect((483, 240, 12, 3.7), "use-band"), label((500, 242), "家具使用带", "aside"),
        rect((483, 249, 12, 3.7), "operation"), label((500, 251), "操作／展开占位", "aside"),
        line((483, 260), (495, 260), "route"), label((500, 260), "通行路线", "aside"),
        line((483, 269), (495, 269), "route bypass"), label((500, 269), "E01 模板路线", "aside"),
        line((483, 278), (495, 278), "restricted"), label((500, 278), "窄口待复核", "aside"),
        label((483, 289), "家具编号见选型尺寸表。", "small"),
    ]

    # Scale bar and explicit status at the bottom.
    bar_x, bar_y = 483, 300
    for index in range(4):
        svg.append(f'<rect x="{fmt(bar_x + index*500/PAPER_UNIT)}" y="{bar_y}" width="{fmt(500/PAPER_UNIT)}" height="2.4" '
                   f'fill="{"#2e5f51" if index % 2 == 0 else "#fcfbf7"}" stroke="#2e5f51" stroke-width=".45"/>')
    for distance, text in ((0, "0"), (1000, "1"), (2000, "2 m")):
        svg.append(label((bar_x + distance/PAPER_UNIT, bar_y + 7), text, "measure"))
    svg += [
        '<path class="north" d="M 423 272 L 419 282 L 423 279 L 427 282 Z"/>',
        label((423, 288), "北", "tag"),
    ]
    svg += frame()
    svg += [label((-8, 329), "外侧尺寸链取自原图分段校准。家具与设备外廓为图面试排值。", "foot"),
            label((-8, 338), "实测、试走及机电确认录入 C 专用复尺记录。设备点位与安装空间见设备图。", "foot")]
    svg += ["</svg>", ""]
    return "\n".join(svg)


def inset(plan, identifier, source_box, position, scale, overlay):
    x, y, width, height = crop_extent(plan, source_box)
    left, top = position
    bounds = (left, top, width * scale, height * scale)
    transform = f"translate({fmt(left)} {fmt(top)}) scale({fmt(scale)}) translate({fmt(-x)} {fmt(-y)})"
    return [
        f'<defs><clipPath id="{identifier}">{rect(bounds, "clip")}</clipPath></defs>',
        f'<g clip-path="url(#{identifier})"><g transform="{transform}">',
        *draw_plan(plan, dimensions=False),
        *overlay,
        "</g></g>",
        rect(bounds, "inset-frame"),
    ]


def detail_sheet(plan):
    title = "R04 / C　E01、D03 与多功能房局部放样"
    doors = {item["id"]: item for item in plan.doors}
    d03, d09, flex = (doors[key] for key in ("D03", "D09", "C门"))
    template_route = next(route for route in plan.scheme["routes"] if route.get("template_at"))
    square_mm = template_route["target_mm"]
    description = (
        f"{square_mm} mm 方形模板在 D09 内侧起步，经家庭活动区到 E01。"
        f"D09 退扇估算约 {d09['retracted_mm']} mm，E01 成品净口估算约 950 mm，分别复核。"
        f"D03 退扇后估算净口约 {d03['retracted_mm']} mm。多功能房按沙发床展开状态试走。"
    )
    svg = sheet_start(title, description)
    svg += heading(title, "局部放样复核　/　单位 mm　/　现场数据待回填")
    svg += [line((470, 8), (470, 296), "rule"), line((-8, 364), (553, 364), "rule")]

    svg.append(label((-8, 18), "E01 路线 · D09 内侧至东过道", "aside-title"))
    square_side = square_mm / PAPER_UNIT
    cx, cy = plan.point(template_route["template_at"])
    template_overlay = [
        rect((cx - square_side / 2, cy - square_side / 2, square_side, square_side), "template"),
        label((cx, cy), str(square_mm), "measure"),
    ]
    svg += inset(plan, "e01-crop", (322, 154, 447, 266), (-8, 27), 1.90, template_overlay)
    svg += [
        label((-8, 231), "褐色虚线框为书柜与长凳前各 450 使用带。", "aside"),
        label((-8, 242), "方框自 D09 内侧起步，现场沿路线连续试走至 E01。", "aside"),
        label((-8, 255), "D09 退扇净口 ______　E01 成品净口 ______　照片 ______", "blank"),
    ]

    svg.append(label((266, 18), "D03 西厨门洞 · 退扇与转角", "aside-title"))
    (x1, y), (x2, _) = (plan.point(point) for point in d03["span"])
    d03_overlay = [
        *plan.dimension((x1, y + 13), (x2, y + 13), f"原洞 ≈{d03['span_mm']}", ((x1 + x2) / 2, y + 18)),
    ]
    svg += inset(plan, "d03-crop", (263, 151, 324, 228), (266, 27), 2.43, d03_overlay)
    svg += [
        label((266, 231), f"保留墙垛。退扇后估算净口约 {d03['retracted_mm']}。", "aside"),
        label((266, 242), "沿两侧框止口和实际转角实测后复走端菜路线。", "aside"),
        label((266, 255), "现状净宽 ______　退扇估算 ______　照片 ______", "blank"),
    ]

    svg.append(label((-8, 272), "多功能房 · 书椅拉出与沙发床展开", "aside-title"))
    svg += inset(plan, "flex-crop", (322, 79, 437, 168), (-8, 281), .92, [])
    svg += [
        label((104, 297), "紫色虚线表示书椅拉出、沙发床展开的外廓。", "aside"),
        label((104, 308), f"推拉门按 {flex['target_mm']} 成品净宽核查。", "aside"),
        label((104, 319), "在沙发床展开的状态下试走，并记录绕行最窄处。", "aside"),
        label((104, 333), "成品净宽 ______　试走 ______　照片 ______", "blank"),
    ]

    svg.append(label((483, 18), "局部复尺记录", "aside-title"))
    rows = (
        "D09 洞口／门套／门槛", "E01 两端边缘／成品净口",
        f"{square_mm} 方形模板试走结果", "D03 洞宽／框止口",
        "D03 退扇后估算与现场核验", "门扇／把手占位与开度",
        "D03 门槛／实际转角", "照片编号／复核人",
    )
    svg.append(rect((481, 28, 73, len(rows) * 16), "field"))
    for index, text in enumerate(rows):
        top = 28 + index * 16
        if index:
            svg.append(line((481, top), (554, top), "field-line"))
        svg += [
            label((485, top + 5), text, "small"),
            line((485, top + 12), (549, top + 12), "field-line"),
        ]
    svg += [
        rect((481, 174, 73, 54), "confirm"),
        label((485, 182), "待确认项", "aside-title"),
        label((485, 193), "D09／E01 门套、门槛及转角", "aside"),
        label((485, 203), "D03 墙垛／原有隔断功能", "aside"),
        label((485, 213), "受阻处、可行调整及照片", "aside"),
        label((485, 222), "按调整方案复测后确认", "aside"),
        label((483, 246), "实测值待现场回填", "unresolved"),
        label((-8, 370), "现场试走受阻时先调整桌椅、柜深或走线，再复测。遇固定构件冲突，记录位置及可行调整。", "foot"),
        "</svg>",
        "",
    ]
    return "\n".join(svg)


def outputs(plan):
    return {
        "drawings/r04-c-a3-measured.svg": measured_plan(plan),
        "drawings/r04-c-details.svg": detail_sheet(plan),
    }
