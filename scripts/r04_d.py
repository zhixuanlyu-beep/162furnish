"""Apply the D trials to the calibrated C plan and generate the comparison."""

import csv
import io
from copy import deepcopy
from textwrap import wrap

from geometry import rect_bounds
from r04 import PAPER_UNIT, Plan, esc, fmt, label, line, rect
from r04_measured import crop_extent, draw_plan, heading, sheet_start


DETAIL_CROP = (170, 106, 466, 308)
LAYOUT_SECTIONS = (
    "furniture", "equipment", "counters", "operation_envelopes",
    "equipment_openings", "service_points", "doors",
)

TRIAL_STYLES = """
  .trial-opening {fill:#e6f4ed;stroke:#26826d;stroke-width:.9;stroke-dasharray:2 1}
  .trial-pass,.trial-pending,.trial-blocked,.trial-serving {fill:none;stroke-width:1.2;
      stroke-linecap:round;stroke-linejoin:round}
  .trial-pass {stroke:#087e8a} .trial-pending {stroke:#3a6699;stroke-dasharray:4 2}
  .trial-blocked {stroke:#b84c38;stroke-dasharray:3 2} .trial-serving {stroke:#ac7028;stroke-dasharray:1 1.8}
  .trial-door {fill:#e0a86a;fill-opacity:.29;stroke:#a05c24;stroke-width:.7;stroke-dasharray:2 1}
  .trial-operator {fill:#d3aacf;fill-opacity:.36;stroke:#8c4a80;stroke-width:.7;stroke-dasharray:1 1}
  .trial-bottleneck {fill:#fffdf7;stroke:#a94b37;stroke-width:.8}
  .trial-bottleneck-label {font-size:3.4px;font-weight:700;text-anchor:middle;dominant-baseline:middle}
  .trial-panel {fill:#f5f3ec;stroke:#c7d1c7;stroke-width:.6}
  .trial-existing {fill:none;stroke:#5e7170;stroke-width:1.15;stroke-dasharray:5 2}
  .template {fill-opacity:.43}
"""


def update_records(base, updates):
    records = {item["id"]: item for item in base}
    for item in updates:
        records[item["id"]] = records.get(item["id"], {}) | item
    return list(records.values())


def remaining_wall(wall_box, opening_box):
    """Split the existing straight wall at the trial opening."""
    left, top, right, bottom = rect_bounds(wall_box)
    x, y, x2, y2 = rect_bounds(opening_box)
    tolerance = 0.0001
    if not (left - tolerance <= x < x2 <= right + tolerance
            and top - tolerance <= y < y2 <= bottom + tolerance):
        raise ValueError(f"Trial opening {opening_box} extends beyond wall {wall_box}")
    if wall_box[2] < wall_box[3] and abs(x - left) < tolerance and abs(x2 - right) < tolerance:
        remaining = [(left, top, right - left, y - top), (left, y2, right - left, bottom - y2)]
    elif wall_box[2] > wall_box[3] and abs(y - top) < tolerance and abs(y2 - bottom) < tolerance:
        remaining = [(left, top, x - left, bottom - top), (x2, top, right - x2, bottom - top)]
    else:
        raise ValueError(f"Trial opening {opening_box} must span the wall thickness")
    return [box for box in remaining if box[2] > tolerance and box[3] > tolerance]


def trial_plan(base, data, trial, *, fallback=False):
    scheme = deepcopy(base.scheme)
    # Focus the comparison on the common D03 and living-room trials.
    scheme["routes"] = []
    scheme["dimensions"] = []
    layout = {} if trial["id"] == "C" else data["d_layout"]
    for section in LAYOUT_SECTIONS:
        changes = layout.get(section, [])
        if fallback:
            changes = update_records(changes, layout["fallback"].get(section, []))
        changes = update_records(changes, trial.get(f"{section}_changes", []))
        scheme[section] = [item for item in update_records(scheme[section], changes) if not item.get("omit")]
    scheme["dimensions"] = layout.get("dimensions", [])

    openings = {item["wall_id"]: item for item in trial["openings"]}
    walls = []
    for wall in scheme["walls"]:
        if wall["id"] in openings:
            opening = openings[wall["id"]]["box"]
            for piece in remaining_wall(wall["box"], opening):
                walls.append(wall | {"box": piece})
        else:
            walls.append(wall)
    scheme["walls"] = walls
    return Plan(base.source, scheme)


def millimetres(value):
    return f"约 {fmt(value)} mm" if value is not None else "待现场试走"


def opening_length(plan, opening):
    _, _, width, height = plan.box(opening["box"])
    return round(max(width, height) * PAPER_UNIT)


def trial_label(route):
    value = route.get("min_clear_mm")
    if value is None:
        return "待现场试走"
    return f"约 {fmt(value)} mm" if value else "图面受阻"


def trial_overlay(plan, trial):
    parts = []
    openings = {item["wall_id"] for item in trial["openings"]}
    anchors = {"W32": (317, 180), "W37": (314, 199), "W43": (359, 256)}
    for wall, at in anchors.items():
        if wall not in openings:
            parts.append(label(plan.point(at), wall, "tag"))
    for opening in trial["openings"]:
        wall = opening["wall_id"]
        x, y, w, h = plan.box(opening["box"])
        length = opening_length(plan, opening)
        parts.append(f'<g><title>{esc(wall)} · {length} mm 图面候选</title>'
                     f'{rect((x, y, w, h), "trial-opening")}</g>')
        if w > h:
            start, end, at = (x, y+7), (x+w, y+7), (x+w/2, y+11)
        else:
            start, end, at = (x+8, y), (x+8, y+h), (x+16, y+h/2)
        if "label_at" in opening:
            at = plan.point(opening["label_at"])
        parts += plan.dimension(start, end, f"{wall} ≈{length}", at)

    for item in plan.scheme["equipment_openings"]:
        if item["equipment_id"] not in {"A02", "A04", "A05"}:
            continue
        css = "trial-operator" if item["kind"] == "operator" else "trial-door"
        parts.append(f'<g><title>{esc(item["equipment_id"])} · {esc(item["note"])}</title>'
                     f'{rect(plan.box(item["box"]), css)}</g>')

    for route in trial["route_trials"]:
        points = " ".join(f"{fmt(x)},{fmt(y)}" for x, y in map(plan.point, route["points"]))
        width = route.get("min_clear_mm")
        target = route.get("target_mm")
        if route.get("kind") == "existing":
            css = "trial-existing"
        elif not target:
            css = "trial-serving"
        elif width is None:
            css = "trial-pending"
        else:
            css = "trial-blocked" if width < target else "trial-pass"
        if route.get("template_at"):
            x, y = plan.point(route["template_at"])
            size = target / PAPER_UNIT
            parts.append(f'<g><title>{target} × {target} mm</title>'
                         f'{rect((x-size/2, y-size/2, size, size), "template")}</g>')
        parts.append(f'<polyline points="{points}" class="{css}"><title>'
                     f'{esc(route["label"])} · {esc(trial_label(route))}</title></polyline>')
        for bottleneck in route.get("bottlenecks", []):
            x, y = plan.point(bottleneck["at"])
            parts += [
                f'<g><title>{esc(bottleneck["note"])}</title>'
                f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="3.1" class="trial-bottleneck"/>',
                label((x, y), bottleneck["id"], "trial-bottleneck-label"),
                "</g>",
            ]
    return parts


def draw_trial(plan, trial):
    return draw_plan(plan, dimensions=False) + trial_overlay(plan, trial)


def sheet(title, description):
    return (sheet_start(title, description) + [f"<style>{TRIAL_STYLES}</style>"]
            + heading(title, "162 户型　/　A3 原尺寸打印 1∶50　/　单位 mm　/　共用 R04 校准底图"))


def scale_bar(left, top):
    segment = 1000 / PAPER_UNIT
    parts = [rect((left, top, segment, 2.5), "retain"),
             rect((left+segment, top, segment, 2.5), "trial-panel")]
    for index, name in enumerate(("0", "1", "2 m")):
        parts.append(label((left+index*segment, top+6), name, "measure"))
    return parts


def wrapped_lines(position, entries, width, step):
    x, y = position
    parts = []
    for entry in entries:
        for row in wrap(entry, width, break_on_hyphens=False):
            parts.append(label((x, y), row, "aside"))
            y += step
    return parts


def opening_summary(plan, trial):
    return [f'{item["wall_id"]} {millimetres(opening_length(plan, item))}'
            for item in trial["openings"]] or ["两厅交界墙保留"]


def route_summary(trial):
    return [f'{route["label"]}：{trial_label(route)}' for route in trial["route_trials"]]


def full_sheet(plan, trial):
    title = f'R04 / {trial["label"]}　家具定位与通行对照'
    has_template_route = any(route.get("target_mm") for route in trial["route_trials"])
    parts = sheet(title, trial["description"])
    parts += draw_trial(plan, trial)
    parts += [
        line((465, 4), (465, 310), "rule"),
        label((477, 13), "图面试排", "aside-title"),
    ]
    parts += wrapped_lines((477, 25), [*opening_summary(plan, trial), trial["description"]], 18, 7)
    parts += [
        label((477, 101), "路线最窄净宽" if has_template_route else "既有动线", "aside-title"),
    ]
    parts += wrapped_lines((477, 112), route_summary(trial), 18, 7)
    parts += [
        label((477, 191), "图例与试走状态", "aside-title"),
        rect((477, 200, 13, 4), "trial-opening"), label((495, 202), "候选开口", "aside"),
        rect((477, 212, 13, 4), "trial-door"), label((495, 214), "设备全开占位", "aside"),
        rect((477, 224, 13, 4), "trial-operator"), label((495, 226), "取盘站位", "aside"),
        rect((477, 236, 13, 4), "use-band"), label((495, 238), "450 使用带", "aside"),
        line((477, 249), (490, 249), "trial-serving"), label((495, 249), "D03 端菜", "aside"),
    ]
    if has_template_route:
        parts += [
            line((477, 260), (490, 260), "trial-pending"), label((495, 260), "模板待复核", "aside"),
            line((477, 267), (490, 267), "trial-pass"), label((495, 267), "图面可通过", "aside"),
            line((477, 273), (490, 273), "trial-blocked"), label((495, 273), "图面受阻", "aside"),
        ]
    else:
        parts += [line((477, 261), (490, 261), "trial-existing"), label((495, 261), "门厅既有路线", "aside")]
    parts += [
        label((477, 285), "四椅各外拉 450", "aside"),
        *scale_bar(477, 299),
        '<path class="north" d="M 445 287 L 441 297 L 445 294 L 449 297 Z"/>',
        label((445, 303), "北", "tag"),
        line((-8, 318), (553, 318), "rule"),
        label((-8, 330), trial.get("footer", "D03 原洞退扇净口图面约 700 mm，单独复尺。两厅新增路线用 900 × 900 mm 方形模板走至 U1 与 E01。"), "foot"),
        label((-8, 340), "图面估算与现场实测分别登记。施工界限按结构和管线核验结果确定。", "foot"),
        "</svg>",
        "",
    ]
    return "\n".join(parts)


def detail_sheet(plan, trial, fallback_routes):
    title = f'R04 / {trial["label"]}　两厅开墙试排局部图'
    parts = sheet(title, trial["description"])
    x, y, width, height = crop_extent(plan, DETAIL_CROP)
    left, top = 4, 20
    bounds = (left, top, width, height)
    parts += [
        f'<defs><clipPath id="detail">{rect(bounds, "")}</clipPath></defs>',
        f'<g clip-path="url(#detail)"><g transform="translate({fmt(left-x)} {fmt(top-y)})">',
        *draw_trial(plan, trial),
        "</g></g>",
        rect(bounds, "inset-frame"),
        *scale_bar(4, top+height+12),
        rect((345, 20, 204, 224), "trial-panel"),
        label((355, 32), "开口与路线", "aside-title"),
    ]
    notes = [*opening_summary(plan, trial), *route_summary(trial)]
    for route in trial["route_trials"]:
        for item in route.get("bottlenecks", []):
            notes.append(f'{item["id"]}  {item["note"]}')
    parts += wrapped_lines((355, 44), notes, 41, 8)
    follow_up = trial["decision"].get("w43_drawn_route_mm")
    if follow_up:
        decision = f"图示 W43 走线所需开口约 {follow_up} mm，按现场试走确定最短开口。"
    else:
        decision = "；".join(route_summary({"route_trials": fallback_routes})) + "。优先复测此单段摆法。"
    parts += wrapped_lines((355, 199), [decision], 40, 8)
    parts += [
        label((4, 270), "同时试排状态", "aside-title"),
        label((4, 283), "四椅各外拉 450。书柜和阅读座位预留 450 使用带，橙色为设备开门／抽拉，紫色为取盘站位。", "aside"),
        label((4, 294), "连续通过图示开口、U1 绕行及 E01。记录模板最窄净宽、实际阻点和转角，并单测 D03 绕转。", "aside"),
        label((4, 305), "复核 W32、W43 与门厅边界，核对梁柱、管线、U2、W49 和两侧地面及吊顶收口。", "aside"),
        line((-8, 318), (553, 318), "rule"),
        label((-8, 330), "候选开口长度沿原墙量取。图面试走样本与现场实测填入 D 复尺记录。", "foot"),
        label((-8, 340), "单段复测通过时选单段。仅双段消除实质冲突时，按现场放样记录所需最短 W43 开口。", "foot"),
        "</svg>",
        "",
    ]
    return "\n".join(parts)


def csv_sheet(headers, rows):
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(rows)
    return "\ufeff" + output.getvalue()


def dimensions_rows(preferred, fallback, trials, field_ids):
    for variant, plan in (("W37 首选柜", preferred), ("南侧备选柜", fallback)):
        for section, category in (("equipment", "设备"), ("furniture", "家具"), ("counters", "台面")):
            for item in plan.scheme[section]:
                if "size_mm" not in item:
                    continue
                width, depth = item["size_mm"]
                x, y, w, h = plan.box(item["box"])
                calibrated = " × ".join(str(round(n * PAPER_UNIT)) for n in (x, y, w, h))
                identifier = item["id"]
                field_id = field_ids.get(identifier, item.get("record_id", ""))
                if identifier in {"A02", "D-OVEN-CABINET"} and plan is fallback:
                    field_id = field_ids["fallback_oven"]
                rows = [
                    variant, identifier, category, item["label"], f"{width:g} × {depth:g}",
                    calibrated, "", field_id, item["note"],
                ]
                yield rows
        for door in plan.doors:
            if door["id"] not in {"D03", "D09", "E01"}:
                continue
            dimensions = [f'原洞约 {door["span_mm"]}']
            if door.get("clear_mm"):
                dimensions.append(f'现状净口约 {door["clear_mm"]}')
            if door.get("retracted_mm"):
                dimensions.append(f'退扇净口约 {door["retracted_mm"]}')
            if door["id"] == "E01":
                dimensions.append("收口后净口约 950")
            yield [variant, door["id"], "原洞口", door["label"], "；".join(dimensions),
                   "", "", field_ids[door["id"]], door["note"]]

    for trial in trials:
        for opening in trial["openings"]:
            wall = opening["wall_id"]
            yield [trial["label"], wall, "墙段", "候选开口",
                   f"{opening_length(preferred, opening)} 沿墙", "", "",
                   field_ids[wall], opening["note"]]


def route_rows(name, routes):
    for route in routes:
        yield [name, route["id"], route["label"], route.get("min_clear_mm"), "", route.get("note", "")]
        for item in route.get("bottlenecks", []):
            yield [name, item["id"], "转角或阻点净宽（mm）", item.get("clear_mm"), "", item["note"]]


def operation_rows(name, plan, equipment_ids):
    for item in plan.scheme["equipment_openings"]:
        if item["equipment_id"] in equipment_ids:
            _, _, width, depth = plan.box(item["box"])
            size = f"{round(width*PAPER_UNIT)} × {round(depth*PAPER_UNIT)} mm"
            yield [name, item["id"], f'{item["equipment_id"]} 开门／站位占位', size, "", item["note"]]


def check_rows(name, checks):
    for check in checks:
        yield [name, check["id"], check["label"], check.get("drawing_estimate", ""), "", check["note"]]


def comparison_rows(plans, trials):
    for plan, trial in zip(plans, trials):
        name = trial["label"]
        openings = {item["wall_id"]: item for item in trial["openings"]}
        for wall in ("W32", "W43"):
            item = openings.get(wall)
            width = opening_length(plan, item) if item else 0
            note = item["note"] if item else "该段保留"
            yield [name, wall, "候选拆墙长度（mm）", width, "", note]
        yield from route_rows(name, trial["route_trials"])
        yield from check_rows(name, trial["checks"])
        if trial.get("decision"):
            decision = trial["decision"]
            yield [name, "D-RT08", "试排判定", decision["status"], "", "；".join(decision["reasons"])]
        yield from operation_rows(name, plan, {"A02", "A04", "A05"})


def comparison_outputs(base, data):
    trials = data["variants"]
    plans = [trial_plan(base, data, trial) for trial in trials]
    preferred = plans[1]
    fallback = trial_plan(base, data, trials[1], fallback=True)
    fallback_data = data["d_layout"]["fallback"]
    outputs = {}
    for plan, trial in zip(plans, trials):
        stem = "r04-" + trial["id"].lower()
        outputs[f"drawings/{stem}-comparison.svg"] = full_sheet(plan, trial)
        if trial["openings"]:
            outputs[f"drawings/{stem}-detail.svg"] = detail_sheet(plan, trial, fallback_data["route_trials"])
    outputs["tables/r04-d-dimensions.csv"] = csv_sheet(
        ("试排", "编号", "类别", "项目", "图面目标或开口（mm）",
         "校准占位 X × Y × 东西宽 × 南北深（mm）", "实测尺寸（mm）", "复尺编号", "现场核验"),
        dimensions_rows(preferred, fallback, trials, data["field_ids"]),
    )
    rows = list(comparison_rows(plans, trials))
    rows.extend(route_rows("南侧备选柜", fallback_data["route_trials"]))
    rows.extend(check_rows("南侧备选柜", fallback_data["checks"]))
    rows.extend(operation_rows("南侧备选柜", fallback, {"A02", "A04"}))
    outputs["tables/r04-d-comparison.csv"] = csv_sheet(
        ("试排", "编号", "对照项", "图面估算", "现场实测", "位置、转角或复尺说明"),
        rows,
    )
    return outputs, preferred, fallback
