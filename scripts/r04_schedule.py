"""Generate the Scheme C furniture, appliance, and field selection schedule.

All plan values come from data/r04-c.json.  Site-measured and selected-product
columns remain blank so the exported table can be used in the field and the
same identifiers can be checked against the drawings.
"""

import csv
import io


HEADERS = (
    "编号", "类别", "区域", "项目", "图面尺寸或占位（mm）",
    "成品目标（mm）", "实测尺寸（mm）", "复尺编号",
    "现场核验或选型", "照片编号", "记录状态",
)


def text(value):
    return f"{value:g}" if isinstance(value, (int, float)) else str(value)


def footprint(item):
    width, depth = item["size_mm"]
    return f"约{text(width)}×{text(depth)}"


def schedule_rows(plan):
    rows = []
    room_names = {room["id"]: room["name"] for room in plan.rooms}

    for door in plan.doors:
        estimates = [f"洞宽约{text(door['span_mm'])}"]
        if door.get("clear_mm"):
            estimates.append(f"现状估算净宽约{text(door['clear_mm'])}")
        if door.get("retracted_mm"):
            estimates.append(f"退扇估算净口约{text(door['retracted_mm'])}")
        target = text(door["target_mm"]) if "target_mm" in door else ""
        category = "阳台界面" if door["room"].startswith("balcony") else "门洞"
        rows.append([
            door["id"], category, room_names[door["room"]], door["label"], "；".join(estimates),
            target, "", door.get("record_id", ""), door["note"], "", door["status"],
        ])

    for window in plan.windows:
        rows.append([
            window["id"], "窗", room_names[window["room"]], window["label"], f"图示宽约{text(window['span_mm'])}",
            "", "", window["record_id"], window["note"], "", "待实测",
        ])

    for item in plan.furniture:
        rows.append([
            item["id"], "家具", room_names[item["room"]], item["label"], footprint(item), "", "",
            item["record_id"], item["note"], "", item["status"],
        ])

    for item in plan.scheme["equipment"]:
        references = dict.fromkeys(item["service_point_ids"] + item["record_ids"])
        rows.append([
            item["id"], "设备", room_names[item["room"]], item["label"], footprint(item), "", "",
            ", ".join(references), item["note"], "", item["status"],
        ])

    for counter in plan.scheme["counters"]:
        length, depth = counter["size_mm"]
        bays = " + ".join(f"{segment['width_mm']} {segment['note']}" for segment in counter["segments"])
        rows.append([
            counter["id"], "台面", room_names[counter["room"]], counter["label"],
            f"沿墙长×进深约{text(length)}×{text(depth)}", "", "", counter["record_id"],
            f"排柜：{bays}。{counter['note']}", "", counter["status"],
        ])
    return rows


def csv_text(plan):
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(HEADERS)
    writer.writerows(schedule_rows(plan))
    return "\ufeff" + output.getvalue()


def outputs(plan):
    return {"tables/r04-c-dimensions.csv": csv_text(plan)}
