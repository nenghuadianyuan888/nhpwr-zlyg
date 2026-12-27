# -*- coding: utf-8 -*-
"""产品与解决方案数据：中文取自客户旧站产品库，英文做字段级本地化。"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(HERE, "source_products.json"), encoding="utf-8") as f:
    _PDATA = json.load(f)["products"]
with open(os.path.join(HERE, "source_solutions.json"), encoding="utf-8") as f:
    _SDATA = json.load(f)["solutions"]

PRODUCTS = {p["id"]: p for p in _PDATA}
SOLUTIONS = {s["slug"]: s for s in _SDATA}

PRODUCT_EN = {
    "p04": ("Remote Feeding Power Generator", "Head-end step-up and transmission: sends power to scattered loads 3–20 km away."),
    "p08": ("Modular Remote Power Rack", "4U rack with hot-swappable modules for centralized DC 48 V in equipment rooms."),
    "p05": ("Isolation Power Converter", "1:1 electrical isolation that suppresses earth potential differences and common-mode interference."),
    "p06": ("Outdoor Isolation Converter (Dual Enclosure)", "Two outdoor enclosure sizes covering 3–50 kVA isolation and conversion."),
    "p01": ("Intelligent Terminal Power Conversion Cabinet", "Converts the remote DC bus into 220 V AC and 48 V DC at the load."),
    "p07": ("Remote Feeding System Terminal", "Steps the 400–1500 V DC feeder down to 48 V or 220 V next to the load."),
    "p02": ("Smart Outdoor Remote Power Cabinet", "Double-door outdoor cabinet integrating conversion, distribution and thermal control."),
    "p03": ("Integrated Outdoor Remote Power Cabinet", "Slim integrated cabinet for pole, wall or space-constrained sites."),
    "p09": ("Integrated Intelligent Distribution & Remote Power Cabinet", "Combines remote power, distribution, metering, monitoring and protection in one cabinet."),
    "p10": ("Cast-aluminium Waterproof Remote Power Module", "Die-cast aluminium, IP67, pole or wall mounted directly."),
    "p11": ("Aluminium-housing Outdoor Remote Power Module", "Aluminium profile, lightweight, for poles and tight spaces."),
}

SPEC_LABEL_EN = {
    "输入制式": "Input", "输入范围": "Input range", "输出制式": "Output", "额定功率": "Rated power",
    "输出电流": "Output current", "远供距离": "Feeding distance", "转换效率": "Efficiency",
    "输出纹波": "Output ripple", "保护配置": "Protection", "通讯接口": "Communication",
    "冷却方式": "Cooling", "参考尺寸": "Dimensions", "机架规格": "Rack size", "冗余方式": "Redundancy",
    "噪声": "Noise", "环境温度": "Ambient temperature", "额定容量": "Rated capacity",
    "隔离方式": "Isolation", "隔离耐压": "Isolation withstand", "输出畸变": "Output THD",
    "过载能力": "Overload", "防护/环境": "Protection / environment", "防护等级": "Protection rating",
    "防雷配置": "Surge protection", "环境控制": "Environmental control", "柜体材质": "Enclosure material",
    "参考功率": "Rated power", "输出波形": "Output waveform", "计量精度": "Metering accuracy",
    "显示": "Display", "参考重量": "Weight", "柜体形式": "Enclosure form", "转换效率": "Efficiency",
    "参考容量": "Rated capacity",
}

VALUE_EN = {
    "10 kW（5×2 kW 模块）": "10 kW (5 × 2 kW modules)",
    "110% 额定负载可运行 60 s": "110% rated load for 60 s",
    "19 英寸 4U": "19-inch 4U",
    "1:1 隔离变压器": "1:1 isolation transformer",
    "25–150 A（按功率配置）": "25–150 A (by power rating)",
    "2×4U 并机": "2 × 4U parallel",
    "3×4U 并机": "3 × 4U parallel",
    "3–20 km（取决于电缆截面与负载）": "3–20 km (depends on cable size and load)",
    "4U 机架": "4U rack",
    "5×4U 并机": "5 × 4U parallel",
    "7 英寸触摸 HMI": '7-inch touch HMI',
    "700×450×1000 mm（20 kVA 落地）": "700 × 450 × 1000 mm (20 kVA floor-standing)",
    "700×500×1200 mm（20 kVA，含脚轮）": "700 × 500 × 1200 mm (20 kVA, castors)",
    "AC 220 V ±10%，单相，50 Hz": "AC 220 V ±10%, single phase, 50 Hz",
    "AC 220 V ±2%，50 Hz；可选 DC 48 V": "AC 220 V ±2%, 50 Hz; optional DC 48 V",
    "AC 220 V 或 380 V（可定制变换）": "AC 220 V or 380 V (custom ratio available)",
    "AC 220 V 或 380 V，50 Hz": "AC 220 V or 380 V, 50 Hz",
    "AC 220/380 V ±15%，50 Hz；可选 DC 400–1500 V": "AC 220/380 V ±15%, 50 Hz; optional DC 400–1500 V",
    "AC 380 V，三相四线+PE，50 Hz": "AC 380 V, 3-phase 4-wire + PE, 50 Hz",
    "CAN/RS485，可选干接点": "CAN/RS485, optional dry contacts",
    "CAN/RS485，干接点告警": "CAN/RS485, dry-contact alarms",
    "DC 180–450 V（低于 200 V 降额）": "DC 180–450 V (derate below 200 V)",
    "DC 180–450 V（低压降额）": "DC 180–450 V (derate at low input)",
    "DC 200–450 V（低压降额）": "DC 200–450 V (derate at low input)",
    "DC 250–450 V（低压降额）": "DC 250–450 V (derate at low input)",
    "DC 400–1500 V 可调": "DC 400–1500 V adjustable",
    "DC 400–1500 V（远供母线）": "DC 400–1500 V (feeder bus)",
    "DC 400–1500 V；可选 AC 220 V": "DC 400–1500 V; optional AC 220 V",
    "DC 48 V 为主，可选 AC 220 V": "DC 48 V standard, optional AC 220 V",
    "DC 48 V、AC 220 V 多路组合": "Multiple DC 48 V / AC 220 V outputs",
    "DC 48 V、AC 220 V 或多路组合": "DC 48 V, AC 220 V or multi-output",
    "DC 48 V（43–58 V 可调）": "DC 48 V (43–58 V adjustable)",
    "DC 48 V（43–58 V 可调）；可选 AC 220 V": "DC 48 V (43–58 V adjustable); optional AC 220 V",
    "ETC 门架、监控箱": "ETC gantry, camera box",
    "ETC 门架、隧道": "ETC gantry, tunnel",
    "IP21 室内": "IP21 indoor",
    "IP54 壁挂": "IP54 wall-mount",
    "IP54 室内": "IP54 indoor",
    "IP54 带旁路": "IP54 with bypass",
    "IP54 落地": "IP54 floor-standing",
    "IP54 落地/壁挂": "IP54 floor / wall",
    "IP54（室内/户外罩棚）": "IP54 (indoor / outdoor canopy)",
    "IP54，-25–+55℃，≤95% RH（无凝露）": "IP54, -25 to +55 °C, ≤95% RH non-condensing",
    "IP55 壁挂": "IP55 wall-mount",
    "IP55 户外": "IP55 outdoor",
    "IP55 落地": "IP55 floor-standing",
    "IP55（可选 IP65 加强型）": "IP55 (IP65 reinforced optional)",
    "IP65 不锈钢": "IP65 stainless steel",
    "IP65 加强": "IP65 reinforced",
    "IP65 壁挂": "IP65 wall-mount",
    "IP65 壁挂/落地": "IP65 wall / floor",
    "IP65 落地": "IP65 floor-standing",
    "IP66 不锈钢": "IP66 stainless steel",
    "IP66 加强散热": "IP66 enhanced cooling",
    "IP66 双路输出": "IP66 dual output",
    "IP66 抱杆/挂墙": "IP66 pole / wall",
    "IP66 防腐": "IP66 anti-corrosion",
    "IP67 不锈钢壳": "IP67 stainless steel housing",
    "IP67 加强散热": "IP67 enhanced cooling",
    "IP67 双路输出": "IP67 dual output",
    "IP67 抱杆/挂墙": "IP67 pole / wall",
    "N+1（按负载配置）": "N+1 (configured by load)",
    "RS485/Modbus RTU、Modbus TCP，可选 4G": "RS485/Modbus RTU, Modbus TCP, optional 4G",
    "RS485/Modbus RTU、干接点，可选 4G": "RS485/Modbus RTU, dry contacts, optional 4G",
    "RS485/Modbus RTU，可选 4G": "RS485/Modbus RTU, optional 4G",
    "RS485/Modbus RTU，可选 4G/NB-IoT": "RS485/Modbus RTU, optional 4G/NB-IoT",
    "RS485/Modbus RTU，可选干接点": "RS485/Modbus RTU, optional dry contacts",
    "THD ≤2%（线性负载）": "THD ≤2% (linear load)",
    "≤1%（峰峰值，额定负载）": "≤1% peak-to-peak at rated load",
    "≥90%（额定负载）": "≥90% at rated load",
    "≥92%（额定负载）": "≥92% at rated load",
    "≥93%（额定负载）": "≥93% at rated load",
    "≥94%（额定负载）": "≥94% at rated load",
    "≥96%（额定负载）": "≥96% at rated load",
    "中型机房": "Medium equipment room",
    "主断路器、分回路断路器、SPD、过压/欠压、过流、门开告警": "Main and branch breakers, SPD, over/under-voltage, over-current, door alarm",
    "单点摄像机": "Single camera",
    "单点监控、通信": "Single CCTV / telecom point",
    "单点监控、通信设备": "Single CCTV / telecom device",
    "单点监控、门禁": "Single CCTV / access control",
    "双开门/单开门，室内外两用": "Double or single door, indoor/outdoor",
    "双负载": "Dual load",
    "双负载冗余": "Dual-load redundancy",
    "园区配电": "Campus distribution",
    "在线维护场景": "Online maintenance",
    "壁挂小柜/落地大柜": "Wall-mount small / floor-standing large",
    "多柜集中隔离": "Centralized multi-cabinet isolation",
    "多设备集中供电": "Centralized multi-device supply",
    "多负载集中供电": "Centralized multi-load supply",
    "多负载集中远供": "Centralized multi-load remote feeding",
    "多路前端": "Multiple front-end points",
    "多路前端、泵站": "Multiple front-end points / pump stations",
    "多路并联、扩容项目": "Multi-unit parallel / expansion",
    "多路摄像机、RSU": "Multiple cameras / RSU",
    "多路监控": "Multiple CCTV points",
    "大型园区、港口": "Large campus / port",
    "大型站点": "Large site",
    "小型前端、收费亭": "Small front-end / toll booth",
    "小型收费站": "Small toll station",
    "小型机房、单柜": "Small equipment room / single rack",
    "小型站点、短距离": "Small site / short span",
    "强制风冷，独立进排风": "Forced air cooling, independent intake/exhaust",
    "户外站点、港口现场": "Outdoor site / port",
    "收费站/港口": "Toll station / port",
    "智能温控风扇": "Thermostatic fans",
    "智能温控风扇，独立进排风": "Thermostatic fans, independent intake/exhaust",
    "智能调速风扇，前进风后出风": "Variable-speed fans, front-to-back airflow",
    "海边、盐雾": "Coastal / salt fog",
    "海边、盐雾环境": "Coastal / salt-fog environment",
    "海边、高湿现场": "Coastal / high-humidity site",
    "温控风扇、加热除湿、水浸/门开告警可选": "Thermostatic fans, heater/dehumidifier, water and door alarms optional",
    "港口/数据中心边缘": "Port / edge data centre",
    "港口、园区配电": "Port / campus distribution",
    "港口、泵站": "Port / pump station",
    "电压/电流 0.5 级，电能 1.0 级（参考）": "Voltage/current class 0.5, energy class 1.0 (reference)",
    "盐雾、腐蚀环境": "Salt fog / corrosive environment",
    "监控机房、收费亭": "CCTV room / toll booth",
    "窄体单开门，落地/壁挂/抱杆": "Slim single door, floor / wall / pole",
    "立杆摄像机、RSU": "Pole camera / RSU",
    "立杆监控、单个前端": "Pole CCTV / single front-end",
    "立杆设备、通信": "Pole equipment / telecom",
    "约 18 kg（10 kW）": "Approx. 18 kg (10 kW)",
    "约 9 kg（5 kW）": "Approx. 9 kg (5 kW)",
    "纯正弦波，THDv ≤3%（线性负载）": "Pure sine wave, THDv ≤3% (linear load)",
    "自然冷却": "Natural cooling",
    "自然冷却+独立风道，可选温控风扇": "Natural cooling + duct, optional fans",
    "自然冷却，可选温控风扇": "Natural cooling, optional thermostatic fans",
    "自然冷却，壳体散热": "Natural cooling through housing",
    "自然冷却，独立风道": "Natural cooling, independent duct",
    "自然冷却，铝型材散热": "Natural cooling through aluminium profile",
    "路侧设备、通信": "Roadside equipment / telecom",
    "输入 40 kA、输出 20 kA SPD（参考）": "40 kA input / 20 kA output SPD (reference)",
    "输入/输出断路器、过压、过流、短路、过温、绝缘监测、SPD": "Input/output breakers, over-voltage, over-current, short circuit, over-temperature, insulation monitoring, SPD",
    "输入—输出 2500 V AC / 1 min": "Input–output 2500 V AC / 1 min",
    "过压、过流、短路、过温、模块故障隔离": "Over-voltage, over-current, short circuit, over-temperature, module fault isolation",
    "过流、过温、短路、SPD、门开告警": "Over-current, over-temperature, short circuit, SPD, door alarm",
    "过流、过温、短路、旁路互锁": "Over-current, over-temperature, short circuit, bypass interlock",
    "远供直流母线，DC 400–1500 V": "Remote DC bus, DC 400–1500 V",
    "通信机房": "Telecom equipment room",
    "通信机房、安防前端": "Telecom room / security front-end",
    "通信站、收费站": "Telecom site / toll station",
    "道路监控、通信基站": "Road CCTV / telecom base station",
    "镀锌钢板喷塑，可选 304 不锈钢": "Powder-coated galvanized steel, 304 stainless optional",
    "镀锌钢板喷塑，可选不锈钢": "Powder-coated galvanized steel, stainless optional",
    "防反接、过压/欠压、过流、短路、过温、SPD": "Reverse polarity, over/under-voltage, over-current, short circuit, over-temperature, SPD",
    "隧道区域控制器": "Tunnel zone controller",
    "隧道控制室": "Tunnel control room",
    "隧道控制柜": "Tunnel control cabinet",
    "隧道洞口": "Tunnel portal",
    "隧道洞口、园区": "Tunnel portal / campus",
    "隧道洞口、收费站": "Tunnel portal / toll station",
    "集中供电点": "Central power point",
    "集中配电中心": "Central distribution centre",
    "集中隔离、配电": "Centralized isolation and distribution",
    "高温地区": "High-temperature region",
}

# 中文产品名英文简写
NAME_EN_MAP = {pid: PRODUCT_EN[pid][0] for pid in PRODUCT_EN}

_CJK = re.compile(r"[\u4e00-\u9fff]")


def en_val(v):
    if v in VALUE_EN:
        return VALUE_EN[v]
    if not _CJK.search(v):
        return v
    # 兜底：常见单位/词替换，确保英文页不残留中文
    t = v
    for a, b in [("（", " ("), ("）", ")"), ("，", ", "), ("；", "; "), ("、", ", "),
                 ("可调", "adjustable"), ("可选", "optional"), ("内置", "integrated"),
                 ("加强", "reinforced"), ("散热", "cooling"), ("户外", "outdoor"),
                 ("室内", "indoor"), ("壁挂", "wall-mount"), ("落地", "floor-standing"),
                 ("抱杆", "pole-mount"), ("挂墙", "wall-mount"), ("不锈钢", "stainless steel"),
                 ("自然冷却", "natural cooling"), ("强制风冷", "forced air cooling")]:
        t = t.replace(a, b)
    t = _CJK.sub("", t).replace("  ", " ").strip()
    return t or v


def specs_en(p):
    return [[SPEC_LABEL_EN.get(a, a), en_val(b)] for a, b in p["specs"]]


def models_en(p):
    rows = []
    for m in p["models"]:
        rows.append([m[0], m[1], m[2], m[3], m[4], en_val(m[5]), en_val(m[6])])
    return rows


def product_en(pid):
    p = PRODUCTS[pid]
    name_en, tagline_en = PRODUCT_EN[pid]
    return {
        "name_en": name_en, "tagline_en": tagline_en,
        "specs_en": specs_en(p), "models_en": models_en(p),
    }


def get_product(pid):
    if pid not in PRODUCTS:
        raise KeyError(pid)
    return PRODUCTS[pid]