"""Build the calibrated R04 concept sheets and the offline comparison booklet."""

import argparse
import json
from bisect import bisect_right
from collections import defaultdict
from itertools import accumulate, pairwise
from pathlib import Path
from urllib.parse import quote

from geometry import movement_boxes, overlap, rect_bounds
from rebuild import esc, fmt, label, line, rect


ROOT = Path(__file__).resolve().parents[1]
PAPER_UNIT = 35  # Drawing coordinates per 35 real mm. At 1:50 this is 0.7 mm on paper.
STYLES = """
  text {font: 4.15px 'Microsoft YaHei','Noto Sans CJK SC','PingFang SC',sans-serif; fill:#253630}
  .paper {fill:#fcfbf7} .rule {stroke:#c7d1c7;stroke-width:.55}
  .title {font-size:12px;font-weight:700} .subtitle {font-size:5px;fill:#4a625a}
  .floor {fill:#f0eee4} .private {fill:#ebe8f0} .public {fill:#edf1e6}
  .service {fill:#e5edf0} .outside {fill:#ecf3f1} .bay {fill:#dbe8e8}
  .retain {fill:#34443e} .adjustable {fill:#62746b}
  .new {fill:#216e60} .remove {fill:#fff2ec;stroke:#b25038;stroke-width:.8;stroke-dasharray:2.6 1.6}
  .verify {fill:#ffe8b7;stroke:#9c681b;stroke-width:.75;stroke-dasharray:2.6 1.4}
  .feature {stroke:#9c681b;stroke-width:1.25;stroke-dasharray:3 2}
  .window {fill:#d5eaf2;stroke:#347790;stroke-width:.65}
  .glass {stroke:#41879c;stroke-width:.65}
  .bed {fill:#ddd5e8;stroke:#796888} .storage {fill:#d9e5db;stroke:#678170}
  .living {fill:#ede0c8;stroke:#8d704b} .dining {fill:#f0dcc0;stroke:#93704e}
  .wet {fill:#d3e5ef;stroke:#608898} .fixture {fill:#f5fafb;stroke:#608898}
  .bed,.storage,.living,.dining,.wet,.fixture {stroke-width:.62}
  .pulled {fill:none;stroke:#a38251;stroke-width:.6;stroke-dasharray:1.95 1.25}
  .pillow {fill:#f5f0f8;stroke:#9d89a9;stroke-width:.45}
  .threshold {stroke:#42645b;stroke-width:.6;stroke-dasharray:1.5 1.1}
  .swing {fill:#b7d5c7;fill-opacity:.19} .arc {fill:none;stroke:#597b70;stroke-width:.65;stroke-dasharray:2 1.3}
  .leaf,.slide {fill:none;stroke:#356f61;stroke-width:1;stroke-linecap:round}
  .route,.restricted {fill:none;stroke:#458779;stroke-width:1.05;stroke-linejoin:round;stroke-linecap:round;stroke-dasharray:4 2.4}
  .restricted {stroke:#a57526} .route-end {fill:#fcfbf7;stroke:#448173;stroke-width:.75}
  .room,.f-label,.measure,.tag {text-anchor:middle;dominant-baseline:middle}
  .room {font-size:5.5px;font-weight:700;paint-order:stroke;stroke:#fcfbf7;stroke-width:1.35;stroke-linejoin:round}
  .f-label {font-size:3.45px} .measure,.tag {font-size:3.9px;paint-order:stroke;stroke:#fcfbf7;stroke-width:1.35}
  .measure {fill:#714d26} .tag {fill:#81551e;font-weight:700}
  .dim {stroke:#9b7d57;stroke-width:.55} .source-dim {stroke:#a9b4a8;stroke-width:.55}
  .aside {font-size:4.15px} .aside-title {font-size:5.2px;font-weight:700}
  .north {fill:#2e5f51} .foot {font-size:4.25px;fill:#4e645c}
"""


def read_data(name):
    return json.loads((ROOT / "data" / f"{name}.json").read_text(encoding="utf-8"))


def axis(spec):
    pixels = spec["pixels"]
    values = [0, *accumulate(spec["segments_mm"])]
    if len(values) != len(pixels) or any(a >= b for a, b in pairwise(pixels)):
        raise ValueError(f"Invalid source dimension chain: {spec}")

    def project(pixel):
        i = min(max(0, bisect_right(pixels, pixel) - 1), len(pixels) - 2)
        fraction = (pixel - pixels[i]) / (pixels[i + 1] - pixels[i])
        return (values[i] + fraction * (values[i + 1] - values[i])) / PAPER_UNIT

    return project


class Plan:
    def __init__(self, model, source, scheme):
        self.source = source
        self.scheme = scheme
        self.x = axis(source["axes"]["x"])
        self.y = axis(source["axes"]["y"])
        self.rooms = self.merge(model["rooms"], scheme["rooms"], scheme.get("hide_rooms", []))
        existing = [{**wall, "status": source["walls"][wall["id"]]} for wall in model["walls"]]
        self.walls = self.merge(existing, source.get("wall_boxes", []), source.get("hide_walls", []))
        self.walls = self.merge(self.walls, scheme["walls"], scheme.get("hide_walls", []))
        self.windows = self.merge(model["windows"], source.get("windows", []), source.get("hide_windows", []))
        self.doors = self.merge(model["openings"], source["doors"], source.get("hide_doors", []))
        self.doors = self.merge(self.doors, scheme["doors"], scheme.get("hide_doors", []))
        self.features = self.merge(model["uncertain_lines"], source.get("features", []))
        reuse = set(scheme.get("reuse_furniture", []))
        self.furniture = [
            {**item, "kind": item["category"]} for item in model["furniture"] if item["id"] in reuse
        ] + scheme["furniture"]

    @staticmethod
    def merge(existing, overrides, hidden=()):
        items = {item["id"]: item for item in existing if item["id"] not in hidden}
        items.update((item["id"], item) for item in overrides)
        return list(items.values())

    def point(self, position):
        return self.x(position[0]), self.y(position[1])

    def box(self, box):
        x, y, right, bottom = rect_bounds(box)
        left, top = self.point((x, y))
        right, bottom = self.point((right, bottom))
        return left, top, right - left, bottom - top

    def dimension(self, start, end, text, at=None, style="dim"):
        x1, y1 = start
        x2, y2 = end
        dx, dy = (0, 1.9) if y1 == y2 else (1.9, 0)
        at = at or ((x1 + x2) / 2 + dx * 2.25, (y1 + y2) / 2 - dy * 2.25)
        return [line(start, end, style), line((x1-dx,y1-dy), (x1+dx,y1+dy), style),
                line((x2-dx,y2-dy), (x2+dx,y2+dy), style), label(at, text, "measure")]

    def window(self, item):
        box = self.box(item["box"])
        x, y, w, h = box
        start, end = ((x, y+h/2), (x+w, y+h/2)) if item["axis"] == 0 else ((x+w/2, y), (x+w/2, y+h))
        return [rect(box, "window"), line(start, end, "glass")]

    def door(self, item):
        start, end = (self.point(p) for p in item["span"])
        kind = item.get("kind", "swing" if "hinge" in item else "opening")
        parts = [line(start, end, "threshold")]
        if kind == "swing":
            hinge = item["hinge"]
            points = [self.point(tuple(v + d * item["radius"] for v, d in zip(hinge, item[key])))
                      for key in ("closed", "opened")]
            (cx, cy), (ox, oy) = points
            hx, hy = self.point(hinge)
            rx = max(abs(cx-hx), abs(ox-hx))
            ry = max(abs(cy-hy), abs(oy-hy))
            clockwise = int((cx-hx)*(oy-hy)-(cy-hy)*(ox-hx) > 0)
            arc = f"M {fmt(cx)} {fmt(cy)} A {fmt(rx)} {fmt(ry)} 0 0 {clockwise} {fmt(ox)} {fmt(oy)}"
            parts.extend([f'<path class="swing" d="{arc} L {fmt(hx)} {fmt(hy)} Z"/>',
                          f'<path class="arc" d="{arc}"/>', line((hx, hy), (ox, oy), "leaf")])
        elif kind in {"sliding", "glazing"}:
            css = "slide" if kind == "sliding" else "glass"
            shift = (1.4, 0) if start[0] == end[0] else (0, 1.4)
            shifted = [tuple(v + d for v, d in zip(p, shift)) for p in (start, end)]
            mid = tuple((a + b) / 2 for a, b in zip(start, end))
            parts.extend([line(start, mid if kind == "sliding" else end, css), line(*shifted, css)])
        return parts

    def furniture_symbol(self, item):
        x, y, w, h = self.box(item["box"])
        body = [rect((x, y, w, h), item["kind"], 'rx=".95"')]
        if item["kind"] == "bed":
            head = item.get("head", "west")
            if head in ("west", "east"):
                pillow_x = x + w * (.78 if head == "east" else .06)
                pillows = [(pillow_x, y + h * at, w * .16, h * .31) for at in (.13, .56)]
            else:
                pillow_y = y + h * (.78 if head == "south" else .06)
                pillows = [(x + w * at, pillow_y, w * .31, h * .16) for at in (.13, .56)]
            body.extend(rect(pillow, "pillow", 'rx=".8"') for pillow in pillows)
        if item["label"]:
            body.append(label((x+w/2, y+h/2), item["label"], "f-label"))
        return body

    def room_kind(self, room):
        key = room["id"]
        if key.startswith(("bed", "flex", "master")):
            return "private"
        if key.startswith(("bath", "kitchen", "utility")):
            return "service"
        if key.startswith("balcony"):
            return "outside"
        return "public"

    def pulled_chairs(self):
        for item in self.furniture:
            if "pull" in item:
                x, y, w, h = self.box(item["box"])
                dx, dy = item["pull"]
                yield x + dx/PAPER_UNIT, y + dy/PAPER_UNIT, w, h

    def bypass_result(self, width_mm, feature_padding_px=1.5):
        """Sweep a square through the new public bypass with all four chairs pulled."""
        route = next(route for route in self.scheme["routes"] if route.get("bypass_trial"))
        obstacles = [self.box(wall["box"]) for wall in self.walls if wall["status"] != "remove"]
        obstacles.extend(self.box(item["box"]) for item in self.furniture)
        obstacles.extend(self.pulled_chairs())
        for item in self.furniture:
            if use_depth := item.get("use_east_mm"):
                x, y, w, h = self.box(item["box"])
                obstacles.append((x+w, y, use_depth/PAPER_UNIT, h))
        for feature in self.features:
            (x1, y1), (x2, y2) = feature["span"]
            padding = feature_padding_px
            footprint = (min(x1, x2) - padding, min(y1, y2) - padding,
                         abs(x2 - x1) + 2*padding, abs(y2 - y1) + 2*padding)
            obstacles.append(self.box(footprint))
        points = [self.point(point) for point in route["points"]]
        return not any(overlap(swept, obstacle)
                       for swept in movement_boxes(points, width_mm/PAPER_UNIT) for obstacle in obstacles)

    def svg(self, letter):
        title = f"R04 / {letter}　{self.scheme['title']}"
        s = [
            '<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" '
            'viewBox="-28 -50 600 424.285714" role="img" aria-labelledby="sheet-title sheet-desc">',
            f'<title id="sheet-title">{esc(title)}</title>',
            f'<desc id="sheet-desc">{esc(self.scheme["summary"])}</desc>',
            f'<style>{STYLES}</style>', rect((-28, -50, 600, 424.285714), "paper"),
            label((-8, -30), title, "title"),
            label((-8, -20), "162 户型概念比选　/　A3 原尺寸打印 1∶50　/　尺寸单位 mm", "subtitle"),
            line((-8, -15), (553, -15), "rule"),
        ]
        for room in self.rooms:
            css = room.get("kind", self.room_kind(room))
            s.extend(rect(self.box(box), f"floor {css}") for box in room["floor"])
            s.extend(rect(self.box(box), "bay") for box in room.get("nonwalking", []))
        for route in self.scheme["routes"]:
            pts = [self.point(p) for p in route["points"]]
            path = " ".join(f"{fmt(x)},{fmt(y)}" for x, y in pts)
            css = "restricted" if route.get("restricted") else "route"
            s.append(f'<polyline points="{path}" class="{css}"/>')
            x, y = pts[-1]
            s.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="1.45" class="route-end"/>')
        for wall in self.walls:
            x, y, w, h = self.box(wall["box"])
            s.append(f'<g><title>{esc(wall["id"])}</title>{rect((x,y,w,h), wall["status"])}</g>')
            if "label_at" in wall:
                s.append(label(self.point(wall["label_at"]), wall["id"], "tag"))
        for window in self.windows:
            s.extend(self.window(window))
        s.extend(rect(box, "pulled", 'rx=".95"') for box in self.pulled_chairs())
        for furniture in self.furniture + ORIGINAL_FIXTURES:
            s.extend(self.furniture_symbol(furniture))
        for door in self.doors:
            s.extend(self.door(door))
            if "label_at" in door:
                s.append(label(self.point(door["label_at"]), door["id"], "tag"))
        for feature in self.features:
            s.append(line(*(self.point(p) for p in feature["span"]), "feature"))
            start, end = feature["span"]
            at = feature.get("label_at", ((start[0]+end[0])/2, (start[1]+end[1])/2+5))
            s.append(label(self.point(at), feature["id"], "tag"))
        for room in self.rooms:
            s.append(label(self.point(room["label_at"]), room["name"], "room"))
        for dim in self.scheme["dimensions"]:
            at = self.point(dim["label_at"]) if "label_at" in dim else None
            s.extend(self.dimension(*(self.point(p) for p in dim["line"]), dim["label"], at))
        x_axis, y_axis = (self.source["axes"][key] for key in ("x", "y"))
        x_marks = [self.x(p) for p in x_axis["pixels"]]
        y_marks = [self.y(p) for p in y_axis["pixels"]]
        for (first, last), mm in zip(pairwise(x_marks), x_axis["segments_mm"]):
            s.extend(self.dimension((first,-5), (last,-5), str(mm), style="source-dim"))
        for (first, last), mm in zip(pairwise(y_marks), y_axis["segments_mm"]):
            s.extend(self.dimension((451,first), (451,last), str(mm), style="source-dim"))
        return "\n".join(s + sheet_legend() + ["</svg>", ""])

    def area_summary(self):
        """Net geometric floor area, subtracting wall footprints from the room union."""
        floors = [(room["name"], rect_bounds(self.box(box))) for room in self.rooms
                  if not room["id"].startswith("balcony") for box in room["floor"]]
        solid = [rect_bounds(self.box(wall["box"])) for wall in self.walls if wall["status"] != "remove"]
        bounds = [box for _, box in floors] + solid
        xs = sorted({v for x1, _, x2, _ in bounds for v in (x1,x2)})
        ys = sorted({v for _, y1, _, y2 in bounds for v in (y1,y2)})
        areas = defaultdict(float)
        for x1, x2 in pairwise(xs):
            for y1, y2 in pairwise(ys):
                x, y = (x1+x2)/2, (y1+y2)/2
                if any(a < x < c and b < y < d for a,b,c,d in solid):
                    continue
                use = next((name for name,(a,b,c,d) in floors if a < x < c and b < y < d), None)
                if use is not None:
                    areas[use] += (x2-x1)*(y2-y1)*PAPER_UNIT**2 / 1_000_000
        return areas


# Approximate locations read from the source raster. Shapes stay inside the original wet rooms.
ORIGINAL_FIXTURES = [
    {"label":"洁具", "kind":"fixture", "box":[369,335,12,15]},
    {"label":"洁具", "kind":"fixture", "box":[471,205,13,13]},
]


def sheet_legend():
    s = [line((470, 8), (470, 296), "rule"),
         label((483, 18), "图例", "aside-title")]
    entries = [("retain", "粗线墙 · 保留"), ("adjustable", "细线墙 · 原位保留"),
               ("remove", "拟拆／拟退门扇"), ("new", "新建隔墙"),
               ("verify", "待核墙段／构件"), ("window", "原窗／玻璃边界")]
    for i, (css, name) in enumerate(entries):
        y = 29 + i * 10
        s.extend([rect((483, y-2.4, 12, 3.7), css), label((500, y+.8), name, "aside")])
    for i, (css, name) in enumerate((("route", "日常通行示意"), ("restricted", "有限制／待复尺"))):
        y = 92 + i * 10
        s.extend([line((483,y), (495,y), css), label((500,y+1), name, "aside")])
    s.extend([label((483, 127), "尺寸与使用", "aside-title"),
              label((483, 138), "外侧尺寸链取自原图。", "aside"),
              label((483, 147), "≈ 为按转绘的估算。", "aside"),
              label((483, 156), "门框、门扇、五金与", "aside"),
              label((483, 165), "构件落地范围需复尺。", "aside"),
              label((483, 178), "新主路目标 ≥900 mm", "aside"),
              label((483, 187), "新常用门净宽 ≥800 mm", "aside"),
              label((483, 200), "椅边虚线为外移 450 mm。", "aside"),
              '<path class="north" d="M 504 220 L 500 230 L 504 227 L 508 230 Z"/>',
              label((504, 237), "北", "tag")])
    x, y = 483, 268
    for i in range(4):
        s.append(f'<rect x="{fmt(x + i*500/PAPER_UNIT)}" y="{y}" width="{fmt(500/PAPER_UNIT)}" '
                 f'height="2.4" fill="{"#2e5f51" if i % 2 == 0 else "#fcfbf7"}" stroke="#2e5f51" stroke-width=".45"/>')
    for distance, name in ((0,"0"), (1000,"1"), (2000,"2 m")):
        s.append(label((x + distance/PAPER_UNIT, y+7), name, "measure"))
    s.extend([line((-8, 318), (553, 318), "rule"),
              label((-8, 330), "概念图供比选。原洞口、设备位置、图面估算与现场复尺条件见 R04 方案册。", "foot"),
              label((-8, 340), "原图轴段分别校准；保留原阳台边界、厨卫位置和粗线墙洞口。", "foot")])
    return s


CHECKS = [
    ("bedrooms", "入户 → 两间常住卧室"),
    ("flex", "入户 → 可关门多功能房"),
    ("bathrooms", "入户 → 两间卫生间"),
    ("balcony", "入户 → 阳台"),
    ("circulation", "专用短廊与共享通行"),
    ("bypass", "U1 西绕模板"),
    ("dining", "四人就餐与端菜"),
    ("doors", "开门与开柜同时使用"),
    ("moving", "家具搬运"),
    ("kitchen_form", "厨房形式"),
    ("kitchen", "厨房操作与家政"),
    ("area", "有效使用面积"),
    ("light", "自然采光"),
    ("privacy", "卧室私密性"),
    ("work", "工程改动量"),
    ("condition", "进入深化的条件"),
]


def table(headers, rows):
    headings = "".join(f'<th scope="col">{esc(h)}</th>' for h in headers)
    contents = "\n".join(
        f'<tr><th scope="row">{esc(key)}</th>' + "".join(f"<td>{esc(value)}</td>" for value in values) + "</tr>"
        for key, *values in rows
    )
    return f'<div class="table-scroll"><table><thead><tr>{headings}</tr></thead><tbody>{contents}</tbody></table></div>'


def area_text(plan):
    areas = plan.area_summary()
    keys = {room["name"]: room["id"] for room in plan.rooms}
    detail = "，".join(f"{name} {area:.1f}" for name, area in areas.items()
                      if keys[name].startswith(("bed", "master", "flex", "short", "east-public", "living", "hall")))
    return f"室内合计约 {sum(areas.values()):.1f} m²。{detail} m²。"


def bypass_text(plan):
    result = "可通过" if plan.bypass_result(900) else "受阻"
    wider = "仍可通过" if plan.bypass_result(900, feature_padding_px=3) else "受阻"
    use_space = "书柜、长凳前各留 450 mm 使用深度。" if any(item.get("use_east_mm") for item in plan.furniture) else ""
    return (f"900 mm 方形模板{result}。U1、U2 按图线各向外加 1.5 像素，四椅外移 450 mm。{use_space}"
            f"落地外廓改按各向外加 3 像素时，模板{wider}。测段在 D09 北侧至 E01 东侧。")


def drawing_section(letter, plan):
    href = f"../drawings/r04-{letter.lower()}.svg"
    notes = "".join(f"<li>{esc(note)}</li>" for note in plan.scheme["notes"])
    return f"""
    <section id="scheme-{letter.lower()}" class="plan-section" aria-labelledby="title-{letter.lower()}">
      <div class="section-head">
        <h2 id="title-{letter.lower()}">{letter} · {esc(plan.scheme['title'])}</h2>
        <a href="{href}">打开可缩放图纸 ↗</a>
      </div>
      <p>{esc(plan.scheme['summary'])}</p>
      <figure>
        <a href="{href}"><img src="{href}" alt="R04 {letter} 方案带尺寸平面图，标出墙体、门窗、家具、厨卫设备和通行路线"></a>
        <figcaption>A3 原尺寸打印，比例 1∶50。缩放查看时以图上尺寸和比例尺为准。</figcaption>
      </figure>
      <ul>{notes}</ul>
    </section>"""


def booklet(source, plans):
    source_notes = "".join(f"<li>{esc(note)}</li>" for note in source["source_notes"])
    opening_rows = [(
        item["id"] + " · " + item["name"],
        f"≈ {item['span_mm']} mm" if item.get("span_mm") else "待复尺",
        f"≈ {item['clear_mm']} mm" if item.get("clear_mm") else "见限制",
        item["note"],
    ) for item in source["openings"]]
    comparison = []
    for key, name in CHECKS:
        if key == "bypass":
            values = [bypass_text(plan) for plan in plans.values()]
        elif key == "area":
            values = [area_text(plan) for plan in plans.values()]
        else:
            values = [plan.scheme["checks"][key] for plan in plans.values()]
        comparison.append((name, *values))
    headings = ["检查项", "A · 西侧客餐厅", "B · 东侧餐厨", "C · 全电开放厨房"]
    links = "".join(f'<a href="#scheme-{letter.lower()}">{letter} 方案</a>' for letter in plans)
    drawings = "".join(drawing_section(letter, plan) for letter, plan in plans.items())
    r03_href = quote("方案册.html")
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="162 户型 R04 概念比选，含 A、B、C 同比例平面图、原洞口复核和使用情景比较。">
  <title>162 户型 R04 · 概念方案册</title>
  <style>
    :root {{color-scheme:light;--paper:#f7f6ef;--sheet:#fcfbf7;--ink:#253630;--muted:#53685e;--edge:#ccd7c9;--link:#246a56}}
    *,*::before,*::after {{box-sizing:border-box}}
    body {{margin:0;background:var(--paper);color:var(--ink);font:16px/1.65 "Microsoft YaHei","Noto Sans CJK SC","PingFang SC",sans-serif}}
    a {{color:var(--link);text-underline-offset:.2em}} a:focus-visible {{outline:2px solid var(--link);outline-offset:4px}}
    header,main,footer {{max-width:1280px;margin:auto;padding-inline:clamp(1rem,4.5vw,4rem)}}
    header {{padding-block:1.75rem 1.5rem}}
    nav {{display:flex;flex-wrap:wrap;gap:.4rem 1.2rem;padding-bottom:.75rem;border-bottom:1px solid var(--edge);font-size:.9rem}}
    h1 {{font-size:clamp(2rem,5vw,3.8rem);line-height:1.15;letter-spacing:-.04em;margin:.85rem 0 .6rem}}
    h2 {{font-size:clamp(1.25rem,3vw,1.7rem);margin:0 0 .55rem}} p {{margin:.4rem 0 .85rem}}
    section {{border-top:1px solid var(--edge);padding:1.75rem 0}}
    .section-head {{display:flex;align-items:baseline;justify-content:space-between;gap:.3rem 1rem;flex-wrap:wrap}}
    figure {{margin:1.1rem 0 .85rem}} img {{display:block;width:100%;height:auto;border:1px solid var(--edge);background:var(--sheet)}}
    figcaption,.muted,footer {{color:var(--muted);font-size:.9rem}} figcaption {{margin-top:.45rem}}
    ul,ol {{padding-left:1.4rem;margin:.6rem 0}} li {{padding:.2rem 0}}
    .table-scroll {{overflow-x:auto}} table {{width:100%;border-collapse:collapse;background:var(--sheet);font-size:.92rem}}
    th,td {{vertical-align:top;text-align:left;padding:.65rem .7rem;border-bottom:1px solid var(--edge)}}
    thead th {{background:#e4ede4}} tbody th {{min-width:8rem;width:18%;font-weight:650}}
    #compare td {{width:27.33%}} #source td:nth-child(2),#source td:nth-child(3) {{white-space:nowrap}}
    footer {{padding-block:1rem 2rem}}
    @media(max-width:840px) {{#compare table {{min-width:760px}}}}
    @media(max-width:650px) {{table {{min-width:590px}}}}
    @media print {{body {{background:white}} nav,footer,.section-head a {{display:none}} figure,tr {{break-inside:avoid}} .table-scroll {{overflow:visible}}}}
  </style>
</head>
<body>
  <header>
    <nav aria-label="方案册目录">
      {links}<a href="#compare">使用比较</a>
      <a href="#source">底图复核</a><a href="#field">现场复尺</a><a href="{r03_href}">R03 方案册</a>
    </nav>
    <h1>162 户型 R04 概念比选</h1>
    <p>三个方案均设两间常住卧室、一间可关门的多功能房和一间主厨房，两个原卫生间均由公共空间进入。A、B 保留可关门的厨房，C 为全电开放厨房。</p>
    <p><strong>C 把东侧通行并入家庭活动区。</strong> 两间常住卧室移至西侧，原 C 北侧保留为可关门多功能房。A 以独立短廊连接东侧主卧，B 把东侧通行并入餐厅。三案均须复核 U1 西绕转角。</p>
  </header>
  <main>{drawings}
    <section id="compare">
      <h2>同一使用情景比较</h2>
      <p>以门厅为起点，按单人通过、四把餐椅就餐外移、指定门扇和柜门开启、拆装家具搬运分别试摆。新主路按连续净宽 900 mm、新常用门按成品净宽 800 mm 控制。各局部净宽按图示障碍估算，整条路线以门口、转角和使用占位中的最窄处为限。</p>
      {table(headings, comparison)}
      <p class="muted">面积按同一校准底图的各区内边计算，扣墙体占地、凸窗台与阳台，含可放家具的地面。按 0.1 m² 示意，局部归属以图示隔墙为界，复尺后重算。</p>
    </section>
    <section id="source">
      <h2>原图校核与保留洞口</h2>
      <ul>{source_notes}</ul>
      <p>图示洞宽由原图像素经分段尺寸校准后取约值。估算成品净宽对有门扇的旧洞口预扣约 70–90 mm 作为框与门扇占位，实际由框、门叶、门柄和可保持开度决定。</p>
      {table(['原洞口', '图示洞宽', '估算净宽', '连段限制与复尺'], opening_rows)}
      <p><a href="../reference/original-floor-plan.jpg">查看原始户型图</a> · <a href="../reports/feasibility.md">R03 门洞及走线基线</a></p>
    </section>
    <section id="field">
      <h2>深化前复尺</h2>
      <ol>
        <li>核 U1、U2 的底标高、厚度、两端与地面投影。用 900 mm 通行模板试走 A 的独立短廊、B 的餐区和 C 的家庭活动区。C 同时复核书柜与长凳的使用范围。</li>
        <li>量 D03、E01、E02、D08、D09、D10、D11 的上下及把手高度净宽，按实际开度逐扇测试，记录窄口、地面高差和家具搬运的转身空间。C 单独实测 D03 退扇后的框内净口。核 D04 的隔断与门槛及东侧阳台实际开启位置。</li>
        <li>核两处原厨房的排水、烟道、进气点、燃气表和设备开门面。确认排水坡度及接点后定洗衣机位。保留原厨卫防水区域及阳台连接墙垛。</li>
        <li>C 按选定电磁灶、烤箱等设备的负荷核配电容量与分路，核原厨 A 的排烟接驳和补风。如果原燃气设施涉及停用或调整，向当地燃气服务单位确认办理方式。</li>
        <li>核结构资料与现场墙、柱、门洞后确认拟拆范围。中国大陆住宅情景下，阳台连接处的砖或混凝土墙体原位保留，厨房和卫生间布置限于原防水区域，燃气设施调整按所在地要求核准。图纸用于方案比选。</li>
      </ol>
      <p><a href="https://www.mohurd.gov.cn/gongkai/zc/wjk/art/2023/art_17339_775528.html">住建部《住宅室内装饰装修管理办法》第五、六、八条</a></p>
    </section>
  </main>
  <footer><a href="../README.md">162furnish 项目资料</a></footer>
</body>
</html>
"""


def open_kitchen_variant(base, changes):
    reused = set(changes["reuse_base_furniture"])
    furniture = [item for item in base["furniture"] if item.get("id") in reused]
    return {
        **base,
        **changes,
        "rooms": Plan.merge(base["rooms"], changes["rooms"]),
        "walls": Plan.merge(base["walls"], changes["walls"]),
        "doors": Plan.merge(base["doors"], changes["doors"], changes["hide_doors"]),
        "furniture": furniture + changes["furniture"],
        "routes": Plan.merge(base["routes"], changes["routes"], changes["hide_routes"]),
        "checks": {**base["checks"], **changes["checks"]},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check whether the committed outputs are current")
    args = parser.parse_args()
    model = read_data("layout")
    source = read_data("r04-source")
    a = read_data("r04-a")
    b = read_data("r04-b")
    schemes = {"A": a, "B": b, "C": open_kitchen_variant(b, read_data("r04-c"))}
    plans = {letter: Plan(model, source, scheme) for letter, scheme in schemes.items()}
    outputs = {
        ROOT / f"drawings/r04-{letter.lower()}.svg": plan.svg(letter) for letter, plan in plans.items()
    }
    outputs[ROOT / "docs/R04概念方案册.html"] = booklet(source, plans)
    stale = []
    for path, content in outputs.items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                stale.append(path.relative_to(ROOT).as_posix())
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
    if stale:
        parser.exit(1, "R04 outputs need rebuilding: " + ", ".join(stale) + "\n")


if __name__ == "__main__":
    main()
