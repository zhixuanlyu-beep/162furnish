"""Evaluate continuous routes, door opening states and simultaneous furniture use."""

import math

from geometry import covered_by_floor, inside_sector, movement_boxes, overlap, route_crosses_threshold, segment_hits


def walking_floor(model):
    floors = [box for room in model["rooms"] for box in room["floor"]]
    floors.extend(door["threshold"] for door in model["openings"] if "threshold" in door)
    return floors


def operation_boxes(model, spec):
    furniture = {item["id"]: item["box"] for item in model["furniture"]}
    unit = model["scale"]["mm_per_unit"]
    for operation in spec["operations"]:
        box = operation.get("box")
        if "pull" in operation:
            x, y, width, height = furniture[operation["furniture"]]
            shift_x, shift_y = (component / unit for component in operation["pull"])
            if bool(shift_x) == bool(shift_y):
                raise ValueError(f"{operation['id']} must move along one axis")
            spread = operation["spread_mm"] / unit
            pad_x = spread if not shift_x else 0
            pad_y = spread if not shift_y else 0
            box = [
                min(x, x+shift_x)-pad_x, min(y, y+shift_y)-pad_y,
                width+abs(shift_x)+2*pad_x, height+abs(shift_y)+2*pad_y,
            ]
        yield operation, box


def segment_blockers(box, floor, obstacles, lines):
    hits = []
    if not covered_by_floor(box, [patch for patch in floor if overlap(box, patch)]):
        hits.append("有效地面外")
    hits.extend(key for key, shape in obstacles if overlap(box, shape))
    hits.extend(key for key, start, end, pad in lines if segment_hits(box, start, end, pad))
    return hits


def route_blockers(route, width, floor, obstacles, lines):
    hits = set()
    for sweep in movement_boxes(route["points"], width):
        hits.update(segment_blockers(sweep, floor, obstacles, lines))
    return sorted(hits)


def max_width(route, floor, obstacles, lines, cap):
    low, high = 0.0, cap
    for _ in range(14):
        probe = (low + high) / 2
        if route_blockers(route, probe, floor, obstacles, lines):
            high = probe
        else:
            low = probe
    return low


def scenario_inputs(model, spec, scenario, operations):
    door_alternatives = scenario.get("door_overrides", {})
    doors = [original | door_alternatives.get(original["id"], {}) for original in model["openings"]]
    floor = walking_floor(model | {"openings": doors})
    adjustments = scenario.get("furniture_adjustments", {})
    walls = [(wall["id"], wall["box"]) for wall in model["walls"]]
    furniture = []
    for item in model["furniture"]:
        x, y, w, h = item["box"]
        dx, dy, dw, dh = adjustments.get(item["id"], (0, 0, 0, 0))
        furniture.append((item["id"], (x+dx, y+dy, w+dw, h+dh)))
    if scenario.get("replacement"):
        replacement = scenario["replacement"]
        furniture = [item for item in furniture if item[0] not in replacement["remove"]]
        furniture.extend((item["id"], item["box"]) for item in replacement["add"])
    active = set(scenario.get("active", []))
    obstacles = walls + furniture + [
        (op["id"], box) for op, box in operations if active.intersection(op["groups"])
    ]
    lines = []
    for door in doors:
        if "hinge" in door:
            leaf_angle = math.radians(door.get("angle_deg", scenario.get("door_angle_deg", 90)))
            start = door["hinge"]
            end = [
                origin + door["radius"] * (closed*math.cos(leaf_angle) + opened*math.sin(leaf_angle))
                for origin, opened, closed in zip(start, door["opened"], door["closed"])
            ]
            lines.append((door["id"], start, end, door.get("leaf_padding_units", spec["leaf_half_padding_units"])))
    if scenario.get("solid_unknown"):
        for line in model["uncertain_lines"]:
            start, end = line["span"]
            lines.append((line["id"], start, end, spec["unknown_half_padding_units"]))
    return floor, obstacles, lines


def inspect_routes(model, spec):
    operations = list(operation_boxes(model, spec))
    routes = {route["id"]: route for route in spec["routes"]}
    outcomes = {}
    for scenario in spec["scenarios"]:
        inputs = scenario_inputs(model, spec, scenario, operations)
        unit = scenario.get("mm_per_unit", model["scale"]["mm_per_unit"])
        outcomes[scenario["id"]] = {}
        for key in scenario.get("routes", routes):
            route = routes[key] | scenario.get("route_overrides", {}).get(key, {})
            blockers = route_blockers(route, route["target_mm"] / unit, *inputs)
            width = max_width(route, *inputs, spec["cap_mm"] / unit) * unit
            outcomes[scenario["id"]][key] = {
                "blockers": blockers, "width_mm": int(width//5)*5,
            }
    exposures = {}
    for key, route in routes.items():
        sweeps = tuple(movement_boxes(route["points"], route["target_mm"] / model["scale"]["mm_per_unit"]))
        exposures[key] = [
            door["id"] for door in model["openings"] if "hinge" in door
            and any(inside_sector(box, door) for box in sweeps)
        ]
    return operations, outcomes, exposures


def fit_checks(model, spec):
    """Change one selected item's outer size or fitted position at a time."""
    items = {item["id"]: item for item in model["furniture"]}
    stations = {check["id"]: check for check in model["clearances"]}
    floors = {room["id"]: room["floor"] for room in model["rooms"]}
    unit = model["scale"]["mm_per_unit"]
    results = []
    for case in spec["fit_cases"]:
        item = items[case["furniture"]]
        width, depth = case["size_mm"]
        if item.get("rotation_deg", 0) == 90:
            width, depth = depth, width
        x, y = item["box"][:2]
        dx, dy = case.get("shift_mm", (0, 0))
        box = (x + dx/unit, y + dy/unit, width/unit, depth/unit)
        obstacles = [(wall["id"], wall["box"]) for wall in model["walls"]]
        obstacles.extend((key, other["box"]) for key, other in items.items() if key != item["id"])
        # Count the trial's encroachment on the listed local functional spaces.
        hits = segment_blockers(box, floors[item["room"]], obstacles, [])
        hits.extend(key for key in case["stations"] if overlap(box, stations[key]["box"]))
        hits.extend(door["id"] for door in model["openings"] if "hinge" in door and inside_sector(box, door))
        results.append((case, sorted(set(hits))))
    return results


def audit_errors(model, spec, analysis):
    operations, outcomes, _ = analysis
    errors = []
    by_room = {room["id"]: room["floor"] for room in model["rooms"]}
    by_item = {item["id"]: item for item in model["furniture"]}
    doors = {door["id"]: door for door in model["openings"]}
    identifiers = [
        item["id"] for key in ("openings", "rooms", "furniture", "walls", "windows", "clearances", "uncertain_lines")
        for item in model[key]
    ] + [item["id"] for key in ("operations", "routes", "scenarios") for item in spec[key]]
    if len(identifiers) != len(set(identifiers)):
        errors.append("模型或审计中存在重复编号")
    for door in doors.values():
        if "threshold" not in door:
            continue
        joins = door["connects"]
        if len(set(joins)) != 2 or not all(
            any(overlap(patch, door["threshold"]) for patch in by_room[room]) for room in joins
        ):
            errors.append(f"{door['id']} 门槛面未与两端房间地面相接")
        if any(overlap(door["threshold"], wall["box"]) for wall in model["walls"]):
            errors.append(f"{door['id']} 门槛面与原墙体相交")
    for route in spec["routes"]:
        crossed = {
            key for key, door in doors.items() if "threshold" in door
            and route_crosses_threshold(route["points"], door)
        }
        missing = set(route["doors"]) - crossed
        if missing:
            errors.append(f"{route['id']} 未覆盖声明的门洞 {sorted(missing)}")
        unknown = crossed - set(route["doors"])
        if unknown:
            errors.append(f"{route['id']} 越过未声明的门洞 {sorted(unknown)}")
    for op, box in operations:
        room = op["room"]
        if not covered_by_floor(box, by_room[room]):
            errors.append(f"{op['id']} 操作包络越出 {room} 地面")
        for obstacle in model["walls"] + model["furniture"]:
            if obstacle["id"] not in op.get("allow_overlap", []) and obstacle["id"] != op.get("furniture"):
                if overlap(box, obstacle["box"]):
                    errors.append(f"{op['id']} 操作包络碰到 {obstacle['id']}")
        if op.get("furniture") and by_item[op["furniture"]]["room"] != room:
            errors.append(f"{op['id']} 引用别处家具")
    for scenario in spec["scenarios"]:
        for key, expected in scenario.get("expect", {}).items():
            observed = outcomes[scenario["id"]][key]["blockers"]
            if (not expected and observed) or any(blocker not in observed for blocker in expected):
                errors.append(f"{scenario['id']} / {key} 回归预期 {expected}，实际 {observed}")
    for case, observed in fit_checks(model, spec):
        if observed != case["expect"]:
            errors.append(f"{case['id']} 家具试摆预期 {case['expect']}，实际 {observed}")
    return errors


def station_result(check, model):
    """A local marked rectangle tests neither a connection nor room usability."""
    box = check["box"]
    unit = model["scale"]["mm_per_unit"]
    width = math.floor(box[check["axis"]+2]*unit/25)*25
    obstacles = [(item["id"], item["box"]) for item in model["walls"] + model["furniture"]]
    blockers = segment_blockers(box, walking_floor(model), obstacles, [])
    swings = [
        door["id"] for door in model["openings"]
        if "hinge" in door and inside_sector(box, door)
    ]
    if blockers:
        return width, "模型占用或越界", blockers, swings
    if width < check["target_mm"]:
        return width, "图示截面低于目标", [], swings
    if "through_door" in check:
        return width, "图示门洞截面，实宽待核", [], swings
    if swings:
        return width, "图示局部无固定阻挡，门扇需分时", [], swings
    return width, "图示局部无固定阻挡", [], []
