"""Search continuous square-envelope paths on a bounded orthogonal row lattice.

Each row contains intervals of continuous free centers, rather than sampled X cells.
An edge between rows requires one X with a continuously clear vertical sweep.
"""

from collections import deque
from math import floor

from geometry import rect_bounds

CORNER_CLEARANCE = 0.0001


def floor_voids(patches, domain, margin):
    """Decompose the complement of the walking floor into rectangles."""
    x, y, w, h = domain
    xlo, ylo, xhi, yhi = x-margin, y-margin, x+w+margin, y+h+margin
    rectangles = [
        (max(xlo, a), max(ylo, b), min(xhi, c), min(yhi, d))
        for a,b,c,d in map(rect_bounds, patches)
        if a < xhi and c > xlo and b < yhi and d > ylo
    ]
    xs = sorted({xlo, xhi, *(v for a,_,b,_ in rectangles for v in (a,b))})
    ys = sorted({ylo, yhi, *(v for _,a,_,b in rectangles for v in (a,b))})
    voids = []
    for top, bottom in zip(ys, ys[1:]):
        center_y = (top+bottom)/2
        start = None
        for left, right in zip(xs, xs[1:]):
            center_x = (left+right)/2
            filled = any(a<center_x<c and b<center_y<d for a,b,c,d in rectangles)
            if filled and start is not None:
                voids.append((start,top,left,bottom))
                start = None
            elif not filled and start is None:
                start = left
        if start is not None:
            voids.append((start,top,xhi,bottom))
    return voids


def line_x_range(start, end, bottom, top):
    x, y = start
    dx, dy = end[0]-x, end[1]-y
    if abs(dy) < 1e-9:
        return (min(x, end[0]), max(x, end[0])) if bottom <= y <= top else None
    first, second = sorted(((bottom-y)/dy, (top-y)/dy))
    first, second = max(0,first), min(1,second)
    if first > second:
        return None
    return sorted((x+dx*first, x+dx*second))


def free_intervals(domain_x, y_first, y_last, half, blockers, lines):
    limit_lo, limit_hi = domain_x
    slab_lo, slab_hi = min(y_first,y_last)-half, max(y_first,y_last)+half
    blocked = [
        (a-half, c+half) for a,b,c,d in blockers
        if b <= slab_hi and d >= slab_lo and a-half <= limit_hi and c+half >= limit_lo
    ]
    for _, start, end, pad in lines:
        shadow = line_x_range(start,end,slab_lo-pad,slab_hi+pad)
        if shadow:
            blocked.append((shadow[0]-pad-half,shadow[1]+pad+half))
    runs = []
    pointer = limit_lo
    for left,right in sorted(blocked):
        if left > pointer + CORNER_CLEARANCE:
            runs.append((pointer,min(limit_hi,left-CORNER_CLEARANCE)))
        pointer = max(pointer,right+CORNER_CLEARANCE)
        if pointer >= limit_hi:
            break
    if pointer < limit_hi:
        runs.append((pointer,limit_hi))
    return [(a,b) for a,b in runs if b>a]


def compact(points):
    result = []
    for point in points:
        if result and point == result[-1]:
            continue
        if len(result) >= 2 and any(result[-2][axis] == result[-1][axis] == point[axis] for axis in (0,1)):
            if result[-2] == point:
                result.pop()
            else:
                result[-1] = point
        else:
            result.append(point)
    return result


class RowSearch:
    def __init__(self, domain, start, finish, inputs, max_width, row_step, additional_rows=()):
        x,y,w,h = domain
        self.x_range = (x,x+w)
        self.start_x, self.finish_x = start[0], finish[0]
        self.rows = sorted({start[1],finish[1],y+h,*additional_rows,*(y+j*row_step for j in range(floor(h/row_step)+1))})
        self.start_row, self.finish_row = self.rows.index(start[1]), self.rows.index(finish[1])
        floors, obstacles, self.lines = inputs
        self.blockers = [rect_bounds(box) for _,box in obstacles] + floor_voids(floors, domain, max_width/2+1)

    def path(self, width):
        half = width/2
        rows = self.rows
        horizontal = [free_intervals(self.x_range,y,y,half,self.blockers,self.lines) for y in rows]
        gates = [
            free_intervals(self.x_range,ya,yb,half,self.blockers,self.lines) for ya,yb in zip(rows,rows[1:])
        ]
        starts = [(self.start_row,i) for i,(a,b) in enumerate(horizontal[self.start_row]) if a <= self.start_x <= b]
        parents = {node:None for node in starts}
        queue = deque(starts)
        while queue:
            current = queue.popleft()
            row,index = current
            a,b = horizontal[row][index]
            if row == self.finish_row and a <= self.finish_x <= b:
                return self._trace(current,parents)
            for next_row in (row-1,row+1):
                if not 0 <= next_row < len(rows):
                    continue
                for next_index,(c,d) in enumerate(horizontal[next_row]):
                    neighbor = (next_row,next_index)
                    if neighbor in parents:
                        continue
                    for e,f in gates[min(row,next_row)]:
                        left,right = max(a,c,e),min(b,d,f)
                        if right-left > CORNER_CLEARANCE:
                            parents[neighbor] = (current,(left+right)/2)
                            queue.append(neighbor)
                            break
        return None

    def _trace(self, current, parents):
        trace = [(self.finish_x,self.rows[self.finish_row])]
        while parents[current] is not None:
            previous, x = parents[current]
            trace.extend([(x,self.rows[current[0]]),(x,self.rows[previous[0]])])
            current = previous
        trace.append((self.start_x,self.rows[self.start_row]))
        return compact(reversed(trace))
