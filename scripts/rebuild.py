"""Build the 2D drawings, furniture schedule and model checks from data/layout.json."""

import argparse
import csv
import html
import io
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PALETTE = {
    "living": ("#e9d9bd", "#795a37"),
    "storage": ("#cddcd3", "#3e6558"),
    "bed": ("#e2dae9", "#65516f"),
    "wet": ("#d7e6ec", "#436a7b"),
    "dining": ("#eee2ce", "#805c37"),
}
STATUSES = {"读图", "推定", "待核", "方案"}
OVERLAP_TOLERANCE = 0.01


def rect_bounds(box):
    x, y, width, depth = box
    return x, y, x + width, y + depth


def overlap(first, second):
    ax, ay, ar, ab = rect_bounds(first)
    bx, by, br, bb = rect_bounds(second)
    return min(ar, br) - max(ax, bx) > OVERLAP_TOLERANCE and min(ab, bb) - max(ay, by) > OVERLAP_TOLERANCE


def contains(outer, inner):
    x, y, right, bottom = rect_bounds(outer)
    ix, iy, ir, ib = rect_bounds(inner)
    return x <= ix and y <= iy and ir <= right and ib <= bottom


def covered_by_floor(box, floor):
    """Check each cell formed by the furniture and room rectangle edges."""
    left, top, right, bottom = rect_bounds(box)
    floor_bounds = [rect_bounds(part) for part in floor]
    xs = sorted({left, right, *(x for a, _, b, _ in floor_bounds for x in (a, b) if left < x < right)})
    ys = sorted({top, bottom, *(y for _, a, _, b in floor_bounds for y in (a, b) if top < y < bottom)})
    for x, next_x in zip(xs, xs[1:]):
        for y, next_y in zip(ys, ys[1:]):
            if not any(contains(part, (x, y, next_x - x, next_y - y)) for part in floor):
                return False
    return True


def inside_sector(box, opening):
    """Intersect an axis-aligned rectangle with a 90° swing quadrant."""
    x, y = opening["hinge"]
    closed, opened = opening["closed"], opening["opened"]
    sx = closed[0] + opened[0]
    sy = closed[1] + opened[1]
    left, top, right, bottom = rect_bounds(box)
    nearest_x, farthest_x = sorted(((left - x) * sx, (right - x) * sx))
    nearest_y, farthest_y = sorted(((top - y) * sy, (bottom - y) * sy))
    if farthest_x <= OVERLAP_TOLERANCE or farthest_y <= OVERLAP_TOLERANCE:
        return False
    distance = math.hypot(max(nearest_x, 0), max(nearest_y, 0))
    return distance < opening["radius"] - OVERLAP_TOLERANCE


def issue_rows(model):
    errors = []
    quantum = model["scale"]["round_mm"]
    unit = model["scale"]["mm_per_unit"]
    known_rooms = {room["id"]: room for room in model["rooms"]}
    identifiers = set()

    for collection in ("walls", "rooms", "windows", "openings", "furniture", "clearances", "uncertain_lines"):
        for item in model[collection]:
            key = item["id"]
            if key in identifiers:
                errors.append(f"重复 ID {key}")
            identifiers.add(key)
            if item["status"] not in STATUSES:
                errors.append(f"{key} 缺少有效的核验状态")
            if "box" in item and (min(item["box"][2:]) <= 0 or not contains(model["bounds"], item["box"])):
                errors.append(f"{key} 范围无效或超出图面")
            for box in item.get("floor", []):
                if min(box[2:]) <= 0 or not contains(model["bounds"], box):
                    errors.append(f"{key} 室内范围无效或超出图面")

    for opening in model["openings"]:
        if "hinge" not in opening:
            continue
        dirs = opening["closed"], opening["opened"]
        cardinal = {(1, 0), (0, 1), (-1, 0), (0, -1)}
        if any(tuple(direction) not in cardinal for direction in dirs) or sum(a * b for a, b in zip(*dirs)):
            errors.append(f"{opening['id']} 门扇方向须为相邻正交方向")
        if opening["radius"] <= 0:
            errors.append(f"{opening['id']} 门扇半径须为正")

    for index, item in enumerate(model["furniture"]):
        key = item["id"]
        if item["room"] not in known_rooms:
            errors.append(f"{key} 引用了未知房间")
        elif not covered_by_floor(item["box"], known_rooms[item["room"]]["floor"]):
            errors.append(f"{key} 超出指定房间的转绘地面")
        for other in model["furniture"][index + 1:] + model["walls"]:
            if overlap(item["box"], other["box"]):
                errors.append(f"{key} 与 {other['id']} 占地重叠")
        for opening in model["openings"]:
            if "hinge" in opening and inside_sector(item["box"], opening):
                errors.append(f"{key} 进入 {opening['id']} 开门扇区")

    rows = []
    for check in model["clearances"]:
        box = check["box"]
        obstructions = [item["id"] for item in model["walls"] + model["furniture"] if overlap(box, item["box"])]
        moving = [door["id"] for door in model["openings"] if "hinge" in door and inside_sector(box, door)]
        shared = [
            active["id"] for active in model["clearances"]
            if active.get("operation") and active["id"] != check["id"] and overlap(box, active["box"])
        ]
        width = math.floor(box[check["axis"] + 2] * unit / quantum) * quantum
        if obstructions:
            result = "模型占用"
        elif width < check["target_mm"]:
            result = "模型低于目标"
        elif check.get("through_door") and moving == [check["through_door"]]:
            result = "模型静态达标，需开门通行"
        elif moving:
            result = "模型静态达标，门扇需错时"
        elif shared:
            result = "模型静态达标，拉椅需错时"
        else:
            result = "模型静态达标"
        rows.append((check, width, result, obstructions, moving + shared))
    return errors, rows


def fmt(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def esc(value):
    return html.escape(str(value), quote=True)


def rect(box, css, extra=""):
    x, y, width, height = (fmt(value) for value in box)
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" class="{css}" {extra}/>'


def line(start, end, css):
    x1, y1 = (fmt(value) for value in start)
    x2, y2 = (fmt(value) for value in end)
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="{css}"/>'


def label(position, string, css):
    x, y = (fmt(value) for value in position)
    return f'<text x="{x}" y="{y}" class="{css}">{esc(string)}</text>'


def door_lines(door):
    start, end = door["span"]
    if "hinge" not in door:
        return [line(start, end, "opening")]
    x, y = door["hinge"]
    radius = door["radius"]
    closed, opened = door["closed"], door["opened"]
    cx, cy = x + closed[0] * radius, y + closed[1] * radius
    ox, oy = x + opened[0] * radius, y + opened[1] * radius
    clockwise = int(closed[0] * opened[1] - closed[1] * opened[0] > 0)
    arc = f"M {fmt(cx)} {fmt(cy)} A {fmt(radius)} {fmt(radius)} 0 0 {clockwise} {fmt(ox)} {fmt(oy)}"
    sector = arc + f" L {fmt(x)} {fmt(y)} Z"
    return [
        f'<path d="{sector}" class="swing"/>',
        line(start, end, "threshold"),
        f'<path d="{arc}" class="arc"/>',
        line((x, y), (ox, oy), "leaf"),
    ]


def plan_svg(model, checks, clearance_plan=False):
    min_x, min_y, width, depth = model["bounds"]
    em = max(width, depth) / 94
    legend_y = min_y + depth + 3 * em
    page_x = min_x - 3 * em
    page_y = min_y - 9 * em
    page_width = width + 6 * em
    page_height = depth + (17 if clearance_plan else 25) * em
    title = "通行与开门复核" if clearance_plan else "家具布置总图"
    caption = "净距按图面比例估算并向下取整 · 绿色检查带可用 · 琥珀色低于目标或须错时" if clearance_plan else "尺寸单位 mm · 户型按原图人工转绘 · 家具位置和外廓为方案建议"
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{fmt(page_x)} {fmt(page_y)} {fmt(page_width)} {fmt(page_height)}" role="img" aria-labelledby="title desc">',
        f'<title id="title">162furnish R01 · {title}</title><desc id="desc">{caption}</desc>',
        f"""<style>
          text {{font-family:"Noto Sans CJK SC","Microsoft YaHei","PingFang SC",sans-serif;fill:#263733}}
          .sheet {{fill:#faf8f2}} .floor {{fill:#f1ece0}} .wall {{fill:#34423e}}
          .window {{fill:#c9e6e9;stroke:#3a7981;stroke-width:{em*.13}}}
          .glass {{stroke:#3a7981;stroke-width:{em*.13}}}
          .swing {{fill:#d8e4df;opacity:.72}} .arc,.leaf,.threshold,.opening {{fill:none;stroke:#35695f;stroke-width:{em*.14}}}
          .arc,.opening {{stroke-dasharray:{em*.48} {em*.33}}} .threshold {{opacity:.4}} .leaf {{stroke-width:{em*.25}}}
          .furn {{stroke-width:{em*.14}}} .ghost {{opacity:.54}}
          .f-label,.room,.check-label,.dim-text {{text-anchor:middle;dominant-baseline:middle}}
          .room,.check-label,.dim-text {{paint-order:stroke;stroke:#faf8f2;stroke-width:{em*.4};stroke-linejoin:round}}
          .room {{font-size:{em*1.62}px;font-weight:700}} .f-label {{font-size:{em*1.05}px;font-weight:650}}
          .title {{font-size:{em*3.8}px;font-weight:700}} .caption,.legend {{font-size:{em*1.35}px}}
          .check {{fill:#81af97;fill-opacity:.26;stroke:#3b705a;stroke-width:{em*.20};stroke-dasharray:{em*.42} {em*.27}}}
          .warn {{fill:#ead3a3;stroke:#976427}} .check-label {{font-size:{em*1.12}px;font-weight:750}}
          .dim {{stroke:#936b3d;stroke-width:{em*.13}}} .dim-text {{font-size:{em*1.15}px;fill:#775021}}
          .uncertain {{stroke:#986830;stroke-width:{em*.2};stroke-dasharray:{em*.53} {em*.32}}}
          .annotation {{font-size:{em*1.13}px;fill:#815726;text-anchor:middle;paint-order:stroke;stroke:#faf8f2;stroke-width:{em*.35}}}
          .north {{fill:#355b51}}
        </style>""",
        rect((page_x, page_y, page_width, page_height), "sheet"),
        label((min_x, min_y - 5.4*em), f"162 / R01　{title}", "title"),
        label((min_x, min_y - 2.7*em), caption, "caption"),
        f'<path d="M {min_x+4*em} {min_y+4*em} l {-em} {2.1*em} h {2*em} Z" class="north"/>',
        label((min_x+4*em, min_y+7.5*em), "北", "annotation"),
    ]
    svg.extend(rect(box, "floor") for room in model["rooms"] for box in room["floor"])
    svg.extend(rect(wall["box"], "wall") for wall in model["walls"])
    for window in model["windows"]:
        box = window["box"]
        x, y, w, h = box
        axis = window["axis"]
        start, end = ((x, y+h/2), (x+w, y+h/2)) if axis == 0 else ((x+w/2, y), (x+w/2, y+h))
        svg.extend([rect(box, "window"), line(start, end, "glass")])
    for door in model["openings"]:
        svg.extend(door_lines(door))
    for feature in model["uncertain_lines"]:
        svg.append(line(*feature["span"], "uncertain"))
    for item in model["furniture"]:
        fill, stroke = PALETTE[item["category"]]
        css = "furn ghost" if clearance_plan else "furn"
        svg.append(rect(item["box"], css, f'fill="{fill}" stroke="{stroke}" rx="{fmt(em*.24)}"'))
        x, y, w, h = item["box"]
        if not clearance_plan and item["category"] == "bed":
            pillow_x = x + w*.78 if item["head"] == "east" else x + w*.06
            for pillow_y in (y+h*.13, y+h*.56):
                svg.append(rect((pillow_x, pillow_y, w*.16, h*.31), "furn", f'fill="#f5eef8" stroke="{stroke}" rx="{fmt(em*.23)}"'))
        shown = item["id"] if clearance_plan else item["label"]
        svg.append(label((x+w/2, y+h/2), shown, "f-label"))
    for room in model["rooms"]:
        svg.append(label(room["label_at"], room["name"], "room"))
    if not clearance_plan:
        for annotation in model["annotations"]:
            svg.append(label(annotation["at"], annotation["label"], "annotation"))
    for dim in model["dimensions"]:
        if clearance_plan:
            continue
        start, end = dim["line"]
        svg.append(line(start, end, "dim"))
        horizontal = start[1] == end[1]
        for x, y in (start, end):
            dx, dy = (0, em*.38) if horizontal else (em*.38, 0)
            svg.append(line((x-dx, y-dy), (x+dx, y+dy), "dim"))
        center = ((start[0]+end[0])/2, (start[1]+end[1])/2)
        svg.append(label(center, f"{dim['label']} · {dim['status']}", "dim-text"))
    if clearance_plan:
        for check, width_mm, result, _, _ in checks:
            x, y, w, h = check["box"]
            if check.get("operation"):
                css = "check warn"
            else:
                css = "check" if result in {"模型静态达标", "模型静态达标，需开门通行"} else "check warn"
            svg.append(rect(check["box"], css))
            svg.append(label(check.get("label_at", (x+w/2, y+h/2)), f"{check['id']} ≈{width_mm}", "check-label"))
    svg.extend([
        label((min_x, legend_y), "深灰 墙体　蓝绿双线 窗／玻璃边界　弧线 有方向的平开门　点线 待核门洞", "legend"),
        label((min_x, legend_y + 2.35*em), "米褐 起居与餐区　淡绿 收纳　浅紫 睡眠　浅蓝 固定洁具或设备占位", "legend"),
        label((min_x, legend_y + 4.7*em), "棕色虚线 性质待核　底图比例与成品尺寸需现场复测 · 方案阶段", "legend"),
    ])
    if not clearance_plan:
        sides = {"north_horizontal": "顶横", "south_horizontal": "底横", "east_vertical": "右竖"}
        for index, (key, direction) in enumerate(sides.items()):
            chain = " / ".join(map(str, model["source_dimensions_mm"][key]))
            svg.append(label((min_x, legend_y + (7.3+2.25*index)*em), f"原图名义轴段 {direction}　{chain}", "legend"))
    svg.append("</svg>")
    return "\n".join(svg) + "\n"


def furniture_csv(model):
    rooms = {room["id"]: room["name"] for room in model["rooms"]}
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["编号", "房间", "家具或设备", "建议尺寸 W×D mm", "状态", "说明"])
    for item in model["furniture"]:
        size = "×".join(map(str, item["size_mm"]))
        writer.writerow([item["id"], rooms[item["room"]], item["name"], size, item["status"], item["note"]])
    return out.getvalue()


def checks_md(model, errors, checks):
    scale = model["scale"]
    out = [
        "# R01 布置校验",
        "",
        f"{scale['explanation']} 模型净距按 {scale['round_mm']} mm 向下取整。",
        "",
        "占地检查包括房间覆盖、家具矩形与墙、其他家具及已录入的 90° 门扇扇区。通行表使用图示位置的矩形检查区，现场连续路线、手柄、门框、踢脚线和操作动作需复测。",
        "",
        f"覆盖 {len(model['rooms'])} 个图示空间、{len(model['openings'])} 处开口、{len(model['furniture'])} 项家具及既有台面占位，另标出 {len(model['windows'])} 处玻璃边界。",
        "",
        f"几何校验共 **{len(errors)}** 项错误，包含家具出界或与墙、家具、已建模门扇发生硬碰撞。",
    ]
    if errors:
        out.extend(["", *(f"- {error}" for error in errors)])
    out.extend([
        "",
        "| 图号 | 核验位置 | 模型估算 mm | 方案目标 mm | 结果 | 占用、门扇或操作带 |",
        "| --- | --- | ---: | ---: | --- | --- |",
    ])
    for check, width, result, obstructions, moving in checks:
        affected = "、".join(obstructions + moving) or "—"
        out.append(f"| {check['id']} | {check['name']} | ≈{width} | {check['target_mm']} | {result} | {affected} |")
    out.extend(["", "目标是本次布局的筛选值。现场净宽与门窗五金留量列为待核。"])
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify generated files without rewriting them.")
    args = parser.parse_args()
    model = json.loads((ROOT / "data/layout.json").read_text(encoding="utf-8"))
    errors, checks = issue_rows(model)
    outputs = {
        "drawings/01-layout.svg": plan_svg(model, checks),
        "drawings/02-clearances.svg": plan_svg(model, checks, clearance_plan=True),
        "tables/furniture.csv": furniture_csv(model),
        "reports/checks.md": checks_md(model, errors, checks),
    }
    mismatches = []
    for name, content in outputs.items():
        target = ROOT / name
        if args.check:
            if not target.is_file() or target.read_bytes() != content.encode("utf-8"):
                mismatches.append(name)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")
    for entry in errors + mismatches:
        print(entry)
    print(f"{len(outputs)} outputs, {len(errors)} geometry errors, {len(mismatches)} stale files")
    return bool(errors or mismatches)


if __name__ == "__main__":
    raise SystemExit(main())
