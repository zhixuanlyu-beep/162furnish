"""Continuous motion of an axis-aligned square in the calibrated plan."""

from bisect import bisect_right
from collections import deque
from itertools import accumulate

from geometry import movement_boxes, overlap, rect_bounds
from r04 import PAPER_UNIT


def square_walk(floor, obstacles, start, goal, width):
    """Find any walk between two center bands, using one calibrated length unit.

    A center cannot enter an obstacle expanded by half the template width.
    The edges of these rectangles divide the center space into cells. Walking
    the cell boundaries finds an orthogonal route whenever one exists.
    """
    half = width / 2
    left, top, right, bottom = rect_bounds(floor)
    left, top, right, bottom = left + half, top + half, right - half, bottom - half
    if left > right or top > bottom:
        return []

    def center_band(box):
        x1, y1, x2, y2 = rect_bounds(box)
        return max(x1, left), max(y1, top), min(x2, right), min(y2, bottom)

    start = center_band(start)
    goal = center_band(goal)
    if any(x1 > x2 or y1 > y2 for x1, y1, x2, y2 in (start, goal)):
        return []

    forbidden = []
    for box in obstacles:
        x1, y1, x2, y2 = rect_bounds(box)
        expanded = (x1 - half, y1 - half, x2 + half, y2 + half)
        if expanded[2] > left and expanded[0] < right and expanded[3] > top and expanded[1] < bottom:
            forbidden.append(expanded)

    xs = {left, right, start[0], start[2], goal[0], goal[2]}
    ys = {top, bottom, start[1], start[3], goal[1], goal[3]}
    for x1, y1, x2, y2 in forbidden:
        xs.update(x for x in (x1, x2) if left < x < right)
        ys.update(y for y in (y1, y2) if top < y < bottom)
    xs, ys = sorted(xs), sorted(ys)

    def blocked(x, y):
        epsilon = 1e-8
        return any(x1 + epsilon < x < x2 - epsilon and y1 + epsilon < y < y2 - epsilon
                   for x1, y1, x2, y2 in forbidden)

    def in_band(x, y, band):
        return band[0] <= x <= band[2] and band[1] <= y <= band[3]

    sources = [(column, row) for column, x in enumerate(xs) for row, y in enumerate(ys)
               if in_band(x, y, start) and not blocked(x, y)]
    parents = dict.fromkeys(sources)
    queue = deque(sources)
    while queue:
        cell = column, row = queue.popleft()
        x, y = xs[column], ys[row]
        if in_band(x, y, goal):
            points = []
            while cell is not None:
                column, row = cell
                points.append((xs[column], ys[row]))
                cell = parents[cell]
            points.reverse()
            return _turns(points)

        for next_column, next_row in ((column - 1, row), (column + 1, row),
                                      (column, row - 1), (column, row + 1)):
            neighbor = next_column, next_row
            if neighbor in parents or not (0 <= next_column < len(xs) and 0 <= next_row < len(ys)):
                continue
            next_x, next_y = xs[next_column], ys[next_row]
            if blocked(next_x, next_y) or blocked((x + next_x) / 2, (y + next_y) / 2):
                continue
            parents[neighbor] = cell
            queue.append(neighbor)
    return []


def _turns(points):
    turns = points[:1]
    for before, current, after in zip(points, points[1:], points[2:]):
        if before[0] != after[0] and before[1] != after[1]:
            turns.append(current)
    return turns + points[-1:] if len(points) > 1 else turns


def widest_walk(floor, obstacles, endpoint_bands, ceiling_mm):
    """Return the largest whole-mm template and its continuous path."""
    low, high = 0, ceiling_mm
    best_path = []
    obstacle_boxes = [box for _, box in obstacles]
    while low < high:
        width = (low + high + 1) // 2
        start, goal = endpoint_bands(width)
        path = square_walk(floor, obstacle_boxes, start, goal, width)
        if path:
            low, best_path = width, path
        else:
            high = width - 1
    return low, best_path


def swept_blockers(points, width, obstacles):
    """Name the obstacles touched by increasing the template along its walk."""
    sweeps = tuple(movement_boxes(points, width))
    return [identifier for identifier, box in obstacles if any(overlap(box, sweep) for sweep in sweeps)]


def source_point(plan, point):
    """Map calibrated millimetres back to source image coordinates."""
    result = []
    for axis, value in zip(("x", "y"), point):
        source = plan.source["axes"][axis]
        pixels = source["pixels"]
        mm = [0, *accumulate(source["segments_mm"])]
        index = min(max(0, bisect_right(mm, value) - 1), len(mm) - 2)
        fraction = (value - mm[index]) / (mm[index + 1] - mm[index])
        result.append(pixels[index] + fraction * (pixels[index + 1] - pixels[index]))
    return result


def main_corridor(plan, variant, fridge, opened):
    """Measure D09-inside to E01 with the four chairs pulled out."""
    target = 900
    doors = {item["id"]: item for item in variant["doors"]}
    rooms = {item["id"]: item for item in variant["rooms"]}

    def box_mm(box):
        return tuple(value * PAPER_UNIT for value in plan.box(box))

    west, north, _, room_bottom = rect_bounds(box_mm(rooms["east-public"]["floor"][0]))
    passage_left, _, east, _ = rect_bounds(box_mm(rooms["passage"]["floor"][0]))
    wall_faces = [rect_bounds(box_mm(item["box"])) for item in variant["walls"]
                  if item["id"] in {"W39", "W40"}]
    jamb_west, jamb_east = min(box[0] for box in wall_faces), max(box[2] for box in wall_faces)
    e01 = doors["E01"]
    opening_mid = sum(plan.y(point[1]) for point in e01["span"]) * PAPER_UNIT / 2
    opening_clear = next((item.get("clear_mm") for item in variant.get("opening_refs", [])
                          if item["id"] == "E01"), None) or 950
    opening_top, opening_bottom = opening_mid - opening_clear / 2, opening_mid + opening_clear / 2
    d09_left, d09_right = sorted(plan.x(point[0]) * PAPER_UNIT for point in doors["D09"]["span"])
    d09_mid = (d09_left + d09_right) / 2
    d09_half_clear = doors["D09"]["clear_mm"] / 2
    floor = (west, north, east - west, room_bottom - north)
    past_e01 = max(jamb_east, passage_left)

    def endpoint_bands(width):
        half = width / 2
        start = (d09_mid - d09_half_clear, room_bottom - half, 2 * d09_half_clear, 0)
        goal = (past_e01 + half, opening_top + half, 0, opening_clear - width)
        return start, goal

    obstacle_items = [*variant["walls"],
                      *(item for item in variant["furniture"]
                        if not item.get("omit") and not item["id"].startswith("F-CHAIR-")),
                      *(item for item in variant["operation_envelopes"]
                        if item.get("furniture", "").startswith("F-CHAIR-")
                        or item["id"] == "O-H-DINING-SIDEBOARD")]
    obstacles = [(item["id"], box_mm(item["box"])) for item in obstacle_items]
    jamb_width = jamb_east - jamb_west
    obstacles.extend([
        ("E01 北侧收口", (jamb_west, north, jamb_width, opening_top - north)),
        ("E01 南侧收口", (jamb_west, opening_bottom, jamb_width, room_bottom - opening_bottom)),
        (fridge["id"], box_mm(fridge["box"])),
    ])
    if opened:
        for key, label in (("opening_box", "全开"), ("door_box", "门扇"), ("drawer_box", "抽屉")):
            if fridge.get(key):
                obstacles.append((f'{fridge["id"]} {label}', box_mm(fridge[key])))

    width, widest_path = widest_walk(floor, obstacles, endpoint_bands, opening_clear)
    fits = width >= target
    if fits:
        start, goal = endpoint_bands(target)
        path = square_walk(floor, [box for _, box in obstacles], start, goal, target)
    else:
        path = widest_path
    blockers = swept_blockers(path, width + 1, obstacles) if not fits else []
    return {
        "target_mm": target,
        "model_clear_mm": width,
        "min_clear_mm": width,
        "shortfall_mm": max(0, target - width),
        "fits": fits,
        "blockers": blockers,
        "points": [source_point(plan, point) for point in path],
        "length_mm": round(sum(abs(ax - bx) + abs(ay - by)
                               for (ax, ay), (bx, by) in zip(path, path[1:]))),
        "note": "方形模板保持同一方向，从 D09 门内试走至 E01 东侧。净宽为校准图面估算。",
    }
