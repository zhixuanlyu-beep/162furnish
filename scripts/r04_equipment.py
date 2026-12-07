"""Build the R04-C kitchen and laundry equipment point sheet.

The drawing uses the same calibrated source axes as the concept plan. Appliance
footprints come from data/r04-c.json. Service points without a surveyed position
remain targets and are shown in the confirmation schedule, never as measured
coordinates.
"""

import argparse
from pathlib import Path

from r04 import Plan, open_kitchen_variant, read_data
from rebuild import esc, fmt, label, line, rect


ROOT = Path(__file__).resolve().parents[1]


STYLES = """
  text {font: 4.15px 'Microsoft YaHei','Noto Sans CJK SC','PingFang SC',sans-serif; fill:#253630}
  .paper {fill:#fcfbf7} .rule {stroke:#c7d1c7;stroke-width:.55}
  .title {font-size:12px;font-weight:700} .subtitle {font-size:5px;fill:#4a625a}
  .floor {fill:#f0eee4} .service {fill:#e5edf0} .public {fill:#edf1e6}
  .wet-zone {fill:#dceaf1;stroke:#8aabb8;stroke-width:.55;stroke-dasharray:2.2 1.4}
  .retain {fill:#34443e} .adjustable {fill:#62746b} .new {fill:#216e60}
  .remove {fill:#fff2ec;stroke:#b25038;stroke-width:.8;stroke-dasharray:2.6 1.6}
  .verify {fill:#ffe8b7;stroke:#9c681b;stroke-width:.75;stroke-dasharray:2.6 1.4}
  .feature {stroke:#9c681b;stroke-width:1.25;stroke-dasharray:3 2}
  .window {fill:#d5eaf2;stroke:#347790;stroke-width:.65} .glass {stroke:#41879c;stroke-width:.65}
  .appliance {fill:#f6fbfc;stroke:#3f7488;stroke-width:.7}
  .counter {fill:#e1edf0;stroke:#5e8997;stroke-width:.65}
  .storage {fill:#d9e5db;stroke:#678170;stroke-width:.62}
  .threshold {stroke:#42645b;stroke-width:.6;stroke-dasharray:1.5 1.1}
  .swing {fill:#b7d5c7;fill-opacity:.22}
  .leaf,.slide {fill:none;stroke:#356f61;stroke-width:1;stroke-linecap:round}
  .arc {fill:none;stroke:#597b70;stroke-width:.65;stroke-dasharray:2 1.3}
  .service-point {fill:#fcfbf7;stroke:#9c681b;stroke-width:.8;stroke-dasharray:1.6 1.1}
  .service-target {fill:none;stroke:#9c681b;stroke-width:.65;stroke-dasharray:1.3 .9}
  .work-zone {fill:#eef4e9;stroke:#77956b;stroke-width:.55;stroke-dasharray:2.4 1.5}
  .appliance-label {font-size:3.65px;text-anchor:middle;dominant-baseline:middle;paint-order:stroke;stroke:#fcfbf7;stroke-width:1.15}
  .room {font-size:6px;font-weight:700;text-anchor:middle;dominant-baseline:middle;paint-order:stroke;stroke:#fcfbf7;stroke-width:1.4}
  .tag,.measure {font-size:3.9px;text-anchor:middle;dominant-baseline:middle;paint-order:stroke;stroke:#fcfbf7;stroke-width:1.35}
  .tag {fill:#81551e;font-weight:700} .measure {fill:#714d26}
  .dim {stroke:#9b7d57;stroke-width:.55}
  .aside-title {font-size:5.2px;font-weight:700} .aside {font-size:4.15px}
  .table-head {font-size:3.8px;font-weight:700} .table {font-size:3.55px}
  .north {fill:#2e5f51} .foot {font-size:4.25px;fill:#4e645c}
"""



class EquipmentSheet:
    """Equipment-only notation layered on the calibrated C plan geometry."""

    def __init__(self, model, source, base_scheme, changes):
        self.scheme = open_kitchen_variant(base_scheme, changes)
        self.plan = Plan(model, source, self.scheme)
        self.point = self.plan.point
        self.box = self.plan.box
        self.dimension = self.plan.dimension

    def appliance(self, item, number, note=None):
        box = self.box(item["box"])
        x, y, width, height = box
        parts = [
            f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(width)}" height="{fmt(height)}" class="appliance" rx=".6" />',
            label((x + width / 2, y + height / 2), number, "appliance-label"),
        ]
        if note:
            parts.append(f'<title>{esc(note)}</title>')
        return parts

    def svg(self):
        scheme = self.scheme
        furniture = {item["label"]: item for item in scheme["furniture"] if item["label"]}

        parts = [
            '<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" '
            'viewBox="-28 -50 700 495" role="img" aria-labelledby="sheet-title sheet-desc">',
            '<title id="sheet-title">R04 / C · 厨房与家政设备点位</title>',
            '<desc id="sheet-desc">C 方案西侧全电开放厨房与东侧原厨 B 家政洗衣区的设备点位、服务点目标与现场确认表。设备与水电点位按方案基线绘制，服务点坐标待现场复尺。</desc>',
            f'<style>{STYLES}</style>',
            rect((-28, -50, 700, 495), "paper"),
            label((-8, -30), "R04 / C · 厨房与家政设备点位", "title"),
            label((-8, -20), "162 户型 · 方案基线点位图 · 尺寸单位 mm · 服务点坐标待复尺", "subtitle"),
            line((-8, -15), (653, -15), "rule"),
        ]

        # Room fills remain subdued so equipment and service targets read first.
        for room_id, css in (("kitchen-a", "service"), ("kitchen-b", "service")):
            room = next(item for item in self.plan.rooms if item["id"] == room_id)
            for floor in room["floor"]:
                parts.append(rect(self.box(floor), f"floor {css}"))
        parts.append(rect(self.box([277, 82, 43, 117]), "wet-zone"))
        parts.append(rect(self.box([439, 82, 47, 84]), "wet-zone"))

        # Show the areas for checking appliance access and standing room.
        parts.append(rect(self.box([295.1, 114, 24.9, 60]), "work-zone", 'rx=".5"'))
        parts.append(rect(self.box([440, 97, 27.5, 65]), "work-zone", 'rx=".5"'))

        for wall in self.plan.walls:
            parts.append(rect(self.box(wall["box"]), wall["status"]))
            if "label_at" in wall and wall["id"] != "W49":
                parts.append(label(self.point(wall["label_at"]), wall["id"], "tag"))
        for window in self.plan.windows:
            parts.extend(self.plan.window(window))
        for door in self.plan.doors:
            parts.extend(self.plan.door(door))
            if "label_at" in door:
                parts.append(label(self.point(door["label_at"]), door["id"], "tag"))

        for feature in self.plan.features:
            parts.append(line(*(self.point(point) for point in feature["span"]), "feature"))
            parts.append(label(self.point(feature["label_at"]), feature["id"], "tag"))

        # West kitchen counter, appliances, and refrigerator in the adjacent dry area.
        counter = furniture["落台"]
        counter_box = self.box([278, 104, 17.1, 62.86])
        parts.append(f'<rect x="{fmt(counter_box[0])}" y="{fmt(counter_box[1])}" width="{fmt(counter_box[2])}" height="{fmt(counter_box[3])}" class="counter" rx=".65" />')
        parts.extend(self.appliance(furniture["水槽"], "A01", "Baseline: sink in west wet-zone counter"))
        parts.extend(self.appliance(furniture["电烤箱"], "A02", "Baseline: built-in electric oven under counter"))
        parts.extend(self.appliance(furniture["电磁灶"], "A03", "Baseline: induction hob under hood"))
        counter_box = self.box(counter["box"])
        parts.append(f'<rect x="{fmt(counter_box[0])}" y="{fmt(counter_box[1])}" width="{fmt(counter_box[2])}" height="{fmt(counter_box[3])}" class="counter" rx=".5" />')
        parts.append(label(self.point((286.5, 169.5)), "落台", "appliance-label"))
        fridge = furniture["冰箱"]
        parts.extend(self.appliance(fridge, "A04", "Baseline: refrigerator in dry dining zone"))
        # Refrigerator door swing target, not a measured installation clearance.
        fridge_box = self.box(fridge["box"])
        fx, fy, fw, fh = fridge_box
        parts.append(f'<path d="M {fmt(fx+fw)} {fmt(fy+3)} A {fmt(fw*.72)} {fmt(fw*.72)} 0 0 1 {fmt(fx+fw-3)} {fmt(fy+fh)} " class="arc" />')

        # East laundry and storage zone.
        laundry = furniture["洗衣预留"]
        parts.extend(self.appliance(laundry, "B01", "Baseline: laundry provision in original kitchen B wet zone"))
        storage = furniture["储藏"]
        storage_box = self.box(storage["box"])
        parts.append(f'<rect x="{fmt(storage_box[0])}" y="{fmt(storage_box[1])}" width="{fmt(storage_box[2])}" height="{fmt(storage_box[3])}" class="storage" rx=".55" />')
        parts.append(label(self.point((477.5, 137)), "储藏", "appliance-label"))

        # Service-point targets are deliberately placed away from fixed obstructions.
        targets = [
            ((294.5, 124), "C-KT01 给排水", "A01 水槽给排水，记录接口位置、管径及标高", (332, 119)),
            ((288, 153), "C-KT02 排烟补风", "A03 灶上烟机，核烟道接驳和补风条件", (334, 156)),
            ((294.5, 140), "C-KT03 电源分路", "A02／A03 电源，核配电箱、负荷与分路", (334, 139)),
            ((193.5, 291), "C-KT03 冰箱电源", "A04 冰箱电源与插座位置待核", (220, 289)),
            ((467, 112), "C-UT01", "B01 洗衣给排水，核原湿区接口", (457, 132)),
            ((467, 119), "C-UT02", "B01 洗衣电源与通风，核分路及保护", (457, 144)),
        ]
        for position, name, note, label_position in targets:
            x, y = self.point(position)
            lx, ly = self.point(label_position)
            parts.extend([
                f'<g><title>{esc(note)}</title>',
                f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="2.05" class="service-point" />',
                f'<path d="M {fmt(x-1.4)} {fmt(y)} L {fmt(x+1.4)} {fmt(y)} M {fmt(x)} {fmt(y-1.4)} L {fmt(x)} {fmt(y+1.4)}" class="dim" />',
                '</g>',
                line((x, y), (lx - (5 if lx > x else -5), ly), "service-target"),
                label((lx, ly), name, "tag"),
            ])

        parts.extend(self.dimension(self.point((278, 104)), self.point((295.1, 104)), "约600", self.point((286.5, 100))))
        parts.append(label(self.point((307, 163)), "C-KT04", "tag"))

        parts.extend([
            label(self.point((299, 92)), "开放电厨 · 原厨 A", "room"),
            label(self.point((461, 89)), "家政洗衣 · 原厨 B", "room"),
            label(self.point((293, 209)), "D03 退扇 · 净口约 700", "tag"),
            label(self.point((310, 109)), "W49 待核", "tag"),
        ])

        # Sheet legend.
        parts.extend([
            line((480, 8), (480, 296), "rule"),
            label((493, 18), "设备点位图例", "aside-title"),
            '<rect x="493" y="27" width="10" height="6" class="appliance" rx=".5" />', label((508, 30.5), "设备占位 / 基线", "aside"),
            rect((493, 39, 10, 6), "counter"), label((508, 42.5), "台面 / 柜体", "aside"),
            '<circle cx="498" cy="53" r="2.05" class="service-point" />', label((508, 53.5), "水电或排烟拟核位置", "aside"),
            rect((493, 60, 10, 6), "work-zone"), label((508, 63.5), "设备操作复核范围", "aside"),
            rect((493, 72, 10, 6), "verify"), label((508, 75.5), "待核构件 / 坐标", "aside"),
            label((493, 91), "设备编号", "aside-title"),
            label((493, 101), "A01 水槽   A02 电烤箱", "aside"),
            label((493, 109), "A03 电磁灶 A04 冰箱", "aside"),
            label((493, 117), "B01 洗衣预留", "aside"),
            label((493, 134), "点位表达", "aside-title"),
            label((493, 144), "设备外廓来自 C 基线。", "aside"),
            label((493, 153), "圆圈示意需复尺的接口。", "aside"),
            label((493, 162), "C-KT04 复核开门和站位。", "aside"),
            label((493, 171), "成品尺寸与开门方向", "aside"),
            label((493, 180), "须按设备选型确认。", "aside"),
            '<path class="north" d="M 514 201 L 510 211 L 514 208 L 518 211 Z" />',
            label((514, 218), "北", "tag"),
            label((493, 235), "现场复尺字段", "aside-title"),
            label((493, 245), "墙面基准 / 距完成面", "aside"),
            label((493, 254), "底标高 / 管径 / 电压", "aside"),
            label((493, 263), "插座类型 / 断路器", "aside"),
            label((493, 272), "照片编号 / 签字", "aside"),
            label((493, 289), "复尺记录", "aside-title"),
            label((493, 299), "docs/R04-C复尺记录.html", "aside"),
            label((493, 308), "照片索引", "aside-title"),
            label((493, 318), "tables/r04-c-photo-index.csv", "aside"),
        ])

        # Schedule is kept in its own band below the floor plan.
        rows = [
            ("A01", "水槽", "约 605×560", "给排水", "____", "P____"),
            ("A02", "电烤箱", "约 605×630 嵌入", "电源与分路待核", "____", "P____"),
            ("A03", "电磁灶", "约 605×595", "电源与分路待核", "____", "P____"),
            ("A04", "冰箱", "约 600×600", "电源待核", "____", "P____"),
            ("B01", "洗衣预留", "约 650×650", "给排水/电源", "____", "P____"),
        ]
        table_x, table_y = -8, 337
        column_x = [table_x, table_x + 28, table_x + 83, table_x + 145, table_x + 210, table_x + 252]
        headers = ["编号", "设备", "基线占位 mm", "服务条件", "实装净位", "照片"]
        for index, header in enumerate(headers):
            parts.append(label((column_x[index] + 2, table_y), header, "table-head"))
        parts.append(line((table_x, table_y + 3.5), (table_x + 300, table_y + 3.5), "rule"))
        for row_index, row in enumerate(rows):
            y = table_y + 11 + row_index * 10
            for index, value in enumerate(row):
                parts.append(label((column_x[index] + 2, y), value, "table"))
            parts.append(line((table_x, y + 5), (table_x + 300, y + 5), "rule"))

        parts.extend([
            label((-8, 399), "待确认服务点  给水/排水/排烟/补风/配电容量与分路/设备成品尺寸与开门面", "aside"),
            label((-8, 410), "现场记录统一以门厅固定墙为基准。服务点须记录墙面、距完成面尺寸、标高、管径与照片编号。", "aside"),
            label((-8, 421), "图上设备尺寸为方案占位，最终按选定型号复核。全电负荷须由机电专业人员签字确认。", "aside"),
            label((-8, 437), "R04-C 设备点位基线 · 服务点坐标和设备选型待确认", "foot"),
        ])
        parts.append("</svg>")
        return "\n".join(parts) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check whether the equipment sheet is current")
    args = parser.parse_args()
    model = read_data("layout")
    source = read_data("r04-source")
    base_scheme = read_data("r04-b")
    changes = read_data("r04-c")
    output = ROOT / "drawings" / "r04-c-equipment.svg"
    content = EquipmentSheet(model, source, base_scheme, changes).svg()
    if args.check:
        if not output.exists() or output.read_text(encoding="utf-8") != content:
            parser.exit(1, f"Equipment sheet is stale: {output.relative_to(ROOT).as_posix()}\n")
        return
    output.write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
