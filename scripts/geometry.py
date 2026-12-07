"""Shared geometry for the plan and its checks."""

import math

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
    epsilon = 1e-7
    return x <= ix + epsilon and y <= iy + epsilon and ir <= right + epsilon and ib <= bottom + epsilon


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


def movement_boxes(points, width):
    """A square with fixed orientation swept across every orthogonal segment."""
    half = width / 2
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        if (x1 == x2) == (y1 == y2):
            raise ValueError("Route segments must be nonzero and orthogonal")
        yield [min(x1, x2) - half, min(y1, y2) - half, abs(x2 - x1) + width, abs(y2 - y1) + width]


def segment_hits(box, start, end, padding=0):
    """Clip a line against an expanded box. Padding conservatively covers leaf hardware."""
    left, top, right, bottom = rect_bounds(box)
    low, high = 0.0, 1.0
    for coordinate, stop, minimum, maximum in zip(start, end, (left, top), (right, bottom)):
        change = stop - coordinate
        if abs(change) < 1e-9:
            if coordinate < minimum - padding or coordinate > maximum + padding:
                return False
            continue
        first = (minimum - padding - coordinate) / change
        second = (maximum + padding - coordinate) / change
        low = max(low, min(first, second))
        high = min(high, max(first, second))
        if low > high:
            return False
    return True


def route_crosses_threshold(points, door):
    """True when the centerline goes from one side of the named opening to the other."""
    first, last = door["span"]
    axis = 0 if first[0] == last[0] else 1
    plane = first[axis]
    cross = 1-axis
    low = door["threshold"][cross]
    high = low + door["threshold"][cross+2]
    previous_side = 0
    on_opening = False
    for point in points:
        offset = point[axis]-plane
        if offset == 0:
            on_opening = low < point[cross] < high
            continue
        side = 1 if offset > 0 else -1
        if previous_side and side != previous_side and (on_opening or low < point[cross] < high):
            return True
        previous_side = side
        on_opening = False
    return False
