"""Render the R02 audit evidence as a browsable Markdown report."""

import math

from geometry import overlap


def list_text(items):
    return "、".join(items) or "—"


def checks_md(model, spec, analysis, fits, errors, checks):
    operations, outcomes, exposures = analysis
    scale = model["scale"]
    routes = {route["id"]: route for route in spec["routes"]}
    local = {row[0]["id"]: row for row in checks}
    openings = {door["id"]: door for door in model["openings"]}
    scenarios = {scenario["id"]: scenario for scenario in spec["scenarios"]}
    p = [
        f"# {model['revision']} 布置与使用核验",
        "",
        scale["explanation"],
        "",
        f"覆盖 {len(model['rooms'])} 个图示空间、{len(model['openings'])} 处开口、"
        f"{len(model['furniture'])} 项家具和既有台面占位、{len(model['windows'])} 处可定位玻璃边界。"
        f"局部截面 {len(checks)} 处，连续路线及条件例 {len(routes)} 条，场景 {len(scenarios)} 组。",
        "",
        f"**{len(errors)} 项模型一致性错误。** 此计数检查家具出界／硬碰撞、房间门槛连接、"
        "操作包络及回归预期。下表中的已知空间瓶颈单独保留。",
    ]
    if errors:
        p.extend(["", *[f"- {error}" for error in errors]])
    p.extend([
        "",
        "## 连续路线",
        "",
        "沿图示折线上移动同一轴对齐的方形包络，折角也纳入检查。每段都须完全落在转绘有效地面和指定门槛的并集内，"
        "并避开墙、家具、选定使用占位与门叶。在铰链线两侧各加 1.25 转绘单位作为门叶/五金估算余量。"
        "凸窗不计入有效地面，阳台 B、C 和入户门外侧无可验证贯通地面。",
        "",
        "表中的宽度为**同一条测线无碰撞的等宽包络**，按 5 mm 向下取整。阻挡在检验目标宽度时记录。"
        "0 表示这条测线的中心即受阻，改换测线的结果未知。比尺、隔断、门铰、门套与真实人体动作都需现场验证。"
        "遇到预计门扇扫掠时先完成开门，再通行。D04 与 D10 的门槛和是否可通过均为待核条件。",
        "",
        "| 线号 | 路线 | 目标 mm | 基准 mm | 家具同时使用 mm | 低比尺 mm | 同时使用时阻挡 | 依赖／扫掠及范围 |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- | --- |",
    ])
    for key, route in routes.items():
        if key == "T16":
            continue
        base, active, smaller = (outcomes[state][key] for state in ("base", "active", "smaller"))
        gates = "门洞 " + list_text(route["doors"]) + "；扫掠 " + list_text(exposures[key])
        p.append(
            f"| {key} | {route['name']} | {route['target_mm']} | {base['width_mm']} | "
            f"{active['width_mm']} | {smaller['width_mm']} | {list_text(active['blockers'])} | {gates}。{route['note']} |"
        )
    option = outcomes["left_hinge"]["T16"]
    p.extend([
        "",
        f"T16 为 D03 西铰条件例，沿用原洞口并完全打开，试算包络为 **{option['width_mm']} mm**，"
        "方案目标 625 mm。该条沿固定测线核验。R03 可变走线搜索和实查判据见 [门洞选项矩阵](feasibility.md)。门框、门扇、台面和灶具的扫掠需实查。",
        "",
        "## 两处约 625 mm 的图示门洞",
        "",
        "| 门号 | 原图转绘跨度 | 扣两端示意余量后的截面 | 方案目标 | 现场可用净宽 |",
        "| --- | ---: | ---: | ---: | --- |",
    ])
    for item in spec["door_widths"]:
        door = openings[item["id"]]
        nominal = round(math.dist(*door["span"])*scale["mm_per_unit"])
        row = local[item["station"]]
        p.append(f"| {item['id']} {item['name']} | 约 {nominal} mm | 约 {row[1]} mm（{item['station']}） | {item['target_mm']} mm | 待测。{item['conditions']} |")
    p.extend([
        "",
        "以上跨度是 20 个转绘单位 × 35 mm；示意截面各端内退约 1 个单位。下折 25 mm 后显示约 625 mm。"
        "T09、T10 进一步计入开门后门叶和连续转折，结果见路线表。",
        "",
        f"现场测法：{spec['door_widths'][0]['site_measure']}",
        "",
        "## 场景与反例",
        "",
        "| 场景 | 变更内容 | 代表结果（mm） |",
        "| --- | --- | --- |",
    ])
    for key, scenario in scenarios.items():
        if key in ("base", "active", "smaller"):
            continue
        observations = []
        shown = scenario.get("expect", {}).keys()
        for key_route in shown:
            observation = outcomes[key][key_route]
            obstacles = f"（{list_text(observation['blockers'])}）" if observation["blockers"] else ""
            observations.append(f"{key_route} {observation['width_mm']}{obstacles}")
        p.append(f"| {scenario['name']} | {scenario['description']} | {'；'.join(observations)} |")
    p.extend([
        "",
        "## 家具外廓试摆",
        "",
        "每次替换一件家具，围绕原图位置复算指定的下床、取物或通行截面。移位以 x 向东、y 向南表示。",
        "",
        "| 试摆 | 家具 | 外廓 W×D mm | 移位 x/y mm | 复核截面 | 侵占或碰撞 |",
        "| --- | --- | --- | --- | --- | --- |",
    ])
    for case, hits in fits:
        size = "×".join(map(str, case["size_mm"]))
        offset = "/".join(map(str, case.get("shift_mm", [0, 0])))
        p.append(f"| {case['id']} | {case['furniture']} | {size} | {offset} | {list_text(case['stations'])} | {list_text(hits)} |")
    p.extend([
        "",
        "## 局部截面与操作包络",
        "",
        f"局部截面按 {scale['round_mm']} mm 向下取整。它仅表达相应区域的示意尺寸和固定阻挡。",
        "",
        "| 图号 | 核验位置 | 模型估算 mm | 方案目标 mm | 结果 | 固定影响／门扇扫掠 |",
        "| --- | --- | ---: | ---: | --- | --- |",
    ])
    for check, width, result, obstructions, moving in checks:
        p.append(f"| {check['id']} | {check['name']} | ≈{width} | {check['target_mm']} | {result} | {list_text(obstructions+moving)} |")
    p.extend([
        "",
        "| 包络 | 家具编号 | 使用假设 | 影响的局部截面 |",
        "| --- | --- | --- | --- |",
    ])
    for op, box in operations:
        occupied = [row[0]["id"] for row in checks if overlap(box, row[0]["box"])]
        p.append(f"| {op['id']} | {op['furniture']} | {op['name']} | {list_text(occupied)} |")
    return "\n".join(p)+"\n"
