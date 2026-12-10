"""Generate the offline F/G/H field-measurement records.

The records share a common measurement contract.  Only the cooking and
laundry positions change between schemes, so a reading can be carried between
sheets without losing a checkpoint.  All observed values start blank.
"""

import html
import json
SCHEMES = ("F", "G", "H")
BOOKLET = "R04-F-G-H方案对比册.html"
DIMENSIONS = "../tables/r04-fgh-dimensions.csv"


SCHEME_INFO = {
    "F": {
        "name": "室内燃气＋阳台干区",
        "summary": "东厨房沿东墙单列燃气灶、烟机、水槽和洗碗机，阳台 C 作浅柜、干式备餐与收纳。",
        "documents": {
            "a3": "../drawings/r04-f-full.svg",
            "detail": "../drawings/r04-f-kitchen.svg",
            "layout": "../drawings/r04-f-details.svg",
            "laundry": "../drawings/r04-f-laundry.svg",
        },
        "kitchen": "燃气灶、烟机、水槽、洗碗机沿东墙单列。",
        "balcony": "浅柜、干式备餐和收纳，不设洗切或燃气设备。",
        "gas": "室内原燃气点与烟道优先核验，作为布置和改动量基准。",
    },
    "G": {
        "name": "室内燃气＋阳台洗切",
        "summary": "保留室内燃气灶与烟机，室内台面承担切配和落盘，阳台 C 试排紧凑水槽及洗切台。",
        "documents": {
            "a3": "../drawings/r04-g-full.svg",
            "detail": "../drawings/r04-g-kitchen.svg",
            "layout": "../drawings/r04-g-details.svg",
            "laundry": "../drawings/r04-g-laundry.svg",
        },
        "kitchen": "室内保留燃气灶、烟机，利用台面切配和落盘。",
        "balcony": "在 D06 可达一侧试排紧凑水槽和洗切台。",
        "gas": "先核室内原燃气点与烟道可用性，阳台洗切单独判定给排水与防水。",
    },
    "H": {
        "name": "阳台燃气＋室内洗切",
        "summary": "室内承担水槽、洗碗机、主备餐台和热菜落台，阳台 C 条件试排燃气灶和烟机。",
        "documents": {
            "a3": "../drawings/r04-h-full.svg",
            "detail": "../drawings/r04-h-kitchen.svg",
            "layout": "../drawings/r04-h-details.svg",
            "laundry": "../drawings/r04-h-laundry.svg",
        },
        "kitchen": "水槽、洗碗机、主备餐台和热菜落台。",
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
            ("project-name", "项目／房号", "text", "162 户型 · R04-F/G/H"),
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
            ("table-size", "四人桌成品外廓（W×D×H mm）", "text", "图面约 1190×750；含拉手与保护层"),
            ("table-position", "餐桌定位与南北向朝向", "text", "距书柜／墙／活动区基准"),
            ("chair-size", "餐椅成品外廓（W×D×H mm）", "text", "四把分别记录"),
            ("chair-pull", "四椅各外拉距离（mm）", "number", "目标 450"),
            ("serving-trial", "灶台到餐桌端菜试走", "text", "通过／最窄／受阻；记录灶位与起止点"),
            ("serving-clear", "端菜路线最窄净宽（mm）", "number", "现场实测"),
            ("d06-turn", "经 D06 端热锅转角", "text", "仅 H 需重点记录；F／G 记门洞通行"),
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
        "method": "F／G／H 共用东侧四人桌、冰箱与阅读位、多功能房、西客厅与家政、阳台 A 洗衣机。餐桌约 1190 × 750 mm，长边南北向，桌西边距西墙约 1350 mm。四椅各外拉 450 mm 后，西侧椅背余约 450 mm，东侧至墙约 900 mm。从 D09 门内以 900 × 900 mm 模板连续试走至 E01，分别核冰箱关门与全开状态。再走 E02 至餐桌北端、餐区至多功能房及东卫。",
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
            ("west-low-route", "矮柜东侧至两卧／家政／阳台路线（mm）", "text", "逐段最窄净宽与转角"),
            ("west-utility-size", "西家政单列储藏成品外廓（mm）", "text", "目标 1530 × 600；沿原西墙"),
            ("west-utility-bays", "西家政柜位分配", "text", "清洁工具／日用品／备用物品，分别记录柜门与取用"),
            ("balcony-a-location", "阳台 A 洗衣机落位", "text", "南段，机门朝北；D04 搬入与门槛"),
            ("balcony-a-door-turn", "D04 搬入与机门／窗扇同时使用", "text", "通过／受阻；给排水、防水、检修条件"),
            ("balcony-a-fallback", "阳台 A 条件不满足时转核 D12", "text", "西卫净宽、洁具、机门与包装搬运"),
            ("east-bath-packing-note", "东卫 D08 进场受阻标记", "text", "图面净口约 625 mm；记录包装差值"),
            ("bedroom-doors", "主次卧门、柜门、床侧与门厅转身", "text", "逐间记录通过／受阻和实测净宽"),
            ("common-layout-notes", "共用布局图面估算与现场实测分列", "textarea", "记录 900 mm 试排目标与实测差值、候选冰箱阻点、保留原布置的对照结论"),
            ("common-layout-photo", "共用布局照片编号", "text", "FGH-CL01～FGH-CL12"),
        ],
    },
    {
        "id": "equipment",
        "code": "FGH-EQ",
        "title": "设备外廓与搬运",
        "tag": "选型／包装待核",
        "method": "F／G／H 共用一套设备外廓。烤箱先按东厨独立柜位试排。A04 冰箱优先移至家庭活动区东北角、取用面朝西。若开门、抽屉或散热与 E01 通行冲突，再试同一北墙靠多功能房门东侧、取用面朝东；两处均受阻时保留原布置对照。冰箱、洗碗机、洗衣机、烤箱和床垫均按包装外廓核搬运。",
        "fields": [
            ("a01-position", "A01 水槽位置", "text", "F 室内东墙，G 阳台 C，H 室内主备餐台"),
            ("a01-size", "A01 水槽柜成品外廓（mm）", "text", "W×D；含台面挑边"),
            ("a01-services", "A01 给水／排水接口", "text", "位置／口径／存水弯／坡度"),
            ("a02-position", "A02 烤箱位置", "text", "东厨独立柜优先；记录与门扇、抽屉冲突"),
            ("a02-cabinet", "A02 烤箱柜成品外廓（mm）", "text", "W×D×H；散热与检修"),
            ("a02-power", "A02 烤箱电源／回路", "text", "位置／铭牌功率／回路／线径／保护"),
            ("a02-clear", "A02 烤箱门全开净距（mm）", "number", "产品图与现场同时核"),
            ("a03-position", "A03 灶位（F／G 室内，H 阳台）", "text", "距基准／台面段／铭牌功率"),
            ("a04-position", "A04 冰箱位置", "text", "东北角取用面朝西；冲突时北墙多功能房门东侧、取用面朝东"),
            ("a04-size", "A04 冰箱成品／散热外廓（mm）", "text", "W×D×H；包装另记"),
            ("a04-clear", "A04 冰箱开门／抽屉全开（mm）", "number", "现场实测"),
            ("a05-position", "A05 洗碗机位置", "text", "F／G 东墙；H 室内台面"),
            ("a05-size", "A05 洗碗机成品外廓（mm）", "text", "图面试排约 600 宽"),
            ("a05-clear", "A05 洗碗机门／拉篮全开（mm）", "number", "现场实测"),
            ("a06-position", "A06 烟机位置与接驳", "text", "F／G 室内灶上；H 阳台条件项"),
            ("oven-run", "烤箱独立柜与东墙单列排布", "text", "F／G／H 分别记录：柜位、与灶／水槽相邻关系、安装图"),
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
    ("gate-storage", "西客厅封闭柜与西家政", "text", "柜门、取用带与路线复核"),
    ("gate-serving", "端菜路线与四椅净宽", "text", "通过／受阻／待确认"),
    ("gate-moving", "设备与包装搬运", "text", "通过／受阻／待确认"),
    ("gate-gas", "燃气与排烟条件", "text", "通过／阻点明确／待确认"),
    ("gate-laundry", "洗衣落位与机电", "text", "西卫／东卫／阳台 A 的可用结果"),
    ("gate-change", "改动量核对", "text", "与 F 基准逐项比较；墙体／门窗／机电／防水"),
    ("open-conflicts", "未决冲突位置与调整", "text", "位置／可行调整／复测结果"),
    ("owner-date", "业主确认日期", "date", ""),
    ("signoff-notes", "定版结论与待确认项", "textarea", "图面估算与现场实测分列；现场无法确认时保留阻点并暂停相关下单"),
]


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


def esc(value):
    return html.escape(str(value), quote=True)


def normalized_scheme(value):
    identifier = str(value.get("id") or value.get("scheme") or "").upper()
    if identifier not in SCHEMES:
        raise ValueError("F/G/H record variant needs an id or scheme of F, G, or H")
    return identifier


def documents_for(scheme, variant):
    defaults = SCHEME_INFO[scheme]["documents"]
    supplied = variant.get("documents") or {}
    result = dict(defaults)
    for key in ("a3", "detail", "kitchen_detail", "layout", "local_detail"):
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
    return f'''<section id="{esc(station["id"])}" class="section" aria-labelledby="{esc(station["id"])}-title">
    <div class="section-head"><h2 id="{esc(station["id"])}-title"><span class="station-id">{esc(station["code"])}</span>{esc(station["title"])}</h2><span class="tag">{esc(station["tag"])}</span></div>
    <p class="method">{esc(station["method"])}</p>
    <div class="fields">{render_fields(station["fields"])}</div>
  </section>'''


def comparison_table(scheme):
    return f'''<table class="summary">
      <caption>F／G／H 共用设备外廓下的方案对照</caption>
      <thead><tr><th scope="col">方案</th><th scope="col">东厨房 B</th><th scope="col">阳台 C</th><th scope="col">进入深化的条件</th></tr></thead>
      <tbody>
        <tr><th scope="row">F · 室内燃气＋阳台干区</th><td>燃气灶、烟机、水槽和洗碗机沿东墙单列</td><td>浅柜、干式备餐和收纳</td><td>核原燃气点、烟道及补风，作为布置和改动量基准。</td></tr>
        <tr><th scope="row">G · 室内燃气＋阳台洗切</th><td>保留燃气灶和烟机，室内台面切配、落盘</td><td>D06 可达一侧试排紧凑水槽及洗切台</td><td>核阳台原设计防水用途、排水、门槛及站位；洗切受阻时采用 F 干区。</td></tr>
        <tr><th scope="row">H · 阳台燃气＋室内洗切</th><td>水槽、洗碗机、主备餐台和热菜落台</td><td>试排燃气灶和烟机，核窗扇、灶前站位及经 D06 端热锅转角</td><td>燃气、排烟或操作空间无法确认时，标出具体阻点，室内灶位继续参与比较。</td></tr>
      </tbody>
    </table>
    <p class="lede">当前记录：<strong>{scheme} · {esc(SCHEME_INFO[scheme]["name"])}</strong>。三案采用同一套设备外廓与共用布局。A04 冰箱优先移至家庭活动区东北角、取用面朝西；若开门、抽屉或散热与 E01 通行冲突，再试同一北墙靠多功能房门东侧、取用面朝东。两处均受阻时保留原布置作对照并记录具体阻点差值。</p>'''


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
    stations = [*COMMON_STATIONS, {
        "id": "gas",
        "code": f"{scheme}-GS",
        "title": "燃气、排烟与阳台条件",
        "tag": "专业确认待完成",
        "method": info["gas"] + " 先查原气点、原烟道、D06 实际净口、窗扇开度和阳台原设计防水用途。燃气单位与物业确认灶位、隔断、补风和允许的排烟路径后，相关方案才进入深化。阳台洗切与燃气烹饪分别判定。",
        "fields": GAS_FIELDS,
    }]
    signoff = {
        "id": "signoff",
        "code": f"{scheme}-SO",
        "title": "定稿核对",
        "tag": "现场与业主确认",
        "method": "验收时核对图纸与表格中的设备和洞口编号，检查门扇、抽屉、椅背及操作区冲突。图面估算与现场实测分列，待确认点明确标注。",
        "fields": SIGNOFF_FIELDS,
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
  <style>{STYLES}</style>
</head>
<body>
<main>
  <header>
    <h1>R04-{scheme} · 复尺记录与现场核验</h1>
    <p>{esc(info["summary"])}</p>
    <p class="status"><strong>当前状态：待现场复尺。</strong> 图面估算、现场实测和业主确认分列。900 mm 为图面试排目标，当前余量很小。燃气、排烟、阳台防水与洗衣机电条件须由相应专业人员确认后，相关方案才进入定版。</p>
    <nav aria-label="复尺记录目录">{nav}<a href="{esc(BOOKLET)}">F／G／H 方案对比册</a><a href="{esc(DIMENSIONS)}" download>尺寸表 CSV</a></nav>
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

  <section class="panel" aria-labelledby="compare-title">
    <h2 id="compare-title">方案范围</h2>
    {comparison_table(scheme)}
  </section>

  <section class="panel" aria-labelledby="drawing-links-title">
    <h2 id="drawing-links-title">图纸与记录</h2>
    <ul>
      <li><a href="{esc(documents["a3"])}">A3 1∶50 全户图</a></li>
      <li><a href="{esc(documents["detail"])}">东厨与阳台放大图</a></li>
      <li><a href="{esc(documents["layout"])}">局部放样图 · 餐区／多功能房／西客厅与家政／阳台 A</a></li>
      <li><a href="{esc(documents["laundry"])}">三处洗衣落位小图</a></li>
      <li><a href="../drawings/r04-f-original.svg">原 F／G／H 布局对照</a></li>
      <li><a href="../reference/original-floor-plan.jpg">原始户型图</a></li>
      <li><a href="{esc(BOOKLET)}">F／G／H 方案对比册</a></li>
      <li><a href="{esc(DIMENSIONS)}" download>尺寸表 CSV</a></li>
    </ul>
  </section>

  {body}

  <footer>
    <p>基线资料：<a href="../data/r04-source.json">源图校准数据</a> · <a href="{esc(BOOKLET)}">F／G／H 方案对比册</a>。图纸为 1∶50 设计基线，不能代替现场实测。涉及拆改既有燃气设施时，按当地燃气管理单位要求核实办理。</p>
  </footer>
</main>

{inline_script(scheme)}
</body>
</html>
'''


def outputs(variants, source=None):
    """Return generated record paths and contents for the F/G/H variants."""
    del source  # Reserved for future calibrated checkpoints; records are stable templates.
    if not variants:
        raise ValueError("F/G/H records need at least one variant")
    generated = {}
    seen = set()
    for variant in variants:
        scheme = normalized_scheme(variant)
        if scheme in seen:
            raise ValueError(f"Duplicate F/G/H record variant: {scheme}")
        seen.add(scheme)
        generated[f"docs/R04-{scheme}复尺记录.html"] = record(scheme, variant)
    return generated
