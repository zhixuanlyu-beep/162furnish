"""Draw and schedule the W32 island trial on the shared calibrated plan."""

from r04 import fmt, label, line, rect
from r04_d import (
    csv_sheet, draw_trial, full_sheet, opening_length, scale_bar, sheet,
    trial_plan, wrapped_lines,
)
from r04_measured import crop_extent


def island_parts(plan, trial):
    island = next(item for item in plan.furniture if item["id"] == trial["island_id"])
    x, y, width, depth = plan.box(island["box"])
    length_mm, depth_mm = island["size_mm"]
    return [
        *plan.dimension((x, y-3), (x+width, y-3), str(depth_mm)),
        *plan.dimension((x-4, y), (x-4, y+depth), str(length_mm),
                        (x-11, y+depth/2)),
    ]


def island_detail(plan, trial):
    title = "R04 / E　W32 岛台放样"
    parts = sheet(title, trial["description"])
    x, y, width, height = crop_extent(plan, (170, 151, 459, 306))
    left, top = 4, 37
    bounds = (left, top, width, height)
    parts += [
        label((left, 25), "餐区至家庭活动区", "aside-title"),
        f'<defs><clipPath id="e-detail">{rect(bounds, "")}</clipPath></defs>',
        f'<g clip-path="url(#e-detail)"><g transform="translate({fmt(left-x)} {fmt(top-y)})">',
        *draw_trial(plan, trial),
        *island_parts(plan, trial),
        "</g></g>",
        rect(bounds, "inset-frame"),
        *scale_bar(left, top+height+9),
    ]
    x_notes = 318
    parts += [
        rect((x_notes, 37, 233, 173), "trial-panel"),
        label((x_notes+10, 50), "尺寸与使用面", "aside-title"),
    ]
    for row, check in enumerate(trial["checks"]):
        top_note = 64 + row*34
        parts.append(label((x_notes+10, top_note), check["label"], "aside-title"))
        parts += wrapped_lines(
            (x_notes+10, top_note+8),
            [check["drawing_estimate"], check["note"]], 48, 7,
        )
    north_gap, south_gap = trial["island_end_gaps_mm"]
    parts += [
        label((4, 243), "图例", "aside-title"),
        rect((4, 253, 14, 4), "storage"), label((22, 255), "干式岛台", "aside"),
        rect((83, 253, 14, 4), "operation"), label((101, 255), "东侧长边取用带", "aside"),
        rect((162, 253, 14, 4), "trial-opening"), label((180, 255), "W32 候选开口", "aside"),
        line((260, 255), (274, 255), "trial-existing"), label((278, 255), "门厅既有路线", "aside"),
        line((366, 255), (380, 255), "trial-serving"), label((384, 255), "D03 端菜", "aside"),
        label((4, 281), f"岛台沿 W32 原墙线南北布置。北端约留 {north_gap} mm，南端约留 {south_gap} mm，按实际完成面收口。", "aside"),
        label((4, 295), "两厅经门厅相连。烤箱留在餐区南墙，复核设备全开时的绕行与 D03 端菜。", "aside"),
        line((-8, 318), (553, 318), "rule"),
        label((-8, 331), "图面估算供现场放样。核准 W32 可开边界、成品宽度与完成面之后再定柜。", "foot"),
        "</svg>",
        "",
    ]
    return "\n".join(parts)


def field_table(plan, trial):
    doors = {door["id"]: door for door in plan.doors}
    rows = [[item["id"], item["label"], item["drawing_estimate"], "", item["note"]]
            for item in trial["checks"]]
    north_gap, south_gap = trial["island_end_gaps_mm"]
    rows += [
        ["E-IS01", "岛台端头收口", f"北约 {north_gap} mm，南约 {south_gap} mm", "",
         "沿 W32 原墙线量两端完成面及收口，按实测确定成品长度。"],
        ["E-RT02", "D03 及端菜转角", f'退扇约 {doors["D03"]["retracted_mm"]} mm', "",
         "分别登记门洞净口与经岛台西侧的净距。"],
        ["E-B01", "D09 原有门口", f'退扇约 {doors["D09"]["retracted_mm"]} mm', "",
         "复核门厅侧门套、门槛和两侧转角。"],
        ["W43", "南侧转角墙段", "保留", "", "记录原墙完成面及与通行的关系。"],
    ]
    rows[0][2] = f'{opening_length(plan, trial["openings"][0])} mm'
    return csv_sheet(("编号", "复核项目", "图面估算", "现场实测", "记录说明"), rows)


def outputs(base, d_data, trial):
    plan = trial_plan(base, d_data, trial, fallback=True)
    return {
        "drawings/r04-e-comparison.svg": full_sheet(plan, trial),
        "drawings/r04-e-island-detail.svg": island_detail(plan, trial),
        "tables/r04-e-dimensions.csv": field_table(plan, trial),
    }
