"""Shared F/G/H layout transforms and continuous clearance checks.

Coordinates remain in the calibrated R04 drawing units.  Distances in the
public result are millimetres.  The original variant dictionary is copied
before any transform so it can still be used as the comparison baseline.
"""

from copy import deepcopy
from math import hypot

from r04 import PAPER_UNIT
from r04_fgh_walk import main_corridor, source_point
from geometry import segment_hits


EAST_WALL_X = 435.5
WEST_WALL_X = 324
CHAIR_PULL_MM = 450
FLEX_SLIDING_TARGET_MM = 800
D09_CLEAR_MM = 700
E01_CLEAR_MM = 950
FRIDGE_OPEN_MM = 500


def _copy(value):
    return deepcopy(value)


def _find(items, identifier):
    return next(item for item in items if item.get("id") == identifier)


def _distance(plan, first, second):
    x1, y1 = plan.point(first)
    x2, y2 = plan.point(second)
    return hypot(x2 - x1, y2 - y1) * PAPER_UNIT


def _box_mm(plan, box):
    return [value * PAPER_UNIT for value in plan.box(box)]


def _source_box(plan, x, y, width, depth):
    left, top = source_point(plan, (x, y))
    right, bottom = source_point(plan, (x + width, y + depth))
    return [left, top, right - left, bottom - top]


def _table_transform(plan, variant):
    furniture = _copy(variant["furniture"])
    envelopes = _copy(variant["operation_envelopes"])
    table = _find(furniture, "F-TABLE")
    original_y, original_depth = table["box"][1], table["box"][3]
    west = plan.x(WEST_WALL_X) * PAPER_UNIT
    shift = west + 1350 - plan.x(table["box"][0]) * PAPER_UNIT
    chairs = [item for item in furniture if item["id"].startswith("F-CHAIR-")]
    pulls = [item for item in envelopes if item.get("furniture", "").startswith("F-CHAIR-")]
    for item in [table, *chairs, *pulls]:
        x, y, width, depth = _box_mm(plan, item["box"])
        item["box"] = _source_box(plan, x + shift, y, width, depth)
    table["box"][1], table["box"][3] = original_y, original_depth
    table["note"] = "四人桌长边南北向。北端端菜，东侧留作主要通道。"
    pulled = [_box_mm(plan, item["box"]) for item in pulls]
    east = plan.x(EAST_WALL_X) * PAPER_UNIT
    return furniture, envelopes, {
        "table_box": table["box"],
        "size_mm": table["size_mm"],
        "long_side": "north-south",
        "west_edge_mm": round(plan.x(table["box"][0]) * PAPER_UNIT - west),
        "west_clearance_mm": round(min(box[0] for box in pulled) - west),
        "east_clearance_mm": round(east - max(x + width for x, _, width, _ in pulled)),
        "chair_pull_mm": CHAIR_PULL_MM,
        "chairs": chairs,
        "chair_pulls": pulls,
        "serving_edge": "north",
    }


def _fridge_transform(plan, variant):
    equipment = _copy(variant["equipment"])
    fridge = _find(equipment, "A04")
    original = fridge | {
        "id": "A04-ORIGINAL",
        "label": "原东南侧冰箱",
        "front": "north",
        "opening_box": _find(variant["equipment_openings"], "O-A04")["box"],
    }
    width, depth = fridge["size_mm"]
    east, north = (value * PAPER_UNIT for value in plan.point((435, 154)))
    left = east - width
    primary = fridge | {
        "label": "冰箱 · 家庭活动区东北角",
        "box": _source_box(plan, left, north, width, depth),
        "front": "west",
        "opening_box": _source_box(plan, left - FRIDGE_OPEN_MM, north, FRIDGE_OPEN_MM, depth),
        "status": "首选试排，待实测",
        "note": "取用面朝西。全开外伸按 500 mm 图面试排，按产品图核门扇、抽屉和散热。",
    }
    left = plan.x(388) * PAPER_UNIT
    fallback = primary | {
        "id": "A04-EAST",
        "label": "冰箱 · 多功能房门东侧",
        "box": _source_box(plan, left, north, width, depth),
        "front": "east",
        "opening_box": _source_box(plan, left + width, north, FRIDGE_OPEN_MM, depth),
        "status": "备选试排，待实测",
        "note": "同一北墙靠多功能房门东侧，取用面朝东。复核门、抽屉与散热。",
    }
    equipment[equipment.index(fridge)] = primary
    return equipment, {
        "primary": primary,
        "fallback": fallback,
        "original": original,
        "selection": "primary",
        "selection_note": "优先取用面朝西。开启或散热影响 E01 时，试北墙靠多功能房门的备选位。",
    }


def _reading_transform(plan, variant):
    furniture = _copy(variant["furniture"])
    envelopes = _copy(variant["operation_envelopes"])
    seat = _find(furniture, "F-reading-seat")
    left, top = (value * PAPER_UNIT for value in plan.point((326, 84)))
    width, depth = seat["size_mm"]
    seat["box"] = _source_box(plan, left, top, width, depth)
    seat["room"] = "flex-b"
    seat["note"] = "可移动阅读座放在多功能房西北角，与书桌错开。"
    band = _find(envelopes, "O-F-reading-seat")
    band["box"] = _source_box(plan, left + width, top, 450, depth)
    band["note"] = "阅读座东侧 450 mm 使用带，复核去 D05 的路线。"
    bookcase = _find(furniture, "C-bookcase")
    use_band = _find(envelopes, "O-C-bookcase")
    return furniture, envelopes, {
        "bookcase": bookcase,
        "bookcase_use_band": use_band,
        "bookcase_clearance_mm": round(plan.box(use_band["box"])[2] * PAPER_UNIT),
        "reading_seat": seat,
        "reading_band": band,
        "reading_location": "multifunction-northwest",
        "reading_box": seat["box"],
    }


def _west_storage_transform(plan, variant):
    furniture = _copy(variant["furniture"])
    sideboard = _find(furniture, "C-SIDEBOARD")
    left, top, width, _ = _box_mm(plan, sideboard["box"])
    cabinet = {
        "id": "F-SOUTH-LOW",
        "label": "南墙续接封闭矮柜",
        "kind": "storage",
        "room": "living",
        "box": _source_box(plan, left + width, top, 900, 400),
        "size_mm": [900, 400],
        "status": "图面试排",
        "record_id": "F-SOUTH-LOW",
        "note": "续接原 1200 mm 推拉餐边柜东侧，保留通往两卧、西家政和阳台 A 的路线。",
    }
    furniture.append(cabinet)
    utility = _find(furniture, "F-WEST-STORAGE")
    left, top, width, depth = _box_mm(plan, utility["box"])
    bay_length = depth / 3
    zones = [
        {"label": name, "box": _source_box(plan, left, top + index * bay_length, width, bay_length)}
        for index, name in enumerate(("清洁工具", "日用品", "备用物品"))
    ]
    return furniture, {
        "closed_low_cabinet": cabinet,
        "west_utility": utility | {"zones": zones},
        "clearance_note": "沿南墙留出通往两卧、西家政及阳台 A 的路线。",
    }


def _multifunction_states(plan, variant, furniture, envelopes):
    sofa = _find(furniture, "B-flex-sofa")
    sofa_open = _find(envelopes, "O-FLEX-SOFA")
    chair_parked = _find(furniture, "B-flex-chair")
    chair = _find(envelopes, "O-FLEX-CHAIR")
    c_door = _find(variant["doors"], "C门")
    chair_right = chair["box"][0] + chair["box"][2]
    parked_right = chair_parked["box"][0] + chair_parked["box"][2]
    return {
        "office": {
            "label": "办公状态",
            "boxes": [item["box"] for item in furniture
                      if item.get("room") == "flex-b" and item.get("id") != "F-reading-seat"],
            "envelopes": [chair],
            "side_gap_mm": round((plan.x(sofa["box"][0]) - plan.x(chair_right)) * PAPER_UNIT),
        },
        "guest": {
            "label": "留宿状态",
            "boxes": [item["box"] for item in furniture
                      if item.get("room") == "flex-b" and item.get("id") != "F-reading-seat"]
                     + [sofa_open["box"]],
            "envelopes": [sofa_open],
            "side_gap_mm": round((plan.x(sofa_open["box"][0]) - plan.x(parked_right)) * PAPER_UNIT),
        },
        "sliding_clear_mm": FLEX_SLIDING_TARGET_MM,
        "sliding_opening": {"id": "C门", "span": c_door["span"],
                            "target_mm": FLEX_SLIDING_TARGET_MM},
        "balcony_b_clear": "窗前保留使用空间",
    }


def _laundry_trials(plan, variant):
    placements = _copy((variant.get("laundry") or {}).get("placements"))
    primary = next((item for item in placements if item.get("room") == "balcony-a"), None)
    fallback = next((item for item in placements if item.get("room") == "bath-a"), None)
    return {
        "primary": primary,
        "fallback": fallback,
        "priority": "balcony-a",
        "priority_status": "优先图面试排；D04 搬入、门槛、窗扇、给排水、防水和检修待现场确认",
        "fallback_status": "阳台 A 条件不满足时转核西卫 D12",
        "east_gate": {
            "clear_mm": 625,
            "status": "图面净口 625 mm 小于 650 mm 机身，保留进场受阻标记",
            "opening_id": "D08",
        },
        "selection_note": "阳台 A 南段、机门朝北优先；条件不满足时转核西卫 D12。",
    }


def _opening_refs(plan, variant):
    refs = _copy(variant.get("opening_refs"))
    by_id = {item["id"]: item for item in refs}
    doors = {item["id"]: item for item in variant["doors"]}
    for identifier, clear_mm in (("E01", E01_CLEAR_MM), ("D09", D09_CLEAR_MM), ("C门", None)):
        if identifier in by_id:
            by_id[identifier]["clear_mm"] = clear_mm
            if identifier == "C门":
                by_id[identifier]["target_mm"] = FLEX_SLIDING_TARGET_MM
            continue
        door = doors[identifier]
        refs.append({
            "id": identifier,
            "label": "多功能房推拉门" if identifier == "C门" else
                     "家庭活动区至东过道净口" if identifier == "E01" else
                     "家庭活动区南侧门洞",
            "span": _copy(door["span"]),
            "span_mm": door["span_mm"],
            "clear_mm": clear_mm,
            "target_mm": FLEX_SLIDING_TARGET_MM if identifier == "C门" else None,
            "status": "图面试排目标，现场按成品净宽复尺",
            "note": "保留原门洞和墙垛。",
        })
    return refs


def _route_specs(variant):
    specs = [_copy(route) for route in variant["routes"] if route["id"] != "FRIDGE-ALT"]
    by_id = {route["id"]: route for route in specs}
    serving = by_id.get("SERVING")
    if serving:
        serving.update({
            "points": [[450, 92.585], [450, 185.5],
                       [373.0, 185.5], [373.0, 207]],
            "label": "东厨至餐桌北端端菜",
            "note": "沿东侧主通道端菜，经 E02、E01 后从北端落菜。",
        })
    flex = by_id.get("FLEX")
    if flex:
        flex.update({
            "points": [[425, 245], [425, 185.5], [372.5, 185.5], [372.5, 82]],
            "target_mm": FLEX_SLIDING_TARGET_MM,
            "note": "从四椅东侧通道经推拉门至床侧及 D05。分别复核书椅外拉和沙发床展开状态。",
        })
    bath = by_id.get("BATH")
    if bath:
        bath.update({
            "points": [[425, 245], [425, 185.5], [450, 185.5],
                       [450, 201], [450, 224]],
            "note": "经 E01、东过道到 D08，复核两个转角和门扇开启。",
        })
    return specs


def obstacle_items(variant):
    """Collect the source-space obstacles for the auxiliary centerlines."""
    obstacles = []
    for item in variant.get("walls", []):
        obstacles.append({"id": item["id"], "kind": "wall", "box": _copy(item["box"])})
    for section in ("equipment", "counters", "fixtures", "furniture"):
        for item in variant.get(section, []):
            if item.get("omit") or item.get("id") == "A06":
                continue
            obstacles.append({"id": item["id"], "kind": section,
                              "box": _copy(item["box"])})
    for item in variant.get("operation_envelopes", []):
        obstacles.append({"id": item["id"], "kind": "operation",
                          "box": _copy(item["box"])})
    for item in variant.get("equipment_openings", []):
        obstacles.append({"id": item["id"], "kind": "equipment_opening",
                          "box": _copy(item["box"])})
    return obstacles


def _analyze_route(plan, route, obstacles):
    target = route.get("target_mm")
    blocked = {}
    landing = route["points"][-1]
    for start, end in zip(route["points"], route["points"][1:]):
        for obstacle in obstacles:
            if route["id"] == "SERVING" and obstacle["id"] == "F-TABLE" and end == landing:
                continue
            if segment_hits(obstacle["box"], start, end):
                blocked[obstacle["id"]] = obstacle["kind"]
    follow_ups = [
        f"现场复尺 {point['id']}" if point.get("id") else "现场复尺净宽"
        for point in route.get("bottlenecks", [])
    ]
    opening_estimate = min(
        (point["clear_mm"] for point in route.get("bottlenecks", [])
         if point.get("clear_mm") is not None),
        default=None,
    )
    result = {
        "id": route["id"],
        "label": route["label"],
        "points": _copy(route["points"]),
        "length_mm": round(sum(_distance(plan, start, end)
                               for start, end in zip(route["points"], route["points"][1:]))),
        "kind": route.get("kind"),
        "target_mm": target,
        "min_clear_mm": route.get("min_clear_mm"),
        "model_clear_mm": None,
        "blockers": list(blocked),
        "blocker_kinds": blocked,
        "blocking_gaps_mm": {},
        "fits": not blocked,
        "opening_estimate_mm": opening_estimate,
        "field_follow_ups": follow_ups,
        "field_status": "待现场实测",
        "note": route.get("note", ""),
    }
    return result


def analyze_routes(plan, variant, obstacles):
    """Measure all requested routes against the normalized layout."""
    results = [_analyze_route(plan, route, obstacles) for route in _route_specs(variant)]
    for result in results:
        if result["id"] == "FLEX":
            result["field_follow_ups"].append("推拉门成品净宽目标 800 mm")
        if result["id"] == "BATH":
            result["opening_estimate_mm"] = 625
            result["field_follow_ups"].append("D08 图示净口约 625 mm")
    return results


def corridor_walks(plan, variant, original, fridge):
    """Run the exact D09-to-E01 square path for all fridge candidates."""
    candidates = (
        ("primary", "家庭活动区东北角 · 取用面朝西", fridge["primary"], variant),
        ("fallback", "北墙多功能房门东侧 · 取用面朝东", fridge["fallback"], variant),
        ("original", "原东侧餐区东南位 · 对照", fridge["original"], original),
    )
    walks = []
    for candidate, label, item, candidate_variant in candidates:
        for opened in (False, True):
            result = main_corridor(plan, candidate_variant, item, opened)
            state = "open" if opened else "closed"
            walks.append({
                "id": f"D09-E01-{candidate.upper()}-{state.upper()}",
                "label": f'D09 门内至 E01 · {label} · {"冰箱全开" if opened else "冰箱关门"}',
                "candidate": candidate,
                "state": state,
                "target_mm": result["target_mm"],
                "model_clear_mm": result["model_clear_mm"],
                "min_clear_mm": result["min_clear_mm"],
                "shortfall_mm": result["shortfall_mm"],
                "fits": result["fits"],
                "blockers": result["blockers"],
                "points": result["points"],
                "length_mm": result["length_mm"],
                "field_status": "待现场实测",
                "note": result["note"],
            })
    return walks


def _dining_dimensions(dining):
    return [
        {"id": "FGH-TABLE-WEST", "name": "餐桌西边至西墙",
         "drawing_estimate": f'{dining["west_edge_mm"]} mm',
         "status": "图面试排", "note": "桌面西边至西墙，按校准底图换算。"},
        {"id": "FGH-CHAIR-WEST", "name": "四椅外拉后西侧椅背余量",
         "drawing_estimate": f'{dining["west_clearance_mm"]} mm',
         "status": "图面试排", "note": "西侧椅背至西墙。"},
        {"id": "FGH-CHAIR-EAST", "name": "四椅外拉后东侧至东墙",
         "drawing_estimate": f'{dining["east_clearance_mm"]} mm',
         "status": "图面试排", "note": "东侧椅背至东墙。"},
    ]


def common_layout(plan, variant):
    """Return shared transforms and checks without mutating the variant."""
    furniture, envelopes, dining = _table_transform(plan, variant)
    equipment, fridge = _fridge_transform(plan, variant)
    furniture, envelopes, reading = _reading_transform(
        plan, {**variant, "furniture": furniture, "operation_envelopes": envelopes})
    furniture, storage = _west_storage_transform(
        plan, {**variant, "furniture": furniture})
    multifunction = _multifunction_states(plan, variant, furniture, envelopes)
    openings = _opening_refs(plan, variant)
    laundry = _laundry_trials(plan, variant)
    transformed = deepcopy(variant)
    transformed["furniture"] = furniture
    transformed["equipment"] = equipment
    transformed["operation_envelopes"] = envelopes
    transformed["doors"] = _copy(variant["doors"])
    transformed["opening_refs"] = _copy(openings)
    transformed["equipment_openings"] = _copy(variant.get("equipment_openings"))
    for item in transformed["equipment_openings"]:
        if item.get("id") == "O-A04":
            item["box"] = _copy(fridge["primary"]["opening_box"])
            item["note"] = "家庭活动区东北角冰箱取用面朝西，开门外伸按 500 mm 图面试排。"
            item["status"] = "待产品开门与散热复核"
    transformed["fridge_alternate"] = _copy(fridge["fallback"])
    obstacles = obstacle_items(transformed)
    walks = corridor_walks(plan, transformed, variant, fridge)
    fridge["walks"] = _copy(walks)
    routes = analyze_routes(plan, transformed, obstacles)
    for walk in walks:
        routes.append({
            "id": walk["id"],
            "label": walk["label"],
            "kind": "fridge-walk",
            "points": walk["points"],
            "template_at": walk["points"][0] if walk["fits"] else None,
            "target_mm": walk["target_mm"],
            "min_clear_mm": walk["min_clear_mm"],
            "model_clear_mm": walk["model_clear_mm"],
            "opening_estimate_mm": walk["target_mm"],
            "blockers": walk["blockers"],
            "fits": walk["fits"],
            "field_follow_ups": ["现场用 900 × 900 mm 模板复走", "分别核冰箱关门与全开状态"],
            "candidate": walk["candidate"],
            "state": walk["state"],
            "field_status": walk["field_status"],
            "note": walk["note"],
        })
    return {
        "variant_id": variant.get("id"),
        "shared_with": ["F", "G", "H"],
        "source_revision": variant.get("revision"),
        "furniture": furniture,
        "equipment": equipment,
        "operation_envelopes": envelopes,
        "dining_trial": dining,
        "fridge_trial": fridge,
        "bookcase": reading,
        "multifunction_states": multifunction,
        "west_storage": storage,
        "laundry_trials": laundry,
        "opening_refs": openings,
        "routes": routes,
        "dimensions": [*(item for item in variant["dimensions"]
                         if item["id"] not in {"EAST-CHAIRS", "WEST-CHAIRS", "CHAIR-A04"}),
                       *_dining_dimensions(dining)],
        "equipment_openings": _copy(transformed["equipment_openings"]),
        "fridge_alternate": _copy(transformed["fridge_alternate"]),
        "comparison": variant["comparison"] | {
            "layout": "东侧餐区与多功能房共用布置。西厅餐边柜东侧续接封闭矮柜，西家政沿原西墙作单列干式储藏。",
            "dining": f'1190 × 750 mm 四人桌长边南北向。桌西边距西墙 {dining["west_edge_mm"]} mm。',
            "chairs": f'四椅外拉后，西侧约 {dining["west_clearance_mm"]} mm，东侧约 {dining["east_clearance_mm"]} mm。',
            "fridge": "A04 首选东北角、取用面朝西。开门、抽屉或散热影响 E01 时，试北墙多功能房门东侧、取用面朝东。书柜原位留 450 mm，阅读座移至多功能房西北角。",
            "multifunction": "分别放样书椅外拉和沙发床向西展开。推拉门净宽目标 800 mm，核到床侧和 D05 的通行，阳台 B 保留窗前使用空间。",
            "serving": "经 E02、E01 到餐桌北端。端菜时收拢烤箱门与抽屉，E02 全开。",
            "transport": "E02 净口约 650 mm，D08 净口约 625 mm。按实际包装、门套和转角复尺。",
            "laundry": laundry["selection_note"],
            "fallback": "保留原餐桌、椅位和东南侧冰箱图面作对照。",
        },
        "original": {
            "id": variant.get("id"),
            "revision": variant.get("revision"),
            "furniture": _copy(variant.get("furniture")),
            "operation_envelopes": _copy(variant.get("operation_envelopes")),
            "equipment": _copy(variant.get("equipment")),
            "laundry": _copy(variant.get("laundry")),
            "routes": _copy(variant.get("routes")),
        },
    }


def apply_common_layout(plan, variant):
    """Return a renderer-ready copy with the normalized shared keys."""
    normalized = deepcopy(variant)
    normalized.update(common_layout(plan, variant))
    return normalized
