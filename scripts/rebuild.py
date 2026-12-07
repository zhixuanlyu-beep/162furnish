"""Build the 2D drawings, furniture schedule and model checks from data/layout.json."""

import argparse
import csv
import html
import io
import json
from pathlib import Path

from audit import audit_errors, fit_checks, inspect_routes, station_result
from feasibility import run_feasibility
from feasibility_report import detail_svg, form_csv, form_html, option_report
from geometry import contains, covered_by_floor, inside_sector, overlap
from reporting import checks_md

ROOT = Path(__file__).resolve().parents[1]

PALETTE = {
    "living": ("#e9d9bd", "#795a37"),
    "storage": ("#cddcd3", "#3e6558"),
    "bed": ("#e2dae9", "#65516f"),
    "wet": ("#d7e6ec", "#436a7b"),
    "dining": ("#eee2ce", "#805c37"),
}
STATUSES = {"读图", "推定", "待核", "方案"}


def issue_rows(model):
    errors = []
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
            for box in item.get("floor", []) + item.get("nonwalking", []):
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
        rotation = item.get("rotation_deg", 0)
        size = item["size_mm"][::-1] if rotation == 90 else item["size_mm"]
        if rotation not in (0, 90) or any(abs(axis*unit-mm)>0.02 for axis,mm in zip(item["box"][2:],size)):
            errors.append(f"{key} 家具表尺寸或朝向与占地不符")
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

    return errors, [(check, *station_result(check, model)) for check in model["clearances"]]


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


def plan_svg(model, checks, spec, analysis, mode="layout"):
    clearance_plan = mode != "layout"
    min_x, min_y, width, depth = model["bounds"]
    em = max(width, depth) / 94
    legend_y = min_y + depth + 3 * em
    page_x = min_x - 3 * em
    page_y = min_y - 9 * em
    page_width = width + 6 * em
    page_height = depth + (17 if clearance_plan else 25) * em
    titles = {
        "layout": ("家具布置总图", "尺寸单位 mm · 按原图人工转绘 · 家具位置和外廓为方案建议"),
        "stations": ("局部截面与门扇", "估算截面以 25 mm 向下取整 · 琥珀色表示低于目标、越界或门扇扫过"),
        "routes": ("连续路线与瓶颈", "四座拉出、衣柜与书椅使用、虚线按实体的场景 · 未知门框及隔断须复尺"),
        "operations": ("家具占位与使用包络", "实线为基准操作包络 · 虚线 O11 为电视柜抽屉反例 · 尺寸均为方案假设"),
    }
    title, caption = titles[mode]
    revision = esc(model["revision"])
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{fmt(page_x)} {fmt(page_y)} {fmt(page_width)} {fmt(page_height)}" role="img" aria-labelledby="title desc">',
        f'<title id="title">162furnish {revision} · {title}</title><desc id="desc">{caption}</desc>',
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
          .bay {{fill:#dbe7e7}} .op {{fill:#c7a775;fill-opacity:.44;stroke:#78532a;stroke-width:{em*.17}}}
          .counterexample {{fill-opacity:.16;stroke-dasharray:{em*.55} {em*.30}}}
          .trace {{fill:none;stroke:#31716a;stroke-width:{em*.42};stroke-linejoin:round;stroke-linecap:round}}
          .trace-fail {{stroke:#a16b28;stroke-dasharray:{em*.65} {em*.44}}}
          .trace-option {{stroke:#3d648c;stroke-width:{em*.29};stroke-dasharray:{em*.30} {em*.28}}}
          .trace-end {{fill:#faf8f2;stroke:#31716a;stroke-width:{em*.22}}}
        </style>""",
        rect((page_x, page_y, page_width, page_height), "sheet"),
        label((min_x, min_y - 5.4*em), f"162 / {revision}　{title}", "title"),
        label((min_x, min_y - 2.7*em), caption, "caption"),
        f'<path d="M {min_x+4*em} {min_y+4*em} l {-em} {2.1*em} h {2*em} Z" class="north"/>',
        label((min_x+4*em, min_y+7.5*em), "北", "annotation"),
    ]
    svg.extend(rect(box, "floor") for room in model["rooms"] for box in room["floor"])
    svg.extend(rect(box, "bay") for room in model["rooms"] for box in room.get("nonwalking", []))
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
    operations, outcomes, _ = analysis
    obscured_labels = {op["furniture"] for op, _ in operations if "pull" in op}
    for item in model["furniture"]:
        fill, stroke = PALETTE[item["category"]]
        css = "furn ghost" if clearance_plan else "furn"
        svg.append(rect(item["box"], css, f'fill="{fill}" stroke="{stroke}" rx="{fmt(em*.24)}"'))
        x, y, w, h = item["box"]
        if not clearance_plan and item["category"] == "bed":
            pillow_x = x + w*.78 if item["head"] == "east" else x + w*.06
            for pillow_y in (y+h*.13, y+h*.56):
                svg.append(rect((pillow_x, pillow_y, w*.16, h*.31), "furn", f'fill="#f5eef8" stroke="{stroke}" rx="{fmt(em*.23)}"'))
        if mode != "routes" and not (mode == "operations" and item["id"] in obscured_labels):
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
    if mode == "stations":
        for check, width_mm, _, blocked, swings in checks:
            x, y, w, h = check["box"]
            css = "check warn" if blocked or swings or width_mm < check["target_mm"] else "check"
            svg.append(rect(check["box"], css))
            svg.append(label(check.get("label_at", (x+w/2, y+h/2)), f"{check['id']} ≈{width_mm}", "check-label"))
    if mode == "routes":
        route_labels = []
        # Draw the separate kitchen working segment over the full approach where they coincide.
        for route in sorted(spec["routes"], key=lambda item: item["id"] == "T14"):
            key = route["id"]
            option = key == "T16"
            result = outcomes["left_hinge" if option else "active"][key]
            css = "trace"
            if option:
                css += " trace-option"
            elif result["blockers"]:
                css += " trace-fail"
            path_points = route["points"][route["draw_from"]:]
            points = " ".join(f"{fmt(x)},{fmt(y)}" for x,y in path_points)
            svg.append(f'<polyline points="{points}" class="{css}"/>')
            x,y = path_points[-1]
            svg.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{fmt(em*.32)}" class="trace-end"/>')
            route_labels.append(label(route["label_at"], key, "check-label"))
        svg.extend(route_labels)
    if mode == "operations":
        for op, box in operations:
            css = "op counterexample" if op["id"] == "O11" else "op"
            x,y,w,h = box
            svg.append(rect(box, css))
            svg.append(label((x+w/2,y+h/2), op["id"], "check-label"))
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
    if mode == "routes":
        svg.append(label((min_x, legend_y+6.9*em), "青实线 达到设定宽度　棕虚线 未达　蓝点线 厨房 A 西铰条件例", "legend"))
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify generated files without rewriting them.")
    args = parser.parse_args()
    model = json.loads((ROOT / "data/layout.json").read_text(encoding="utf-8"))
    spec = json.loads((ROOT / "data/audit.json").read_text(encoding="utf-8"))
    options = json.loads((ROOT / "data/feasibility.json").read_text(encoding="utf-8"))
    trial = run_feasibility(model, spec, options)
    analysis = inspect_routes(model, spec)
    errors, checks = issue_rows(model)
    errors.extend(audit_errors(model, spec, analysis))
    _, outcomes, exposures = analysis
    fits = fit_checks(model, spec)
    metrics = {
        "revision": model["revision"],
        "consistency_errors": errors,
        "scenario_widths_mm": outcomes,
        "swing_exposures": exposures,
        "fit_cases": {case["id"]: hits for case, hits in fits},
    }
    outputs = {
        "drawings/01-layout.svg": plan_svg(model, checks, spec, analysis),
        "drawings/02-clearances.svg": plan_svg(model, checks, spec, analysis, mode="stations"),
        "drawings/03-routes.svg": plan_svg(model, checks, spec, analysis, mode="routes"),
        "drawings/04-operations.svg": plan_svg(model, checks, spec, analysis, mode="operations"),
        "drawings/05-feasibility.svg": detail_svg(model, trial),
        "tables/furniture.csv": furniture_csv(model),
        "tables/site-measurements.csv": form_csv(options),
        "docs/现场测量表.html": form_html(options),
        "reports/feasibility.md": option_report(model, options, trial),
        "reports/feasibility.json": json.dumps(trial, ensure_ascii=False, indent=2)+"\n",
        "reports/checks.md": checks_md(model, spec, analysis, fits, errors, checks),
        "reports/metrics.json": json.dumps(metrics, ensure_ascii=False, indent=2)+"\n",
    }
    mismatches = []
    for name, content in outputs.items():
        target = ROOT / name
        if args.check:
            # Git may check out LF files with CRLF line endings on Windows.
            actual = target.read_bytes().replace(b"\r\n", b"\n") if target.is_file() else None
            if actual != content.encode("utf-8"):
                mismatches.append(name)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")
    for entry in errors + mismatches:
        print(entry)
    print(f"{len(outputs)} outputs, {len(errors)} consistency errors, {len(mismatches)} stale files")
    return bool(errors or mismatches)


if __name__ == "__main__":
    raise SystemExit(main())
