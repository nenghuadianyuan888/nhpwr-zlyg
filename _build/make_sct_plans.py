# -*- coding: utf-8 -*-
"""生成 SCT 模板三站的 plans.json 条目（zlyg / ygdy / ygdyg）。"""
import copy
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, "plans.json"), encoding="utf-8"))
BASE = P["zhiliu"]

SITE_META = {
    "zlyg": {
        "site_name": "能华直流远供电源站",
        "short": "直流远供电源",
        "title": "能华直流远供电源站 · 网站内容规划表",
        "kw": {"main": "直流远供电源、直流远供系统", "sub": "高压直流远供电源；直流远供电源系统；远供电源；直流远供电源厂家"},
    },
    "ygdy": {
        "site_name": "能华远供电源设备站",
        "short": "远供电源设备",
        "title": "能华远供电源设备站 · 网站内容规划表",
        "kw": {"main": "远供电源设备、局端电源发生器", "sub": "远端机；隔离电源转换器；远供电源模块；模块化远供电源机架"},
    },
    "ygdyg": {
        "site_name": "能华远供电源柜站",
        "short": "远供电源柜",
        "title": "能华远供电源柜站 · 网站内容规划表",
        "kw": {"main": "远供电源柜、户外远供电源柜", "sub": "终端智能电源转换柜；远供隔离转换柜；户外一体化远供电源柜；智能室外远供电源柜"},
    },
}

TITLES = {
    "zlyg": {
        "": "直流远供电源_直流远供系统_高压直流远供电源厂家-能华",
        "products/": "直流远供电源_产品中心_局端/隔离/末端/户外柜全系-能华",
        "solutions/": "直流远供电源解决方案_按场景选型配置-能华",
    },
    "ygdy": {
        "": "远供电源设备_局端电源发生器_远端机_隔离电源转换器-能华",
        "products/": "远供电源设备_产品中心_局端/隔离/末端/模块全系-能华",
        "products/headend/": "局端电源发生器_模块化远供电源机架_远供电源设备-能华",
        "products/transmission/": "隔离电源转换器_远供线路隔离设备_远供电源设备-能华",
        "products/terminal/": "远端机_终端智能电源转换柜_远供电源设备-能华",
        "products/outdoor/": "远供电源模块_铸铝防水模块_远供电源设备-能华",
        "solutions/": "远供电源设备解决方案_按场景配设备清单-能华",
        "selection/guide.html": "远供电源设备选型指南_五步算容量与压降-能华",
        "selection/voltage-drop-calculation.html": "远供电源设备压降计算器_距离与线径在线算-能华",
        "selection/dc-vs-ac.html": "直流远供与交流远供设备对比_选型参考-能华",
        "selection/working-principle.html": "远供电源设备工作原理_局端到末端链路-能华",
        "selection/faq.html": "远供电源设备常见问题_选型安装FAQ-能华",
        "cases/": "远供电源设备应用案例_现场配置参考-能华",
        "cases/highway-etc.html": "高速公路ETC门架远供_远供电源设备应用案例-能华",
        "cases/tunnel.html": "隧道远距离供电_远供电源设备应用案例-能华",
        "support/downloads.html": "远供电源设备选型手册_参数表下载-能华",
        "support/installation.html": "远供电源设备安装与调试指南-能华",
        "support/inquiry-checklist.html": "远供电源设备报价_选型询价清单-能华",
        "news/": "远供电源设备技术文章_选型与运维资讯-能华",
        "about/": "关于能华机电_远供电源设备生产厂家-能华",
        "about/factory.html": "远供电源设备工厂_生产装配与检测-能华",
        "about/quality.html": "远供电源设备质量体系_出厂检测标准-能华",
        "contact/": "联系能华_远供电源设备选型与报价-能华",
    },
    "ygdyg": {
        "": "远供电源柜_户外远供电源柜_终端智能电源转换柜-能华",
        "products/": "远供电源柜_产品中心_户外柜/转换柜/配电柜全系-能华",
        "products/headend/": "远供电源发生器柜_局端远供电源柜-能华",
        "products/transmission/": "远供隔离转换柜_户外双规格隔离转换器-能华",
        "products/terminal/": "终端智能电源转换柜_远供末端转换柜-能华",
        "products/outdoor/": "户外远供电源柜_智能室外/一体化/配电柜-能华",
        "solutions/": "远供电源柜解决方案_户外成套柜配置-能华",
        "selection/guide.html": "远供电源柜选型指南_防护温控防腐进出线-能华",
        "selection/voltage-drop-calculation.html": "远供电源柜容量与压降计算_在线工具-能华",
        "selection/dc-vs-ac.html": "户外远供电源柜与室内柜对比_防护与成本-能华",
        "selection/working-principle.html": "远供电源柜组成与工作原理_转换配电保护-能华",
        "selection/faq.html": "远供电源柜常见问题_防护散热防腐FAQ-能华",
        "cases/": "远供电源柜应用案例_高速隧道港口现场-能华",
        "cases/highway-etc.html": "高速公路ETC门架远供_远供电源柜应用案例-能华",
        "cases/tunnel.html": "隧道远距离供电_远供电源柜应用案例-能华",
        "support/downloads.html": "远供电源柜选型手册_柜体图纸下载-能华",
        "support/installation.html": "远供电源柜安装与调试指南_基础接地接线-能华",
        "support/inquiry-checklist.html": "远供电源柜报价_柜体选型询价清单-能华",
        "news/": "远供电源柜技术文章_户外柜选型安装资讯-能华",
        "about/": "关于能华机电_远供电源柜生产厂家-能华",
        "about/factory.html": "远供电源柜工厂_钣金装配与出厂测试-能华",
        "about/quality.html": "远供电源柜质量体系_防护等级与检验-能华",
        "contact/": "联系能华_远供电源柜选型与报价-能华",
    },
}

HOME_DESC = {
    "zlyg": "济南能华机电专注直流远供电源系统，提供局端电源发生器、隔离转换器、远端机、终端智能电源转换柜与户外远供电源柜，把 380V 市电升压到 400–1500V 直流并送到 3–20km 外的分散负载，支持按距离与负载选型报价。",
    "ygdy": "济南能华机电专注远供电源设备研发制造，提供局端电源发生器、模块化远供电源机架、隔离电源转换器、远端机、终端智能电源转换柜与防水电源模块，按距离与负载配置，支持并机扩容与N+1冗余。",
    "ygdyg": "济南能华机电专注远供电源柜研发制造，提供智能室外远供电源柜、户外一体化远供电源柜、综合智能配电远供柜、终端智能电源转换柜、户外隔离转换器与IP67防水电源模块，IP65/IP67防护，支持非标定制。",
}


def retitle(site, p):
    """为 ygdy / ygdyg 生成差异化且不重复的标题。"""
    url = p["url"].lstrip("/")
    m = TITLES[site]
    if url in m:
        return m[url]
    pt = p["ptype"]
    name = p["name"].replace("（分类页）", "")
    if pt == "产品详情":
        return f"{name}_{p['kw']}_{'远供电源设备' if site == 'ygdy' else '远供电源柜'}-能华"[:40]
    if pt == "方案详情":
        return f"{name}_{'远供电源设备' if site == 'ygdy' else '远供电源柜'}配置方案-能华"[:40]
    if pt == "案例详情":
        return f"{name}_{'远供电源设备' if site == 'ygdy' else '远供电源柜'}应用案例-能华"[:40]
    return p["title"]


def redescribe(site, p):
    if p["url"] in ("", "/"):
        return HOME_DESC[site]
    d = p["desc"]
    if site == "ygdy":
        d = d.replace("直流远供", "远供电源设备").replace("远距离供电", "远供电源设备")
        for a, b in [("远供电源设备设备", "远供电源设备"), ("远供电源设备系统成套设备", "远供电源设备成套"),
                     ("远供电源设备系统怎么选", "远供电源设备怎么选"), ("远供电源设备电源", "远供电源设备")]:
            d = d.replace(a, b)
    elif site == "ygdyg":
        d = d.replace("直流远供", "远供电源柜").replace("远距离供电", "远供电源柜")
        for a, b in [("远供电源柜设备全系", "远供电源柜全系"), ("远供电源柜系统成套设备", "远供电源柜成套设备"),
                     ("远供电源柜系统怎么选", "远供电源柜怎么选"), ("远供电源柜电源", "远供电源")]:
            d = d.replace(a, b)
    return d[:120]


def T(tid, cat, title, kw, ptype, outline, links, pri="P1"):
    return [tid, cat, "认知期", "工程技术人员", title, kw, ptype, outline, links, pri]


YGDY_NEW = [
    T("F01", "F 设备认知", "远供电源设备有哪些？局端、隔离、末端与模块四类设备清单", "远供电源设备", "清单文",
      "四类设备的功能与链路位置；每类对应的型号系列；按链路选型顺序；常见配置组合", "P1 产品总览；P2 局端分类"),
    T("F02", "F 设备认知", "局端电源发生器怎么选？容量、送出电压与并机配置", "局端电源发生器", "选型指南",
      "按最远点与总负载算容量；送出电压 400/750/1500V 选择；并机与 N+1；监控与绝缘监测", "P3 产品详情"),
    T("F03", "F 设备认知", "隔离电源转换器的作用是什么？1:1 隔离与升降压区别", "隔离电源转换器", "科普长文",
      "电气隔离原理；抑制共模干扰与地电位差；升降压与 1:1 隔离；户外双规格选择", "P5 产品详情"),
    T("F04", "F 设备认知", "远端机是什么？和普通降压电源有什么区别", "远端机", "对比文",
      "远端机组成；宽输入范围；隔离降压；防护与监控；与普通降压电源的差异", "P7 产品详情"),
    T("F05", "F 设备认知", "模块化远供电源机架怎么配？N+1 冗余与热插拔", "模块化远供电源机架", "选型指南",
      "机架容量与模块数量；N+1 冗余；热插拔维护；并机均流", "P4 产品详情"),
    T("F06", "F 设备认知", "远供电源模块选铸铝还是铝壳？IP67 与 IP65 对比", "远供电源模块", "对比文",
      "铸铝与铝壳工艺；IP67/IP65 防护；散热与安装；海边与隧道选型", "P9/P10 产品详情", "P2"),
    T("F07", "F 设备认知", "远供电源发生器容量怎么算？负载、同时率与余量", "远供电源发生器容量", "计算教程",
      "负载清单；同时率；20%–30% 余量；峰值与启动冲击", "选型指南"),
    T("F08", "F 设备认知", "远供电源设备一套多少钱？四类设备报价构成", "远供电源设备价格", "采购指南",
      "局端、隔离、末端、户外柜价格构成；铜价与配置影响；报价清单", "询价清单", "P2"),
    T("F09", "F 设备认知", "远供电源设备与普通稳压电源有什么不同？", "远供电源设备", "对比文",
      "长电缆负载；送出电压可调；保护与绝缘监测；远端取电", "P28 原理", "P2"),
    T("F10", "F 设备认知", "远供电源设备招标技术参数怎么写？关键指标清单", "远供电源设备参数", "资料模板",
      "输入输出参数；效率；保护功能；IP 等级；通信接口", "采购清单", "P2"),
]

YGDYG_NEW = [
    T("G01", "G 柜体认知", "远供电源柜是什么？户外柜、转换柜、配电柜与模块的区别", "远供电源柜", "科普长文",
      "柜体分类；柜内组成；防护与温控；选型顺序", "P1 产品总览；P4 户外柜分类"),
    T("G02", "G 柜体认知", "户外远供电源柜怎么选？IP 等级、温控与防腐", "户外远供电源柜", "选型指南",
      "IP65/IP67；自然冷却/风扇/空调；盐雾防腐；进出线方向", "P4 户外柜分类"),
    T("G03", "G 柜体认知", "终端智能电源转换柜的功能与选型要点", "终端智能电源转换柜", "选型指南",
      "多路配电；旁路维护；计量与监控；输入输出配置", "P5 终端转换柜"),
    T("G04", "G 柜体认知", "远供隔离转换柜与隔离电源转换器的区别", "远供隔离转换柜", "对比文",
      "柜式成套与模块器件；户外双规格；防护与维护", "P6 隔离转换器"),
    T("G05", "G 柜体认知", "户外一体化远供电源柜怎么散热？风扇、空调与自然冷却", "户外一体化远供电源柜", "科普长文",
      "损耗计算；风道设计；风扇与空调选型；防尘防雨", "P8 一体化柜"),
    T("G06", "G 柜体认知", "智能室外远供电源柜的防雷接地怎么做", "智能室外远供电源柜", "技术文章",
      "两级 SPD；等电位；接地电阻；屏蔽与布线", "P7 室外柜"),
    T("G07", "G 柜体认知", "综合智能配电远供柜的回路设计与计量", "综合智能配电远供柜", "设计指南",
      "回路划分；断路器选型；计量与遥测；检修旁路", "P9 配电柜"),
    T("G08", "G 柜体认知", "远供电源柜盐雾防腐：海边项目选材与表面处理", "远供电源柜防腐", "选型指南",
      "不锈钢/冷轧钢喷塑；盐雾等级；密封与紧固件", "港口方案", "P2"),
    T("G09", "G 柜体认知", "远供电源柜非标定制要提供哪些图纸与参数", "远供电源柜定制", "资料模板",
      "尺寸与安装；进出线；回路图；环境与温控；交付资料", "询价清单", "P2"),
    T("G10", "G 柜体认知", "不锈钢户外柜和冷轧钢喷塑柜怎么选？", "不锈钢户外柜", "对比文",
      "材质对比；防腐年限；成本；适用环境", "P5 终端转换柜", "P2"),
]

PICK_YGDY = [1, 5, 6, 7, 8, 10, 11, 12, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 26, 27, 28, 30, 32, 33, 34, 36, 44, 46, 47, 48]
PICK_YGDYG = [5, 7, 8, 17, 18, 19, 23, 24, 26, 29, 31, 32, 33, 34, 37, 40, 44, 46, 47, 48, 51]


def build():
    out = {}
    for site in ["zlyg", "ygdy", "ygdyg"]:
        plan = copy.deepcopy(BASE)
        plan["site"].update(SITE_META[site])
        plan["site"]["title"] = SITE_META[site]["title"]
        for p in plan["pages"]:
            if site != "zlyg":
                p["title"] = retitle(site, p)
                p["desc"] = redescribe(site, p)
                # 站点主词写入副标题与 kw 字段，规划表查看更清楚
                if p["url"] in ("", "/"):
                    p["kw"] = SITE_META[site]["kw"]["main"]
                    p["sub"] = SITE_META[site]["kw"]["sub"]
            elif p["url"].lstrip("/") in TITLES["zlyg"]:
                p["title"] = TITLES["zlyg"][p["url"].lstrip("/")]
                if p["url"] in ("", "/"):
                    p["desc"] = HOME_DESC["zlyg"]
                    p["kw"] = SITE_META[site]["kw"]["main"]
                    p["sub"] = SITE_META[site]["kw"]["sub"]
        plan["site"]["products"] = SITE_META[site]["kw"]["main"]
        if site == "zlyg":
            plan["topics"] = copy.deepcopy(BASE["topics"])
        elif site == "ygdy":
            picked = [copy.deepcopy(BASE["topics"][i]) for i in PICK_YGDY]
            plan["topics"] = YGDY_NEW + picked
        else:
            picked = [copy.deepcopy(BASE["topics"][i]) for i in PICK_YGDYG]
            plan["topics"] = YGDYG_NEW + picked
        out[site] = plan
    return out


if __name__ == "__main__":
    new = build()
    P.update(new)
    json.dump(P, open(os.path.join(HERE, "plans.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k in ["zlyg", "ygdy", "ygdyg"]:
        print(k, "pages", len(P[k]["pages"]), "topics", len(P[k]["topics"]))