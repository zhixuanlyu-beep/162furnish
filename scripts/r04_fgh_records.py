"""Generate the selected H offline field-measurement record.

The historical field keys remain in a collapsed H draft group so existing
imports and saved browser drafts continue to load.  All observed values start
blank.
"""

import html
import json
SCHEMES = ("H",)
BOOKLET = "R04-H方案册.html"
DIMENSIONS = "../tables/r04-h-dimensions.csv"


SCHEME_INFO = {
    "H": {
        "name": "阳台燃气＋室内洗切",
        "summary": "原西厨房改为书房／电脑室，餐厅重排四人桌、餐边柜和冰箱，东过道保持净空。东厨房 B 负责洗切，阳台 C 条件试排燃气灶和烟机。东卫放置宽 600 × 深 720 mm 洗衣机，机门朝西。",
        "documents": {
            "a3": "../drawings/r04-h-full.svg",
            "detail": "../drawings/r04-h-kitchen.svg",
            "layout": "../drawings/r04-h-details.svg",
            "west_living": "../drawings/r04-h-west-living.svg",
            "study": "../drawings/r04-h-study.svg",
            "laundry": "../drawings/r04-h-laundry.svg",
        },
        "kitchen": "水槽、洗碗机、切配台、独立烤箱和热菜落台。",
        "balcony": "条件比选燃气灶与烟机，核窗扇、灶前站位和经 D06 的端热锅转角。",
        "gas": "阳台燃气为条件项，须由燃气单位与物业确认灶位、隔断、补风和允许排烟路径。",
    },
}


COMMON_STATIONS = [
    {
        "id": "basis",
        "code": "FGH-BS",
        "title": "统一基准与图面尺寸",
        "tag": "现场实测待填",
        "method": "沿用门厅两面固定墙作全屋基准。先记录校准底图尺寸与完成面，再沿同一方向展开东厨、阳台 C、东过道和洗衣落位的尺寸链。",
        "fields": [
            ("project-name", "项目／户号", "text", "162 户型 · R04-H"),
            ("measure-date", "复尺日期", "date", ""),
            ("surveyor", "复尺人", "text", "姓名／单位"),
            ("measure-tools", "测量工具与精度", "text", "激光测距／卷尺／水平仪；精度"),
            ("datum-wall-a", "门厅基准墙 A", "text", "墙面编号／朝向"),
            ("datum-wall-b", "门厅基准墙 B", "text", "墙面编号／朝向"),
            ("datum-squareness", "两墙垂直偏差（mm）", "number", "现场实测"),
            ("datum-elevation", "统一地面标高（mm）", "number", "相对基准"),
            ("chain-closure", "尺寸链闭合差（mm）", "number", "各向差异写在备注"),
            ("geometry-measures", "墙柱、门洞与转角实测", "textarea", "逐项：编号 起止面 实测 毛坯／完成面 工具 照片编号"),
            ("geometry-notes", "图面估算、现场实测与待确认项", "textarea", "东厨、阳台 C、D06、E02、东过道、东卫、西卫、阳台 A；写明差异与需查事项"),
            ("geometry-photo", "基准照片编号", "text", "FGH-GL01～FGH-GL08"),
        ],
    },
    {
        "id": "kitchen-balcony",
        "code": "FGH-KC",
        "title": "东厨房 B 与阳台 C 尺寸",
        "tag": "约 5.5㎡＋1.9㎡",
        "method": "东厨房图面约 5.5 ㎡，阳台 C 图面约 1.9 ㎡。现有模型估读阳台 C 进深约 1.02 m，D06 图示宽约 735 mm。先按图面试排，再按完成面复尺。",
        "fields": [
            ("kitchen-b-length", "东厨房南北完成面长度（mm）", "number", "含墙垛，从 D06 内侧至南端"),
            ("kitchen-b-width", "东厨房东西完成面宽度（mm）", "number", "图面估读约 1650"),
            ("kitchen-b-area", "东厨房实测净面积（㎡）", "number", "长 × 宽计算并注明扣减"),
            ("balcony-c-length", "阳台 C 东西宽度（mm）", "number", "靠窗侧与靠 D06 侧分别记录在备注"),
            ("balcony-c-depth", "阳台 C 南北进深（mm）", "number", "图面估读约 1020"),
            ("balcony-c-area", "阳台 C 实测净面积（㎡）", "number", "图面约 1.9"),
            ("d06-aperture", "D06 原洞口宽度（mm）", "number", "图面约 735"),
            ("d06-clear", "D06 净口／墙垛实际宽度（mm）", "number", "分别记录洞口、框内净口和两侧墙垛"),
            ("d06-threshold", "D06 门槛／高差（mm）", "text", "高度、材质、收口、是否可通行"),
            ("e02-clear", "E02 厨房门净口（mm）", "number", "保留门，记录门扇与把手占位"),
            ("window-c", "X7 阳台 C 窗扇尺寸与开度", "text", "窗洞／开启扇／开启方向／把手／可保持角度"),
            ("balcony-use", "阳台原设计用途与防水范围", "textarea", "物业或原图依据；地漏、防水层、门槛、窗下墙；拍照编号"),
            ("kitchen-balcony-photo", "东厨／阳台照片编号", "text", "FGH-KC01～FGH-KC08"),
        ],
    },
    {
        "id": "routes",
        "code": "FGH-RT",
        "title": "端菜、四椅与家庭活动区通行",
        "tag": "试走待填",
        "method": "东侧四人桌沿用约 1190 × 750 mm，南北向放在家庭活动区西半部。阅读长凳先移出试排区，保留书柜并试排可移动阅读座位。四椅各外拉 450 mm 后，复走从灶台到餐桌的端菜路线、E01／E02 转角及通往多功能房和东卫的通行。",
        "fields": [
            ("table-size", "四人桌成品外廓（W×D×H mm）", "text", "图面 1190 × 700 mm，按南北长 × 东西宽定位"),
            ("table-position", "餐桌定位与南北向朝向", "text", "距书柜／墙／活动区基准"),
            ("chair-size", "餐椅成品外廓（W×D×H mm）", "text", "四把分别记录"),
            ("chair-pull", "四椅各外拉距离（mm）", "number", "目标 450"),
            ("serving-trial", "灶台到餐桌端菜试走", "text", "通过／最窄／受阻；记录灶位与起止点"),
            ("serving-clear", "端菜路线最窄净宽（mm）", "number", "现场实测"),
            ("d06-turn", "经 D06 端热锅转角", "text", "H 重点记录；最窄净宽与碰触点"),
            ("e01-trial", "E01 连续通行", "text", "通过／受阻位置"),
            ("e01-clear", "E01 通行最窄净宽（mm）", "number", "现场实测"),
            ("e02-trial", "E02 门扇／操作带同时使用", "text", "通过／分时／受阻"),
            ("flex-route", "通往多功能房与东卫", "text", "两条路线分别记录"),
            ("bookcase-size", "保留书柜成品外廓（W×D×H mm）", "text", "含拉手／柜门"),
            ("reading-seat", "可移动阅读座位试排", "text", "位置、拉出距离、是否影响通行"),
            ("route-notes", "试走记录与家具调整", "textarea", "路线编号、最窄点、碰触点、移凳／移桌后复测结果"),
            ("route-photo", "试走照片编号", "text", "FGH-RT01～FGH-RT08"),
        ],
    },
    {
        "id": "common-layout",
        "code": "FGH-CL",
        "title": "共用布局、封闭收纳与洗衣",
        "tag": "图面目标 900",
        "method": "H 保留东侧四人桌、冰箱与阅读位、多功能房、西客厅与家政。餐桌约 1190 × 750 mm，长边南北向，桌西边距西墙约 1350 mm。四椅各外拉 450 mm 后，西侧椅背余约 450 mm，东侧至墙约 900 mm。从 D09 门内以 900 × 900 mm 模板连续试走至 E01，分别核冰箱关门与全开状态。再走 E02 至餐桌北端、餐区至多功能房及东卫。",
        "fields": [
            ("dining-table-position", "餐桌西边至西墙（mm）", "number", "图面目标约 1350；同时记南北定位"),
            ("dining-west-clear", "四椅外拉后西侧椅背余量（mm）", "number", "图面目标约 450"),
            ("dining-east-clear", "四椅外拉后东侧至墙（mm）", "number", "图面目标约 900"),
            ("dining-north-clear", "餐桌北端端菜落点（mm）", "text", "台面余量、上菜站位与 E02 关系"),
            ("d09-template-trial", "D09 门内至 E01 连续试走", "text", "通过／受阻位置；900 × 900 mm 模板"),
            ("d09-fridge-closed", "冰箱关门时模板试走", "text", "通过／最窄净宽／碰触点"),
            ("d09-fridge-open", "冰箱全开时模板试走", "text", "通过／分时／受阻；门或抽屉全开"),
            ("fridge-usage-face", "A04 冰箱取用面与开门方向", "text", "东北角取用面朝西；冲突时试北墙东侧、取用面朝东"),
            ("fridge-clear", "A04 取用面净距（mm）", "number", "开门／抽屉全开后的通行余量"),
            ("reading-position", "可移动阅读座位位置", "text", "多功能房西北角，与书桌错开"),
            ("bookcase-clear", "书柜 450 mm 取用带", "text", "通过／受阻；现场实测"),
            ("flex-office-state", "多功能房办公状态", "text", "书椅外拉、书桌和阅读座使用；记录净宽"),
            ("flex-guest-state", "多功能房留宿状态", "text", "沙发床向西展开；推拉门至床侧及 D05 通行"),
            ("flex-door-clear", "多功能房推拉门净宽（mm）", "number", "800 mm 成品净宽目标"),
            ("west-low-cabinet", "南墙封闭矮柜成品外廓（mm）", "text", "现有 1200 mm 餐边柜东侧续接 900 × 深 400"),
            ("west-low-route", "矮柜东侧至两卧／书房／阳台路线（mm）", "text", "逐段最窄净宽与转角"),
            ("west-utility-size", "西家政单列储藏成品外廓（mm）", "text", "目标 1530 × 600；沿原西墙"),
            ("west-utility-bays", "西家政柜位分配", "text", "清洁工具／日用品／备用物品，分别记录柜门与取用"),
            ("balcony-a-location", "阳台 A 洗衣机落位", "text", "南段，机门朝北；D04 搬入与门槛"),
            ("balcony-a-door-turn", "D04 搬入与机门／窗扇同时使用", "text", "通过／受阻；给排水、防水、检修条件"),
            ("balcony-a-fallback", "阳台 A 条件不满足时转核 D12", "text", "西卫净宽、洁具、机门与包装搬运"),
            ("east-bath-packing-note", "东卫 D08 进场受阻标记", "text", "图面净口约 625 mm；记录包装差值"),
            ("bedroom-doors", "主次卧门、柜门、床侧与门厅转身", "text", "逐间记录通过／受阻和实测净宽"),
            ("common-layout-notes", "共用布局图面估算与现场实测分列", "textarea", "记录 900 mm 试排目标与实测差值、冰箱阻点与现场结论"),
            ("common-layout-photo", "共用布局照片编号", "text", "FGH-CL01～FGH-CL12"),
        ],
    },
    {
        "id": "equipment",
        "code": "FGH-EQ",
        "title": "设备外廓与搬运",
        "tag": "选型／包装待核",
        "method": "H 使用一套设备外廓。烤箱先按东厨独立柜位试排。A04 冰箱优先放在餐厅东北角、取用面朝西。若开门、抽屉或散热与 E01 通行冲突，再试同一北墙靠多功能房门东侧、取用面朝东；记录两处的具体阻点。冰箱、洗碗机、洗衣机、烤箱和床垫均按包装外廓核搬运。",
        "fields": [
            ("a01-position", "A01 水槽位置", "text", "H 室内主备餐台"),
            ("a01-size", "A01 水槽柜成品外廓（mm）", "text", "W×D；含台面挑边"),
            ("a01-services", "A01 给水／排水接口", "text", "位置／口径／存水弯／坡度"),
            ("a02-position", "A02 烤箱位置", "text", "东厨独立柜优先；记录与门扇、抽屉冲突"),
            ("a02-cabinet", "A02 烤箱柜成品外廓（mm）", "text", "W×D×H；散热与检修"),
            ("a02-power", "A02 烤箱电源／回路", "text", "位置／铭牌功率／回路／线径／保护"),
            ("a02-clear", "A02 烤箱门全开净距（mm）", "number", "产品图与现场同时核"),
            ("a03-position", "A03 灶位（H 阳台）", "text", "距基准／台面段／铭牌功率"),
            ("a04-position", "A04 冰箱位置", "text", "东北角取用面朝西；冲突时北墙多功能房门东侧、取用面朝东"),
            ("a04-size", "A04 冰箱成品／散热外廓（mm）", "text", "W×D×H；包装另记"),
            ("a04-clear", "A04 冰箱开门／抽屉全开（mm）", "number", "现场实测"),
            ("a05-position", "A05 洗碗机位置", "text", "H 室内台面"),
            ("a05-size", "A05 洗碗机成品外廓（mm）", "text", "图面试排约 600 宽"),
            ("a05-clear", "A05 洗碗机门／拉篮全开（mm）", "number", "现场实测"),
            ("a06-position", "A06 烟机位置与接驳", "text", "H 阳台条件项"),
            ("oven-run", "烤箱独立柜与东墙单列排布", "text", "H 柜位、与水槽相邻关系、安装图"),
            ("counter-size", "东墙台面成品外廓（W×D mm）", "text", "含台面挑边、转角与收口"),
            ("fridge-fallback", "冰箱东侧餐区备选落位试排", "text", "尺寸、E01 净宽、操作带、是否采用"),
            ("equipment-moving", "设备与床垫包装搬运", "text", "冰箱／洗碗机／烤箱／洗衣机／床垫；逐项通过或受阻"),
            ("equipment-notes", "设备冲突与待确认项", "textarea", "独立烤箱柜、冰箱开门、洗碗机拉出、烟机外廓、产品安装图编号"),
            ("equipment-photo", "设备照片编号", "text", "FGH-EQ01～FGH-EQ10"),
        ],
    },
    {
        "id": "laundry",
        "code": "FGH-LD",
        "title": "洗衣机三处落位对照",
        "tag": "同一台 650×650",
        "method": "同一台约 650 × 650 mm 洗衣机优先深化阳台 A 南段，机门朝北。核 D04 搬入、门槛、窗扇、给排水、防水和检修。条件不满足时转核西卫 D12。东卫 D08 图面净口约 625 mm，保留进场受阻标记。三处都记录包装搬入、机门全开、检修、给排水、电源和防水条件。",
        "fields": [
            ("washer-envelope", "B01 洗衣机成品外廓（W×D×H mm）", "text", "约 650×650；门／把手另计"),
            ("washer-packaging", "包装外廓（W×D×H mm）", "text", "按拟选型号记录"),
            ("washer-door", "机门全开半径／检修空间（mm）", "text", "分别记录开门与拉出检修"),
            ("west-bath-size", "西卫净尺寸与洁具占位", "text", "图面估读约 3050×1550；门扇、洗手台、马桶"),
            ("west-bath-entry", "西卫 D12 进场瓶颈（mm）", "number", "门洞／门扇／转角最窄净宽"),
            ("west-bath-door", "西卫洁具与门扇占位", "text", "洗手台／马桶／淋浴；门扇与把手开度"),
            ("west-bath-services", "西卫给排水／电源／防水", "text", "位置／条件／可改造范围"),
            ("west-bath-trial", "西卫洗衣试排", "text", "可放／受阻／待确认；记录具体阻点"),
            ("east-bath-entry", "东卫 D08 进场瓶颈（mm）", "number", "图面净宽约 625，现场实测"),
            ("east-bath-door", "东卫门扇与洁具占位", "text", "D08 开向／角度；淋浴／马桶／洗手台"),
            ("east-bath-size", "东卫净尺寸与洁具占位", "text", "图面估读约 1650×1690；淋浴／马桶／洗手台"),
            ("east-bath-services", "东卫给排水／电源／防水", "text", "位置／条件／可改造范围"),
            ("east-bath-trial", "东卫洗衣试排", "text", "可放／受阻／待确认；记录具体阻点"),
            ("balcony-a-use", "阳台 A 原设计用途与防水", "text", "原图依据／物业意见／地漏／防水／门槛"),
            ("balcony-a-door", "阳台 A D04 门槛与 X3 玻璃界面", "text", "门槛高差／开向／可保持角度／墙垛"),
            ("balcony-a-size", "阳台 A 可用落位尺寸（mm）", "text", "图面估读约 950×2900，扣除柜体与门槛"),
            ("balcony-a-services", "阳台 A 给排水／电源／门槛", "text", "现有接口、排水用途、防水、门槛高差"),
            ("balcony-a-trial", "阳台 A 洗衣试排", "text", "可放／受阻／待确认；记录具体阻点"),
            ("laundry-choice", "按实测初选洗衣落位", "text", "西卫／东卫／阳台 A／暂不选定"),
            ("laundry-compare", "三处落位逐项比较", "textarea", "分别：包装搬入／机门全开／检修／给排水／电源／防水／业主意见"),
            ("laundry-notes", "洗衣落位比较记录", "textarea", "三处逐项：搬入、开门、检修、给排水、电源、防水、业主意见"),
            ("laundry-photo", "洗衣照片编号", "text", "FGH-LD01～FGH-LD12"),
        ],
    },
]


GAS_FIELDS = [
    ("gas-source", "原燃气点位置／表阀", "text", "室内东厨／阳台 C；管径与可保持位置"),
    ("gas-flue", "原烟道位置与截面", "text", "室内／阳台；接驳方向与条件"),
    ("gas-property", "物业与燃气单位确认", "text", "灶位／隔断／补风／排烟路径；单位、日期、意见编号"),
    ("gas-makeup", "补风条件", "text", "门窗面积／开启方式／机械补风"),
    ("gas-separation", "隔断与门窗条件", "text", "阳台 C 是否为可开敞空间；门／窗／隔断要求"),
    ("gas-clearance", "灶前站位与操作净距（mm）", "number", "按产品图和现场实测"),
    ("gas-route", "端热锅经过 D06 的转角", "text", "H 重点；记录最窄净宽和碰触点"),
    ("gas-trial", "燃气方案条件结论", "text", "可深化／阻点明确／待确认"),
    ("gas-notes", "燃气与排烟记录", "textarea", "原气点、原烟道、D06 净口、窗扇、补风、确认路径、照片编号"),
    ("gas-photo", "燃气照片编号", "text", "FGH-GS01～FGH-GS08"),
]


SIGNOFF_FIELDS = [
    ("gate-common-layout", "共用布局与 D09／E01 模板", "text", "通过／受阻／待确认；900 mm 目标与实测分列"),
    ("gate-fridge", "冰箱两处落位与开门状态", "text", "东北角朝西／北墙朝东／保留原布置；记录阻点差值"),
    ("gate-multifunction", "多功能房办公与留宿", "text", "两种状态分别通过／受阻／待确认"),
    ("gate-storage", "西客厅封闭收纳调整", "text", "柜门、取用带与路线复核，家政物品容量缺口另记"),
    ("gate-study", "书房工位与机电条件", "text", "单人工位、双人让行、D03 实测、X4 与专业点位确认"),
    ("gate-serving", "端菜路线与四椅净宽", "text", "通过／受阻／待确认"),
    ("gate-moving", "设备与包装搬运", "text", "通过／受阻／待确认"),
    ("gate-gas", "燃气与排烟条件", "text", "通过／阻点明确／待确认"),
    ("gate-laundry", "洗衣落位与机电", "text", "西卫／东卫／阳台 A 的可用结果"),
    ("gate-change", "改动量核对", "text", "墙体／门窗／机电／防水／柜体；逐项记录变动"),
    ("open-conflicts", "未决冲突位置与调整", "text", "位置／可行调整／复测结果"),
    ("owner-date", "业主确认日期", "date", ""),
    ("signoff-notes", "定版结论与待确认项", "textarea", "图面估算与现场实测分列；现场无法确认时保留阻点并暂停相关下单"),
]


LIVING_BRANCHES = (
    ("D01", "次卧", 900, "沙发背后"),
    ("D02", "主卧", 900, "客厅东侧分流"),
    ("D03", "书房", 900, "客厅东侧分流"),
    ("D04", "阳台 A", 900, "沙发背后"),
    ("D12", "西卫", 800, "客厅东侧分流"),
)

LIVING_CONDITIONS = (
    ("daily", "normal", "日常摆位"),
    ("storage", "storage-access", "封闭柜取物"),
    ("tv", "tv-service", "电视柜检修"),
)


def living_check_fields(walks=()):
    """Return five branch checks for each of H's three living-room conditions."""
    estimates = {(walk["door_id"], walk["condition"]): walk["model_clear_mm"] for walk in walks}
    fields = []
    for branch, room, target, approach in LIVING_BRANCHES:
        for suffix, condition, condition_label in LIVING_CONDITIONS:
            estimate = estimates.get((branch, condition))
            estimate_text = f" · 图面估算 {estimate} mm" if estimate is not None else ""
            fields.append((
                f"living-check-{branch.lower()}-{suffix}",
                f"{branch} {room} · {condition_label}（{target} × {target} mm）{estimate_text}",
                "text",
                f"现场实测最窄净宽（mm）及模板通行结果 · {approach}",
            ))
    return fields


LIVING_FIELDS = [
    ("living-sofa-north", "L01 沙发背距北墙（mm）", "number", "图面目标 950"),
    ("living-sofa-west", "L01 沙发西端距西侧完成面（mm）", "number", "图面目标 1000"),
    ("living-sofa-note", "L01 沙发朝南及实际外廓", "text", "2631 × 843 mm；记录包装、拆分和西端转身空间"),
    ("living-tv-rear", "L04 电视柜背后距南墙（mm）", "number", "图面试排 25"),
    ("living-tv-axle", "L04 与沙发中轴对齐偏差（mm）", "number", "沿南墙布置；实测柜体中心和两端"),
    ("living-tv-position", "L04 电视柜定位与南墙完成面", "text", "1817 × 275 mm；记录插座、网口、踢脚和收口"),
    ("living-tv-services", "电视、机顶盒、音响与线缆", "text", "集中在 L04，线缆沿南墙或柜内；插头、散热和网口"),
    ("living-tv-distance", "实际坐姿视距（mm）", "number", "沙发坐面至屏幕，定尺前复核"),
    ("living-tv-glare", "阳台侧反光与观看条件", "text", "时段、窗帘／遮光、屏幕朝向和业主意见"),
    ("living-tv-service", "L03 让位距离（mm）", "number", "茶几向沙发侧试移 200"),
    ("living-tv-drawer", "L04 抽屉全开实际外伸（mm）", "number", "按实物或安装图复核"),
    ("living-tv-envelope", "L04 检修实际外廓（宽 × 深 mm）", "text", "记录检修所需尺寸和茶几移位后的实测净距"),
    ("living-coffee-size", "L03 茶几成品外廓（W×D×H mm）", "text", "保留 1012 × 387 mm；含拉手和突出物"),
    ("living-coffee-gap", "L03 北缘距沙发前缘（mm）", "number", "图面目标约 400"),
    ("living-coffee-clear", "L03 同轴与检修后净距（mm）", "number", "记录与沙发、电视柜及两侧通行最窄值"),
    ("living-storage-size", "南墙封闭收纳成品外廓（mm）", "text", "1200 × 400 推拉柜＋900 × 400 续接矮柜"),
    ("living-storage-front", "封闭柜前取物带（mm）", "number", "图面目标 450；记录门扇、拉手和站立位置"),
    ("living-storage-inventory", "家政物品盘点与柜内容量", "textarea", "逐项：物品、外廓、数量、西客厅柜位、可用容量、缺口"),
    ("living-template-start", "D10 门扇扫掠区以西起步点", "text", "记录 D10 开启角度、扫掠边界、把手和实际起步位置"),
    ("living-turn-west", "沙发西端转身空间", "text", "次卧／阳台 A 分支通过沙发背后；实测最窄净宽和转身"),
    ("living-d10-clear", "D10 既有净口实测（mm） · 图面约 600 mm", "number", "量门套、门槛、完成面和门扇角"),
    ("living-d12-clear", "D12 既有净口实测（mm） · 图面约 750 mm", "number", "门前段另按 800 mm 模板复核转身"),
    ("living-delivery-package", "沙发实际包装／拆分最大外廓（mm）", "text", "W×D×H；包装、拆扶手／拆靠背状态分别记录"),
    ("living-delivery-route", "D11 → D10 → 西客厅搬入路线", "textarea", "逐段最窄净口、门槛、转角、可保持门扇角度和通过结果"),
    ("living-obstruction", "受阻位置、工况与差值", "textarea", "编号／定位、家具状态、模板尺寸、实测与目标差值"),
    ("living-retest", "调整后复测与定尺结论", "textarea", "调整项、复测位置、结果；未通过项暂停相关下单"),
    ("living-notes", "西客厅复核结论与待确认项", "textarea", "定尺、机电、反光、容量缺口和复测再定尺"),
]


STUDY_STATION = {
    "id": "study",
    "code": "H-STUDY",
    "title": "书房工位、机电与收纳",
    "tag": "现场复尺待填",
    "method": (
        "主图按北端 1200 × 600 mm 单人工位及书房西墙书柜放样。双工位沿东墙，每桌 1100 × 550 mm，"
        "两人就坐时图面侧边约 320 mm。靠门工位起身收椅时椅背超出桌沿不超过 300 mm，图面约余 670 mm。"
        "室内按 650 mm 连续试走，D03 净口单列。家政柜物品先盘点西客厅封闭柜可用容量。"
    ),
    "fields": [
        ("study-room-size", "书房完成面净尺寸（mm）", "text", "东西宽、南北长、墙脚和突出物"),
        ("study-d03-clear", "D03 既有最窄净口（mm）", "number", "门套、门槛和五金实测，另核桌板搬入"),
        ("study-single-layout", "单人桌、拉椅与书柜取物", "textarea", "北端桌位、取书带、D03 至座位的连续通行"),
        ("study-dual-seated", "双工位两人就坐侧边余量（mm）", "number", "图面约 320 mm，实测桌前和椅后占位"),
        ("study-tuck-projection", "收椅后椅背超出桌前缘（mm）", "number", "按不超过 300 mm 放样"),
        ("study-dual-tucked", "双工位收椅后室内连续净宽（mm）", "number", "D03 门内至内侧工位，目标 650 mm"),
        ("study-dual-route", "双人进出与让行结论", "textarea", "两人就坐、靠门工位起身收椅、从 D03 走到内侧工位及离场"),
        ("study-window-glare", "X4 窗扇开启与屏幕反光", "text", "开度、窗台、桌面和日常使用位置"),
        ("study-power-data", "电源、网口及走线", "textarea", "位置、主机和线缆占位，相应专业人员核定"),
        ("study-former-services", "原厨给排水及燃气点位", "textarea", "记录现状、与家具距离及专业核定结果"),
        ("study-storage-inventory", "移出家政物品与接收柜容量", "textarea", "逐项盘点，记录西客厅封闭柜的可用空间"),
        ("study-storage-gap", "家政收纳缺口及去处", "textarea", "列缺口与待定去处，确认后再定柜"),
    ],
}


def scheme_stations(scheme, living_checks=None):
    """Return the common stations with the H-specific checkpoints and groups."""
    if scheme != "H":
        return COMMON_STATIONS
    check_fields = list(living_checks or living_check_fields())
    stations = []
    for station in COMMON_STATIONS:
        if station["id"] not in {"routes", "common-layout", "laundry"}:
            stations.append(station)
            continue
        updated = dict(station)
        if station["id"] == "routes":
            updated["title"] = "端菜、四椅与餐厅通行"
            updated["method"] = (
                "沿 1190 × 700 mm 南北向四人桌复核北端落菜和东侧主通道。四椅各外拉 450 mm 后，"
                "分别走阳台 C → D06 → 室内落台 → E02 → E01 → 餐桌北端、餐厅至多功能房及 E01 → D08。"
                "东过道地面保持净空。单列 D06 门槛、窗扇、灶前站位和 E02／烤箱门开启冲突。"
            )
            stations.append(updated)
            continue
        if station["id"] == "common-layout":
            updated["title"] = "餐厅、东过道、西客厅与封闭收纳"
            updated["method"] = (
                "餐厅布置 1190 × 700 mm 南北向四人桌，桌西边距西墙 1350 mm，北端落菜。西墙北段布置"
                " 1200 × 350 mm 餐边柜，距北墙 300 mm，柜前留 450 mm。原餐厅书柜移入书房。"
                "四椅各外拉 450 mm，D09 门内至 E01 的连续净宽图面结果为 950 mm。冰箱放餐厅东北角、取用面朝西。"
                "东过道图面净深约 991 mm，地面净空。从 D09 门内以 900 × 900 mm 模板连续试走至 E01，"
                "分别核冰箱关门与全开状态，再走端菜、多功能房和东卫路线。H 洗衣机放东卫东南侧，"
                "阳台 A 腾出原洗衣试排位置，保留窗前通行与机动空间。"
                "西客厅三人沙发 L01 朝南，电视柜 L04 移至南墙。厅内从 D10 门扇扫掠区以西起步，"
                "用 900 × 900 mm 模板分别校核 D01、D02、D03、D04，D12 按 800 × 800 mm 模板复核。"
                "D01、D04 沿沙发背后通行，D02、D03、D12 在客厅东侧分流。"
            )
            legacy_keys = {"balcony-a-location", "balcony-a-door-turn", "balcony-a-fallback",
                           "west-utility-size", "west-utility-bays",
                           "west-low-cabinet", "west-low-route"}
            active_fields = []
            for field_spec in station["fields"]:
                if field_spec[0] in legacy_keys:
                    continue
                if field_spec[0] == "east-bath-packing-note":
                    field_spec = (
                        "east-bath-packing-note", "D08 图面净口与包装余量", "text",
                        "H：图面净口约 625 mm，比 600 mm 机身宽度多 25 mm；包装另记",
                    )
                active_fields.append(field_spec)
            active_fields.extend([
                ("dining-sideboard", "餐边柜定位、外廓和取物带", "text", "1200 × 350 mm，距北墙 300 mm，柜前 450 mm"),
                ("east-passage-clear", "东过道南北向最窄净深（mm）", "number", "图面约 991 mm，核 E01、E02、D08 转角及突出物"),
            ])
            legacy_fields = [field_spec for field_spec in station["fields"]
                             if field_spec[0] in legacy_keys]
            current_fields = LIVING_FIELDS
            updated["fields"] = active_fields + current_fields + check_fields + legacy_fields
            updated["field_groups"] = [
                {
                    "title": "H 餐厅与共用布局",
                    "note": "以下为当前 H 方案的现场复核项。",
                    "fields": active_fields,
                },
                {
                    "title": "H 西客厅家具、电器与操作外廓",
                    "note": "L01、L03、L04 和南墙封闭收纳沿用现有成品尺寸。定位、操作外廓与通行路线在此统一记录。",
                    "fields": current_fields,
                },
                {
                    "title": "H 西客厅五条分支 · 三种工况",
                    "note": (
                        "每行对应一条厅内分支和一种使用工况，共 15 项。"
                        "D01、D02、D03、D04 按 900 × 900 mm 模板，D12 按 800 × 800 mm 模板。"
                        "标签列出图面估算，填写现场最窄净宽及模板通行结果。"
                    ),
                    "fields": check_fields,
                },
                {
                    "title": "旧版草稿字段",
                    "legacy": True,
                    "note": "旧版阳台 A 洗衣、D12 转核、西家政柜及西客厅旧收纳字段保留用于草稿导入与导出。",
                    "fields": legacy_fields,
                },
            ]
            stations.append(updated)
            continue
        stations.append(STUDY_STATION)
        updated["title"] = "东卫洗衣机落位与搬入"
        updated["tag"] = "600×720 · 机门朝西"
        updated["method"] = "H 按 600 × 720 mm 机身将洗衣机放在东卫东南侧，机门朝西，沿用东侧和南侧定位线。按产品安装图复核机身、开门带及检修带均在东卫范围内，并与洁具和 D08 门扇扫掠区错开。沿 D11 → D09 → E01 → D08 量最窄净口、门槛和转角，分别用包装与裸机最大外廓试走。D08 图面净口约 625 mm，比机身宽度多 25 mm。重点核 720 mm 机深在东过道及入卫后的转向，以及把手、接管、机门全开、洁具使用、排水、防水、电源和检修。进场或安装条件未通过时记录阻点和差值，暂停该机型下单及相关柜体定尺。旧版阳台 A、西卫与东卫对照字段保留在下方，已有草稿仍可导入。"
        active_fields = [
            ("washer-width", "H B01 机身宽度（mm）", "number", "目标 600；按拟选型号铭牌与安装图"),
            ("washer-depth", "H B01 机身深度（mm）", "number", "目标 720；含门／把手外凸另记"),
            ("east-bath-position", "H 东卫东南侧定位线", "text", "东侧／南侧定位线与机身、开门带、检修带外廓"),
            ("east-bath-door-sweep", "D08 门扇扫掠与洗衣机错开", "text", "门扇角度、把手、机身和检修带；记录净距"),
            ("east-bath-open", "机门全开、洁具使用与检修", "text", "机门朝西；与淋浴／马桶／洗手台同时使用的净距"),
            ("east-bath-route", "D11 → D09 → E01 → D08 搬入净口", "textarea", "逐段最窄净口、门槛、转角；包装与裸机最大外廓分别试走"),
            ("east-bath-depth-turn", "720 mm 机深在东过道与入卫转向", "text", "东过道、D08 门槛内、东南落位前的转向"),
            ("east-bath-handles", "把手、接管与排水／电源", "text", "把手外凸、进排水位置、坡度、插座与防水"),
            ("east-bath-maintenance", "东卫防水与检修条件", "text", "地面防水、排水、检修空间、安装图编号"),
            ("washer-packaging", "H 包装外廓（W×D×H mm）", "text", "按拟选 H 型号记录；包装与裸机分别试走"),
            ("washer-door", "机门全开半径／检修空间（mm）", "text", "机门朝西；分别记录开门与拉出检修"),
            ("east-bath-entry", "东卫 D08 进场瓶颈（mm）", "number", "图面净口约 625；比 600 mm 机身宽度多 25 mm"),
            ("east-bath-door", "东卫门扇与洁具占位", "text", "D08 开向／角度；淋浴／马桶／洗手台"),
            ("east-bath-size", "东卫净尺寸与洁具占位", "text", "核对机身、开门带、检修带均在东卫范围内"),
            ("east-bath-services", "东卫给排水／电源／防水", "text", "位置／条件／可改造范围"),
            ("east-bath-trial", "东卫洗衣试排", "text", "可放／受阻／待确认；记录具体阻点"),
            ("laundry-choice", "按实测确认洗衣落位", "text", "H：东卫／暂不选定"),
            ("laundry-compare", "H 东卫落位核验结果", "textarea", "机身 600 × 720／包装搬入／机门朝西／检修／洁具／给排水／电源／防水／业主意见"),
            ("laundry-notes", "H 东卫搬入与安装记录", "textarea", "D11 → D09 → E01 → D08 各净口、门槛、转角、机深转向、把手、接管、机门全开与检修"),
            ("laundry-photo", "洗衣照片编号", "text", "FGH-LD01～FGH-LD12"),
        ]
        legacy_keys = {
            "washer-envelope", "west-bath-size", "west-bath-entry", "west-bath-door",
            "west-bath-services", "west-bath-trial", "balcony-a-use", "balcony-a-door",
            "balcony-a-size", "balcony-a-services", "balcony-a-trial",
        }
        legacy_fields = []
        for field_spec in station["fields"]:
            if field_spec[0] not in legacy_keys:
                continue
            if field_spec[0] == "washer-envelope":
                field_spec = (
                    "washer-envelope", "历史 B01 洗衣机外廓（旧对照）", "text",
                    "旧草稿约 650×650；H 当前按 600 × 720 mm，见上方当前字段",
                )
            legacy_fields.append(field_spec)
        updated["fields"] = active_fields + legacy_fields
        updated["field_groups"] = [
            {
                "title": "H 东卫当前落位与搬入",
                "note": "以下字段用于当前 600 × 720 mm 机型和东卫东南侧落位。",
                "fields": active_fields,
            },
            {
                "title": "旧版草稿字段",
                "legacy": True,
                    "note": "以下旧版阳台 A、西卫及 B01 650×650 项继续参与导入、保存和导出，供旧草稿复核。",
                "fields": legacy_fields,
            },
        ]
        stations.append(updated)
    return stations


def signoff_fields(scheme):
    """Return sign-off fields with H's living-room and laundry checkpoints."""
    if scheme != "H":
        return SIGNOFF_FIELDS
    result = []
    for field_spec in SIGNOFF_FIELDS:
        if field_spec[0] == "gate-common-layout":
            field_spec = (
                "gate-common-layout", "共用布局、餐厅与西客厅模板", "text",
                "D09／E01 及五条西客厅分支；900／800 mm 目标与实测分列",
            )
        if field_spec[0] == "gate-storage":
            field_spec = (
                "gate-storage", "西客厅封闭收纳、取物与容量", "text",
                "南墙 1200 × 400＋900 × 400 mm；柜前 450 mm 与家政容量缺口",
            )
        if field_spec[0] == "gate-laundry":
            field_spec = (
                "gate-laundry", "洗衣落位、搬入与机电（H 东卫）", "text",
                "东卫 600 × 720 mm、机门朝西及 D11 → D09 → E01 → D08 结果",
            )
        result.append(field_spec)
    result.insert(4, (
        "gate-west-living",
        "西客厅家具、电器、五条分支与搬入",
        "text",
        "三种工况逐项结果；D11 → D10 → 西客厅按实际沙发包装／拆分外廓",
    ))
    return result


STYLES = """
:root { color-scheme: light; --paper:#f7f5ed; --sheet:#fffdf8; --ink:#26342e; --muted:#53655c; --line:#c9d3c9; --soft:#edf1e9; --accent:#245d4b; --warn:#9c6920; --warn-soft:#fff2d4; --field:#fff; }
* { box-sizing:border-box; }
[hidden] { display:none !important; }
body { margin:0; background:var(--paper); color:var(--ink); font:16px/1.62 "Microsoft YaHei","Noto Sans CJK SC","PingFang SC",sans-serif; }
main { width:min(100% - 2rem, 76rem); margin:0 auto 3rem; }
a { color:var(--accent); text-underline-offset:.18em; }
:focus-visible { outline:3px solid #317558; outline-offset:2px; }
h1,h2,h3,p { margin:0; }
h1 { font-size:clamp(1.8rem,4.4vw,2.9rem); line-height:1.18; }
h2 { font-size:clamp(1.2rem,2.7vw,1.55rem); }
h3 { font-size:1rem; }
header { padding:1.8rem 0 1rem; }
header p { margin-top:.6rem; color:var(--muted); }
nav,.actions { display:flex; flex-wrap:wrap; gap:.5rem 1rem; }
nav { margin-top:.9rem; padding-top:.7rem; border-top:1px solid var(--line); }
nav a { font-size:.92rem; }
.status { margin-top:.75rem; padding:.6rem .75rem; background:var(--warn-soft); border-left:.25rem solid var(--warn); }
.toolbar,.panel,.section { background:var(--sheet); border:1px solid var(--line); border-radius:.5rem; }
.toolbar { position:sticky; top:0; z-index:2; margin-bottom:1rem; padding:.65rem .8rem; }
.toolbar .status { margin:.45rem 0 0; background:none; border:0; padding:0; color:var(--muted); font-size:.9rem; }
button { min-height:2.6rem; padding:.45rem .8rem; border:1px solid #81958a; border-radius:.3rem; background:var(--sheet); color:var(--ink); font:inherit; cursor:pointer; }
button:hover { background:var(--soft); }
button.primary { background:var(--accent); border-color:var(--accent); color:#fff; }
button.primary:hover { background:#194a3a; }
.panel,.section { padding:clamp(.85rem,2.4vw,1.3rem); margin-bottom:1rem; scroll-margin-top:4rem; }
.panel ul,.panel ol { padding-left:1.35rem; margin:.5rem 0 0; }
.lede { color:var(--muted); }
.section-head { display:flex; justify-content:space-between; align-items:baseline; gap:.5rem 1rem; flex-wrap:wrap; }
.station-id { color:var(--accent); font-variant-numeric:tabular-nums; margin-right:.4em; }
.tag { display:inline-block; padding:.08rem .45rem; border:1px solid #d4b270; border-radius:99px; background:var(--warn-soft); color:#724b10; font-size:.78rem; font-weight:600; }
.method { margin-top:.5rem; color:var(--muted); }
.fields { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr)); gap:.65rem .85rem; margin-top:.9rem; }
.field { display:block; min-width:0; }
.field-name { display:block; font-weight:600; }
.wide { grid-column:1/-1; }
input,select,textarea { display:block; width:100%; min-width:0; min-height:2.65rem; margin:.2rem 0 0; padding:.42rem .55rem; color:var(--ink); background:var(--field); border:1px solid #81958a; border-radius:.3rem; font:inherit; }
textarea { min-height:4.8rem; resize:vertical; }
.summary { width:100%; border-collapse:collapse; margin-top:.65rem; background:var(--sheet); font-size:.92rem; }
.summary th,.summary td { padding:.55rem .6rem; border-bottom:1px solid var(--line); text-align:left; vertical-align:top; }
.summary th { background:var(--soft); }
.gate-list { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,17rem),1fr)); gap:.65rem; margin-top:.7rem; }
.gate { padding:.7rem .75rem; border:1px solid var(--line); border-radius:.35rem; }
.gate strong { display:block; }
.print-only { display:none; }
footer { padding:0 0 2rem; color:var(--muted); font-size:.88rem; }
@page { size:A3 portrait; margin:12mm; }
@media (max-width:36rem) { main { width:min(100% - 1rem,76rem); } .toolbar { position:static; } .actions button { flex:1 1 42%; } .summary { min-width:40rem; } }
@media print {
  body { background:#fff; color:#000; font-size:8.5pt; line-height:1.3; }
  main { width:auto; margin:0; }
  header { padding:0 0 3mm; }
  h1 { font-size:19pt; } h2 { font-size:11.5pt; break-after:avoid; } h3 { font-size:9.5pt; break-after:avoid; }
  nav,.toolbar,.screen-only,.actions { display:none !important; }
  .status,.panel,.section { margin:0 0 3mm; padding:2.5mm 0 0; background:none; border:0; border-top:1px solid #888; border-radius:0; }
  .status { border:0; padding:0; }
  .fields { display:grid; grid-template-columns:repeat(3,1fr); gap:1.2mm 3mm; margin-top:1.5mm; }
  .field { break-inside:avoid; }
  input,select,textarea { display:none !important; }
  .print-only { display:block; }
  .print-value { min-height:1.5em; border-bottom:1px solid #999; white-space:pre-wrap; overflow-wrap:anywhere; }
  .summary { font-size:7.8pt; break-inside:avoid; }
  .summary th,.summary td { padding:1mm 1.4mm; }
  .gate-list { grid-template-columns:repeat(2,1fr); gap:1.5mm; }
  .gate { padding:1.5mm 2mm; break-inside:avoid; }
  footer { padding:0; }
}
"""


H_GROUP_STYLES = """
.field-group { min-width:0; margin:1rem 0 0; padding:.65rem .75rem .8rem; border:1px solid var(--line); border-radius:.4rem; background:var(--soft); }
.field-group legend { padding:0 .35rem; font-weight:700; }
.field-group .fields { margin-top:.25rem; }
.group-note { margin-top:.2rem; color:var(--muted); font-size:.9rem; }
@media print {
  .field-group { margin-top:2mm; padding:1.5mm; border-color:#aaa; break-inside:auto; }
  .field-group .fields { margin-top:1mm; }
}
"""


def esc(value):
    return html.escape(str(value), quote=True)


def normalized_scheme(value):
    identifier = str(value.get("id") or value.get("scheme") or "").upper()
    if identifier not in SCHEMES:
        raise ValueError("The field record requires Scheme H")
    return identifier


def documents_for(scheme, variant):
    defaults = SCHEME_INFO[scheme]["documents"]
    supplied = variant.get("documents") or {}
    result = dict(defaults)
    for key in ("a3", "detail", "kitchen_detail", "layout", "local_detail", "study", "west_living"):
        if supplied.get(key):
            destination = {"kitchen_detail": "detail", "local_detail": "layout"}.get(key, key)
            result[destination] = supplied[key]
    for key in ("laundry", "laundry_west", "laundry_east", "laundry_balcony"):
        if supplied.get(key):
            result["laundry"] = supplied[key]
            break
    return result


def field(label, key, kind, placeholder="", *, wide=False, value=""):
    css = "field wide" if wide or kind == "textarea" else "field"
    attributes = f' data-key="{esc(key)}"'
    if value:
        attributes += f' value="{esc(value)}"'
    if placeholder:
        attributes += f' placeholder="{esc(placeholder)}"'
    if kind == "textarea":
        control = f'<textarea{attributes}></textarea>'
    elif kind == "number":
        control = f'<input type="number" step="any"{attributes}>'
    else:
        control = f'<input type="{esc(kind)}"{attributes}>'
    return (f'<label class="{css}"><span class="field-name">{esc(label)}</span>'
            f'{control}</label>')


def render_fields(fields):
    # The station tuples use (key, label, control, help), while field() takes
    # the human-facing label before the data key.  Reorder them at the render
    # boundary so every tuple keeps its reading-friendly order.
    return "\n".join(field(label, key, kind, placeholder)
                     for key, label, kind, placeholder in fields)


def section(station):
    if station.get("field_groups"):
        sections = []
        for group in station["field_groups"]:
            title = esc(group["title"])
            fields = (f'<p class="group-note">{esc(group["note"])}</p>'
                      f'<div class="fields">{render_fields(group["fields"])}</div>')
            if group.get("legacy"):
                sections.append(f'<details class="field-group"><summary>{title}</summary>{fields}</details>')
            else:
                sections.append(f'<fieldset class="field-group"><legend>{title}</legend>{fields}</fieldset>')
        groups = "".join(sections)
    else:
        groups = f'<div class="fields">{render_fields(station["fields"])}</div>'
    return f'''<section id="{esc(station["id"])}" class="section" aria-labelledby="{esc(station["id"])}-title">
    <div class="section-head"><h2 id="{esc(station["id"])}-title"><span class="station-id">{esc(station["code"])}</span>{esc(station["title"])}</h2><span class="tag">{esc(station["tag"])}</span></div>
    <p class="method">{esc(station["method"])}</p>
    {groups}
  </section>'''


def inline_script(scheme):
    draft_key = f"162furnish:R04-{scheme}:field-measurement:v1"
    legacy_draft_keys = [
        f"162furnish:R04-{scheme}:field-measurement:v1",
        f"162furnish:R04-{scheme}:field-record:v1",
        f"162furnish:R04-{scheme}:measurements:v1",
        f"162furnish:R04-{scheme}:measurements",
    ]
    return f'''<script>
(() => {{
  "use strict";
  const draftKey = {json.dumps(draft_key, ensure_ascii=False)};
  const legacyDraftKeys = {json.dumps(legacy_draft_keys, ensure_ascii=False)};
  const planVersion = "R04-{scheme}";
  const status = document.getElementById("status");
  const form = document.querySelector("main");
  const inputs = [...document.querySelectorAll("[data-key]")];
  const byKey = new Map(inputs.map(input => [input.dataset.key, input]));

  function setStatus(message, error = false) {{
    status.textContent = message;
    status.dataset.error = String(error);
  }}

  function values() {{
    const record = {{}};
    for (const input of inputs) record[input.dataset.key] = input.value;
    return record;
  }}

  function apply(record) {{
    for (const input of inputs) input.value = record[input.dataset.key] ?? "";
    updatePrintedValues();
  }}

  function recordFrom(value, allowCurrentExport = false) {{
    if (!value || typeof value !== "object" || Array.isArray(value)) return null;
    if (allowCurrentExport && ("project" in value || "plan_version" in value)) {{
      if (value.project !== undefined && value.project !== "162furnish") return null;
      if (value.plan_version !== undefined && value.plan_version !== planVersion) return null;
      value = value.readings;
      if (!value || typeof value !== "object" || Array.isArray(value)) return null;
    }}
    return value;
  }}

  function knownRecord(value, allowCurrentExport = false) {{
    const record = recordFrom(value, allowCurrentExport);
    if (!record) return null;
    const known = Object.fromEntries(Object.entries(record).filter(([key, value]) =>
      byKey.has(key) && typeof value === "string"));
    return Object.keys(known).length ? known : null;
  }}

  function updatePrintedValues() {{
    for (const input of inputs) {{
      const wrapper = input.closest(".field");
      if (!wrapper) continue;
      let printed = wrapper.querySelector(":scope > .print-value");
      if (!printed) {{
        printed = document.createElement("span");
        printed.className = "print-value print-only";
        wrapper.append(printed);
      }}
      printed.textContent = input.value || " ";
    }}
  }}

  function save() {{
    try {{
      localStorage.setItem(draftKey, JSON.stringify(values()));
      setStatus("草稿已保存到当前浏览器。");
    }} catch {{
      setStatus("当前浏览器无法保存草稿。请导出 JSON 保留记录。", true);
    }}
  }}

  function download(name, mimeType, content) {{
    const url = URL.createObjectURL(new Blob([content], {{type: mimeType}}));
    const link = document.createElement("a");
    link.href = url;
    link.download = name;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }}

  function print() {{
    updatePrintedValues();
    window.print();
  }}

  function csvCell(value) {{
    const text = String(value ?? "");
    return text.includes('"') || text.includes(",") || text.includes("\\r") || text.includes("\\n") ? '"' + text.replaceAll('"', '""') + '"' : text;
  }}

  document.getElementById("save-record").addEventListener("click", save);
  document.getElementById("print-blank").addEventListener("click", print);
  document.getElementById("print-record").addEventListener("click", print);

  document.getElementById("export-json").addEventListener("click", () => {{
    download("R04-{scheme}复尺记录.json", "application/json", JSON.stringify({{
      project: "162furnish",
      plan_version: planVersion,
      exported_at: new Date().toISOString(),
      readings: values(),
    }}, null, 2) + String.fromCharCode(10));
  }});

  document.getElementById("import-json").addEventListener("click", () => document.getElementById("import-file").click());
  document.getElementById("import-file").addEventListener("change", async event => {{
    const file = event.target.files[0];
    if (!file) return;
    try {{
      const parsed = JSON.parse(await file.text());
      const record = knownRecord(parsed, true);
      if (!record) throw new Error("record shape");
      const current = values();
      const differs = Object.keys(current).some(key => current[key] !== (record[key] ?? ""));
      if (differs && Object.values(current).some(value => value !== "") &&
          !window.confirm("导入内容与当前已填记录不同。是否替换当前字段？")) {{
        setStatus("已取消导入，当前记录保持不变。");
        return;
      }}
      apply(record);
      save();
      setStatus("已导入 " + file.name + "。请复核各段记录。");
    }} catch {{
      setStatus("导入失败。请选择 R04-{scheme} 导出的 JSON 草稿。", true);
    }} finally {{
      event.target.value = "";
    }}
  }});

  document.getElementById("export-csv").addEventListener("click", () => {{
    const rows = [["键", "记录项", "值"]];
    for (const input of inputs) {{
      const label = input.closest(".field")?.querySelector(".field-name")?.textContent ?? input.dataset.key;
      rows.push([input.dataset.key, label, input.value]);
    }}
    download("R04-{scheme}复尺记录.csv", "text/csv;charset=utf-8", "\\uFEFF" + rows.map(row => row.map(csvCell).join(",")).join("\\r\\n") + "\\r\\n");
    setStatus("已导出填写记录 CSV。");
  }});

  document.getElementById("clear-record").addEventListener("click", () => {{
    if (!window.confirm("清空本页全部已填记录？导出的文件不会被删除。")) return;
    for (const input of inputs) input.value = "";
    try {{ localStorage.removeItem(draftKey); }} catch {{}}
    updatePrintedValues();
    setStatus("本页记录已清空。");
  }});

  form.addEventListener("input", () => {{
    updatePrintedValues();
    save();
  }});

  try {{
    for (const key of legacyDraftKeys) {{
      const saved = localStorage.getItem(key);
      if (!saved) continue;
      const record = knownRecord(JSON.parse(saved));
      if (!record) continue;
      apply(record);
      setStatus("已恢复当前浏览器中的草稿。");
      break;
    }}
  }} catch {{
    setStatus("当前浏览器无法读取草稿。可继续填写并导出 JSON。", true);
  }}
  updatePrintedValues();
}})();
</script>'''


def record(scheme, variant):
    info = SCHEME_INFO[scheme]
    documents = documents_for(scheme, variant)
    walks = variant.get("west_living", {}).get("walks", ())
    stations = [*scheme_stations(scheme, living_check_fields(walks)), {
        "id": "gas",
        "code": f"{scheme}-GS",
        "title": "燃气、排烟与阳台条件",
        "tag": "专业确认待完成",
        "method": info["gas"] + " 先查原气点、原烟道、D06 实际净口、窗扇开度和阳台原设计防水用途。现场核验通过后再定灶位及相关柜体。",
        "fields": GAS_FIELDS,
    }]
    signoff = {
        "id": "signoff",
        "code": f"{scheme}-SO",
        "title": "定稿核对",
        "tag": "现场与业主确认",
        "method": "验收时核对图纸与表格中的设备和洞口编号，检查门扇、抽屉、椅背及操作区冲突。图面估算与现场实测分列，待确认点明确标注。",
        "fields": signoff_fields(scheme),
    }
    nav = "\n".join(f'<a href="#{esc(item["id"])}">{esc(item["title"])}</a>' for item in stations + [signoff])
    body = "\n".join(section(item) for item in stations + [signoff])
    title = f"R04-{scheme} · 复尺记录与现场核验"
    description = f"162 户型 R04-{scheme} 现场复尺记录。{info['summary']} 实测值留空待填。"
    return f'''<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{esc(description)}">
  <title>{esc(title)}</title>
  <style>{STYLES}{H_GROUP_STYLES if scheme == "H" else ""}</style>
</head>
<body>
<main>
  <header>
    <h1>R04-{scheme} · 复尺记录与现场核验</h1>
    <p>{esc(info["summary"])}</p>
    <p class="status"><strong>当前状态：待现场复尺。</strong> 图面估算、现场实测和业主确认分列。900 mm 为图面试排目标，当前余量很小。燃气、排烟、阳台防水与洗衣机电条件须由相应专业人员确认后，相关方案才进入定版。</p>
    <nav aria-label="复尺记录目录">{nav}<a href="{esc(BOOKLET)}">H 方案册</a><a href="{esc(DIMENSIONS)}" download>H 尺寸表 CSV</a></nav>
  </header>

  <div class="toolbar screen-only">
    <div class="actions">
      <button type="button" id="save-record" class="primary">保存本机草稿</button>
      <button type="button" id="export-json">导出 JSON 草稿</button>
      <button type="button" id="import-json">导入 JSON 草稿</button>
      <input type="file" id="import-file" accept=".json,application/json" hidden>
      <button type="button" id="export-csv">导出填写记录 CSV</button>
      <button type="button" id="print-blank">打印空白 A3 表</button>
      <button type="button" id="print-record">打印当前记录</button>
      <button type="button" id="clear-record">清空草稿</button>
    </div>
    <p id="status" class="status" role="status" aria-live="polite"></p>
  </div>

  <section class="panel" aria-labelledby="drawing-links-title">
    <h2 id="drawing-links-title">图纸与记录</h2>
    <ul>
      <li><a href="{esc(documents["a3"])}">A3 1∶50 全户图</a></li>
      <li><a href="{esc(documents["detail"])}">东厨与阳台放大图</a></li>
      <li><a href="{esc(documents["layout"])}">局部放样图 · 餐厅／多功能房／西客厅／阳台 A</a></li>
      <li><a href="{esc(documents["west_living"])}">西客厅五条分支与三种工况放样图</a></li>
      <li><a href="{esc(documents["study"])}">书房单人、双人工位放样图</a></li>
      <li><a href="{esc(documents["laundry"])}">东卫洗衣机落位与搬入小图</a></li>
      <li><a href="../reference/original-floor-plan.jpg">原始户型图</a></li>
      <li><a href="{esc(BOOKLET)}">H 方案册</a></li>
      <li><a href="{esc(DIMENSIONS)}" download>尺寸表 CSV</a></li>
    </ul>
  </section>

  {body}

  <footer>
    <p>图纸按 1∶50 校准底图生成，现场数据另行实测。<a href="../data/r04-source.json">源图校准数据</a></p>
  </footer>
</main>

{inline_script(scheme)}
</body>
</html>
'''


def outputs(variants, source=None):
    """Return the generated Scheme H offline record."""
    del source  # Reserved for future calibrated checkpoints; records are stable templates.
    if not variants:
        raise ValueError("The field record requires Scheme H")
    generated = {}
    seen = set()
    for variant in variants:
        scheme = normalized_scheme(variant)
        if scheme in seen:
            raise ValueError(f"Duplicate field record: {scheme}")
        seen.add(scheme)
        generated[f"docs/R04-{scheme}复尺记录.html"] = record(scheme, variant)
    return generated
