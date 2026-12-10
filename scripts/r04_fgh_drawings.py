"""Draw the approved F/G/H shared-layout, kitchen, laundry and comparison sheets."""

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
  .fgh-original {fill:#f2f1eb;stroke:#5f6861;stroke-width:.8;stroke-dasharray:3 1.6}
  .fgh-shared {fill:#dcefe6;fill-opacity:.72;stroke:#24745a;stroke-width:.9}
  .fgh-office {fill:#e9eef8;fill-opacity:.72;stroke:#496b98;stroke-width:.8}
  .fgh-guest {fill:#f4e8db;fill-opacity:.65;stroke:#9a6238;stroke-width:.8;stroke-dasharray:2.5 1.4}
  .fgh-zone {fill:#eef5e9;fill-opacity:.72;stroke:#557d53;stroke-width:.65;stroke-dasharray:1.8 1.2}
  .fgh-zone-label {font-size:3.1px;font-weight:700;fill:#385a42;text-anchor:middle}
  .fgh-panel-title {font-size:4.8px;font-weight:700;fill:#305c50}
  .fgh-mini {font-size:3.2px;fill:#4f655c}
  .fgh-detail-note {font-size:3.65px;fill:#3f554c}
  .fgh-original-key {fill:none;stroke:#5f6861;stroke-width:1.1;stroke-dasharray:3 1.6}
  .fgh-detail-frame {fill:#fcfbf7;stroke:#c5d1c8;stroke-width:.55}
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

    fridge_trial = plan.scheme.get("fridge_trial", {})
    primary = fridge_trial.get("primary") or next(
        (item for item in plan.scheme.get("equipment", []) if item.get("id") == "A04"), None)
    fallback = fridge_trial.get("fallback") or plan.scheme.get("fridge_alternate")
    for item, css, text in ((primary, "fgh-shared", "A04 · 主"),
                            (fallback, "fgh-alternate", "A04 · 条件")):
        if not item or not item.get("box"):
            continue
        box = plan.box(item["box"])
        x, y, width, depth = box
        parts.append(f'<g><title>{esc(item.get("note", item.get("label", "A04")))}</title>'
                     f'{rect(box, css)}</g>')
        parts += [rect((x+width/2-8, y+depth/2-2.3, 16, 4.6), "fgh-label-mask"),
                  label((x+width/2, y+depth/2), text, "fgh-callout-label")]
    indoor = plan.scheme.get("fridge_indoor_trial")
    if indoor and detail:
        parts.extend(conditional_equipment(plan, indoor, "fgh-verify"))

    laundry_trial = plan.scheme.get("laundry_trials", {})
    washer = laundry_trial.get("primary") or placement(plan, "balcony-a")
    if washer and washer.get("box"):
        parts.extend(laundry_overlay(plan, washer))

    opening_ids = {door["id"] for door in plan.doors} | {"A04-ALT", "A04"}
    routes = plan.scheme.get("routes", [])
    if not detail:
        main_walk = next((route for route in routes
                          if route.get("candidate") == "primary"
                          and route.get("state") == "closed"), None)
        routes = [route for route in routes
                  if route.get("kind") in {"serving", "circulation"}
                  and route["id"] in {"SERVING", "FLEX", "BATH"}]
        if main_walk:
            routes.append(main_walk)
    for route in routes:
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


def item_by_id(plan, section, identifier):
    return next((item for item in plan.scheme.get(section, [])
                 if item.get("id") == identifier), None)


def plan_item(plan, section, identifier):
    item = item_by_id(plan, section, identifier)
    if not item or not item.get("box"):
        return None, None
    return item, plan.box(item["box"])


def detail_trial(plan, name):
    """Read an optional normalized local trial, accepting a wrapped trial record."""
    trial = plan.scheme.get(name)
    if isinstance(trial, dict) and "box" not in trial and isinstance(trial.get("trial"), dict):
        return trial["trial"]
    return trial if isinstance(trial, dict) else {}


def local_boxes(plan, item, keys=("boxes", "box")):
    boxes = []
    if not item:
        return boxes
    for key in keys:
        value = item.get(key)
        if isinstance(value, dict):
            value = [value]
        for record in value or []:
            box = record.get("box") if isinstance(record, dict) else record
            if box:
                boxes.append((record if isinstance(record, dict) else {}, plan.box(box)))
    return boxes


def panel_crop(plan, source_box, position, scale, *, clip_id, overlays=(),
               dimensions=False, label_text=None):
    x, y, width, height = crop_extent(plan, source_box)
    left, top = position
    bounds = (left, top, width*scale, height*scale)
    transform = (f"translate({fmt(left)} {fmt(top)}) scale({fmt(scale)}) "
                 f"translate({fmt(-x)} {fmt(-y)})")
    parts = [f'<defs><clipPath id="{clip_id}">{rect(bounds, "")}</clipPath></defs>',
             f'<g clip-path="url(#{clip_id})"><g transform="{transform}">',
             *draw_plan(plan, dimensions=dimensions), *overlays, "</g></g>",
             rect(bounds, "fgh-detail-frame")]
    if label_text:
        parts.append(label((left+2, top+6), label_text, "fgh-mini"))
    return parts


def room_edges(plan, item):
    rooms = {room["id"]: room for room in plan.rooms}
    room = rooms.get(item.get("room", "east-public"))
    if not room:
        return None
    return plan.box(room["floor"][0])


def detail_table(plan):
    """Return the normalized dining trial and its calibrated target position."""
    trial = detail_trial(plan, "dining_trial")
    table = item_by_id(plan, "furniture", "F-TABLE")
    if not table:
        return trial, None
    table = deepcopy(table)
    if trial.get("table_box"):
        table["box"] = trial["table_box"]
    elif trial.get("west_edge_mm") is not None:
        room = room_edges(plan, table)
        if room:
            west, _, _, _ = room
            _, _, width, _ = plan.box(table["box"])
            table["box"] = [table["box"][0], table["box"][1],
                            width*PAPER_UNIT/35, table["box"][3]]
            table["_target_left"] = west + trial["west_edge_mm"] / PAPER_UNIT
    return trial, table


def dining_overlay(plan):
    trial, table = detail_table(plan)
    parts = []
    if not table:
        return parts
    box = plan.box(table["box"])
    x, y, width, depth = box
    if trial.get("table_box"):
        parts.append(f'<g><title>{esc(table.get("note", "四人餐桌"))}</title>'
                     f'{rect(box, "fgh-shared")}</g>')
        parts.append(label((x+width/2, y+depth/2), "F-TABLE", "f-label"))
    else:
        parts.append(f'<g><title>{esc(table.get("note", "四人餐桌"))}</title>'
                     f'{rect(box, "fgh-verify")}</g>')
        parts.append(label((x+width/2, y+depth/2), "F-TABLE · 现位", "f-label"))
    room = room_edges(plan, table)
    if room:
        west, _, room_width, _ = room
        west_clearance = round((x-west)*PAPER_UNIT)
        east_clearance = round((west+room_width-(x+width))*PAPER_UNIT)
        target_west = trial.get("west_edge_mm")
        if target_west is not None:
            target_x = west + target_west/PAPER_UNIT
            parts.append(f'<g><title>餐桌西边距西墙目标 {target_west} mm</title>'
                         f'{rect((target_x, y, width, depth), "fgh-shared")}</g>')
            parts.append(label((target_x+width/2, y+depth/2+4), "目标", "fgh-callout-label"))
            west_clearance = round(target_west)
        parts += plan.dimension((west, y+depth+4), (x, y+depth+4),
                                f"西侧 {west_clearance}", ((west+x)/2, y+depth+10))
        parts += plan.dimension((x+width, y+depth+4), (west+room_width, y+depth+4),
                                f"东侧 {east_clearance}",
                                ((x+width+west+room_width)/2, y+depth+10))
    for chair in plan.scheme.get("furniture", []):
        if chair.get("id", "").startswith("F-CHAIR-"):
            cx, cy, cw, cd = plan.box(chair["box"])
            parts.append(f'<g><title>{esc(chair.get("note", chair["id"]))}</title>'
                         f'{rect((cx, cy, cw, cd), "fgh-chair-pull")}</g>')
    for envelope in plan.scheme.get("operation_envelopes", []):
        if str(envelope.get("furniture", "")).startswith("F-CHAIR-"):
            parts.append(f'<g><title>{esc(envelope.get("note", envelope["id"]))}</title>'
                         f'{rect(plan.box(envelope["box"]), "fgh-chair-pull")}</g>')
    for identifier in ("D09", "E01"):
        door = next((door for door in plan.doors if door["id"] == identifier), None)
        if door:
            start, end = (plan.point(point) for point in door["span"])
            midpoint = ((start[0]+end[0])/2, (start[1]+end[1])/2)
            parts.append(label((midpoint[0], midpoint[1]-2.7), identifier,
                               "fgh-opening-label"))
    return parts


def multifunction_overlay(plan, state):
    trial = detail_trial(plan, "multifunction_states")
    record = trial.get(state, {})
    boxes = local_boxes(plan, record, ("boxes", "box"))
    if not boxes:
        ids = ("B-flex-desk", "B-flex-chair") if state == "office" else ("B-flex-sofa",)
        for identifier in ids:
            item, box = plan_item(plan, "furniture", identifier)
            if item:
                boxes.append((item, box))
    parts = []
    for record, box in boxes:
        css = "fgh-office" if state == "office" else "fgh-guest"
        title = (record.get("note") or record.get("label")
                 or ("办公使用状态" if state == "office" else "留宿展开状态"))
        parts.append(f'<g><title>{esc(title)}</title>{rect(box, css)}</g>')
        x, y, width, depth = box
        name = record.get("id") or record.get("label")
        if name:
            parts.append(label((x+width/2, y+depth/2), name, "fgh-mini"))
    for envelope in plan.scheme.get("operation_envelopes", []):
        reference = str(envelope.get("furniture", ""))
        relevant = (reference == "B-flex-chair" if state == "office"
                    else reference == "B-flex-sofa")
        if relevant:
            parts.append(f'<g><title>{esc(envelope.get("note", envelope["id"]))}</title>'
                         f'{rect(plan.box(envelope["box"]), "fgh-verify")}</g>')
    door = next((door for door in plan.doors if door["id"] == "C门"), None)
    if door:
        start, end = (plan.point(point) for point in door["span"])
        mid = ((start[0]+end[0])/2, (start[1]+end[1])/2)
        parts.append(label((mid[0], mid[1]-2.5), "C门 · 800 目标",
                           "fgh-opening-label"))
    flex = next((route for route in plan.scheme.get("routes", [])
                 if route.get("id") == "FLEX"), None)
    if flex:
        points = route_points(plan, flex)
        parts.append(f'<polyline points="{points}" class="fgh-route"><title>'
                     f'{esc(flex.get("label", "餐区至多功能房"))} · '
                     f'{esc(flex.get("note", ""))}</title></polyline>')
        x, y = plan.point(flex["points"][-2])
        parts.append(label((x+2.4, y), "FLEX", "fgh-opening-label"))
    return parts


def west_storage_overlay(plan):
    trial = detail_trial(plan, "west_storage")
    parts = []
    low = trial.get("closed_low_cabinet", {})
    if low.get("box"):
        box = plan.box(low["box"])
        x, y, width, depth = box
        parts.append(f'<g><title>南墙封闭矮柜 · {esc(low.get("note", "900 × 400 mm 试排"))}</title>'
                     f'{rect(box, "fgh-shared")}</g>')
        parts.append(label((x+width/2, y+depth/2), "封闭矮柜",
                           "fgh-callout-label"))
    utility = trial.get("west_utility", {})
    if utility.get("box"):
        box = plan.box(utility["box"])
        x, y, width, depth = box
        parts.append(f'<g><title>西家政单列干式储藏 · {esc(utility.get("note", "1530 × 600 mm 试排"))}</title>'
                     f'{rect(box, "fgh-shared")}</g>')
        parts.append(label((x+width/2, y+depth/2), "西家政",
                           "fgh-callout-label"))
    for zone in utility.get("zones", []):
        if zone.get("box"):
            x, y, width, depth = plan.box(zone["box"])
            parts.append(f'<g><title>{esc(zone.get("label", "柜位"))}</title>'
                         f'{rect((x, y, width, depth), "fgh-zone")}</g>')
            parts.append(label((x+width/2, y+depth/2),
                               zone.get("label", ""), "fgh-zone-label"))
    if not low and not utility:
        for identifier in ("F-WEST-STORAGE", "C-SIDEBOARD"):
            item, box = plan_item(plan, "furniture", identifier)
            if item:
                parts.append(f'<g><title>{esc(item.get("note", item["label"]))}</title>'
                             f'{rect(box, "fgh-verify")}</g>')
    for identifier in ("D03", "D04", "D12"):
        door = next((door for door in plan.doors if door["id"] == identifier), None)
        if door:
            start, end = (plan.point(point) for point in door["span"])
            mid = ((start[0]+end[0])/2, (start[1]+end[1])/2)
            parts.append(label((mid[0], mid[1]-2.8), identifier,
                               "fgh-opening-label"))
    return parts


def balcony_laundry_overlay(plan):
    trial = detail_trial(plan, "laundry_trials")
    primary = trial.get("primary") or placement(plan, "balcony-a")
    parts = []
    if primary:
        for key, css in (("maintenance_box", "fgh-laundry-service"),
                         ("door_box", "fgh-laundry-door"), ("box", "fgh-laundry")):
            if primary.get(key):
                parts.append(f'<g><title>阳台 A 洗衣机 · {key}</title>'
                             f'{rect(plan.box(primary[key]), css)}</g>')
        if primary.get("box"):
            x, y, width, depth = plan.box(primary["box"])
            parts.append(label((x+width/2, y+depth/2), "B01", "f-label"))
            parts.append(label((x+width/2, y-2.8), "优先", "fgh-ok"))
    fallback = trial.get("fallback") or placement(plan, "bath-a")
    if fallback and fallback.get("box"):
        parts.append(f'<g><title>西卫 B01 条件备选</title>'
                     f'{rect(plan.box(fallback["box"]), "fgh-alternate")}</g>')
    door = next((door for door in plan.doors if door["id"] == "D04"), None)
    if door:
        start, end = (plan.point(point) for point in door["span"])
        mid = ((start[0]+end[0])/2, (start[1]+end[1])/2)
        parts.append(label((mid[0], mid[1]-2.7), "D04",
                           "fgh-opening-label"))
    return parts


def detail_sheet(plan, trial):
    """Draw the shared local layout and both uses of the multi-function room."""
    title = f'R04 / {trial["id"]}　共用布置局部放样'
    parts = sheet(
        title,
        "F／G／H 共用东餐区、多功能房、西客厅与西家政，并优先深化阳台 A 洗衣。",
        "局部放样　/　A3 原尺寸打印　/　各格独立比例尺　/　单位 mm　/　图面试排",
    )
    panels = (
        ("东侧餐区", (322, 153, 437, 264), (-8, 20), 1.34, dining_overlay(plan)),
        ("多功能房 · 办公", (322, 78, 437, 154), (266, 20), 1.43,
         multifunction_overlay(plan, "office")),
        ("多功能房 · 留宿", (322, 78, 437, 154), (266, 122), 1.43,
         multifunction_overlay(plan, "guest")),
        ("西客厅与家政", (78, 196, 329, 307), (-8, 137), .79,
         west_storage_overlay(plan)),
        ("阳台 A · 洗衣机", (43, 194, 86, 300), (252, 226), 1.36,
         balcony_laundry_overlay(plan)),
    )
    for index, (panel_title, crop, position, scale, overlays) in enumerate(panels):
        parts.append(label((position[0], position[1]-4), panel_title,
                           "fgh-panel-title"))
        parts += panel_crop(
            plan, crop, position, scale,
            clip_id=f"fgh-{trial['id']}-detail-{index}", overlays=overlays,
        )
    parts += [
        rect((4, 225, 548, 85), "fgh-panel"),
        label((14, 237), "放样与复尺顺序", "aside-title"),
        label((14, 249), "四椅各外拉 450。冰箱关门和全开分别从 D09 门内以 900 × 900 模板连续试走至 E01。",
              "fgh-detail-note"),
        label((14, 260), "再走 E02 至餐桌北端、餐区至多功能房及东卫。D09、E01、D05、D08 的现场净宽单列记录。",
              "fgh-detail-note"),
        label((14, 271), "多功能房推拉门按 800 成品净宽目标。办公状态核书椅外拉，留宿状态核沙发床展开后的通行。",
              "fgh-detail-note"),
        label((14, 282), "西客厅保留沙发、茶几和电视柜。南墙续接 900 × 400 封闭矮柜，西家政按 1530 × 600 单列干式储藏。",
              "fgh-detail-note"),
        label((14, 293), "阳台 A 优先南段 650 × 650 洗衣机，机门朝北。核 D04 搬入、门槛、窗扇、给排水、防水和检修。",
              "fgh-detail-note"),
        label((14, 304), "条件不满足时转核西卫 D12。东卫 D08 图面净口约 625，保留进场受阻标记。",
              "fgh-detail-note"),
        line((-8, 318), (553, 318), "rule"),
        label((-8, 330), "图面尺寸用于下一轮试排，采购和施工按完成面复尺及产品安装图。900 为通行目标，余量须现场判定。",
              "foot"),
        label((-8, 340), "两处冰箱候选均影响通行时，保留原布置对照，并在方案对比册记录具体阻点及差值。",
              "foot"),
        "</svg>", "",
    ]
    return "\n".join(parts)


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
    route_labels = {
        "SERVING": "灶台到餐桌",
        "FLEX": "通往多功能房",
        "BATH": "通往东卫",
        "D09-E01-PRIMARY-CLOSED": "D09→E01 主位冰箱关门",
        "G-WASH": "阳台洗切站位",
    }
    routes = [
        route for route in plan.scheme.get("routes", [])
        if route.get("kind") != "fridge-walk"
        or (route.get("candidate") == "primary" and route.get("state") == "closed")
    ]
    for row, route in enumerate(routes):
        width = "待现场复走"
        if route.get("model_clear_mm") is not None:
            width = mm(route["model_clear_mm"])
        elif route.get("opening_estimate_mm") is not None:
            width = f'门口约 {mm(route["opening_estimate_mm"])}'
        route_name = route_labels.get(route["id"], route.get("label", route["id"]))
        parts.append(label((477, 124 + row*9), f'{route_name}  {width}', "fgh-compact"))
    parts += [label((477, 210), "图例", "aside-title"),
              line((477, 226), (490, 226), "glass"), label((495, 226), "D06 保留原洞口", "aside"),
              rect((477, 234, 13, 4), "trial-door"), label((495, 236), "设备开门／拉出", "aside"),
              rect((477, 244, 13, 4), "fgh-chair-pull"), label((495, 246), "四椅外拉 450", "aside"),
              line((477, 257), (490, 257), "fgh-serve"), label((495, 257), "端菜路线", "aside"),
              line((477, 267), (490, 267), "fgh-route"), label((495, 267), "通行路线", "aside"),
              rect((477, 278, 13, 4), "fgh-alternate"), label((495, 280), "A04 条件候选", "aside"),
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
    parts += [label((4, 287), "黄色虚线为 A04-IN 东厨旧试排对照。H 图另标 D06／X7 燃气条件阻点。", "aside"),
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


def original_sheet(base, data_by_id):
    """Compare each scheme's prior F/G/H layout with the shared trial."""
    title = "R04 / F／G／H　原布置与共用布局对照"
    parts = sheet(
        title,
        "灰色虚线为各案原餐桌与东南 A04，绿色为共用试排，紫色虚线为新的 A04 候选。",
        "原布置对照　/　A3 原尺寸打印 1∶50　/　单位 mm　/　图面估算",
    )
    parts += draw_plan(base, dimensions=False)
    shared_ids = {"F-TABLE", "F-WEST-STORAGE", "F-CHAIR-1", "F-CHAIR-2",
                  "F-CHAIR-3", "F-CHAIR-4"}
    for scheme_id in SCHEME_IDS:
        trial = data_by_id[scheme_id]
        plan = Plan(base.source, scheme_from_data(trial))
        original = trial.get("original", {})
        original_scheme = deepcopy(trial)
        original_scheme.update(original)
        original_plan = Plan(base.source, scheme_from_data(original_scheme))
        for item in original.get("furniture", []):
            if item.get("id") not in {"F-TABLE", "F-CHAIR-1", "F-CHAIR-2",
                                      "F-CHAIR-3", "F-CHAIR-4"}:
                continue
            x, y, width, depth = original_plan.box(item["box"])
            parts.append(f'<g><title>{scheme_id} 原布置 · {esc(item.get("label", item["id"]))}</title>'
                         f'{rect((x, y, width, depth), "fgh-original")}</g>')
        for item in original.get("equipment", []):
            if item.get("id") != "A04":
                continue
            x, y, width, depth = original_plan.box(item["box"])
            parts.append(f'<g><title>{scheme_id} 原布置 · 东南 A04</title>'
                         f'{rect((x, y, width, depth), "fgh-original")}</g>')
            parts.append(label((x+width/2, y+depth/2), "A04 原", "fgh-mini"))
        for item in trial.get("furniture", []):
            if item.get("id") not in shared_ids:
                continue
            x, y, width, depth = plan.box(item["box"])
            parts.append(f'<g><title>{scheme_id} 共用试排 · {esc(item.get("label", item["id"]))}</title>'
                         f'{rect((x, y, width, depth), "fgh-shared")}</g>')
        fridge = trial.get("fridge_trial", {})
        for key in ("primary", "fallback"):
            candidate = fridge.get(key)
            if candidate and candidate.get("box"):
                x, y, width, depth = plan.box(candidate["box"])
                parts.append(f'<g><title>{scheme_id} · A04 {key}</title>'
                             f'{rect((x, y, width, depth), "fgh-alternate")}</g>')
    parts += [
        line((465, 4), (465, 310), "rule"),
        label((477, 13), "对照说明", "aside-title"),
        label((477, 26), "原 F／G／H 布置", "fgh-compact-title"),
        rect((477, 32, 13, 5), "fgh-original"),
        label((495, 35), "原餐桌／椅与东南 A04", "aside"),
        label((477, 47), "共用试排", "fgh-compact-title"),
        rect((477, 53, 13, 5), "fgh-shared"),
        label((495, 56), "东餐区与西家政", "aside"),
        rect((477, 65, 13, 5), "fgh-alternate"),
        label((495, 68), "A04 新候选", "aside"),
        label((477, 84), "主要变化", "aside-title"),
        label((477, 96), "四人桌移至东侧家庭活动区", "fgh-compact"),
        label((477, 105), "原西厨改为单列家政储藏", "fgh-compact"),
        label((477, 114), "阅读长凳移出试排区", "fgh-compact"),
        label((477, 123), "东厨 B 与阳台 C 保留各案布置", "fgh-compact"),
        label((477, 143), "冰箱取用", "aside-title"),
        label((477, 155), "原东南位与新东北角候选对照", "fgh-compact"),
        label((477, 164), "新主位与条件位分别试走 E01", "fgh-compact"),
        label((477, 184), "尺寸判读", "aside-title"),
        label((477, 196), "原图与现场实测分别登记", "fgh-compact"),
        label((477, 205), "图面余量不替代完成面复尺", "fgh-compact"),
        label((477, 226), "底图", "aside-title"),
        line((477, 238), (490, 238), "fgh-original-key"),
        label((495, 238), "共用校准底图", "aside"),
        label((477, 256), "F／G／H 共用布置", "aside-title"),
        label((477, 268), "全户与局部放样图逐案核对", "fgh-compact"),
        label((477, 277), "旧草稿仍可导入复尺记录", "fgh-compact"),
        *scale_bar(477, 301),
        line((-8, 318), (553, 318), "rule"),
        label((-8, 330), "原布置仅作对照。家具、设备及操作外廓按完成面和产品图复尺后再定版。", "foot"),
        label((-8, 340), "四椅外拉后从 D09 门内以 900 × 900 模板连续试走至 E01，冰箱关门与全开分别记录。", "foot"),
        "</svg>", "",
    ]
    return "\n".join(parts)


def outputs(base, data_by_id):
    """Return the F/G/H A3 sheets keyed by repository-relative path."""
    generated = {}
    for scheme_id in SCHEME_IDS:
        trial = data_by_id[scheme_id]
        plan = Plan(base.source, scheme_from_data(trial))
        stem = f"drawings/r04-{scheme_id.lower()}"
        generated[f"{stem}-full.svg"] = full_sheet(plan, trial)
        generated[f"{stem}-kitchen.svg"] = kitchen_sheet(plan, trial)
        generated[f"{stem}-laundry.svg"] = laundry_sheet(plan, trial)
        generated[f"{stem}-details.svg"] = detail_sheet(plan, trial)
    generated["drawings/r04-f-original.svg"] = original_sheet(base, data_by_id)
    return generated
