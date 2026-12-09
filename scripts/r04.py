"""Generate the furniture drawings, equipment sheets and offline booklet for R04-C."""

import argparse
import html
import json
from bisect import bisect_right
from itertools import accumulate, pairwise
from pathlib import Path

from geometry import rect_bounds


ROOT = Path(__file__).resolve().parents[1]
PAPER_UNIT = 35  # Each drawing unit represents 35 real mm and 0.7 mm at 1:50.


def read_data(name):
    return json.loads((ROOT / "data" / f"{name}.json").read_text(encoding="utf-8"))


def fmt(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def esc(value):
    return html.escape(str(value), quote=True)


def rect(box, css, extra=""):
    x, y, width, height = (fmt(value) for value in box)
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" class="{css}" {extra}/>'


def line(start, end, css):
    x1, y1 = (fmt(value) for value in start)
    x2, y2 = (fmt(value) for value in end)
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="{css}"/>'


def label(position, string, css):
    x, y = (fmt(value) for value in position)
    return f'<text x="{x}" y="{y}" class="{css}">{esc(string)}</text>'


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
    def __init__(self, source, scheme):
        self.source = source
        self.scheme = scheme
        self.x = axis(source["axes"]["x"])
        self.y = axis(source["axes"]["y"])
        self.rooms = scheme["rooms"]
        self.walls = scheme["walls"]
        self.windows = scheme["windows"]
        self.doors = scheme["doors"]
        self.features = scheme["features"]
        self.furniture = scheme["furniture"]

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
        name = item["label"] if item["kind"] == "fixture" else item["id"]
        if name:
            body.append(label((x+w/2, y+h/2), name, "f-label"))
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


def load_plan():
    return Plan(read_data("r04-source"), read_data("r04-c"))


def write_outputs(parser, check, outputs):
    stale = []
    for name, content in outputs.items():
        path = ROOT / name
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                stale.append(name)
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
    if stale:
        parser.exit(1, "R04-C outputs need rebuilding: " + ", ".join(stale) + "\n")
    print(f"R04-C: {len(outputs)} outputs {'checked' if check else 'generated'}")


def booklet(plan):
    field_link = "R04-C复尺记录.html"
    layout = "../drawings/r04-c-a3-measured.svg"
    details = "../drawings/r04-c-details.svg"
    notes = "\n".join(f"<li>{esc(note)}</li>" for note in plan.scheme["notes"])
    source_notes = "\n".join(f"<li>{esc(note)}</li>" for note in plan.source["source_notes"])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="162 户型方案 C 家具与电器深化资料及现场复尺。">
  <title>162 户型 · 方案 C 家具与电器深化</title>
  <style>
    :root {{color-scheme:light;--paper:#f7f6ef;--sheet:#fcfbf7;--ink:#253630;--muted:#53685e;--edge:#ccd7c9;--link:#246a56}}
    *,*::before,*::after {{box-sizing:border-box}}
    body {{margin:0;background:var(--paper);color:var(--ink);font:16px/1.65 "Microsoft YaHei","Noto Sans CJK SC","PingFang SC",sans-serif}}
    a {{color:var(--link);text-underline-offset:.2em}}
    a:focus-visible {{outline:2px solid var(--link);outline-offset:4px}}
    header,main,footer {{max-width:1200px;margin:auto;padding-inline:clamp(1rem,4.5vw,4rem)}}
    header {{padding-block:1.75rem 1rem}}
    nav {{display:flex;flex-wrap:wrap;gap:.45rem 1.4rem;padding-bottom:.75rem;border-bottom:1px solid var(--edge)}}
    h1 {{font-size:clamp(1.8rem,5vw,3.3rem);line-height:1.2;margin:1.25rem 0 .65rem}}
    h2 {{font-size:clamp(1.25rem,3vw,1.65rem);margin:0 0 .55rem}}
    p {{margin:.45rem 0 .85rem}}
    section {{border-top:1px solid var(--edge);padding:1.55rem 0}}
    figure {{margin:1rem 0}}
    img {{display:block;width:100%;height:auto;border:1px solid var(--edge);background:var(--sheet)}}
    figcaption,footer {{color:var(--muted);font-size:.9rem}}
    figcaption {{margin-top:.45rem}}
    ul,ol {{padding-left:1.5rem;margin:.6rem 0}}
    li {{padding:.2rem 0}}
    footer {{padding-block:.8rem 2rem}}
    @media print {{body {{background:white}} nav,footer {{display:none}} figure {{break-inside:avoid}}}}
  </style>
</head>
<body>
  <header>
    <nav aria-label="方案册目录">
      <a href="#layout">家具与通行</a>
      <a href="#equipment">排柜与设备</a>
      <a href="#field">现场复尺</a>
      <a href="#source">底图校准</a>
    </nav>
    <h1>方案 C · 家具与电器深化</h1>
    <p>{esc(plan.scheme["summary"])}</p>
    <p>尺寸用于图面试排。采购与定版依据现场复尺和拟选产品安装图。</p>
  </header>
  <main>
    <section id="layout">
      <h2>家具定位与通行</h2>
      <figure>
        <a href="{layout}"><img src="{layout}" alt="方案 C 的 A3 家具定位与通行图，含墙体、门窗、家具编号与使用占位"></a>
        <figcaption>A3 原尺寸打印，比例 1∶50，尺寸单位 mm。</figcaption>
      </figure>
      <ul>
        <li><a href="{layout}">打开 A3 家具定位与通行图</a></li>
        <li><a href="{details}">打开 E01、D03 与多功能房局部放样图</a></li>
        <li><a href="../tables/r04-c-dimensions.csv" download>下载家具与电器选型尺寸表</a></li>
      </ul>
      <ul>{notes}</ul>
    </section>
    <section id="equipment">
      <h2>西厨排柜与东家政</h2>
      <ul>
        <li><a href="../drawings/r04-c-west-kitchen.svg">西厨排柜立面及设备点位图</a></li>
        <li><a href="../drawings/r04-c-east-laundry.svg">东家政设备点位图</a></li>
        <li><a href="../drawings/r04-c-equipment.svg">设备点位总览</a></li>
      </ul>
      <p>优先核西墙可用长度、W49 及 D03 转角。两份安装图均允许时，烤箱试排在电磁灶下。独立烤箱柜须先核西墙可加长范围。两种摆法均受阻时，保留 600 mm 洗碗机需求，记录冲突并暂停相关柜体与设备下单。</p>
    </section>
    <section id="field">
      <h2>现场复尺与定版</h2>
      <p><a href="{field_link}">打开 C 专用复尺记录</a> · <a href="../tables/r04-c-photo-index.csv" download>下载照片索引</a></p>
      <ol>
        <li>以门厅两面固定墙为基准复核 W49、原门洞和西厨可用台面长度。分记 D03、D09 现状净宽及保留原框退扇后的估算净口，E01 成品净口按约 950 mm 单独复核。</li>
        <li>保留书柜与长凳使用带，在 D09 内侧家庭活动区用 900 × 900 mm 方形模板连续试走至 E01，D09 净口与模板路线分别判读。核多功能房推拉门 800 mm 成品净宽，并试走沙发床展开后的路线。四椅各外拉 450 mm 后复走西厅横穿段及 D03 端菜路线。按包装外廓核冰箱、洗碗机、洗衣机及两床床垫搬入。</li>
        <li>用拟选设备安装图复核开门、操作与检修空间。由机电专业人员确认给排水、同时负荷与分路、排烟补风和东家政接口。试走受阻时先调整桌位、可移动家具或柜深，再复测。</li>
        <li>试走、搬运与机电复核通过后，由业主确认使用和收纳布置，再由设计师定版。</li>
      </ol>
    </section>
    <section id="source">
      <h2>底图校准</h2>
      <ul>{source_notes}</ul>
      <p><a href="../reference/original-floor-plan.jpg">原始户型图</a></p>
    </section>
  </main>
  <footer><a href="../README.md">162furnish 项目资料</a></footer>
</body>
</html>
"""


def main():
    from r04_equipment import outputs as equipment_outputs
    from r04_measured import outputs as measured_outputs
    from r04_schedule import outputs as schedule_outputs

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check whether the R04-C outputs are current")
    args = parser.parse_args()
    plan = load_plan()
    write_outputs(parser, args.check, {
        **measured_outputs(plan),
        **equipment_outputs(plan),
        **schedule_outputs(plan),
        "docs/方案册.html": booklet(plan),
    })


if __name__ == "__main__":
    main()
