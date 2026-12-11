"""Scheme H layout transforms and continuous clearance checks.

Coordinates remain in the calibrated R04 drawing units.  Distances in the
public result are millimetres. The source dictionary is copied before any transform.
"""

from copy import deepcopy
from math import hypot

from r04 import PAPER_UNIT
from r04_fgh_walk import main_corridor, source_point, square_walk, swept_blockers, widest_walk
from geometry import covered_by_floor, rect_bounds, segment_hits


EAST_WALL_X = 435.5
WEST_WALL_X = 324
CHAIR_PULL_MM = 450
FLEX_SLIDING_TARGET_MM = 800
D09_CLEAR_MM = 700
E01_CLEAR_MM = 950
FRIDGE_OPEN_MM = 500
STUDY_ENTRANCE_TARGET_MM = 650
STUDY_CHAIR_OCCUPIED_MM = 650
STUDY_TUCKED_PROTRUSION_MM = 300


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
    old_width = _box_mm(plan, table["box"])[2]
    north = plan.y(original_y) * PAPER_UNIT
    table["box"] = _source_box(plan, west + 1350, north, 700, 1190)
    east_shift = old_width - 700
    east_chairs = [item for item in chairs if item["id"] in {"F-CHAIR-3", "F-CHAIR-4"}]
    east_pulls = [item for item in pulls if item.get("furniture") in {"F-CHAIR-3", "F-CHAIR-4"}]
    for item in [*east_chairs, *east_pulls]:
        x, y, width, depth = _box_mm(plan, item["box"])
        item["box"] = _source_box(plan, x - east_shift, y, width, depth)
    table["size_mm"] = [700, 1190]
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


def _west_room_box(plan, variant, room_id, north_mm, width_mm, depth_mm):
    """Place a west-wall item using the room's calibrated north face."""
    room = _find(variant["rooms"], room_id)
    west = min(rect[0] for rect in room["floor"])
    north = min(rect[1] for rect in room["floor"])
    room_west, room_north = (value * PAPER_UNIT for value in plan.point((west, north)))
    return _source_box(plan, room_west, room_north + north_mm, width_mm, depth_mm)


def _study_trial(plan, variant):
    """Build the primary single desk and the drawing-only dual comparison."""
    furniture = _copy(variant["furniture"])
    bookcase = _find(furniture, "C-bookcase")
    bookcase.update({
        "box": _west_room_box(plan, variant, "kitchen-a", 1650, 410, 1565),
        "size_mm": [410, 1565],
        "room": "kitchen-a",
        "note": "沿书房西墙布置，自北向 1650 mm 起；柜前 450 mm 取书带。",
        "use_east_mm": 450,
    })
    room = _find(variant["rooms"], "kitchen-a")
    room_west, room_north, room_width, room_depth = (
        value * PAPER_UNIT for value in plan.box(room["floor"][0]))
    room_east = room_west + room_width

    def room_item(identifier, label, north_mm, width_mm, depth_mm, box=None):
        return {
            "id": identifier,
            "label": label,
            "box": box or _source_box(plan, room_west, room_north + north_mm,
                                      width_mm, depth_mm),
        }

    desk_left = room_west + (room_width - 1200) / 2
    single_desk = room_item("H-STUDY-DESK", "北墙单人书桌", 100, 1200, 600,
                            _source_box(plan, desk_left, room_north + 100, 1200, 600))
    single_chair = room_item("H-STUDY-CHAIR", "单人桌椅", 700, 450, 450,
                             _source_box(plan, desk_left + 375,
                                         room_north + 700, 450, 450))
    furniture.extend([
        single_desk | {"room": "kitchen-a", "kind": "living", "size_mm": [1200, 600],
                       "note": "桌面居中，后缘距北墙 100 mm，核 X4 窗扇开启及屏幕反光。"},
        single_chair | {"room": "kitchen-a", "kind": "living", "size_mm": [450, 450],
                        "note": "座椅外廓用于图面放样，实测拉椅和 D03 进出。"},
    ])
    single_tucked = room_item("H-STUDY-CHAIR-TUCKED", "单人桌椅收拢", 700, 450, 150,
                              _source_box(plan, desk_left + 375,
                                          room_north + 700, 450, 150))
    dual_desks = [
        room_item("H-STUDY-DESK-1", "东墙北工位", 650, 550, 1100,
                  _source_box(plan, room_east - 550, room_north + 650, 550, 1100)),
        room_item("H-STUDY-DESK-2", "东墙南工位", 1900, 550, 1100,
                  _source_box(plan, room_east - 550, room_north + 1900, 550, 1100)),
    ]
    dual_chairs = [
        room_item("H-STUDY-CHAIR-1", "北工位坐椅", 975, 450, 450,
                  _source_box(plan, room_east - 550 - 450, room_north + 975, 450, 450)),
        room_item("H-STUDY-CHAIR-2", "南工位坐椅", 2225, 450, 450,
                  _source_box(plan, room_east - 550 - 450, room_north + 2225, 450, 450)),
    ]
    dual_tucked = [
        room_item("H-STUDY-CHAIR-2-TUCKED", "靠门南工位收椅", 2225, 300, 450,
                  _source_box(plan, room_east - 550 - 300, room_north + 2225, 300, 450)),
    ]
    seated_bands = [
        room_item("O-H-STUDY-CHAIR-1", "北工位就坐使用带", 975, 650, 450,
                  _source_box(plan, room_east - 550 - 650, room_north + 975, 650, 450)),
        room_item("O-H-STUDY-CHAIR-2", "南工位就坐使用带", 2225, 650, 450,
                  _source_box(plan, room_east - 550 - 650, room_north + 2225, 650, 450)),
    ]
    for band in seated_bands:
        band["furniture"] = band["id"].removeprefix("O-")
        band["kind"] = "use_band"
    seated_boxes = [band["box"] for band in seated_bands]
    occupied = round(room_width - 550 - 650)
    tucked = round(room_width - 550 - 300)
    bookcase_use = room_item("O-C-bookcase", "书柜前取书带", 1650, 450, 1565,
                             _source_box(plan, room_west + 410, room_north + 1650,
                                         450, 1565))
    bookcase_use["furniture"] = "C-bookcase"
    bookcase_use["kind"] = "use_band"
    return furniture, {
        "single": {
            "desks": [single_desk],
            "chair_boxes": [single_chair["box"]],
            "tucked_chair_boxes": [single_tucked["box"]],
        },
        "dual": {
            "desks": dual_desks,
            "chair_boxes": seated_boxes,
            "tucked_chair_boxes": [seated_boxes[0], dual_tucked[0]["box"]],
        },
        "entrance_target_mm": STUDY_ENTRANCE_TARGET_MM,
        "tucked_clear_mm": tucked,
        "occupied_clear_mm": occupied,
        "single_chair": single_chair,
        "single_tucked_chair": single_tucked,
        "dual_chairs": dual_chairs,
        "dual_tucked_chairs": dual_tucked,
        "seated_use_bands": seated_bands,
        "bookcase_use_band": bookcase_use,
        "bookcase_use_mm": 450,
        "chair_use_mm": STUDY_CHAIR_OCCUPIED_MM,
        "tucked_protrusion_mm": STUDY_TUCKED_PROTRUSION_MM,
        "room_box_mm": [round(room_width), round(room_depth)],
        "wall_status": "unchanged",
        "door_id": "D03",
        "window_id": "X4",
        "note": "单人北墙桌为全屋图落位。东墙双工位仅为局部比选，不迁移书柜。",
    }


def _dining_sideboard_transform(plan, variant):
    furniture = _copy(variant["furniture"])
    envelopes = _copy(variant["operation_envelopes"])
    sideboard = {
        "id": "H-DINING-SIDEBOARD",
        "label": "推拉餐边浅柜",
        "kind": "storage",
        "category": "storage",
        "room": "east-public",
        "box": _west_room_box(plan, variant, "east-public", 300, 350, 1200),
        "size_mm": [350, 1200],
        "status": "图面试排",
        "record_id": "H-DINING-SIDEBOARD",
        "note": "西墙北段沿墙布置，柜前保留 450 mm 取物带；东侧餐桌通道独立复核。",
        "use_east_mm": 450,
    }
    furniture.append(sideboard)
    left, top, width, depth = _box_mm(plan, sideboard["box"])
    use_box = _source_box(plan, left + width, top, 450, depth)
    use_band = next((item for item in envelopes
                     if item["id"] == "O-H-DINING-SIDEBOARD"), None)
    if use_band is None:
        use_band = {"id": "O-H-DINING-SIDEBOARD", "kind": "use_band"}
        envelopes.append(use_band)
    use_band.update({
        "furniture": "H-DINING-SIDEBOARD",
        "box": use_box,
        "note": "餐边浅柜东侧 450 mm 取物带，东侧主通道另测。",
    })
    return furniture, envelopes, {
        "sideboard": sideboard,
        "use_band": use_band,
        "west_margin_mm": 1350,
        "use_band_mm": 450,
    }


def _study_walk(plan, variant, study, state):
    """Test the interior template from D03 to the desk approach."""
    room = _find(variant["rooms"], "kitchen-a")
    west, north, room_width, room_depth = _box_mm(plan, room["floor"][0])
    width = STUDY_ENTRANCE_TARGET_MM
    half = width / 2
    door = _find(variant["doors"], "D03")
    door_x = sum(plan.x(point[0]) for point in door["span"]) * PAPER_UNIT / 2 - west
    start = (door_x, room_depth - half, 0, 0)
    single = state == "single"
    goal = (half, 1500 if single else 1750, room_width - width, 50)
    setup = study["single" if single else "dual"]
    chair_key = "tucked_chair_boxes" if state == "dual-yielding" else "chair_boxes"
    boxes = [desk["box"] for desk in setup["desks"]] + setup[chair_key]
    if single:
        boxes.extend([_find(variant["furniture"], "C-bookcase")["box"], study["bookcase_use_band"]["box"]])
    obstacles = [(x - west, y - north, box_width, depth)
                 for x, y, box_width, depth in (_box_mm(plan, box) for box in boxes)]
    path = square_walk((0, 0, room_width, room_depth), obstacles, start, goal, width)
    return {
        "target_mm": width,
        "fits": bool(path),
        "points": [source_point(plan, (west + x, north + y)) for x, y in path],
        "room_points_mm": [[round(x, 3), round(y, 3)] for x, y in path],
        "state": state,
        "goal_note": "D03 门内至桌前接近区试走 650 mm 模板。D03 既有净口单列实测。",
    }


def _fridge_transform(plan, variant):
    equipment = _copy(variant["equipment"])
    fridge = _find(equipment, "A04")
    width, depth = fridge["size_mm"]
    room_name = _find(variant["rooms"], "east-public")["name"]
    east, north = (value * PAPER_UNIT for value in plan.point((435, 154)))
    left = east - width
    primary = fridge | {
        "label": f"冰箱 · {room_name}东北角",
        "box": _source_box(plan, left, north, width, depth),
        "front": "west",
        "opening_box": _source_box(plan, left - FRIDGE_OPEN_MM, north, FRIDGE_OPEN_MM, depth),
        "status": "图面落位，待实测",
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
    use_band = next((item for item in envelopes if item["id"] == "O-C-bookcase"), None)
    if use_band is None:
        use_band = {"id": "O-C-bookcase", "furniture": "C-bookcase", "kind": "use_band"}
        envelopes.append(use_band)
    left, top, width, depth = _box_mm(plan, bookcase["box"])
    use_band["box"] = _source_box(plan, left + width, top, 450, depth)
    use_band["note"] = "书柜东侧 450 mm 取书使用带。"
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
        "note": "续接原 1200 mm 推拉餐边柜东侧，保留通往两卧、书房和阳台 A 的路线。",
    }
    furniture.append(cabinet)
    return furniture, {
        "closed_low_cabinet": cabinet,
        "west_utility": None,
        "inventory_note": "书房不再布置家政储藏柜；仅使用西客厅既有封闭柜，现场盘点容量并单列缺口。",
        "clearance_note": "沿南墙留出通往两卧、书房及阳台 A 的路线。",
    }


def _west_living_walks(plan, variant, trial, furniture, conditions, sofa):
    """Check full square movement on the living-room side of each opening."""
    floor_parts = [_box_mm(plan, box) for box in _find(variant["rooms"], "living")["floor"]]
    bounds = [rect_bounds(box) for box in floor_parts]
    xs = sorted({edge for left, _, right, _ in bounds for edge in (left, right)})
    ys = sorted({edge for _, top, _, bottom in bounds for edge in (top, bottom)})
    west, east = xs[0], xs[-1]
    north, south = ys[0], ys[-1]
    floor = (west, north, east - west, south - north)
    obstacles = []
    for x, right in zip(xs, xs[1:]):
        for y, bottom in zip(ys, ys[1:]):
            cutout = (x, y, right - x, bottom - y)
            if not covered_by_floor(cutout, floor_parts):
                obstacles.append(("厅内墙边", cutout))
    doors = {item["id"]: item for item in variant["doors"]}
    d10 = doors["D10"]
    hinge_x, hinge_y = d10["hinge"]
    radius = d10["radius"]
    sweep = _box_mm(plan, (hinge_x - radius, hinge_y, radius, radius))
    obstacles.append(("D10 门扇扫掠区", sweep))
    start_y = floor_parts[1][1] + floor_parts[1][3] / 2
    fixed = {item["id"]: _box_mm(plan, item["box"])
             for item in furniture if item["room"] == "living" and not item.get("omit")}
    sofa_x, sofa_y, sofa_width, _ = sofa
    walks = []
    for condition in conditions:
        occupied = fixed | {item["furniture"]: _box_mm(plan, item["box"])
                            for item in condition["furniture_overrides"]}
        active = obstacles + list(occupied.items()) + [
            (item["id"], _box_mm(plan, item["box"])) for item in condition["envelopes"]
        ]
        for branch in trial["branches"]:
            identifier = branch["door_id"]
            target = branch["target_mm"]
            (x1, y1), (x2, y2) = doors[identifier]["span"]
            first_x, last_x = (plan.x(x) * PAPER_UNIT for x in (x1, x2))
            door_y = plan.y(y1) * PAPER_UNIT
            behind_sofa = branch.get("behind_sofa")
            # At the sofa midpoint, keep both west branches on the north side.
            route_obstacles = active + ([("沙发背后通道", (sofa_x + sofa_width / 2, sofa_y, 1, south - sofa_y))]
                                        if behind_sofa else [])

            def endpoints(width):
                half = width / 2
                start = (sweep[0] - half, start_y, 0, 0)
                if identifier == "D12":
                    # Turn in front of the projected jambs, keeping the template in the hall.
                    goal = ((first_x + last_x) / 2, floor_parts[1][1] + floor_parts[1][3] - half, 0, 0)
                elif identifier == "D04":
                    goal = (west + half, door_y, 0, plan.y(y2) * PAPER_UNIT - door_y)
                else:
                    goal = (first_x, north + half, last_x - first_x, 0)
                return start, goal

            ceiling = int(last_x - first_x) if identifier == "D12" else int(floor_parts[1][3])
            width, widest = widest_walk(floor, route_obstacles, endpoints, ceiling)
            path = (square_walk(floor, [box for _, box in route_obstacles], *endpoints(target), target)
                    if width >= target else widest)
            points = [source_point(plan, point) for point in path]
            walks.append({
                "id": f'LIVING-{identifier}-{condition["record_suffix"]}',
                "kind": "west-living-walk",
                "condition": condition["id"],
                "door_id": identifier,
                "label": f'{identifier} {branch["label"]} · {condition["label"]}',
                "points": points,
                "template_at": points[0] if points and width >= target else None,
                "target_mm": target,
                "model_clear_mm": width,
                "min_clear_mm": width,
                "fits": width >= target,
                "shortfall_mm": max(0, target - width),
                "blockers": swept_blockers(widest, target, route_obstacles) if 0 < width < target else [],
                "note": ("由 D10 门扇扫掠区以西沿沙发背后走至厅内侧，复核沙发西端转身。"
                         if behind_sofa else "由 D10 门扇扫掠区以西在客厅东侧分流，既有门洞净口单列。"),
            })
    return walks


def _west_living_trial(plan, variant, furniture):
    trial = _copy(variant["west_living"])
    living = _find(variant["rooms"], "living")
    west, north, _, depth = _box_mm(plan, living["floor"][0])
    sofa, table, tv = (_find(furniture, identifier) for identifier in ("L01", "L03", "L04"))
    sofa_width, sofa_depth = sofa["size_mm"]
    table_width, table_depth = table["size_mm"]
    tv_width, tv_depth = tv["size_mm"]
    sofa_x, sofa_y = west + trial["sofa_west_mm"], north + trial["sofa_north_mm"]
    axis = sofa_x + sofa_width / 2
    table_x, table_y = axis - table_width / 2, sofa_y + sofa_depth + trial["table_gap_mm"]
    tv_x, tv_y = axis - tv_width / 2, north + depth - trial["tv_rear_mm"] - tv_depth
    sofa.update(box=_source_box(plan, sofa_x, sofa_y, sofa_width, sofa_depth),
                front="south", note="朝南，后方通次卧和阳台 A，西端留转身处。")
    table.update(box=_source_box(plan, table_x, table_y, table_width, table_depth),
                 note=f'与沙发同轴，检修时向沙发侧移 {trial["table_service_shift_mm"]} mm。')
    tv.update(box=_source_box(plan, tv_x, tv_y, tv_width, tv_depth),
              front="north", note=trial["av_note"])

    storage = []
    for identifier in ("C-SIDEBOARD", "F-SOUTH-LOW"):
        cabinet = _find(furniture, identifier)
        x, y, width, _ = _box_mm(plan, cabinet["box"])
        access = trial["storage_access_mm"]
        cabinet["note"] = f'沿西客厅南墙，柜前留 {access} mm。{trial["inventory_note"]}'
        storage.append({
            "id": f"O-{identifier}", "furniture": identifier, "label": f'{cabinet["label"]}取物带',
            "box": _source_box(plan, x, y - access, width, access),
            "note": f'柜前留 {access} mm 取物带。{trial["inventory_note"]}',
        })
    shifted_y = table_y - trial["table_service_shift_mm"]
    gap = tv_y - shifted_y - table_depth
    shifted = {
        "id": "O-L03-SHIFTED", "furniture": "L03", "label": "检修时茶几位置",
        "box": _source_box(plan, table_x, shifted_y, table_width, table_depth),
        "note": table["note"],
    }
    service = {
        "id": "O-L04-SERVICE", "furniture": "L04", "label": "电视柜检修可用区",
        "box": _source_box(plan, tv_x, shifted_y + table_depth, tv_width, max(0, gap)),
        "note": "茶几移位后柜前可用图面外廓，实测抽屉全开与检修所需深度。",
    }
    case_envelopes = {"normal": [], "storage-access": storage, "tv-service": [service]}
    case_overrides = {"normal": [], "storage-access": [], "tv-service": [shifted]}
    for condition in trial["conditions"]:
        key = condition["id"]
        condition.update(envelopes=case_envelopes[key], furniture_overrides=case_overrides[key])
    trial["service_available_mm"] = round(gap)
    trial["walks"] = _west_living_walks(
        plan, variant, trial, furniture, trial["conditions"], (sofa_x, sofa_y, sofa_width, sofa_depth))
    trial["delivery"] = {
        "id": "L01-IN", "kind": "sofa-transport",
        "label": " → ".join([*trial["delivery_openings"], "西客厅"]),
        "points": trial["delivery_guide"],
        "opening_ids": trial["delivery_openings"], "fits": None,
        "target_mm": None, "model_clear_mm": None, "physical_check_required": True,
        "note": trial["delivery_note"],
    }
    return trial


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


def _laundry_trials(variant):
    east = _copy(_find(variant["laundry"]["placements"], "L-EAST"))
    clear = _find(variant["opening_refs"], "D08")["clear_mm"]
    width = east["size_mm"][0]
    return {
        "primary": east,
        "fallback": None,
        "priority": "east-bath-southeast",
        "priority_status": "东卫东南侧，机身沿东侧和南侧定位线，机门朝西，搬入与安装条件待实测。",
        "fallback_status": "条件不通过时暂停该机型下单及相关柜体定尺",
        "east_gate": {
            "clear_mm": clear,
            "body_width_mm": width,
            "margin_mm": clear - width,
            "status": f"图面净口 {clear} mm 比 {width} mm 机身宽度多 {clear - width} mm，包装与裸机搬入待实测",
            "opening_id": "D08",
        },
        "selection_note": variant["laundry"]["selection_note"],
    }


def _opening_refs(plan, variant):
    refs = _copy(variant.get("opening_refs"))
    by_id = {item["id"]: item for item in refs}
    doors = {item["id"]: item for item in variant["doors"]}
    room_name = _find(variant["rooms"], "east-public")["name"]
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
                     f"{room_name}至东过道净口" if identifier == "E01" else
                     f"{room_name}南侧门洞",
            "span": _copy(door["span"]),
            "span_mm": door["span_mm"],
            "clear_mm": clear_mm,
            "target_mm": FLEX_SLIDING_TARGET_MM if identifier == "C门" else None,
            "status": "图面试排目标，现场按成品净宽复尺",
            "note": "保留原门洞和墙垛。",
        })
    return refs


def _route_specs(variant):
    specs = _copy(variant["routes"])
    by_id = {route["id"]: route for route in specs}
    transport = by_id.get("B01-IN")
    if transport:
        transport["field_status"] = "待现场实测"
        transport["centerline_only"] = True
        transport["field_follow_ups"] = [
            "分别用包装与裸机最大外廓试走 D11 → D09 → E01 → D08",
            "复核东过道转向及入卫后转向，记录实际可转角度与碰撞点",
            "量门套、门槛、完成面和最窄净口",
        ]
    serving = by_id.get("SERVING")
    if serving:
        left, top, width, _ = _find(variant["furniture"], "F-TABLE")["box"]
        center = left + width / 2
        serving["points"][-2:] = [[center, 185.5], [center, top]]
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
    specs = _route_specs(variant)
    results = [_analyze_route(plan, route, obstacles) for route in specs]
    for route, result in zip(specs, results):
        if result["id"] == "FLEX":
            result["field_follow_ups"].append("推拉门成品净宽目标 800 mm")
        if result["id"] == "BATH":
            result["opening_estimate_mm"] = 625
            result["field_follow_ups"].append("D08 图示净口约 625 mm")
        if route.get("analysis_kind") == "field-guide":
            result.update({
                "fits": None,
                "blockers": [],
                "blocker_kinds": {},
                "physical_check_required": True,
                "threshold_checks": _copy(route.get("threshold_checks", [])),
                "turns": _copy(route.get("turns", [])),
                "guide": True,
                "centerline_only": True,
                "analysis_status": "仅中心线试走提示，净宽与转向通过性待现场实测",
                "field_status": route.get("field_status", "待现场实测"),
            })
            result["field_follow_ups"] = [
                *result["field_follow_ups"],
                *route.get("field_follow_ups", []),
            ]
    return results


def corridor_walks(plan, variant, fridge):
    """Check the D09-to-E01 template with the fridge closed and fully open."""
    room_name = _find(variant["rooms"], "east-public")["name"]
    walks = []
    for opened in (False, True):
        state = "open" if opened else "closed"
        walks.append(main_corridor(plan, variant, fridge["primary"], opened) | {
            "id": f"D09-E01-PRIMARY-{state.upper()}",
            "label": f'D09 门内至 E01 · {room_name}东北角 · {"冰箱全开" if opened else "冰箱关门"}',
            "candidate": "primary",
            "state": state,
            "field_status": "待现场实测",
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
    furniture, envelopes, dining_sideboard = _dining_sideboard_transform(
        plan, {**variant, "furniture": furniture, "operation_envelopes": envelopes})
    furniture, study = _study_trial(plan, {**variant, "furniture": furniture})
    equipment, fridge = _fridge_transform(plan, variant)
    furniture, envelopes, reading = _reading_transform(
        plan, {**variant, "furniture": furniture, "operation_envelopes": envelopes})
    furniture, storage = _west_storage_transform(
        plan, {**variant, "furniture": furniture})
    west_living = _west_living_trial(plan, variant, furniture)
    multifunction = _multifunction_states(plan, variant, furniture, envelopes)
    openings = _opening_refs(plan, variant)
    laundry = _laundry_trials(variant)
    transformed = deepcopy(variant)
    transformed["furniture"] = furniture
    transformed["equipment"] = equipment
    transformed["operation_envelopes"] = envelopes
    transformed["doors"] = _copy(variant["doors"])
    transformed["opening_refs"] = _copy(openings)
    transformed["equipment_openings"] = _copy(variant.get("equipment_openings"))
    transformed_study = _copy(study)
    for state in ("single", "dual", "dual-yielding"):
        transformed_study[state.replace("-", "_") + "_walk"] = _study_walk(
            plan, transformed, transformed_study, state)
    room_name = _find(variant["rooms"], "east-public")["name"]
    for item in transformed["equipment_openings"]:
        if item.get("id") == "O-A04":
            item["box"] = _copy(fridge["primary"]["opening_box"])
            item["note"] = f"{room_name}东北角冰箱取用面朝西，开门外伸按 500 mm 图面试排。"
            item["status"] = "待产品开门与散热复核"
    transformed["fridge_alternate"] = _copy(fridge["fallback"])
    obstacles = obstacle_items(transformed)
    walks = corridor_walks(plan, transformed, fridge)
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
        "source_revision": variant.get("revision"),
        "furniture": furniture,
        "equipment": equipment,
        "operation_envelopes": envelopes,
        "dining_trial": dining,
        "dining_sideboard": dining_sideboard,
        "fridge_trial": fridge,
        "bookcase": reading,
        "multifunction_states": multifunction,
        "west_storage": storage,
        "west_living": west_living,
        "study_trial": transformed_study,
        "laundry_trials": laundry,
        "opening_refs": openings,
        "routes": routes,
        "dimensions": [*(item for item in variant["dimensions"]
                         if item["id"] not in {"EAST-CHAIRS", "WEST-CHAIRS", "CHAIR-A04"}),
                       *_dining_dimensions(dining)],
        "equipment_openings": _copy(transformed["equipment_openings"]),
        "fridge_alternate": _copy(transformed["fridge_alternate"]),
    }


def apply_common_layout(plan, variant):
    """Return a renderer-ready copy with the normalized shared keys."""
    normalized = deepcopy(variant)
    normalized.update(common_layout(plan, variant))
    return normalized
