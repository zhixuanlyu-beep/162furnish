"""Make the option matrix, field worksheet and detail plate from R03 data."""

import csv
import html
import io
import math

from geometry import overlap


def approx(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def state(width, target):
    return "达到" if width >= target else "未达到"


def option_report(model, config, result):
    door = next(item for item in model["openings"] if item["id"] == "D03")
    cabinet = next(item["box"] for item in model["furniture"] if item["id"] == "K01")
    padding = next(case["leaf_padding_units"] for case in config["kitchen"] if case["id"] == "K02")
    cabinet_end = cabinet[1]+cabinet[3]
    open_tip = door["span"][0][1]-door["radius"]-padding
    turn_gap = (open_tip-cabinet_end)*model["scale"]["mm_per_unit"]
    out = [
        "# R03 通行方案搜索与通过条件",
        "",
        "所有尺寸均基于人工转绘。固定墙、原洞口和管线用途作为基准，门框、五金和独立活动件仅在所列条件下改变。"
        "隔断关闭、锁合和现有功能是实物前提。",
        "",
        f"对矩形有效地面、墙、柜体及开门后的叶片进行二维方形包络搜索。连续横向中心区间以 "
        f"{config['row_step_units']} 图面单位的纵向格线相接，厨房 A 加入上一轮已知转点。"
        "搜索得到的路线再用独立的连续扫掠检查，范围内结果向下取整到 5 mm。"
        "未找到更宽路线受取点和转绘约束。门洞有效截面作为确定的模型上限单列。",
        "",
        "## 厨房 A · D03 与 K01",
        "",
        "从客厅到台面前，连续包络的方案目标为 **625 mm**。下表保留旧方案的东铰 90° 反例。"
        f"扫掠碰撞排查从 10° 开始，每 {config['check_opening_every_degrees']}° 采样一次，"
        f"检查距铰心 {config['pivot_clearance_units']} 图面单位以外的叶片及把手估算包络。"
        "近铰位和锁扣闭合区、机械限位与使用功能必须实查。未列压力条件的行使用 35 mm/单位。",
        "",
        f"K02 绕叶尖时，台面末端在约 y={approx(cabinet_end)}，90° 东铰叶尖北侧包络边在 y={approx(open_tip)}。"
        f"纵向夹缝约 {round(turn_gap)} mm，与路线搜索的 {result['kitchen']['K02']['width_mm']} mm 一致。",
        "",
        "| 编号 | 候选 | 路线 mm | 摆动审查 | 结论／现场前提 |",
        "| --- | --- | ---: | --- | --- |",
    ]
    for item in config["kitchen"]:
        row=result["kitchen"][item["id"]]
        sweep="、".join(row["swing_hits"]) or "远离铰点部分无模型碰撞"
        if row["swing_hits"]:
            status="否决，扫掠撞墙"
        elif not row["target_met"]:
            status="未达到 625 mm"
        elif item.get("check_living"):
            status="开启位置成立，开门时侵入厨房进门线及阳台路线。仅对照"
        else:
            status="有条件通过"
        out.append(f"| {item['id']} | {item['name']} | {row['width_mm']} | {sweep} | {status}。{item['site_gate']} |")
    slide=result["slide"]
    out += [
        "",
        f"**K19 整幅贴墙滑门停车长度否决。** 假设门扇覆盖原图洞口及两端搭接，需要约 "
        f"{slide['required_mm']} mm 直线停车。西边邻门前约 {slide['available_mm']['west']} mm，东边转角前约 "
        f"{slide['available_mm']['east']} mm。现有隔断功能不能用常开或取消门扇替代。",
        "",
        "先量原门、可保持角度和台面端，首选同洞口、可恢复且能完整闭合的几何条件。"
        "在常规 90° 条件下查西铰，再比较已有东铰配件可否保持较大开角。K22、K23 的压力例"
        "在 33 mm/单位、半单位框侧占用和每侧额外 12.5 mm 容差下试算。"
        "只有 K01 确认存在无管线、无设备、无承托功能的独立活动端柜时，再实测 300 mm 的退让假设。",
        "",
        "### K17 向客厅开启的路线冲突",
        "",
        "采用 15° 步进的六个开门停位，同时在 90° 完整外开扫掠扇区与路线方形包络之间测交。"
        "表中的合用结果含四座起身，沿用既有各路线目标。门扇动作前后应分开，几何结果不构成改向建议。",
        "",
        "| 路线 | 35 比尺扫掠侵入 | 33 比尺扫掠侵入 | 35 比尺六停位合用最小 mm |",
        "| --- | --- | --- | ---: |",
    ]
    outward=result["kitchen"]["K17"]
    for route in config["dining"]["to_living_routes"]:
        sector=outward["living_sector"][route]
        min_width=min(row[route]["combined"]["width_mm"] for row in outward["living_sweep"].values())
        out.append(f"| {route} | {'有' if sector['35'] else '无'} | {'有' if sector['33'] else '无'} | {min_width} |")
    out += [
        "",
        "## D07、D08 · 原洞口上限与转角",
        "",
        "每处原洞口转绘跨度约 20 图面单位，35 比尺约 700 mm，33 比尺约 660 mm。"
        "原框示意内退后的 18 单位约 630 mm，按 25 mm 向下取整在总图 P12/P13 标为约 625 mm。"
        "对于 650 mm 目标，若 700/660 mm 的跨度在现场成立，允许两侧框止口、叶片和突出物合计分别至多 50/10 mm。"
        "当该截面先小于目标时，换转法也无法让 650 mm 模板过门。以上跨度和占用均待复尺。",
        "",
        "| 编号 | 每侧内退（图面单位） | 叶片半余量（单位） | 比尺 | 每侧另减 mm | 开度 | 槛面上限 mm | D07／D08／两门连续 mm | 650 mm |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for item in config["narrow"]:
        row=result["narrow"][item["id"]]
        cases=" / ".join(str(row[k]["width_mm"]) for k in ("B7","B8","B78"))
        cap=approx(row["aperture_cap_mm"]["D07"])
        out.append(
            f"| {item['id']} | {item['inset_units']} | {item['leaf_padding_units']} | {item['unit_mm']} | "
            f"{item['jamb_uncertainty_mm_per_side']} | {item['angle_deg']}° | {cap} | {cases} | "
            f"{state(row['B78']['width_mm'],650)} |"
        )
    out += [
        "",
        "N04 表明兼容薄框止口和小突出门叶同时成立时，转线可以改善。单独改动一项的 N02/N03 均不足。"
        "N05 的 12.5 mm 每侧折减及 N07 的 85° 检验会再次失效。"
        "先量最窄实际净宽和可保持开度，再试两个门之间的连续转角。该条件不足时保留现状尺寸，"
        "将过道地面和门前站位腾空，分别开启及通过。",
        "",
        "## D01 与餐区 · 低比尺和实际姿态",
        "",
        "D01 的路线目标保留 **625 mm**。原配置即使优化对中，33 比尺下叶片及门槛仍限制卧室 B 进门。"
        "B07 的兼容薄框、小突出五金与两侧各 12.5 mm 余量同时入模，几何通过依赖原洞口事实。",
        "",
        "| 门洞试算 | 比尺 | 每侧内退（单位） | 叶片半余量（单位） | 每侧另减 mm | 槛面上限 mm | D01 连续 mm | 625 mm |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for item in config["bedroom"]:
        row=result["bedroom"][item["id"]]
        out.append(
            f"| {item['id']} | {item['unit_mm']} | {item['inset_units']} | {item['leaf_padding_units']} | "
            f"{item['jamb_uncertainty_mm_per_side']} | {approx(row['aperture_cap_mm'])} | {row['width_mm']} | "
            f"{state(row['width_mm'],625)} |"
        )
    out += [
        "",
        "桌和餐椅规格沿用 R02。每侧两座中心距从约 630 mm 调至约 718 mm（35 比尺）。"
        "同时复核 460×500 mm 椅、全拉 450 mm＋肩宽 550 mm，以及起身 550 mm＋肩宽 650 mm。"
        "压力试验还包含起身位置整体偏移 12.5 mm。起身足迹超越图示时，以分时和实物复尺处理。",
        "",
        "| 场景 | 比尺 | 姿态 | 南北偏量 mm | T02 卧 A / 700 | T03 卧 B / 625 | T04 厨 A / 625 | T06 阳台 / 750 | T11 入席 / 700 | T12 沙发 / 650 |",
        "| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for key,row in result["dining"].items():
        tag="起身" if row["posture"]=="rise" else "全拉"
        if key=="C05":
            tag+="＋B07 门洞条件"
        values=" | ".join(str(route["width_mm"])+(" ⚠" if route["blockers"] else "") for route in row["routes"].values())
        out.append(f"| {key} | {row['unit_mm']} | {tag} | {row['offset_mm']} | {values} |")
    out += [
        "",
        "⚠ 表示该图示路线在相应目标下受阻。基准家具摆位采用 R03 小幅调整，限制在有模型支持的全拉和错时用法。"
        "低比尺下的卧室 B 门洞需实测，起身压力下的局部不足暂保留为分时条件。"
        "所有现场通过判据与空白记录见 [现场测量表](../docs/现场测量表.html)。",
    ]
    return "\n".join(out)+"\n"


def form_csv(config):
    output=io.StringIO(newline="")
    writer=csv.writer(output,lineterminator="\n")
    writer.writerow(["编号","测点","量法","通过或否决判据","现场记录"])
    for row in config["site_checks"]:
        writer.writerow([row[k] for k in ("id","where","measure","pass","fields")])
    return output.getvalue()


def form_html(config):
    e=html.escape
    rows="\n".join(
        f'<tr><th scope="row">{e(row["id"])}<br>{e(row["where"])}</th>'
        f'<td>{e(row["measure"])}<p class="fields">{e(row["fields"])}</p></td>'
        f'<td>{e(row["pass"])}</td></tr>' for row in config["site_checks"]
    )
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>162furnish R03 · 现场测量表</title>
<style>
  body{{max-width:1050px;margin:2rem auto;padding:0 1rem;color:#23332e;font:16px/1.55 "Noto Sans CJK SC",sans-serif}}
  a{{color:#346657}} table{{border-collapse:collapse;width:100%;font-size:.92rem}}
  th,td{{border:1px solid #c3cec4;padding:.65rem;text-align:left;vertical-align:top}}
  thead,tbody th{{background:#eff3ed}} tbody th{{width:14%}} .fields{{margin:.5rem 0 0;color:#4c655a;white-space:pre-line}}
  .meta{{padding:.75rem;background:#faf5e8}}
  @media(max-width:620px){{tr,th,td{{display:block}} thead{{position:absolute;clip:rect(0 0 0 0)}} tbody tr{{margin:.7rem 0}} tbody th{{width:auto}}}}
  @media print{{
    body{{margin:0;padding:0;font-size:9.5pt}} h1{{font-size:19pt;margin:.25em 0}}
    p{{margin:.45em 0}} .navigation{{display:none}} .meta{{padding:.45em}}
    table{{font-size:8.5pt;line-height:1.32}} th,td{{padding:.38em}} .fields{{margin:.3em 0 0}}
    tr{{break-inside:avoid}}
  }}
</style></head><body>
<h1>R03 现场测量表</h1>
<p>先记录现状和功能，然后测有效宽与开度，最后用方形模板复核连续转角。空白项可打印填写，尺寸单位为 mm。</p>
<p class="meta">日期 __________　记录人 __________　测量工具／精度 __________　门处于正常可保持角度：是／否</p>
<p class="navigation"><a href="方案册.html">回方案册</a> · <a href="../drawings/05-feasibility.svg">核对图纸测点</a> · <a href="../tables/site-measurements.csv">下载 CSV</a></p>
<table><thead><tr><th scope="col">测点</th><th scope="col">量法与记录</th><th scope="col">通过或否决判据</th></tr></thead>
<tbody>{rows}</tbody></table>
</body></html>
"""


def box_svg(box, css):
    x,y,w,h = map(approx,box)
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" class="{css}"/>'


def svg_text(x,y,string,css):
    return f'<text x="{x}" y="{y}" class="{css}">{html.escape(string)}</text>'


def polyline(points,css):
    coords=" ".join(f"{approx(x)},{approx(y)}" for x,y in points)
    return f'<polyline points="{coords}" class="{css}"/>'


def crop(model, placement, window, paths, leaf_poses, marks):
    x,y,w,h=placement
    frame=" ".join(map(str,window))
    clip=f"frame-{x}"
    out=[
        f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="{frame}" preserveAspectRatio="xMidYMid meet" overflow="hidden">',
        f'<defs><clipPath id="{clip}" clipPathUnits="userSpaceOnUse">{box_svg(window,"clip-area")}</clipPath></defs>',
        f'<g clip-path="url(#{clip})">',
        box_svg(window,"field"),
    ]
    for room in model["rooms"]:
        out.extend(box_svg(box,"floor") for box in room["floor"] if overlap(box,window))
    out.extend(box_svg(wall["box"],"wall") for wall in model["walls"] if overlap(wall["box"],window))
    for item in model["furniture"]:
        if overlap(item["box"],window):
            out.append(box_svg(item["box"],"cabinet" if item["id"]=="K01" else "furniture"))
    for door in model["openings"]:
        if "threshold" in door and overlap(door["threshold"],window):
            out.append(box_svg(door["threshold"],"threshold"))
    out.extend(polyline(points,css) for points,css in paths)
    for hinge,direction,radius,angle,css in leaf_poses:
        closed,opened=direction
        theta=math.radians(angle)
        end=[v+radius*(math.cos(theta)*a+math.sin(theta)*b) for v,a,b in zip(hinge,closed,opened)]
        out.append(polyline([hinge,end],css))
        out.append(f'<circle cx="{hinge[0]}" cy="{hinge[1]}" r=".65" class="pivot"/>')
    out.extend(svg_text(x,y,string,"map-label") for x,y,string in marks)
    out.append("</g></svg>")
    return out


def detail_svg(model, result):
    kitchen,narrow,bedroom=result["kitchen"],result["narrow"],result["bedroom"]
    result_line=(
        f"卧室 B 低比尺现状 {bedroom['B02']['width_mm']} mm · 同洞口压力条件例 {bedroom['B07']['width_mm']} mm"
        " · 目标 625 mm"
    )
    svg=[
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 800" role="img" aria-labelledby="title detail">',
        '<title id="title">162furnish R03 · 门洞选项与现场测点</title>',
        '<desc id="detail">厨房 A 东铰与西铰条件例，以及 D07、D08 现状和薄框条件走线路径。</desc>',
        """<style>
text{font-family:"Noto Sans CJK SC","Microsoft YaHei",sans-serif;fill:#243b34}
.bg{fill:#f9f7ef}.field{fill:#f7f2e8}.floor{fill:#ebe6d9}.wall{fill:#35453f}
.cabinet{fill:#cbdde6;stroke:#547585;stroke-width:.45}.furniture{fill:#d9d0be}
.threshold{fill:#cce4de}
.old,.option,.leaf-old,.leaf-option,.leaf-observed{fill:none;stroke-linejoin:round;stroke-linecap:round}
.old{stroke:#ae6d37;stroke-width:1.1;stroke-dasharray:2 1.35}
.option{stroke:#267365;stroke-width:.8}
.leaf-old{stroke:#ae6d37;stroke-width:.55}.leaf-option{stroke:#267365;stroke-width:.65}
.leaf-observed{stroke:#58708a;stroke-width:.46;stroke-dasharray:1.3 .9}
.pivot{fill:#35453f}.title{font-size:38px;font-weight:700}.section{font-size:23px;font-weight:700}
.note{font-size:16px}.value{font-size:18px;font-weight:600}
.map-label{font-size:4px;font-weight:650;paint-order:stroke;stroke:#f7f2e8;stroke-width:1.3}
</style>""",
        box_svg([0,0,1120,800],"bg"),
        svg_text(35,60,"162 / R03　门洞选项与现场测点","title"),
        svg_text(35,91,"方形包络试算 · 保留原洞口 · 门框、限位、闭合与既有隔断功能待现场确认","note"),
        svg_text(36,132,"D03 · 厨房 A 转入台面前","section"),
        svg_text(585,132,"D07 / D08 · 两门连续与转角","section"),
    ]
    svg.extend(crop(
        model,[30,148,520,455],[268,112,62,123],
        [(kitchen["K02"]["points"],"old"),(kitchen["K12"]["points"],"option")],
        [([301,201],([-1,0],[0,-1]),21,90,"leaf-old"),
         ([280,201],([1,0],[0,-1]),21,90,"leaf-option"),
         ([301,201],([-1,0],[0,-1]),21,140,"leaf-observed")],
        [(281,149,"K01 原台面"),(279,208,"D03"),(281,221,"S01 / S02"),(279,171,"S03")],
    ))
    svg.extend(crop(
        model,[580,148,510,455],[392,155,92,75],
        [(narrow["N01"]["B78"]["points"],"old"),(narrow["N04"]["B78"]["points"],"option")],
        [([437,198],([0,-1],[-1,0]),20,90,"leaf-old"),
         ([440,201],([1,0],[0,1]),20,90,"leaf-old")],
        [(421,177,"D07"),(424,207,"D08"),(444,170,"S04"),(447,225,"S05")],
    ))
    svg.extend([
        svg_text(36,627,f"K02 东铰 90°　{kitchen['K02']['width_mm']} mm · K12 西铰条件　{kitchen['K12']['width_mm']} mm","value"),
        svg_text(585,627,f"N01 原框　{narrow['N01']['B78']['width_mm']} mm · N04 薄框条件　{narrow['N04']['B78']['width_mm']} mm","value"),
        svg_text(36,665,"棕虚线 原试例　青实线 条件例　蓝点线 东铰 140° 的停位","note"),
        svg_text(36,699,result_line,"value"),
        svg_text(36,735,"S00 入口见连续路线图 T01。S01–S07 见现场测量表。包络宽度按 5 mm 下折。","note"),
        svg_text(36,762,"本图仅示意可搜索范围和测点。以实测门框、最小净宽与连续转角作通过判据。","note"),
        "</svg>",
    ])
    return "\n".join(svg)+"\n"
