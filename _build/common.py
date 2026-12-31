# -*- coding: utf-8 -*-
"""构建上下文：合并规划表、产品库、文章与导航数据。"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
import site_defs as D
import catalog
import articles

with open(os.path.join(HERE, "plans.json"), encoding="utf-8") as f:
    PLANS = json.load(f)


def rel_of(url):
    if url == "/":
        return ""
    r = url.lstrip("/")
    if r.endswith("/index.html"):
        r = r[:-10]
    return r


def en_rel_of(rel):
    if rel == "":
        return "en/"
    return "en/" + rel


def is_article_rel(rel):
    return rel.startswith("news/") and rel != "news/"


EN_PAGE_LABELS = {
    "products/": "Products", "solutions/": "Solutions", "news/": "News", "about/": "About Us",
    "contact/": "Contact", "privacy/": "Privacy Policy", "sitemap/": "Site Map",
    "cases/": "Case Studies", "support/downloads.html": "Downloads",
    "support/installation.html": "Installation Guide", "support/inquiry-checklist.html": "Request a Quote",
}


def build_ctx(key):
    site = dict(D.SITES[key])
    plan = PLANS[key]
    pages = []
    for p in plan["pages"]:
        q = dict(p)
        q["rel"] = rel_of(p["url"])
        q["file"] = ("index.html" if q["rel"] == "" else (q["rel"] + "index.html" if q["rel"].endswith("/") else q["rel"]))
        pages.append(q)
    by_rel = {p["rel"]: p for p in pages}
    by_ptype = {}
    for p in pages:
        by_ptype.setdefault(p["ptype"], []).append(p)

    # ---- 产品 ----
    products = []
    for p in pages:
        if p["ptype"] != "产品详情":
            continue
        fname = p["rel"].split("/")[-1]
        pid = D.PLAN_PRODUCT_MAP[fname]
        raw = catalog.PRODUCTS[pid]
        en = catalog.product_en(pid)
        cat_slug = p["rel"].split("/")[1]
        cat_en_name = D.CAT_EN[cat_slug][0]
        prod = {
            "id": pid, "series": raw["series"], "name": raw["name"], "name_en": en["name_en"],
            "tagline": raw["tagline"], "tagline_en": en["tagline_en"],
            "intro": raw.get("intro", []), "features": raw.get("features", []),
            "specs": raw["specs"], "specs_en": en["specs_en"],
            "models": raw["models"], "models_en": en["models_en"],
            "faqs": raw.get("faqs", []), "apps": raw.get("apps", []),
            "route": p["rel"], "rel": p["rel"], "page": p,
            "cat": cat_slug, "cat_en_name": cat_en_name,
            "img": D.CUT[D.PRODUCT_IMG[pid]], "cat_zh": "",
        }
        products.append(prod)

    categories = []
    for p in pages:
        if p["ptype"] != "分类页":
            continue
        slug = p["rel"].split("/")[1]
        en_name, en_desc = D.CAT_EN[slug]
        cat_zh = re.sub(r"（分类页）", "", p["name"])
        for prod in products:
            if prod["cat"] == slug:
                prod["cat_zh"] = cat_zh
        categories.append({
            "slug": slug, "rel": p["rel"], "page": p, "name": cat_zh, "name_en": en_name,
            "desc": p["desc"], "desc_en": en_desc,
            "products": [x for x in products if x["cat"] == slug],
        })

    # ---- 解决方案 ----
    solutions = []
    for p in pages:
        if p["ptype"] != "方案详情":
            continue
        slug = p["rel"].split("/")[-1].replace(".html", "")
        base_slug = D.SOLUTION_BASE.get(slug, "highway")
        solutions.append({
            "slug": slug, "rel": p["rel"], "page": p, "name": p["name"],
            "name_en": D.SOLUTION_EN.get(slug, p["name"]),
            "base": catalog.SOLUTIONS.get(base_slug),
        })

    # ---- 选型页 ----
    selection = {}
    for p in pages:
        fn = p["rel"].split("/")[-1]
        if "guide" in fn:
            selection["guide"] = p
        elif "voltage-drop" in fn or p["ptype"] in ("计算工具", "工具页"):
            selection["calc"] = p
        elif "vs" in fn or "compare" in fn or p["ptype"] in ("对比文章", "对比文"):
            selection["compare"] = p
        elif "principle" in fn or p["ptype"] in ("科普长文", "原理图解"):
            selection["principle"] = p
        elif "faq" in fn:
            selection["faq"] = p

    cases = [p for p in pages if p["ptype"] == "案例详情"]
    case_pages = [p for p in pages if p["ptype"] == "案例列表"]
    about_pages = [p for p in pages if p["ptype"] == "企业介绍"]
    support_pages = [p for p in pages if p["ptype"] in ("资料下载", "技术指南", "转化页")]
    news_page = by_rel.get("news/")

    topics = articles.norm_topics(plan["topics"], key)
    posts = articles.build_initial_posts(site, plan["topics"])
    for ep in articles.load_extra_posts(key):
        ep.setdefault("rel", f"news/{ep['key']}/")
        ep.setdefault("kw", ep.get("kw", site["short"]))
        ep.setdefault("cat", "application")
        ep.setdefault("cat_zh", "技术文章")
        posts.append(ep)
    posts.extend(articles.build_bulk_posts(site))
    posts.sort(key=lambda x: (x.get("date", ""), x.get("key", "")), reverse=True)
    posts_by_key = {p["key"]: p for p in posts}
    en_posts = articles.build_en_posts(site)

    # ---- 页脚栏目 ----
    zh_cols = [
        ("产品中心", [("产品总览", "products/")] + [(c["name"], c["rel"]) for c in categories]),
        ("解决方案", [(s["name"], s["rel"]) for s in solutions[:4]] + [("全部方案", "solutions/")]),
        ("选型与计算", [("选型指南", selection["guide"]["rel"]), ("压降计算工具", selection["calc"]["rel"]),
                    ("DC 远供 vs AC 远供", selection["compare"]["rel"]), ("工作原理", selection["principle"]["rel"]),
                    ("常见问题 FAQ", selection["faq"]["rel"])]),
        ("服务支持", [("资料下载", "support/downloads.html"), ("安装与调试指南", "support/installation.html"),
                  ("选型询价清单", "support/inquiry-checklist.html"), ("关于我们", "about/"), ("联系我们", "contact/")]),
    ]
    en_cols = [
        ("Products", [("Product Overview", "products/")] + [(c["name_en"], c["rel"]) for c in categories]),
        ("Solutions", [(s["name_en"], s["rel"]) for s in solutions[:4]] + [("All Solutions", "solutions/")]),
        ("Sizing & Tools", [("Sizing Guide", selection["guide"]["rel"]), ("Voltage Drop Calculator", selection["calc"]["rel"]),
                            ("DC vs AC Remote Power", selection["compare"]["rel"]), ("Working Principle", selection["principle"]["rel"]),
                            ("FAQ", selection["faq"]["rel"])]),
        ("Support", [("Downloads", "support/downloads.html"), ("Installation Guide", "support/installation.html"),
                     ("Request a Quote", "support/inquiry-checklist.html"), ("About Us", "about/"), ("Contact", "contact/")]),
    ]

    site.update({
        "key": key, "plan": plan, "pages": pages, "by_rel": by_rel, "products": products,
        "categories": categories, "solutions": solutions, "selection": selection,
        "cases": cases, "case_pages": case_pages, "about_pages": about_pages,
        "support_pages": support_pages, "news_page": news_page, "topics": topics,
        "posts": posts, "posts_by_key": posts_by_key, "en_posts": en_posts,
        "footer_cols": {"zh": zh_cols, "en": en_cols},
        "example": articles.SITE_EXAMPLE[key],
    })
    return site


def _fit_en_title(t, limit=60):
    """英文 SEO 标题控长：优先整段删中间段，其次去掉 “ – ” 副题，最后按词边界截断。"""
    t = " ".join(str(t).split())
    if len(t) <= limit:
        return t
    parts = [x.strip() for x in t.split(" | ")]
    while len(parts) > 2 and len(" | ".join(parts)) > limit:
        parts.pop(1)
    t2 = " | ".join(parts)
    if len(t2) > limit and " – " in t2:
        head = t2.split(" – ", 1)[0]
        tail = (" | " + parts[-1]) if (len(parts) > 1 and parts[-1] not in head) else ""
        if len(head + tail) <= limit:
            t2 = head + tail
    if len(t2) > limit:
        c = t2[:limit + 1].rsplit(" ", 1)[0]
        t2 = c.rstrip(" |–-:,;·")
    return t2


def _fit_en_desc(d, limit=157):
    """英文 meta description 控长到 157 字符内，尽量在句末/词边界收尾。"""
    d = " ".join(str(d).split())
    if len(d) <= limit:
        return d
    cut = d[:limit]
    i = cut.rfind(". ")
    if i >= 90:
        return cut[:i + 1]
    j = cut.rfind(" ")
    return cut[:j].rstrip(" ,;:–-") + "."


def en_title_desc(site, page, kind=None, extra=None):
    """英文镜像页标题/描述/关键词（统一经 _fit_en_title / _fit_en_desc 控长）。"""
    t, d, k = _en_title_desc_raw(site, page, kind, extra)
    return _fit_en_title(t), _fit_en_desc(d), k


def _en_title_desc_raw(site, page, kind=None, extra=None):
    """为英文镜像页生成标题/描述/关键词（原始文本，不控长）。"""
    rel = page["rel"]
    kind = kind or page["ptype"]
    short = site["short_en"]
    products_by_rel = {p["rel"]: p for p in site["products"]}
    sol_by_rel = {s["rel"]: s for s in site["solutions"]}
    if rel == "":
        return site["home_en_title"], site["home_en_desc"], f"{short}, DC remote power, remote power system, NH POWER, Jinan Nenghua"
    if rel == "products/":
        return (f"{short} Products | Head-end, Line, Terminal & Outdoor Equipment | NH POWER",
                f"Browse the {short.lower()} product range: head-end generators, modular racks, isolation converters, remote terminals, outdoor cabinets and IP-rated modules. Technical data and model tables on every page.",
                f"{short} products, remote power equipment, DC power cabinet, remote terminal, outdoor power cabinet")
    if kind == "分类页":
        c = next(c for c in site["categories"] if c["rel"] == rel)
        return (f"{c['name_en']} – {short} Equipment | NH POWER",
                c["desc_en"] + f" Model tables, application notes and selection guidance from NH POWER.",
                f"{c['name_en']}, {short}, remote power equipment, NH POWER")
    if kind == "产品详情":
        prod = products_by_rel[rel]
        return (f"{prod['name_en']} {prod['series']} | {short} | NH POWER",
                f"{prod['name_en']} ({prod['series']}): {prod['tagline_en']} View specifications, model table, protection, FAQ and request a sizing proposal.",
                f"{prod['series']}, {prod['name_en']}, {short}, remote power, NH POWER")
    if rel == "solutions/":
        return (f"{short} Solutions by Application | NH POWER",
                f"Application solutions for {short.lower()}: system architecture, equipment configuration, design points, FAQs and recommended products for each site type.",
                f"{short} solutions, remote power application, NH POWER")
    if kind == "方案详情":
        s = sol_by_rel[rel]
        return (f"{s['name_en']} | {short} Solution | NH POWER",
                f"{s['name_en']}: site challenges, system architecture, equipment list, design points, FAQs and a request-for-quote checklist from NH POWER.",
                f"{s['name_en']}, {short} solution, remote power design, NH POWER")
    if rel == "cases/":
        return (f"{short} Project Reference Templates | NH POWER",
                f"Reference layouts for {short.lower()} projects. Each case shows the site scope, load list, equipment configuration and lessons, ready to be replaced with verified project data before publication.",
                f"{short} cases, remote power project, NH POWER")
    if kind == "案例详情":
        return (f"{short} Case Reference: {page.get('name','Project')} | NH POWER",
                f"Reference case layout for a {short.lower()} project: site challenges, load and distance, equipment configuration, commissioning notes and results. Example data is marked as a template.",
                f"{short} case study, remote power project, NH POWER")
    if kind in ("选型指南",):
        return (f"{short} Sizing Guide – Five Steps to Select a System | NH POWER",
                f"Size a {short.lower()} system in five steps: farthest distance, coincident load, transmission voltage, cable size and voltage drop, then head-end and terminal equipment. Includes worked examples and a typical configuration table.",
                f"{short} sizing, remote power selection, voltage drop, NH POWER")
    if kind in ("计算工具", "工具页"):
        return (f"Remote Power Voltage Drop Calculator | {short} | NH POWER",
                "Calculate line current, voltage drop, end-point voltage and line loss for a two-wire DC remote power feeder. Change distance, load, bus voltage and cable size to see the result instantly.",
                "voltage drop calculator, DC remote power, cable sizing, remote power calculation")
    if kind in ("对比文章", "对比文"):
        return (f"DC Remote Power vs AC Remote Power vs Local Supply | {short} | NH POWER",
                f"Compare DC remote power, AC remote power and individual local connections on reach, conductor size, voltage drop, protection, maintenance and suitable applications for {short.lower()} projects.",
                f"DC remote power vs AC remote power, {short} comparison, remote power selection")
    if kind in ("科普长文", "原理图解"):
        return (f"How DC Remote Power Works – System Principle | {short} | NH POWER",
                "Understand the head-end, DC feeder, isolation and terminal stages of a remote power system, plus chain and star topologies, earthing, insulation monitoring and protection.",
                f"DC remote power principle, remote power system, {short} working principle")
    if kind in ("FAQ 页", "FAQ 聚合"):
        return (f"{short} FAQ – Frequently Asked Questions | NH POWER",
                f"Answers to common questions about {short.lower()}: distance limits, voltage drop, protection, outdoor IP ratings, redundancy, installation and quotation inputs.",
                f"{short} FAQ, remote power questions, NH POWER")
    if rel == "support/downloads.html":
        return (f"{short} Technical Downloads – Selection Manuals & Datasheets | NH POWER",
                "Download the selection manual, product datasheet summary, inquiry checklist and site survey form for NH POWER remote power systems.",
                f"{short} downloads, selection manual, remote power datasheet")
    if rel == "support/installation.html":
        return (f"{short} Installation & Commissioning Guide | NH POWER",
                "Installation guide for remote power systems: routing and separation, cable termination, polarity checks, earthing, SPD, insulation tests, commissioning and handover records.",
                f"{short} installation, remote power commissioning, wiring guide")
    if rel == "support/inquiry-checklist.html":
        return (f"Request a {short} Quote – Six Inputs for a Fast Proposal | NH POWER",
                "Send six project inputs (farthest distance, total load, load voltage, number of points, installation environment and existing supply) and receive a configuration proposal within one business day.",
                f"{short} quote, remote power inquiry, configuration proposal")
    if rel == "news/":
        return (f"{short} News & Technical Insights | NH POWER",
                f"Technical articles, selection notes, installation guidance and project checklists for {short.lower()} systems, updated regularly by NH POWER engineers.",
                f"{short} news, remote power articles, technical insights, NH POWER")
    if rel == "about/":
        return (f"About NH POWER – {short} Manufacturer | Jinan Nenghua",
                f"Jinan Nenghua Mechanical & Electrical Equipment Co., Ltd. designs and manufactures {short.lower()} equipment in Jinan, China, from head-end generators to outdoor modules and cabinets.",
                f"NH POWER, Jinan Nenghua, {short} manufacturer, remote power factory")
    if rel == "about/factory.html":
        return (f"NH POWER Factory – Manufacturing & Testing | {short}",
                "Inside the NH POWER factory: sheet-metal fabrication, assembly, burn-in, electrical testing and pre-delivery inspection for remote power generators, cabinets and modules.",
                "NH POWER factory, remote power manufacturing, power cabinet assembly")
    if rel == "about/quality.html":
        return (f"Quality Control & Testing | NH POWER {short}",
                "Quality process for NH POWER remote power equipment: incoming inspection, assembly checks, insulation and withstand tests, load tests, burn-in and final inspection.",
                "remote power quality, power equipment testing, NH POWER quality")
    if rel == "contact/":
        return (f"Contact NH POWER – {short} Engineering & Sales",
                "Contact Jinan Nenghua for remote power selection and quotation: phone 0531-68684888, mobile/WeChat +86 187 6644 6695, email 18766446695@163.com, or use the online inquiry form.",
                f"contact NH POWER, {short} supplier, remote power manufacturer")
    if rel == "privacy/":
        return ("Privacy Policy | NH POWER", "How this website handles inquiry information and basic analytics data.", "privacy policy, NH POWER")
    if rel == "sitemap/":
        return (f"{short} Site Map – All Pages | NH POWER", "Complete index of Chinese and English pages on this NH POWER remote power website.", f"{short} sitemap, NH POWER")
    return f"{page.get('name', short)} | {short} | NH POWER", site["home_en_desc"], f"{short}, remote power, NH POWER"

# ---------------------------------------------------------------------------
# 英文方案卡片短描述 / 案例英文名（避免英文页出现中文）
# ---------------------------------------------------------------------------
SOL_SHORT_EN = {
    "highway-etc": "Head-end at the toll room, DC 400–1500 V feeder to each gantry, remote terminal steps down to 48 V / 220 V.",
    "etc-gantry": "Central generator at the toll station, DC feeder along the route, remote terminals at each ETC gantry.",
    "highway-tunnel": "Generator at the portal, DC bus along the tunnel, remote or isolated outputs at each section.",
    "tunnel": "Head-end at the portal or machine room, DC feeder through the tunnel, step-down and isolation at each zone.",
    "rail-metro-tunnel": "Central supply at the station, DC feeder along the tunnel, isolated 48 V / 220 V outputs for signalling and lighting.",
    "utility-tunnel": "One head-end feeds sensors, lighting and drainage along the gallery; remote modules close to each load.",
    "tunnel-retrofit": "Reuse existing cable routes where possible and upgrade head-end and terminal equipment for longer spans or higher load.",
    "smart-highway": "DC bus along the roadside, remote power for cameras, radar, weather sensors and RSU equipment.",
    "highway-surveillance": "Head-end at the service area or toll room, long-span feeder to pole cameras, 48 V / 220 V at each pole.",
    "toll-service-area": "Central DC supply for toll lanes, service areas and monitoring centres, with local step-down and distribution.",
    "video-surveillance": "One head-end feeds many poles over a DC bus; remote modules deliver 48 V / 220 V at each pole cabinet.",
    "safe-city": "Central room feeds distributed camera poles and junction boxes, reducing separate mains connections across the city.",
    "road-monitor": "DC feeder along the road, remote power at each pole for cameras, radars and supplementary lighting.",
    "campus-monitor": "One power room for the campus or park, DC feeder to buildings and poles, remote step-down at each node.",
    "communication-base-station": "Central generator or rectifier feeds remote 5G or repeater sites, cutting separate power applications and site visits.",
    "5g-base-station": "Modular head-end and remote terminals share a DC bus to feed AAU/RRU and auxiliary loads at multiple 5G sites.",
    "microwave-repeater": "Central DC supply to repeater or microwave sites on towers and remote hills, with remote alarms and restart.",
    "telecom-room": "DC 48 V centralized supply from a head-end rack to remote equipment rooms and edge nodes, with metering and alarms.",
    "port": "Head-end at the substation, DC feeders to quay cranes, lighting and yard cabinets; high IP and corrosion protection.",
    "island-border": "Off-grid or weak-grid sites fed from one solar/diesel/head-end point; corrosion-resistant outdoor equipment.",
}
CASE_EN = {
    "highway-etc": "Expressway ETC Gantry Remote Power",
    "etc-gantry": "Expressway ETC Gantry Remote Power",
    "tunnel": "Highway Tunnel Remote Power",
    "highway-tunnel": "Highway Tunnel Remote Power",
    "rail-metro-tunnel": "Rail & Metro Tunnel Remote Power",
    "utility-tunnel": "Utility Tunnel Remote Power",
    "tunnel-retrofit": "Tunnel Remote Power Retrofit",
    "smart-highway": "Smart Highway Roadside Remote Power",
    "highway-surveillance": "Expressway Surveillance Remote Power",
    "toll-service-area": "Toll Station & Service Area Remote Power",
    "video-surveillance": "Video Surveillance Remote Power",
    "safe-city": "Safe City Front-end Remote Power",
    "road-monitor": "Road Traffic Surveillance Remote Power",
    "campus-monitor": "Campus & Industrial Park Surveillance Remote Power",
    "5g-base-station": "5G Base Station Remote Power",
    "microwave-repeater": "Microwave Repeater Site Remote Power",
    "telecom-room": "Telecom Room DC 48 V Power",
    "port": "Port & Yard Remote Power",
    "island-border": "Island & Off-grid Site Remote Power",
}


def sol_short_en(sol):
    return SOL_SHORT_EN.get(sol["slug"], "Reference architecture, configuration table and design notes for this site; replace the example values with your point list.")


def case_name_en(slug):
    return CASE_EN.get(slug, "Remote Power Reference Project")
