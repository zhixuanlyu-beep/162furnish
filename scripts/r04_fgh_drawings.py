"""Draw the selected Scheme H floor plan and detail sheets."""

from copy import deepcopy

from r04 import PAPER_UNIT, Plan, esc, fmt, label, line, rect
from r04_d import TRIAL_STYLES
from r04_measured import crop_extent, draw_plan, heading, sheet_start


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
  .fgh-study-desk {fill:#e6edf6;fill-opacity:.88;stroke:#486b94;stroke-width:.8}
  .fgh-study-chair {fill:#f3e5d2;fill-opacity:.82;stroke:#9b6435;stroke-width:.7;stroke-dasharray:2 1.2}
  .fgh-study-tucked {fill:#e4f2e7;fill-opacity:.78;stroke:#287a58;stroke-width:.8}
  .fgh-study-aisle {fill:#eef5e9;fill-opacity:.5;stroke:#557d53;stroke-width:.65;stroke-dasharray:2 1.2}
  .fgh-west-walk {fill:none;stroke:#236f68;stroke-width:1.2;stroke-linejoin:round;stroke-linecap:round}
  .fgh-west-walk-d01 {stroke:#236f68}
  .fgh-west-walk-d02 {stroke:#8a5d29}
  .fgh-west-walk-d03 {stroke:#6c548a}
  .fgh-west-walk-d04 {stroke:#31748a}
  .fgh-west-walk-d12 {stroke:#9d573b}
  .fgh-west-condition {fill:#fff4d6;fill-opacity:.58;stroke:#a16a25;stroke-width:.8;stroke-dasharray:2.2 1.3}
  .fgh-west-template {fill:#e8f6ff;fill-opacity:.74;stroke:#23648a;stroke-width:.9}
  .fgh-west-turn {fill:none;stroke:#9d573b;stroke-width:.85;stroke-dasharray:2 1.4}
  .fgh-west-delivery {fill:none;stroke:#65544c;stroke-width:1.2;stroke-dasharray:3 2}
  .fgh-west-axis {fill:none;stroke:#53665c;stroke-width:.65;stroke-dasharray:2 1.7}
  .fgh-west-route-label {font-size:3.25px;font-weight:700;fill:#244f49;text-anchor:middle;paint-order:stroke;stroke:#fcfbf7;stroke-width:1.1;stroke-linejoin:round}
  .fgh-west-key {font-size:3.45px;fill:#3f554c}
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


def h_gas_labels(plan):
    """Name the balcony gas equipment and the two field conditions."""
    if plan.scheme.get("id") != "H":
        return []
    parts = []
    gas = next((item for item in plan.scheme.get("equipment", [])
                if item.get("id") == "A03"), None)
    if gas and gas.get("box"):
        x, y, width, depth = plan.box(gas["box"])
        parts.append(label((x-10, y+depth+4), "灶前站位", "fgh-opening-label"))
    for identifier, text in (("D06", "D06 门槛／窗扇"), ("X7", "窗扇条件")):
        item = next((record for record in plan.doors if record.get("id") == identifier), None)
        item = item or next((record for record in plan.windows if record.get("id") == identifier), None)
        if not item:
            continue
        geometry = item.get("box") or item.get("threshold")
        if geometry:
            x, y, width, depth = plan.box(geometry)
        else:
            start, end = (plan.point(point) for point in item["span"])
            x, y = min(start[0], end[0]), min(start[1], end[1])
            width, depth = abs(end[0]-start[0]), abs(end[1]-start[1])
        parts.append(label((x+width/2, y-3.2 if identifier == "X7" else y+depth+4.3),
                           text, "fgh-opening-label"))
    return parts


def trial_overlay(plan, *, detail=False):
    parts = gas_blockers(plan)
    parts += h_gas_labels(plan)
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

    laundry_trial = plan.scheme.get("laundry_trials", {})
    washer = laundry_trial.get("primary")
    if washer and washer.get("box"):
        parts.extend(laundry_overlay(plan, washer))

    if plan.scheme.get("id") == "H" and not detail:
        turn_route = next((route for route in plan.scheme.get("routes", []) if route["id"] == "B01-IN"), None)
        if turn_route and turn_route.get("points"):
            route_status = turn_route.get("field_status", "待现场实测")
            parts.append(f'<polyline points="{route_points(plan, turn_route)}" '
                         f'class="fgh-route"><title>{esc(turn_route.get("note", "洗衣机搬入中心线"))}'
                         f' · {esc(route_status)}'
                         f'</title></polyline>')
            for turn in turn_route.get("turns", []):
                x, y = plan.point(turn["at"])
                parts += [f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="3.2" class="fgh-callout"/>',
                          label((x+5, y-3), turn.get("label", "转向待实测"), "fgh-opening-label")]
            for index, point in enumerate(turn_route["points"]):
                if index in (0, len(turn_route["points"])-1):
                    x, y = plan.point(point)
                    parts.append(label((x, y+3.2), "D11" if index == 0 else "B01",
                                       "fgh-opening-label"))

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
    elif plan.scheme.get("id") == "H":
        routes = [route for route in routes if route["id"] == "SERVING"]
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
             rect(bounds, "fgh-detail-frame"),
             f'<g clip-path="url(#{clip_id})"><g transform="{transform}">',
             *draw_plan(plan, dimensions=dimensions), *overlays, "</g></g>"]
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
    for identifier in ("H-DINING-SIDEBOARD", "C-SIDEBOARD"):
        item, sideboard = plan_item(plan, "furniture", identifier)
        if not item:
            continue
        x, y, width, depth = sideboard
        parts.append(f'<g><title>{esc(item.get("note", item["label"]))}</title>'
                     f'{rect(sideboard, "fgh-shared")}</g>')
        parts.append(label((x+width/2, y+depth/2), identifier, "fgh-mini"))
        band = next((envelope for envelope in plan.scheme.get("operation_envelopes", [])
                     if envelope.get("furniture") == identifier), None)
        if band and band.get("box"):
            parts.append(f'<g><title>{esc(band.get("note", "柜前 450 mm 取物带"))}</title>'
                         f'{rect(plan.box(band["box"]), "fgh-verify")}</g>')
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
    if not low:
        for identifier in ("C-SIDEBOARD", "H-DINING-SIDEBOARD"):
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


def west_living_route_css(route):
    """Give each of the five room branches a stable, distinguishable color."""
    return f'fgh-west-walk fgh-west-walk-{route["door_id"].lower()}'


def west_living_overlay(plan, living, condition, *, show_routes=False):
    """Draw orientation and the selected west-living use condition."""
    parts = []
    _, (x, y, width, depth) = plan_item(plan, "furniture", "L01")
    _, (_, tv_y, _, _) = plan_item(plan, "furniture", "L04")
    axis = x + width / 2
    parts += [line((axis, y + depth), (axis, tv_y), "fgh-west-axis"),
              label((axis + 12, y + depth - 4), "↓ 朝南", "fgh-west-route-label")]
    for item in condition["envelopes"] + condition["furniture_overrides"]:
        box = plan.box(item["box"])
        bx, by, bw, bd = box
        name = "取物带" if condition["id"] == "storage-access" else item["label"]
        parts += [f'<g><title>{esc(item["note"])}</title>{rect(box, "fgh-west-condition")}</g>',
                  label((bx + bw/2, by + bd/2), name, "fgh-west-route-label")]
    if not show_routes:
        return parts
    walks = [walk for walk in living["walks"] if walk["condition"] == condition["id"] and walk["points"]]
    first = next((walk for walk in walks if walk["template_at"]), None)
    if first:
        sx, sy = plan.point(first["template_at"])
        size = first["target_mm"] / PAPER_UNIT
        parts.append(f'<g><title>{first["target_mm"]} × {first["target_mm"]} mm 起步放样</title>'
                     f'{rect((sx-size/2, sy-size/2, size, size), "fgh-west-template")}</g>')
    turn = next((walk for walk in walks if walk["door_id"] == "D12" and walk["fits"]), None)
    if turn:
        tx, ty = plan.point(turn["points"][-1])
        size = turn["target_mm"] / PAPER_UNIT
        parts.append(f'<g><title>D12 {turn["target_mm"]} × {turn["target_mm"]} mm 门前转身</title>'
                     f'{rect((tx-size/2, ty-size/2, size, size), "fgh-west-turn")}</g>')
    delivery = living["delivery"]
    parts.append(f'<polyline points="{route_points(plan, delivery)}" class="fgh-west-delivery">'
                 f'<title>{esc(delivery["label"])} · {esc(delivery["note"])}</title></polyline>')
    for route in walks:
        parts.append(f'<polyline points="{route_points(plan, route)}" '
                     f'class="{west_living_route_css(route)}"><title>{esc(route["label"])}</title></polyline>')
        end_x, end_y = plan.point(route["points"][-1])
        parts.append(label((end_x, end_y + 5), route["door_id"], "fgh-west-route-label"))
    if first:
        parts.append(label((sx, sy - 2), "起步", "fgh-west-route-label"))
    return parts


def west_living_sheet(plan, trial):
    """Draw the west living room set-out with five branches and three conditions."""
    title = f'R04 / {trial["id"]}　西客厅家具、电器与动线'
    parts = sheet(
        title,
        "三人沙发朝南，电视柜沿南墙与沙发中轴对齐。由 D10 门扇扫掠区以西起步，分五条厅内分支，分别核日常摆位、封闭柜取物和电视柜检修。",
        "西客厅动线放样　/　A3 原尺寸打印　/　独立比例尺　/　单位 mm　/　图面试排",
    )
    living = trial["west_living"]
    normal = living["conditions"][0]
    local_plan = Plan(plan.source, plan.scheme | {"routes": [], "operation_envelopes": []})
    crop = (46, 189, 447, 312)
    _, _, crop_width, crop_height = crop_extent(plan, crop)
    scale = min(540 / crop_width, 145 / crop_height)
    left = (545 - crop_width * scale) / 2
    parts += [label((0, -3), "日常摆位 · 五条厅内分支", "fgh-panel-title"),
              *panel_crop(local_plan, crop, (left, 4), scale, clip_id="fgh-h-west-living-main",
                          overlays=west_living_overlay(plan, living, normal, show_routes=True)),
              *scale_bar(0, 155, scale),
              label((100, 158), "虚线为 D11 → D10 → 西客厅 搬入中心线。厅内模板从 D10 门扇扫掠区以西起步。", "aside")]
    parts.append(rect((0, 170, 545, 13), "fgh-head"))
    columns = (5, 104, 172, 239, 306, 377)
    headers = ("厅内分支", "方形模板", "日常摆位估算", "封闭柜取物估算", "电视柜检修估算", "现场实测 · 日常／取物／检修")
    for x, text in zip(columns, headers):
        parts.append(label((x, 177), text, "fgh-compact-title"))
    walks = {(walk["door_id"], walk["condition"]): walk for walk in living["walks"]}
    for index, branch in enumerate(living["branches"], start=1):
        y = 177 + 11 * index
        door = branch["door_id"]
        target = branch["target_mm"]
        normal_walk = walks[door, normal["id"]]
        parts += [line((columns[0], y), (columns[0]+9, y), west_living_route_css(normal_walk)),
                  label((columns[0]+13, y), f'{door} {branch["label"]}', "fgh-compact"),
                  label((columns[1], y), f"{target} × {target}", "fgh-compact"),
                  line((0, y+5), (545, y+5), "fgh-row")]
        for x, condition in zip(columns[2:5], living["conditions"]):
            walk = walks[door, condition["id"]]
            status = "fgh-ok" if walk["fits"] else "fgh-bad"
            parts.append(label((x, y), mm(walk["model_clear_mm"]), f"fgh-compact {status}"))
        parts.append(label((columns[5], y), "________　/　________　/　________ mm", "fgh-compact"))

    inset_crop = (81, 219, 263, 305)
    _, _, inset_width, inset_height = crop_extent(plan, inset_crop)
    inset_scale = min(172 / inset_width, 78 / inset_height)
    captions = (
        f'L01 背距北 {living["sofa_north_mm"]}，西端距墙 {living["sofa_west_mm"]}；茶几距沙发 {living["table_gap_mm"]}。',
        f'南墙两柜前各留 {living["storage_access_mm"]} 取物带，核实际可用容量。',
        f'茶几向沙发移 {living["table_service_shift_mm"]}，柜前约 {living["service_available_mm"]}；实测抽屉和检修需求。',
    )
    for index, (condition, caption) in enumerate(zip(living["conditions"], captions)):
        x = 182 * index
        moved = {item["furniture"]: item["box"] for item in condition["furniture_overrides"]}
        case_plan = local_plan
        if moved:
            furniture = [item | {"box": moved.get(item["id"], item["box"])} for item in plan.furniture]
            case_plan = Plan(plan.source, local_plan.scheme | {"furniture": furniture})
        parts += [label((x, 249), condition["label"], "fgh-panel-title"),
                  *panel_crop(case_plan, inset_crop, (x, 253), inset_scale,
                              clip_id=f'fgh-west-{condition["id"]}',
                              overlays=west_living_overlay(case_plan, living, condition)),
                  label((x, 337), caption, "fgh-mini")]
    d10 = next(item["clear_mm"] for item in plan.doors if item["id"] == "D10")
    d12 = next(item["clear_mm"] for item in plan.doors if item["id"] == "D12")
    parts += [line((-8, 343), (553, 343), "rule"),
              label((0, 350), f'D10 图面净口约 {d10} mm，D12 约 {d12} mm，两处分别实测。D12 门前转身用 800 × 800 mm 模板校核。', "foot"),
              label((0, 358), living["delivery_note"], "foot"),
              label((0, 366), f'L04 与 L01 同轴，电视柜背距南墙 {living["tv_rear_mm"]} mm。电视、机顶盒和音响集中在 L04。', "foot"),
              "</svg>", ""]
    return "\n".join(parts)


def study_trial(plan):
    """Return the normalized study comparison and its two desk scenarios."""
    trial = detail_trial(plan, "study_trial")
    return trial if isinstance(trial, dict) else {}


def study_state_boxes(plan, trial, state):
    """Read desk and chair boxes for one study comparison state."""
    record = trial.get(state, {}) if isinstance(trial.get(state), dict) else {}
    desks = local_boxes(plan, record, ("desks",))
    chairs = local_boxes(plan, record, ("chair_boxes",))
    tucked = local_boxes(plan, record, ("tucked_chair_boxes",))
    return desks, chairs, tucked


def study_overlay(plan, state="single", *, tuck_near_chair=False):
    """Draw the study desks, seated envelopes and tucked-chair comparison."""
    trial = study_trial(plan)
    desks, chairs, tucked = study_state_boxes(plan, trial, state)
    parts = []
    for record, box in desks:
        x, y, width, depth = box
        parts.append(f'<g><title>{esc(record.get("label", record.get("id", "书桌")))}</title>'
                     f'{rect(box, "fgh-study-desk")}</g>')
        parts.append(label((x+width/2, y+depth/2), record.get("id", "DESK"), "fgh-mini"))
    chair_boxes = tucked if tuck_near_chair else chairs
    for index, (record, box) in enumerate(chair_boxes):
        css = "fgh-study-tucked" if tuck_near_chair and index == 1 else "fgh-study-chair"
        parts.append(f'<g><title>{esc(record.get("label", "坐椅使用占位"))}</title>'
                     f'{rect(box, css)}</g>')
    bookcase = item_by_id(plan, "furniture", "C-bookcase")
    if bookcase and bookcase.get("box"):
        x, y, width, depth = plan.box(bookcase["box"])
        parts.append(f'<g><title>{esc(bookcase.get("note", "书房书柜"))}</title>'
                     f'{rect((x, y, width, depth), "fgh-shared")}</g>')
    band = detail_trial(plan, "bookcase").get("bookcase_use_band", {})
    if state == "single" and band.get("box"):
        parts.append(f'<g><title>{esc(band.get("note", "书柜前 450 mm 取书带"))}</title>'
                     f'{rect(plan.box(band["box"]), "fgh-verify")}</g>')
    door = next((item for item in plan.doors if item.get("id") == "D03"), None)
    if door:
        start, end = (plan.point(point) for point in door["span"])
        mid = ((start[0]+end[0])/2, (start[1]+end[1])/2)
        parts.append(label((mid[0], mid[1]+4.2), "D03 · 净口另量", "fgh-opening-label"))
    window = next((item for item in plan.windows if item.get("id") == "X4"), None)
    if window:
        x, y, width, depth = plan.box(window["box"])
        parts.append(label((x+width/2, y-2.4), "X4", "fgh-opening-label"))
    return parts


def study_aisle_overlay(plan, state):
    """Show the measured aisle beside the east-wall dual workstations."""
    trial = study_trial(plan)
    _, chairs, tucked = study_state_boxes(plan, trial, "dual")
    boxes = tucked if state == "tucked" else chairs
    if len(boxes) < 2:
        return []
    room = next((item for item in plan.rooms if item.get("id") == "kitchen-a"), None)
    if not room:
        return []
    room_x = plan.box(room["floor"][0])[0]
    aisle_right, seat_y, _, seat_depth = boxes[1][1]
    aisle = (room_x, seat_y, aisle_right - room_x, seat_depth)
    parts = [f'<g><title>东墙双工位侧边净宽 · {state}</title>'
             f'{rect(aisle, "fgh-study-aisle")}</g>']
    if state == "seated":
        clear = trial.get("occupied_clear_mm")
    else:
        clear = trial.get("tucked_clear_mm")
    if clear is not None:
        label_y = seat_y + seat_depth / 2
        parts += plan.dimension((room_x, label_y), (aisle_right, label_y),
                                fmt(clear), ((room_x+aisle_right)/2, label_y+4))
    route = trial.get("dual_yielding_walk" if state == "tucked" else "dual_walk", {})
    if route.get("points"):
        parts.append(f'<polyline points="{route_points(plan, route)}" class="fgh-route">'
                     f'<title>{esc(route.get("goal_note", "650 mm 连续试走"))}</title></polyline>')
    return parts


def h_balcony_a_overlay(plan):
    """Show balcony A's cleared trial space and keep D04 as the field gate."""
    parts = []
    room = next((item for item in plan.rooms if item.get("id") == "balcony-a"), None)
    if room:
        for floor in room["floor"]:
            x, y, width, depth = plan.box(floor)
            parts.append(f'<g><title>阳台 A 腾出原洗衣试排位，保留窗前通行与机动空间</title>'
                         f'{rect((x+1.5, y+1.5, max(width-3, 0), max(depth-3, 0)), "fgh-pass")}</g>')
            parts.append(label((x+width/2, y+depth-5), "窗前通行", "fgh-zone-label"))
    door = next((door for door in plan.doors if door.get("id") == "D04"), None)
    if door:
        start, end = (plan.point(point) for point in door["span"])
        mid = ((start[0]+end[0])/2, (start[1]+end[1])/2)
        parts.append(label((mid[0]-2.5, mid[1]-2.7), "D04", "fgh-opening-label"))
    return parts


def h_study_sheet(plan, trial):
    """Draw the west-room study, including seated and yielding dual desks."""
    study = study_trial(plan)
    title = f'R04 / {trial["id"]}　原西厨改书房'
    parts = sheet(
        title,
        "主图按北墙 1200 × 600 mm 单人桌布置，书柜沿西墙保留。东墙双工位仅作局部比选，分两人就坐与靠门工位收椅让行。",
        "书房局部放样　/　A3 原尺寸打印　/　独立比例尺　/　单位 mm　/　图面试排",
    )
    primary_items = {item["id"] for item in plan.scheme["furniture"] if item.get("room") == "kitchen-a"}
    dual_plan = Plan(plan.source, plan.scheme | {
        "furniture": [item for item in plan.scheme["furniture"] if item["id"] not in primary_items],
        "operation_envelopes": [item for item in plan.scheme["operation_envelopes"]
                                if item.get("furniture") not in primary_items],
    })
    crop = (274, 74, 325, 208)
    _, _, crop_width, crop_height = crop_extent(plan, crop)
    scale = 197 / crop_height
    top = 18
    panels = (
        (plan, "single", "主图 · 北墙单人桌"),
        (dual_plan, "seated", "双工位 · 两人就坐"),
        (dual_plan, "tucked", "双工位 · 靠门工位收椅"),
    )
    for index, (panel, state, panel_title) in enumerate(panels):
        left = 10 + index * 184 + (164 - crop_width * scale) / 2
        overlay = study_overlay(panel, "single" if state == "single" else "dual",
                                tuck_near_chair=state == "tucked")
        if state in {"seated", "tucked"}:
            overlay += study_aisle_overlay(panel, state)
        parts += [label((left, top-6), panel_title, "fgh-panel-title"),
                  *panel_crop(panel, crop, (left, top), scale,
                              clip_id=f"fgh-h-study-{state}", overlays=overlay)]
    parts += scale_bar(10, 225, scale)
    occupied = study["occupied_clear_mm"]
    tucked = study["tucked_clear_mm"]
    target = study["entrance_target_mm"]
    parts += [rect((10, 237, 539, 74), "fgh-panel"),
              label((18, 247), "定位与现场复尺", "aside-title"),
              label((18, 259), "单人桌 1200 × 600，后缘距北墙 100。书柜 1565 × 410，沿西墙自北 1650 起，柜前留 450。", "fgh-compact"),
              label((18, 270), "双工位各 1100 × 550，沿东墙自北 650 与 1900 起排。双工位图腾出西墙书柜位。", "fgh-compact"),
              label((18, 281), f"靠门工位侧边约 {fmt(occupied)} mm。起身收椅至外伸 300 mm 以内后约 {fmt(tucked)} mm，北工位仍就坐。", "fgh-compact"),
              label((18, 292), f"从 D03 门内走至内侧工位前，室内模板目标 {fmt(target)} mm。D03 原门洞净口单列实测。", "fgh-compact"),
              label((18, 303), "核 X4 窗扇、屏幕反光、电源、网口与走线。原厨给排水与燃气点位由相应专业人员核验。", "fgh-compact")]
    parts += [line((-8, 318), (553, 318), "rule"),
              label((-8, 330), "原家政物品移出书房，西客厅封闭柜实际容量和缺口分开登记。", "foot"),
              label((-8, 340), "单人北墙桌为全户图落位。双工位与收椅状态为局部比选，须现场用 650 mm 连续模板复核。", "foot"),
              "</svg>", ""]
    return "\n".join(parts)


def detail_sheet(plan, trial):
    """Draw dining, multifunction-room states, west living and balcony A."""
    title = f'R04 / {trial["id"]}　局部放样'
    parts = sheet(
        title,
        "餐厅、多功能房、西客厅与阳台 A。西客厅保留原家具并续接封闭矮柜；书房单独出图。",
        "局部放样　/　A3 原尺寸打印　/　各格独立比例尺　/　单位 mm　/　图面试排",
    )
    panels = (
        ("餐厅", (322, 153, 437, 264), (-8, 20), 1.34,
         dining_overlay(plan)),
        ("多功能房 · 办公", (322, 78, 437, 154), (266, 20), 1.43,
         multifunction_overlay(plan, "office")),
        ("多功能房 · 留宿", (322, 78, 437, 154), (266, 122), 1.43,
         multifunction_overlay(plan, "guest")),
        ("西客厅与封闭收纳", (78, 196, 329, 307), (-8, 137), .79,
         west_storage_overlay(plan)),
        ("阳台 A · 窗前通行", (43, 194, 86, 300), (252, 226), 1.36,
         h_balcony_a_overlay(plan)),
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
        label((14, 282), "西客厅保留沙发、茶几和电视柜。南墙续接 900 × 400 封闭矮柜，书房家政物品移出后另计收纳。",
              "fgh-detail-note"),
        label((14, 293), "阳台 A 保留窗前通行和机动空间。东卫洗衣见搬入及开门检修放样图。",
              "fgh-detail-note"),
        label((14, 304), "原西厨改书房；单人北墙桌为全户落位，双工位及收椅让行见独立书房图。",
              "fgh-detail-note"),
        line((-8, 318), (553, 318), "rule"),
        label((-8, 330), "图面尺寸用于下一轮试排，采购和施工按完成面复尺及产品安装图。900 为通行目标，余量须现场判定。",
              "foot"),
        label((-8, 340), "如冰箱开门影响通行，在复尺记录中登记阻点及差值。",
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
    title = f'R04 / {trial["label"]}　A3 全户试排'
    parts = sheet(title, trial.get("description", ""),
                  "162 户型　/　A3 原尺寸打印 1∶50　/　单位 mm　/　图面试排")
    parts += draw_variant(plan)
    west = trial["west_living"]
    parts += west_living_overlay(plan, west, west["conditions"][0], show_routes=True)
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
        "L01-IN": "沙发搬入 D11 → D10",
        "D09-E01-PRIMARY-CLOSED": "D09→E01 冰箱关门",
    }
    routes = [
        route for route in plan.scheme.get("routes", [])
        if route.get("kind") != "fridge-walk"
        or (route.get("candidate") == "primary" and route.get("state") == "closed")
    ]
    for row, route in enumerate([*routes, west["delivery"]]):
        width = "待现场复走"
        if route.get("model_clear_mm") is not None:
            width = mm(route["model_clear_mm"])
        elif route.get("opening_estimate_mm") is not None:
            width = f'门口约 {mm(route["opening_estimate_mm"])}'
        route_name = route_labels.get(route["id"], route.get("label", route["id"]))
        parts.append(label((477, 124 + row*9), f'{route_name}  {width}', "fgh-compact"))
    parts += [label((477, 186), "西厅五条厅内分支另见", "fgh-compact"),
              label((477, 194), "西客厅动线放样图", "fgh-compact"),
              label((477, 210), "图例", "aside-title"),
              line((477, 226), (490, 226), "glass"), label((495, 226), "D06 保留原洞口", "aside"),
              rect((477, 234, 13, 4), "trial-door"), label((495, 236), "设备开门／拉出", "aside"),
              rect((477, 244, 13, 4), "fgh-chair-pull"), label((495, 246), "四椅外拉 450", "aside"),
              line((477, 257), (490, 257), "fgh-serve"), label((495, 257), "端菜路线", "aside"),
              line((477, 267), (490, 267), "fgh-route"), label((495, 267), "通行路线", "aside"),
              rect((477, 278, 13, 4), "fgh-blocker"), label((495, 280), "燃气条件待核", "aside")]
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
    parts += [label((4, 287), "D06 门槛与 X7 窗扇开启条件待现场复核。", "aside"),
              label((4, 300), "D06 图示宽约 735 mm。阳台进深约 1.02 m，橱柜与站位均按成品外廓复核。", "aside"),
              line((-8, 318), (553, 318), "rule"),
              label((-8, 330), "端菜经阳台 C → D06 → 室内热菜落台 → E02 → E01 → 餐桌北端。", "foot"),
              label((-8, 340), "烟机、灶位、隔断、补风和排烟路径须经燃气单位及物业确认后再深化。", "foot"),
              "</svg>", ""]
    return "\n".join(parts)


def laundry_crop(room):
    if room == "bath-a":
        return (329, 298, 423, 355)
    if room == "bath-b":
        return (432, 194, 492, 262)
    return (39, 190, 86, 297)


def h_laundry_crop():
    """Include the D11-to-D08 route and the east corridor turn."""
    return (390, 168, 492, 309)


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


def h_laundry_sheet(plan, trial):
    """Draw H's east-bath washer move, door and service trial at a readable scale."""
    title = f'R04 / {trial["id"]}　东卫洗衣机搬入与开门检修放样'
    trial_data = trial.get("laundry_trials", {})
    washer = trial_data["primary"]
    washer_size = washer.get("size_mm") if washer else None
    size_text = " × ".join(fmt(value) for value in washer_size) + " mm" if washer_size else "待选型"
    parts = sheet(
        title,
        f"B01 机身宽 × 深 {size_text}，东南侧布置，机门朝西。D08 图面净口约 625 mm，比机身宽度多 25 mm。",
        "东卫洗衣放样　/　A3 原尺寸打印　/　独立比例尺　/　单位 mm　/　图面试排",
    )
    left, top = 8, 24
    crop_x, crop_y, crop_w, crop_h = crop_extent(plan, h_laundry_crop())
    scale = min(2.05, 404 / crop_w, 210 / crop_h)
    bounds = (left, top, crop_w*scale, crop_h*scale)
    transform = (f"translate({fmt(left)} {fmt(top)}) scale({fmt(scale)}) "
                 f"translate({fmt(-crop_x)} {fmt(-crop_y)})")
    overlays = laundry_overlay(plan, washer) if washer else []
    route = next((item for item in plan.scheme.get("routes", []) if item["id"] == "B01-IN"), None)
    if route and route.get("points"):
        overlays.append(f'<polyline points="{route_points(plan, route)}" class="fgh-route">'
                        f'<title>{esc(route.get("note", "洗衣机搬入中心线"))}</title></polyline>')
        for turn in route.get("turns", []):
            x, y = plan.point(turn["at"])
            overlays += [f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="3.2" class="fgh-callout"/>',
                         label((x+4.5, y-3), turn.get("label", "转向待实测"),
                               "fgh-opening-label")]
        overlays.append(label((left+3, top+bounds[3]-4),
                              f"现场试走 · {route.get('field_status', '待现场实测')}",
                              "fgh-opening-label"))
    parts += [label((left, top-6), "D11 至 D08 · 搬入路线与转角", "fgh-panel-title"),
              f'<defs><clipPath id="fgh-h-laundry-route">{rect(bounds, "")}</clipPath></defs>',
              rect(bounds, "fgh-detail-frame"),
              f'<g clip-path="url(#fgh-h-laundry-route)"><g transform="{transform}">',
              *draw_plan(plan, dimensions=False), *overlays, "</g></g>"]
    parts += scale_bar(left, top+bounds[3]+7, scale)
    parts += laundry_panel(plan, (211, 22), "bath-b", "东卫 · 开门与检修放样")
    panel_x = 407
    parts += [rect((panel_x, 22, 142, 224), "fgh-panel"),
              label((panel_x+5, 33), "进场与安装", "aside-title")]
    entries = [
        "B01 洗衣机",
        f"宽 × 深 {size_text}",
        "东南侧，机门朝西",
        "D08 净口 625",
        "比机身宽余 25",
        "D11→D09→E01→D08",
        "包装／裸机分别试走",
        "E01 与 D08 内转向",
        "机门／把手／接管",
        "洁具／排水／防水",
        "电源／检修外廓",
        "条件未过暂停下单",
    ]
    parts += text_lines((panel_x+5, 48), entries, 22, 8.4, "fgh-compact")
    parts += [label((4, 264), "橙色为机门开启带，绿色为检修带，蓝色为机身边界；均须按拟选产品安装图复核。",
                    "fgh-detail-note"),
              label((4, 275), "中心线仅表示搬入路径和现场转向点。包装、门槛、转角与裸机最大外廓分别实测，图面不代替旋转放样。",
                    "fgh-detail-note"),
              label((4, 286), f"D08 图面净口 625 mm 比机身宽多 25 mm，余量很窄。机身宽 × 深 {size_text} 的过门转向和入卫后回旋须重点复走。",
                    "fgh-detail-note"),
              label((4, 297), "机门、洁具、门扇、排水、防水、电源及检修须同时可用。任一条件不满足时记录阻点和差值，暂停机型下单及柜体定尺。",
                    "fgh-detail-note"),
              line((-8, 318), (553, 318), "rule"),
              label((-8, 330), "现场沿 D11 → D09 → E01 → D08 量最窄净口、门槛和转角，包装与裸机最大外廓分别试走。",
                    "foot"),
              label((-8, 340), "图面尺寸为试排估算。现场实测与产品安装图分别登记，确认后再定版。", "foot"),
              "</svg>", ""]
    return "\n".join(parts)


def outputs(base, trial):
    """Return the six A3 drawings for Scheme H."""
    plan = Plan(base.source, scheme_from_data(trial))
    return {
        "drawings/r04-h-full.svg": full_sheet(plan, trial),
        "drawings/r04-h-kitchen.svg": kitchen_sheet(plan, trial),
        "drawings/r04-h-laundry.svg": h_laundry_sheet(plan, trial),
        "drawings/r04-h-details.svg": detail_sheet(plan, trial),
        "drawings/r04-h-study.svg": h_study_sheet(plan, trial),
        "drawings/r04-h-west-living.svg": west_living_sheet(plan, trial),
    }
