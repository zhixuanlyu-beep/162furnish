"""Build C-specific A3 measured-design sheets from the calibrated R04 model.

The source coordinates are the same ones used by r04.py.  Values marked
"baseline" are drawing estimates.  Site dimensions and equipment data are
deliberately left blank for the field record and must be entered before final
release.
"""

import argparse
from pathlib import Path

from r04 import PAPER_UNIT, Plan, open_kitchen_variant, read_data
from rebuild import esc, fmt, label, line, rect


ROOT = Path(__file__).resolve().parents[1]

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
  .pulled {fill:none;stroke:#a38251;stroke-width:.6;stroke-dasharray:1.95 1.25}
  .pillow {fill:#f5f0f8;stroke:#9d89a9;stroke-width:.45}
  .threshold {stroke:#42645b;stroke-width:.6;stroke-dasharray:1.5 1.1}
  .swing {fill:#b7d5c7;fill-opacity:.19} .arc {fill:none;stroke:#597b70;stroke-width:.65;stroke-dasharray:2 1.3}
  .leaf,.slide {fill:none;stroke:#356f61;stroke-width:1;stroke-linecap:round}
  .route {fill:none;stroke:#458779;stroke-width:1.05;stroke-linejoin:round;stroke-linecap:round;stroke-dasharray:4 2.4}
  .restricted {fill:none;stroke:#a57526;stroke-width:1.05;stroke-linejoin:round;stroke-linecap:round;stroke-dasharray:4 2.4}
  .route-end {fill:#fcfbf7;stroke:#448173;stroke-width:.75}
  .room,.f-label,.measure,.tag {text-anchor:middle;dominant-baseline:middle}
  .room {font-size:5.5px;font-weight:700;paint-order:stroke;stroke:#fcfbf7;stroke-width:1.35;stroke-linejoin:round}
  .f-label {font-size:3.45px} .measure,.tag {font-size:3.9px;paint-order:stroke;stroke:#fcfbf7;stroke-width:1.35}
  .measure {fill:#714d26} .tag {fill:#81551e;font-weight:700}
  .dim {stroke:#9b7d57;stroke-width:.55} .source-dim {stroke:#a9b4a8;stroke-width:.55}
  .aside-title {font-size:5.2px;font-weight:700} .aside {font-size:4.15px}
  .small {font-size:3.55px;fill:#4e645c} .blank {font-size:4.15px;fill:#a75b28}
  .north {fill:#2e5f51} .foot {font-size:4.1px;fill:#4e645c}
  .field {fill:#fffdf7;stroke:#c79e5b;stroke-width:.6}
  .field-line {stroke:#d4c3a5;stroke-width:.35} .confirm {fill:#fff3d9;stroke:#b27b2a;stroke-width:.65;stroke-dasharray:2 1.3}
  .inset-frame {fill:none;stroke:#a8b8ac;stroke-width:.65}
  .template {fill:#e9f7ff;fill-opacity:.70;stroke:#23648a;stroke-width:.9}
  .use-band {fill:#c9a55b;fill-opacity:.24;stroke:#a47a35;stroke-width:.55;stroke-dasharray:2 1.5}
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
    for route in plan.scheme["routes"]:
        points = [plan.point(point) for point in route["points"]]
        path = " ".join(f"{fmt(px)},{fmt(py)}" for px, py in points)
        css = "restricted" if route.get("restricted") else "route"
        parts.append(f'<polyline points="{path}" class="{css}"/>')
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
    parts.extend(rect(box, "pulled", 'rx=".95"') for box in plan.pulled_chairs())
    for furniture in plan.furniture:
        parts.extend(plan.furniture_symbol(furniture))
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
    title = "R04 / C　A3 实测定稿工作底图"
    description = (
        "C 方案复尺工作底图。图中标出原图校准尺寸、成品净宽目标和待确认项。"
        "实测尺寸与相应照片待现场回填。"
    )
    svg = sheet_start(title, description)
    svg += heading(title, "162 户型 · C 专用复尺定稿资料　/　A3 1∶50　/　单位 mm　/　现场数据待回填")
    svg += draw_plan(plan)

    # Calibrated source axis chains, kept separate from scheme proposals.
    x_axis, y_axis = (plan.source["axes"][key] for key in ("x", "y"))
    x_marks = [plan.x(pixel) for pixel in x_axis["pixels"]]
    y_marks = [plan.y(pixel) for pixel in y_axis["pixels"]]
    for (first, last), millimetres in zip(zip(x_marks, x_marks[1:]), x_axis["segments_mm"]):
        svg.extend(plan.dimension((first, -5), (last, -5), str(millimetres), style="source-dim"))
    for (first, last), millimetres in zip(zip(y_marks, y_marks[1:]), y_axis["segments_mm"]):
        svg.extend(plan.dimension((451, first), (451, last), str(millimetres), style="source-dim"))

    # Side panel: measured data entry and final release gate.
    svg += [label((483, 18), "关键复尺与净宽", "aside-title"),
            label((483, 28), "实测值与照片编号", "aside"),
            label((483, 36), "现场复尺后回填。", "aside"),
            rect((481, 43, 69, 79), "field"),
            line((481, 54), (550, 54), "field-line"),
            line((481, 65), (550, 65), "field-line"),
            line((481, 76), (550, 76), "field-line"),
            line((481, 87), (550, 87), "field-line"),
            line((481, 98), (550, 98), "field-line"),
            line((481, 109), (550, 109), "field-line"),
            label((485, 48), "C 推拉门净宽   目标 ≥800", "small"),
            label((485, 59), "实测 ______  照片 ______", "blank"),
            label((485, 70), "D03 退扇后估算净口 ≈700", "small"),
            label((485, 81), "实测 ______  照片 ______", "blank"),
            label((485, 92), "U1 900 方形模板试走", "small"),
            label((485, 103), "实测 ______  照片 ______", "blank"),
            label((485, 114), "U1 底标高 ______  U2 ______", "blank")]
    svg += [label((483, 134), "定稿放行条件", "aside-title"),
            label((483, 145), "□ 四人餐椅外移 450", "aside"),
            label((483, 154), "□ U1 900 方形模板绕行", "aside"),
            label((483, 163), "□ 沙发床展开试摆", "aside"),
            label((483, 172), "□ 冰箱／洗衣机／床垫搬运", "aside"),
            label((483, 181), "□ 全电负荷、分路与排烟", "aside"),
            label((483, 190), "□ 东侧洗衣排水与机电", "aside"),
            rect((481, 201, 69, 29), "confirm"),
            label((485, 208), "待确认项", "aside-title"),
            label((485, 218), "原 D03 墙垛／框止口", "aside"),
            label((485, 225), "W49 性质与设备端面", "aside")]
    svg += [label((483, 246), "现场实测值待填写。", "unresolved"),
            label((483, 254), "现场回填后由设计师定版。", "unresolved"),
            label((483, 264), "图例", "aside-title"),
            rect((483, 270, 12, 3.7), "retain"), label((500, 272), "保留墙", "aside"),
            rect((483, 278, 12, 3.7), "new"), label((500, 280), "新建隔墙", "aside"),
            rect((483, 286, 12, 3.7), "remove"), label((500, 288), "拟拆／退扇", "aside")]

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
    svg += [label((-8, 329), "基线：原图分段校准 + C 概念方案。棕色尺寸为源图换算值，≈ 为方案估算。", "foot"),
            label((-8, 338), "实测值、设备型号、照片编号由 C 专用复尺记录回填后再定版。", "foot")]
    svg += ["</svg>", ""]
    return "\n".join(svg)


def inset(plan, source_box, position, scale, overlay):
    x, y, width, height = crop_extent(plan, source_box)
    left, top = position
    size = (width * scale, height * scale)
    return [
        f'<svg x="{fmt(left)}" y="{fmt(top)}" width="{fmt(size[0])}" height="{fmt(size[1])}" '
        f'viewBox="{fmt(x)} {fmt(y)} {fmt(width)} {fmt(height)}" overflow="hidden">',
        *draw_plan(plan, dimensions=False),
        *overlay,
        "</svg>",
        rect((left, top, *size), "inset-frame"),
    ]


def detail_sheet(plan):
    title = "R04 / C　U1 转角与 D03 门洞局部图"
    description = (
        "按 C 方案基线放大。U1 西绕用 900 mm 方形模板连续试走，"
        "D03 退扇后估算净口约 700 mm。坐标、标高、框止口和实际转角待复尺。"
    )
    svg = sheet_start(title, description)
    svg += heading(title, "局部放样复核　/　单位 mm　/　现场数据待回填")
    svg += frame()

    svg.append(label((-8, 18), "U1 转角 · 家庭活动区至东过道", "aside-title"))
    use_bands = []
    for furniture in plan.furniture:
        if use_depth := furniture.get("use_east_mm"):
            x, y, width, height = plan.box(furniture["box"])
            use_bands.append(rect((x + width, y, use_depth / PAPER_UNIT, height), "use-band"))
    square_side = 900 / PAPER_UNIT
    cx, cy = plan.point((370, 207))
    u1_overlay = [
        *use_bands,
        rect((cx - square_side / 2, cy - square_side / 2, square_side, square_side), "template"),
        label((cx, cy), "900", "measure"),
    ]
    svg += inset(plan, (322, 158, 447, 258), (-8, 27), 1.90, u1_overlay)
    svg += [
        label((-8, 231), "褐色虚线框为书柜与长凳前各 450 使用带。", "aside"),
        label((-8, 242), "方框示意一个模板位置，现场沿路线连续试走至 E01。", "aside"),
        label((-8, 255), "U1 底标高 ______　落地外廓 ______　照片 ______", "blank"),
    ]

    svg.append(label((266, 18), "D03 原厨 A 门洞 · 退扇与转角", "aside-title"))
    x1, y = plan.point((280, 201))
    x2 = plan.x(301)
    d03_overlay = [
        *plan.dimension((x1, y + 13), (x2, y + 13), "原洞 ≈740", ((x1 + x2) / 2, y + 18)),
    ]
    svg += inset(plan, (263, 151, 324, 228), (266, 27), 2.43, d03_overlay)
    svg += [
        label((266, 231), "保留墙垛。退扇后估算净口约 700。", "aside"),
        label((266, 242), "沿两侧框止口和实际转角实测后复走端菜路线。", "aside"),
        label((266, 255), "最窄净口 ______　门槛高差 ______　照片 ______", "blank"),
    ]

    svg.append(label((483, 18), "局部复尺记录", "aside-title"))
    rows = (
        "U1 两端坐标／底标高", "U1 厚度／落地范围",
        "900 方形模板试走结果", "D03 洞宽／框止口",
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
        label((485, 193), "U1 性质、标高及固定范围", "aside"),
        label((485, 203), "D03 墙垛／原有隔断功能", "aside"),
        label((485, 213), "受阻处、可行调整及照片", "aside"),
        label((485, 222), "按调整方案复测后确认", "aside"),
        label((483, 246), "实测值待现场回填", "unresolved"),
        label((-8, 329), "现场试走受阻时先调整桌椅、柜深或走线，再复测。遇固定构件冲突，记录位置及可行调整。", "foot"),
        "</svg>",
        "",
    ]
    return "\n".join(svg)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check whether the A3 sheets are current")
    args = parser.parse_args()
    model = read_data("layout")
    source = read_data("r04-source")
    scheme = open_kitchen_variant(read_data("r04-b"), read_data("r04-c"))
    plan = Plan(model, source, scheme)
    outputs = {
        ROOT / "drawings/r04-c-a3-measured.svg": measured_plan(plan),
        ROOT / "drawings/r04-c-details.svg": detail_sheet(plan),
    }
    stale = []
    for path, content in outputs.items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                stale.append(path.relative_to(ROOT).as_posix())
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
    if stale:
        parser.exit(1, "R04-C measured sheets need rebuilding: " + ", ".join(stale) + "\n")


if __name__ == "__main__":
    main()
