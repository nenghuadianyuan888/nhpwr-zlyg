# -*- coding: utf-8 -*-
"""新闻/技术文章：由规划表选题矩阵生成初始文章；daily_gen.py 每日追加 10 篇。"""
import hashlib
import json
import os
import re
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
import site_defs as D
import catalog

# 各站文章中的示例参数与常用设备
SITE_EXAMPLE = {
    "zhiliu": {"dist": 8, "load": 3, "volt": 750, "section": 70, "dev": "ZGY-SG 电源发生器 + ZGY-RT 远端机", "scene": "高速/隧道/监控站点"},
    "suidao": {"dist": 6, "load": 4, "volt": 750, "section": 70, "dev": "ZGY-SG 电源发生器 + ZGY-ITB 户外隔离转换器", "scene": "隧道洞口与洞内分区"},
    "gaosu": {"dist": 10, "load": 3, "volt": 750, "section": 95, "dev": "ZGY-SG 电源发生器 + ZGY-RT 远端机", "scene": "ETC 门架与路侧点位"},
    "cctv": {"dist": 5, "load": 1.5, "volt": 750, "section": 35, "dev": "ZGY-SG 电源发生器 + ZGY-RT/IP67 模块", "scene": "监控立杆与前端箱"},
    "tongxin": {"dist": 8, "load": 2, "volt": 750, "section": 50, "dev": "ZGY-RM 模块化机架 + ZGY-RT 远端机", "scene": "5G 站点与通信机房"},
}

CAT_MAP = {
    "A 原理认知": "principle", "原理认知": "principle", "选型计算": "selection", "方案设计": "solution",
    "施工安装": "installation", "运维排查": "ops", "产品对比": "selection", "行业应用": "application",
    "应用知识": "application", "认知": "principle", "选型": "selection", "运维": "ops",
    # 批量产品词文章的 12 个分类（bulk_lib.CAT_SEG 口径）映射到列表筛选按钮
    "选型指南": "selection", "线缆与距离": "selection", "方案对比": "solution", "设计规范": "solution",
    "故障排查": "ops", "运维保养": "ops", "成本与报价": "selection", "案例复盘": "application",
    "标准与认证": "principle", "能效与损耗": "principle", "趋势观察": "principle", "应用方案": "application",
}


def norm_topics(raw, site_key):
    topics = []
    for i, t in enumerate(raw):
        if len(t) >= 10 and re.match(r"^[A-Za-z]\d+$", str(t[0])):
            tid, cat, stage, aud, title, kw, ptype, outline, links, pri = t[:10]
        else:
            cat, stage, aud, title, kw, ptype, outline, links, pri = t[:9]
            tid = ("S%02d" % (i + 1)) if site_key != "zhiliu" else ("T%02d" % (i + 1))
        title = str(title).strip()
        if kw not in title:
            title = f"{kw}：{title}"
        topics.append({
            "id": str(tid).lower(), "cat": cat, "stage": stage, "audience": aud,
            "title": title, "kw": kw, "ptype": ptype, "outline": outline,
            "links": links, "pri": pri,
        })
    return topics


def _sections(outline):
    parts = [p.strip() for p in re.split(r"[；;]", str(outline)) if p.strip()]
    if len(parts) < 3:
        parts += ["先算距离与负载，再定送出电压", "按最远点压降校核导线截面", "把保护、接地与运维一起设计"]
    return parts[:5]


def _h(s):
    return int(hashlib.md5(s.encode("utf-8")).hexdigest()[:8], 16)


def _para(kw, site, sec_name, idx, seed, ex=None):
    ex = ex or SITE_EXAMPLE[site["key"]]
    pools = [
        [f"围绕{kw}，工程上最先要确认的是供电距离、负载功率与末端允许电压三个边界条件。边界不同，设备容量、电缆截面和拓扑都会随之变化，不能只看单一参数就下单。",
         f"谈{kw}时，建议先把现场条件写成一张表：最远距离、同时运行负载、负载电压、安装环境和现有取电条件。这张表越清楚，后续选型与报价越准确。",
         f"{kw}不是一台设备能解决的问题，而是“局端—线路—末端”的系统设计。先确定系统边界，再分配每一段的设备与线缆，能够避免后期扩容或压降不足。",
         f"对{site['short']}项目而言，{kw}的关键在于把复杂现场拆成可计算的几个参数；只要距离、功率和允许压降明确，配置就有据可依。"],
        [f"以{site['short']}常见工况为例：最远点约 {ex['dist']} km、负载约 {ex['load']} kW、送出直流母线 {ex['volt']} V 时，线路电流约为 {round(ex['load']*1000/ex['volt'])} A。按铜芯电缆往返压降估算，截面与敷设方式都要留出余量。",
         f"举一个便于复核的算例：距离 {ex['dist']} km、负载 {ex['load']} kW、母线 {ex['volt']} V。先算电流，再按 ΔU=2ILρ/S 估算压降，最后与末端设备的最低输入电压比较，不能等现场调试才发现不够。",
         f"如果按 {ex['dist']} km、{ex['load']} kW 的典型点位核算，{ex['volt']} V 直流母线的电流约 {round(ex['load']*1000/ex['volt'])} A；导线截面要结合最远点允许压降选取，并在设计表里写明校核结果。",
         f"复核{kw}的算例时，建议把线路电流、压降和末端电压三项写在同一张表里，并与末端设备的最低输入电压对照；如果余量不足，优先增大截面或提高送出电压，而不是简单加大局端功率。"],
        [f"落到{sec_name}这一步，建议把设备配置写成清单：局端容量、回路数量、线缆规格、末端设备与保护器件逐项列出。{ex['dev']}可作为同类项目的起步组合，再按现场调整。",
         f"{sec_name}阶段不要忽略防护与维护：户外或潮湿环境要匹配 IP 等级，雷击多发区要配置分级 SPD 与等电位接地，远端设备要留出远程告警和重启手段。",
         f"完成{sec_name}核对时，重点检查三件事：最远点压降是否合格、故障影响范围是否可控、后期扩容是否需要更换主干电缆。三项都通过，方案才具备可实施性。",
         f"在{sec_name}环节，建议同时做一份施工与验收清单：线缆标识、绝缘测试、接地电阻、保护定值、通信点位都要有记录，便于交付和后期运维。",
         f"{sec_name}完成后，还要把设计值留档：线路型号、长度、实测电流、末端电压与保护整定值；后期新增点位时可以直接在此基础上复算，减少重复勘查。"],
        [f"实际项目中，{kw}常见误区是“先买设备再算线路”。正确顺序恰好相反：先用距离和负载算压降，反推送出电压与线径，再确定局端与末端容量，这样既不浪费，也避免末端欠压。",
         f"另一个容易忽略的点是同时率：点位表上的铭牌功率相加往往偏大，而夜间补光灯、加热器集中开启又可能形成峰值。{kw}的负载统计应分清连续负载与峰值负载。",
         f"关于{kw}，还要把运维成本算进去。分散取电意味着多个电表、多个报装点和多次巡检；集中远供把电源点收拢到一处，日常巡检和故障定位都更集中。",
         f"从全生命周期看，{kw}不仅是初装成本，还包括电费、巡检、故障停电与扩容改造。把这几项与分散取电逐项对比，更容易判断哪种方案适合当前项目。"],
    ]
    return pools[idx % len(pools)][seed % 4]


def article_body(topic, site, date_str="", extra_sections=None, ex_override=None):
    kw = topic["kw"]
    ex = ex_override or SITE_EXAMPLE[site["key"]]
    seed = _h(kw + topic["title"] + date_str)
    secs = extra_sections or _sections(topic["outline"])
    intro = (f"<p><strong>{kw}</strong>是{site['short']}选型与工程实施中经常遇到的问题。"
             f"{_para(kw, site, '方案设计', 0, seed, ex)}</p>"
             f"<p>{_para(kw, site, '方案设计', 0, seed + 1, ex)}</p>")
    body = intro
    for i, s in enumerate(secs):
        s_clean = re.sub(r"[：:].*$", "", s) if len(s) > 26 and ("：" in s or ":" in s) else s
        body += f"<h2>{s_clean}</h2>"
        body += f"<p>{_para(kw, site, s_clean, 1 + (i % 3), seed + i + 2, ex)}</p>"
        body += f"<p>{_para(kw, site, s_clean, 1 + ((i + 1) % 3), seed + i + 7, ex)}</p>"
    # 算例 & 清单
    current = round(ex["load"] * 1000 / ex["volt"])
    drop = round(2 * current * ex["dist"] * 1000 * 0.0175 / ex["section"], 1)
    end_v = round(ex["volt"] - drop, 1)
    body += f'''
<h2>一个可照着复核的算例</h2>
<p>假设{ex['scene']}最远点距离 {ex['dist']} km，总负载 {ex['load']} kW，送出直流母线 {ex['volt']} V：</p>
<ul>
<li>线路电流：I = {ex['load']} kW ÷ {ex['volt']} V ≈ {current} A；</li>
<li>按 {ex['section']} mm² 铜芯、往返 2 倍长度估算：ΔU = 2 × I × L × ρ ÷ S ≈ {drop} V；</li>
<li>末端母线约 {end_v} V，需高于末端设备最低输入电压并留出调节余量。</li>
</ul>
<div class="notice notice-info"><div>以上为估算示例，实际设计需按敷设方式、环境温度、同时率与厂家技术协议复核；可在<a href="{{{{selection/voltage-drop-calculation.html}}}}">压降计算工具</a>中改参数重算。</div></div>
<h2>实施前检查清单</h2>
<ul>
<li>最远距离与全线路径是否按实际敷设长度统计（含引上、引下与预留）；</li>
<li>负载是否区分连续功率与峰值功率，是否考虑 20%–30% 扩展余量；</li>
<li>电缆截面、保护器件、接地与 SPD 是否与设计电流匹配；</li>
<li>是否明确末端设备的最低输入电压与允许压降；</li>
<li>是否规划了远程监控、告警与检修断电点。</li>
</ul>'''
    # FAQ
    faqs = [
        (f"{kw}最关键的一个参数是什么？", "最远点距离与负载功率必须一起看：只看距离会低估电流，只看功率会忽略压降，两者共同决定送出电压、线径与设备容量。"),
        (f"{site['short']}项目可以直接套用文中的算例吗？", f"算例用于说明方法，不能替代设计校核。把实际点位表、线缆规格与设备最低输入电压提供给能华工程师，可复核 {ex['dev']} 等配置。"),
    ]
    return body, faqs


def make_post(topic, site, idx, date_str):
    body, faqs = article_body(topic, site, date_str)
    kw = topic["kw"]
    excerpt = (f"{kw}：{topic['outline'].split('；')[0]}。本文按现场条件、计算方法和设备配置逐步说明，供{site['short']}项目选型参考。")[:110]
    cover_pool = [D.SCENE["cabinet"], D.SCENE["row"], D.SCENE["montage"], D.CUT["co-generator"], D.CUT["remote-terminal"],
                  D.CUT["distribution-open"], D.CUT["rack-4u"], D.CUT["outdoor-pair"]]
    return {
        "key": topic["id"], "rel": f"news/{topic['id']}/", "title": topic["title"], "kw": kw,
        "cat": CAT_MAP.get(topic["cat"], "application"), "cat_zh": topic["cat"], "date": date_str,
        "excerpt": excerpt, "body": body, "faqs": faqs,
        "desc": (f"{kw}：{excerpt}")[:118],
        "seo_title": f"{topic['title'][:30]}_{site['short']}_能华".replace("__", "_")[:38],
        "keywords": f"{kw},{site['short']},{site['short_en']},远供电源,能华机电",
        "cover": cover_pool[idx % len(cover_pool)],
        "priority": 0.6, "links": topic["links"], "read": "约 6 分钟",
    }


def _dates(n, end=None):
    end = end or date(2026, 12, 26)
    return [(end - timedelta(days=(n - 1 - i))).isoformat() for i in range(n)]


def build_initial_posts(site, topics_raw):
    topics = norm_topics(topics_raw, site["key"])
    dates = _dates(len(topics), date(2026, 12, 26))
    posts = []
    for i, t in enumerate(topics):
        p = make_post(t, site, i, dates[i])
        p["home_pin"] = i < 3
        posts.append(p)
    posts.sort(key=lambda x: (x["date"], x["key"]), reverse=True)
    return posts


COVER_POOL = [D.SCENE["cabinet"], D.SCENE["row"], D.SCENE["montage"], D.CUT["co-generator"], D.CUT["remote-terminal"],
              D.CUT["distribution-open"], D.CUT["rack-4u"], D.CUT["outdoor-pair"]]


def build_bulk_posts(site):
    """由 bulk_plan_<key>.json 生成批量产品词文章（10,000 篇计划由 kw_product.py 产出）。
    正文确定性生成，不落大 JSON；相关文章取计划里相邻的 3 篇（同一产品词头聚集，内链更相关）。"""
    import bulk_lib
    plan = bulk_lib.load_plan(site["key"])
    n = len(plan)
    posts = []
    for i, it in enumerate(plan):
        gen = bulk_lib.make_post(it, site)
        related = [plan[(i + d) % n]["key"] for d in (1, 2, 3)] if n > 3 else []
        posts.append({
            "key": it["key"], "rel": f"news/{it['key']}/", "title": it["title"], "kw": it["kw"],
            "cat": CAT_MAP.get(it["cat"], "application"), "cat_zh": it["cat"], "date": it["date"],
            "excerpt": gen["excerpt"], "body": gen["body"], "faqs": gen["faqs"], "desc": gen["desc"],
            "seo_title": (f"{it['kw']}_能华机电" if site["short"] in it["kw"] else f"{it['kw']}_{site['short']}_能华")[:38],
            "keywords": ",".join(dict.fromkeys([it["kw"], site["short"], site["short_en"], "远程供电", "远距离供电", "能华机电"])),
            "cover": COVER_POOL[i % len(COVER_POOL)], "priority": 0.5, "read": "约 7 分钟",
            "bulk": True, "related": related,
        })
    return posts


def load_extra_posts(site_key):
    path = os.path.join(HERE, f"posts_extra_{site_key}.json")
    if os.path.exists(path):
        try:
            data = json.load(open(path, encoding="utf-8"))
            # 只保留有正文的
            return [p for p in data if p.get("body")]
        except Exception:
            return []
    return []


# 每日文章角度池（10 个/天，循环使用；结合日期与参数保持唯一）
DAILY_ANGLES = [
    ("距离与压降核算", "voltage", "距离、电流、压降"),
    ("负载统计与同时率", "load", "同时率、峰值、余量"),
    ("局端容量选择", "headend", "局端、并机、N+1"),
    ("电缆截面与敷设", "cable", "截面、铜芯、压降"),
    ("末端设备匹配", "terminal", "48V、220V、最低输入"),
    ("防雷接地与IP防护", "surge", "SPD、等电位、IP等级"),
    ("典型拓扑与分段", "topology", "点对点、集中、分段"),
    ("扩容与改造", "expand", "扩容、分回路、改造"),
    ("运维监控与告警", "om", "RS485、告警、重启"),
    ("项目询价清单", "quote", "6项参数、报价、清单"),
]


def make_daily_posts(site, topics_raw, date_str, count=10):
    topics = norm_topics(topics_raw, site["key"])
    y, m, d = [int(x) for x in date_str.split("-")]
    dnum = date(y, m, d).timetuple().tm_yday
    ex = SITE_EXAMPLE[site["key"]]
    posts = []
    for i in range(count):
        t = topics[(dnum * 3 + i) % len(topics)]
        angle, code, params = DAILY_ANGLES[i % len(DAILY_ANGLES)]
        # 每日数值变化，形成不同正文；按 ≤10% 压降自动匹配标准铜芯截面
        dist = max(1, ex["dist"] + ((dnum + i) % 5) - 2)
        load = max(0.5, round(ex["load"] + (((dnum * 2 + i) % 5) - 2) * 0.25, 2))
        std = [16, 25, 35, 50, 70, 95, 120, 150, 185, 240]
        req = 0.0175 * 2 * dist * 1000 * (load * 1000 / ex["volt"]) / (0.1 * ex["volt"])
        section = next((x for x in std if x >= req), std[-1])
        post_ex = {"dist": dist, "load": load, "volt": ex["volt"], "section": section, "dev": ex["dev"], "scene": ex["scene"]}
        title_angle = f"{t['kw']}：" + {
            "voltage": f"压降怎么算？以{dist}km、{load}kW为例",
            "load": f"负载怎么统计？同时率与20%余量的取法",
            "headend": f"局端容量选多大？并机与N+1配置说明",
            "cable": f"电缆截面怎么选？{dist}km回路核算示例",
            "terminal": f"末端48V/220V怎么匹配？最低输入电压核对",
            "surge": f"防雷接地怎么做？SPD分级与IP等级选择",
            "topology": f"拓扑怎么布？点对点、集中供多点与分段比较",
            "expand": f"后期要扩容，主干线和回路怎么预留？",
            "om": f"怎么远程监控？RS485、告警与重启配置",
            "quote": f"询价要提供哪些参数？6项资料清单",
        }[code]
        slug = f"daily-{date_str.replace('-', '')}-{i + 1:02d}"
        outline = f"{params}；{t['outline']}；{angle}的现场核对要点"
        topic = dict(t)
        topic.update({
            "id": slug, "title": title_angle, "kw": t["kw"], "outline": outline,
            "cat": t["cat"], "ptype": "每日技术文章",
        })
        body, faqs = article_body(topic, site, date_str + str(i), ex_override=post_ex)
        excerpt = f"{t['kw']}：围绕{dist}km、{load}kW、{section}mm²铜芯典型工况，说明{angle}的取值、计算与配置要点。"[:118]
        cover_pool = [D.SCENE["cabinet"], D.SCENE["row"], D.SCENE["montage"], D.CUT["co-generator"], D.CUT["remote-terminal"], D.CUT["distribution-open"]]
        posts.append({
            "key": slug, "rel": f"news/{slug}/", "title": title_angle, "kw": t["kw"],
            "cat": CAT_MAP.get(t["cat"], "application"), "cat_zh": t["cat"], "date": date_str,
            "excerpt": excerpt, "body": body, "faqs": faqs,
            "desc": excerpt, "seo_title": f"{title_angle[:30]}_{site['short']}_能华"[:38],
            "keywords": f"{t['kw']},{site['short']},远距离供电,能华机电",
            "cover": cover_pool[(dnum + i) % len(cover_pool)], "priority": 0.55,
            "links": t["links"], "read": "约 6 分钟", "daily": True,
        })
    return posts


# 英文文章（每站 6 篇，英文站独立列表）
EN_TOPICS = [
    ("How to calculate voltage drop on a 400–1500 V DC feeder", "voltage-drop", "voltage drop, cable size, reach"),
    ("Five inputs every remote power RFQ should include", "rfq-checklist", "distance, load, voltage, environment, points"),
    ("DC remote power vs local AC connections for scattered loads", "dc-vs-local-ac", "total cost, cable, maintenance"),
    ("IP65 vs IP67: choosing outdoor enclosures and modules", "ip65-vs-ip67", "ingress protection, coastal sites"),
    ("Designing surge protection and earthing for long feeders", "spd-and-earthing", "SPD, equipotential bonding, shield"),
    ("A practical checklist for remote power commissioning", "commissioning", "insulation, polarity, voltage, alarms"),
]


def build_en_posts(site):
    ex = SITE_EXAMPLE[site["key"]]
    out = []
    for i, (title, slug, kw) in enumerate(EN_TOPICS):
        body = f'''
<p><strong>{title.split(':')[0]}</strong> is one of the first questions engineers ask when planning a {site['short_en'].lower()} system. On a {ex['volt']} V DC feeder, distance, load current and allowed end-point voltage must be evaluated together before choosing a head-end generator or cable.</p>
<h2>Start with the three boundary values</h2>
<p>Write down the farthest distance ({ex['dist']} km in this example), the coincident load ({ex['load']} kW) and the minimum input voltage of the terminal equipment. For a {ex['volt']} V bus the line current is about {round(ex['load']*1000/ex['volt'])} A. Use ΔU = 2 × I × L × ρ / S for a two-wire DC feeder and compare the result with the allowed drop.</p>
<div class="notice notice-info"><div>Example only: {ex['dist']} km at {ex['load']} kW over {ex['section']} mm² copper gives roughly {round(2*round(ex['load']*1000/ex['volt'])*ex['dist']*1000*0.0175/ex['section'],1)} V drop. Recalculate with your own route length, cable type and temperature.</div></div>
<h2>Translate the result into equipment</h2>
<p>A typical {site['short_en'].lower()} chain uses a head-end generator, a protected DC feeder and a remote terminal near the load. Keep 20%–30% power headroom, split circuits by route section, and define SPD, earthing and isolation monitoring before the bill of materials is fixed.</p>
<h2>Site checklist</h2>
<ul><li>Use the real cable route including risers, loops and spare length.</li><li>Separate continuous and peak loads (heaters, fill lights, battery charging).</li><li>Check that the farthest terminal stays above its minimum input at low mains.</li><li>Record insulation, polarity, voltage and alarm tests at commissioning.</li></ul>
<p>Need a second check? Send the point list and single-line diagram to NH POWER; an engineer will return a configuration proposal within one business day.</p>'''
        out.append({
            "key": slug, "rel": f"en/news/{slug}/", "title": title, "date": (date(2026, 12, 24) - timedelta(days=i * 2)).isoformat(),
            "cat": "technical", "cat_zh": "Technical guide", "excerpt": f"A practical guide to {kw} for {site['short_en'].lower()} projects.",
            "desc": f"{title} – practical guidance from NH POWER for {site['short_en'].lower()} projects.",
            "seo_title": f"{(title if len(title) <= 46 else title[:47].rsplit(' ', 1)[0].rstrip(' ,;:–-—')).strip()} | NH POWER", "keywords": f"{kw}, {site['short_en']}, remote power",
            "cover": [D.SCENE["cabinet"], D.CUT["co-generator"], D.CUT["remote-terminal"], D.SCENE["row"], D.CUT["distribution-open"], D.SCENE["montage"]][i],
            "body": body, "read": "5 min read", "priority": 0.55,
        })
    return out
SITE_EXAMPLE.update({
    "zlyg": {"dist": 8, "load": 3, "volt": 750, "section": 70, "dev": "ZGY-SG 电源发生器 + ZGY-RT 远端机", "scene": "高速/隧道/监控站点"},
    "ygdy": {"dist": 8, "load": 3, "volt": 750, "section": 70, "dev": "ZGY-SG 电源发生器 + ZGY-IT 隔离转换器 + ZGY-RT 远端机", "scene": "局端—线路—末端设备选型"},
    "ygdyg": {"dist": 8, "load": 3, "volt": 750, "section": 70, "dev": "ZGY-OC 室外远供电源柜 + ZGY-OI 一体化柜", "scene": "户外柜与成套配电"},
})


def make_kw_posts(site, kw_items, date_str, count=10, start_slug=1):
    """由“扩词”条目生成当日文章：1 条扩词 = 1 篇，标题即长尾问句，正文角度（code）与标题问题一致。"""
    ex = SITE_EXAMPLE[site["key"]]
    y, m, d = [int(x) for x in date_str.split("-")]
    dnum = date(y, m, d).timetuple().tm_yday
    std = [16, 25, 35, 50, 70, 95, 120, 150, 185, 240]
    cover_pool = [D.SCENE["cabinet"], D.SCENE["row"], D.SCENE["montage"], D.CUT["co-generator"], D.CUT["remote-terminal"], D.CUT["distribution-open"]]
    posts = []
    for i, it in enumerate(kw_items[:count]):
        kw = it["kw"]
        code = it.get("code") or "voltage"
        angle, _code, params = next((a for a in DAILY_ANGLES if a[1] == code), DAILY_ANGLES[0])
        # 每日数值变化，形成不同正文；按 ≤10% 压降自动匹配标准铜芯截面
        dist = max(1, ex["dist"] + ((dnum + i) % 5) - 2)
        load = max(0.5, round(ex["load"] + (((dnum * 2 + i) % 5) - 2) * 0.25, 2))
        req = 0.0175 * 2 * dist * 1000 * (load * 1000 / ex["volt"]) / (0.1 * ex["volt"])
        section = next((x for x in std if x >= req), std[-1])
        post_ex = {"dist": dist, "load": load, "volt": ex["volt"], "section": section, "dev": ex["dev"], "scene": ex["scene"]}
        title = it.get("title") or (kw + "？")
        slug = f"daily-{date_str.replace('-', '')}-{start_slug + i:02d}"
        cat_zh = it.get("cat_zh") or "选型计算"
        outline = f"{params}；{kw}的现场条件与取值；{angle}的核对要点"
        topic = {"id": slug, "title": title, "kw": kw, "cat": cat_zh, "outline": outline, "ptype": "扩词文章"}
        body, faqs = article_body(topic, site, date_str + str(i), ex_override=post_ex)
        excerpt = f"{kw}：围绕{dist}km、{load}kW、{section}mm²铜芯典型工况，说明{angle}的取值、计算与配置要点。"[:118]
        posts.append({
            "key": slug, "rel": f"news/{slug}/", "title": title, "kw": kw,
            "cat": CAT_MAP.get(cat_zh, "application"), "cat_zh": cat_zh, "date": date_str,
            "excerpt": excerpt, "body": body, "faqs": faqs, "desc": excerpt,
            "seo_title": f"{title[:30]}_{site['short']}_能华"[:38],
            "keywords": f"{kw},{site['short']},远距离供电,能华机电",
            "cover": cover_pool[(dnum + i) % len(cover_pool)], "priority": 0.55,
            "links": "", "read": "约 6 分钟", "daily": True, "kw_expand": True,
        })
    return posts
