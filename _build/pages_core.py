# -*- coding: utf-8 -*-
"""核心页面渲染：首页、产品、解决方案、案例、关于、联系、隐私、网站地图。"""
import re

import site_defs as D
import catalog
import templates as T
from templates import icon, esc
import common


def nav_of(rel):
    r = rel[3:] if rel.startswith("en/") else rel
    for prefix, key in [("products", "products"), ("solutions", "solutions"), ("selection", "selection"),
                        ("cases", "cases"), ("support", "support"), ("news", "news"), ("about", "about"), ("contact", "contact")]:
        if r.startswith(prefix):
            return key
    return "home"


def en_prefix(lang, rel):
    return ("en/" + rel.lstrip("/")) if lang == "en" else rel


def bn(title, sub, imgs=None, kicker="", bg=None, cls="", img_alt=""):
    b = {"title": title, "sub": sub, "imgs": imgs or [], "kicker": kicker, "bg": bg or "assets/img/bg/bg-banner.jpg", "class": cls, "img_alt": img_alt or title}
    return b


def make_page(site, zh, lang, title=None, desc=None, keywords=None, content="", nav=None, crumbs=None,
              banner=None, schema=None, priority="0.8", changefreq="monthly", pair="auto", og_image=None,
              noindex=False, og_type="website", h1=None, crumb_title=""):
    rel = zh["rel"] if lang == "zh" else common.en_rel_of(zh["rel"])
    if lang == "en":
        et, ed, ek = common.en_title_desc(site, zh)
        title = title or et
        desc = desc or ed
        keywords = keywords or ek
        pair_val = zh["rel"]
    else:
        title = title or zh["title"]
        desc = desc or zh["desc"]
        keywords = keywords or zh["kw"]
        pair_val = common.en_rel_of(zh["rel"]) if pair == "auto" else pair
    if pair != "auto":
        pair_val = pair
    if lang == "zh" and common.is_article_rel(zh["rel"]):
        pair_val = None
    p = {
        "lang": lang, "rel": rel, "title": title, "desc": desc, "keywords": keywords, "content": content,
        "nav": nav or nav_of(rel), "crumbs": crumbs or [], "banner": banner, "schema": schema or [],
        "priority": priority, "changefreq": changefreq, "pair": pair_val, "og_image": og_image or "assets/img/og-cover.jpg",
        "noindex": noindex, "og_type": og_type, "h1": h1 or (banner or {}).get("title", ""), "crumb_title": crumb_title,
    }
    return p


# ---------------------------------------------------------------------------
# 首页
# ---------------------------------------------------------------------------
def home_page(site, lang):
    """首页 · 套用 sct.cn 模板结构：横幅 → 产品中心 → 关于我们 → 应用场景 → 新闻 → 联系。"""
    zh = site["by_rel"][""]
    en = lang == "en"
    S = site
    title1 = S["hero_h1_zh"] if not en else S["hero_h1_en"]
    sub = S["hero_sub_zh"] if not en else S["hero_sub_en"]
    kicker = S["eyebrow_zh"] if not en else S["eyebrow_en"]
    tags = S["hero_tags_zh"] if not en else S["hero_tags_en"]
    cta1 = ("获取选型方案", "support/inquiry-checklist.html", "primary") if not en else ("Get a sizing proposal", "en/support/inquiry-checklist.html", "primary")
    cta2 = ("查看产品中心", "products/", "ghost-light") if not en else ("Browse products", "en/products/", "ghost-light")
    imgs = "".join(
        f'<img src="{{{{{D.CUT[k]}}}}}" alt="{esc((title1.replace("<span>", " ").replace("</span>", "")) if not en else S["name_en"])}" width="320" height="320">'
        for k in S["hero_imgs"])
    tags_html = "".join(f"<li>{t}</li>" for t in tags)
    hero = f'''
<section class="sct-hero" id="hero" aria-label="{esc(S['name_en'] if en else S['brand_zh'])}">
  <div class="sct-hero-bg" style="background-image:url('{{{{{S['hero_bg']}}}}}')"></div>
  <div class="container sct-hero-inner">
    <div class="sct-hero-copy">
      <div class="sct-hero-kicker">{kicker}</div>
      <h1>{title1}</h1>
      <p class="sct-hero-sub">{sub}</p>
      <div class="sct-hero-cta">{T.btn(cta1[0], cta1[1], cta1[2])}{T.btn(cta2[0], cta2[1], cta2[2])}</div>
      <ul class="sct-hero-tags">{tags_html}</ul>
    </div>
    <div class="sct-hero-products">{imgs}</div>
  </div>
</section>'''

    # ---- 产品中心（4 格马赛克）----
    cats = S["categories"]
    big_slug = {"zlyg": "headend", "ygdy": "headend", "ygdyg": "outdoor"}.get(S["key"], "headend")
    ordered = [c for c in cats if c["slug"] == big_slug] + [c for c in cats if c["slug"] != big_slug]
    tiles = ""
    for i, c in enumerate(ordered[:4]):
        cname = c["name_en"] if en else c["name"]
        cdesc = (c["desc_en"] if en else c["desc"])
        if isinstance(cdesc, str) and len(cdesc) > 60:
            cdesc = cdesc[:58].rstrip("，,。. ") + ("…" if not en else "…")
        prods = c["products"]
        if i == 0 and len(prods) >= 2:
            imgs_html = (f'<img class="t-sub" src="{{{{{prods[1]["img"]}}}}}" alt="{esc(prods[1]["name_en"] if en else prods[1]["name"])}" loading="lazy">'
                         f'<img class="t-main" src="{{{{{prods[0]["img"]}}}}}" alt="{esc(prods[0]["name_en"] if en else prods[0]["name"])}" loading="lazy">')
        else:
            imgs_html = f'<img class="t-main" src="{{{{{prods[0]["img"]}}}}}" alt="{esc(prods[0]["name_en"] if en else prods[0]["name"])}" loading="lazy">'
        cls = "sct-tile big" if i == 0 else ("sct-tile wide" if i == 3 else "sct-tile")
        tiles += (f'<a class="{cls}" href="{{{{{en_prefix(lang, c["rel"])}}}}}">'
                  f'<span class="t-img">{imgs_html}</span>'
                  f'<span class="t-label"><span class="t-en">{("CATEGORY 0%d" % (i + 1)) if en else ""}</span>'
                  f'<strong>{esc(cname)}</strong><em>{esc(cdesc)}</em></span></a>')
    q_links = []
    for lz, le, key in [("五步选型指南", "Five-step sizing guide", "guide"), ("压降在线计算器", "Voltage-drop calculator", "calc"),
                        ("DC 远供 vs AC 远供", "DC vs AC remote power", "compare")]:
        q_links.append(f'<a href="{{{{{en_prefix(lang, S["selection"][key]["rel"])}}}}}">{le if en else lz} <span>→</span></a>')
    products_sec = f'''
<section class="sct-home-products" id="home-products">
  <div class="container">
    <div class="sct-sec-head">
      <div><div class="sct-sec-en">PRODUCT CENTER</div><h2>{'Product Center' if en else '产品中心'}</h2></div>
      <a class="sct-more" href="{{{{{en_prefix(lang, "products/")}}}}}">{'View all products' if en else '查看更多'} <span>→</span></a>
    </div>
    <div class="sct-prod-mosaic">{tiles}</div>
    <div class="sct-quicklinks">{''.join(q_links)}</div>
  </div>
</section>'''

    # ---- 关于我们（深色底 + 实景图 + 数据）----
    stats = S["stats_zh"] if not en else S["stats_en"]
    stats_html = "".join(f'<div class="sct-stat"><b>{b}</b><span>{l}</span></div>' for b, l in stats)
    points_zh = ["源头厂家：济南自有工厂，钣金、装配、老化与出厂检测一站完成",
                 "全链路设备：局端、隔离、末端、户外柜与模块同一供应商配套",
                 "按图定制：按距离、负载、环境定制容量、回路、柜体与监控接口",
                 "技术支持：工程师 1 个工作日内回复选型配置与报价"]
    points_en = ["Own factory in Jinan: sheet metal, assembly, burn-in and final test in house",
                 "Full-chain supply: head-end, isolation, terminal, cabinets and modules from one supplier",
                 "Built to your site: capacity, circuits, enclosure and monitoring tailored to distance, load and environment",
                 "Engineering support: sizing proposal and quotation within one business day"]
    pts = "".join(f"<li>{t}</li>" for t in (points_en if en else points_zh))
    about_sec = f'''
<section class="sct-about" id="about">
  <div class="container">
    <div class="sct-about-grid">
      <div class="sct-about-copy">
        <div class="sct-about-en">ABOUT US</div>
        <h2>{'About NH POWER' if en else '关于我们'}<span>{'Jinan Nenghua Mechanical & Electrical Equipment Co., Ltd.' if en else '济南能华机电设备有限公司'}</span></h2>
        <p class="sct-about-text">{S['about_en'] if en else S['about_zh']}</p>
        <ul class="sct-about-points">{pts}</ul>
        <a class="sct-btn-line" href="{{{{{en_prefix(lang, "about/")}}}}}">{'More about us' if en else '了解更多'} <span>→</span></a>
      </div>
      <div class="sct-about-photo">
        <img src="{{{{assets/img/sct/about-workshop.jpg}}}}" alt="{'NH POWER factory workshop' if en else '济南能华机电电源设备生产车间'}" loading="lazy" width="800" height="560">
      </div>
    </div>
    <div class="sct-stats">{stats_html}</div>
  </div>
</section>'''

    # ---- 应用场景（5 格图片墙）----
    scene_map = {
        "highway-etc": "assets/img/sct/highway-hero.jpg", "tunnel": "assets/img/sct/tunnel-hero.jpg",
        "video-surveillance": "assets/img/sct/scene-cctv.jpg", "communication-base-station": "assets/img/sct/scene-5g.jpg",
        "port": "assets/img/sct/scene-port.jpg", "island-border": "assets/img/sct/scene-island.jpg",
    }
    scene_tiles = ""
    for i, s in enumerate(S["solutions"][:5]):
        sname = s["name_en"] if en else s["name"]
        if not en:
            sname = sname.replace("（平安城市/雪亮工程）", "").replace("与地下管廊", "").replace("与通信点位", "").replace("与堆场", "").replace("、边海防与偏远站点", "与边海防")
        img = scene_map.get(s["slug"], "assets/img/sct/highway-hero.jpg")
        cls = "sct-scene-tile big" if i == 0 else "sct-scene-tile"
        scene_tiles += (f'<a class="{cls}" href="{{{{{en_prefix(lang, s["rel"])}}}}}">'
                        f'<img src="{{{{{img}}}}}" alt="{esc(sname)}" loading="lazy">'
                        f'<span class="sct-scene-label"><em>APPLICATION 0{i + 1}</em><strong>{esc(sname)}</strong></span></a>')
    scenes_sec = f'''
<section class="sct-scenes" id="scenes">
  <div class="container">
    <div class="sct-sec-head">
      <div><div class="sct-sec-en">CASE</div><h2>{'Application Scenarios' if en else '应用场景'}</h2></div>
      <a class="sct-more" href="{{{{{en_prefix(lang, "solutions/")}}}}}">{'View all solutions' if en else '查看更多'} <span>→</span></a>
    </div>
    <div class="sct-scene-grid">{scene_tiles}</div>
  </div>
</section>'''

    # ---- 新闻资讯（3 卡）----
    posts = S["posts"][:3] if not en else S["en_posts"][:3]
    news_cards = ""
    for p in posts:
        md, y = p["date"][5:], p["date"][:4]
        cat = p.get("cat_zh", "") if not en else "Technical"
        news_cards += (f'<article class="sct-news-card"><a class="snc-img" href="{{{{{p["rel"]}}}}}">'
                       f'<img src="{{{{{p["cover"]}}}}}" alt="{esc(p["title"])}" loading="lazy"></a>'
                       f'<div class="snc-body"><div class="snc-meta"><time datetime="{p["date"]}">{y}.{md}</time><span>{esc(cat)}</span></div>'
                       f'<h3><a href="{{{{{p["rel"]}}}}}">{esc(p["title"])}</a></h3>'
                       f'<p>{esc(p["excerpt"])}</p>'
                       f'<a class="snc-more" href="{{{{{p["rel"]}}}}}">{"Read more" if en else "查看详情"} <span>→</span></a></div></article>')
    news_sec = f'''
<section class="sct-news" id="news">
  <div class="container">
    <div class="sct-sec-head">
      <div><div class="sct-sec-en">NEWS</div><h2>{'News & Insights' if en else '新闻资讯'}</h2></div>
      <a class="sct-more" href="{{{{{en_prefix(lang, "news/")}}}}}">{'View all news' if en else '查看更多'} <span>→</span></a>
    </div>
    <div class="sct-news-grid">{news_cards}</div>
  </div>
</section>'''

    # ---- 联系我们（联系信息 + 表单）----
    if en:
        contact_rows = f'''
          <li><b>Phone</b><a href="tel:{D.COMPANY['tel']}">{D.COMPANY['tel']}</a></li>
          <li><b>Mobile / WeChat</b><a href="tel:{D.COMPANY['mobile']}">{D.COMPANY['mobile_disp_en']}</a></li>
          <li><b>Email</b><a href="mailto:{T.enc_mail(D.COMPANY['email'])}">{T.enc_mail(D.COMPANY['email'])}</a></li>
          <li><b>Address</b>{D.COMPANY['addr_en']}</li>'''
        form = inquiry_form(True, site)
        c_title = 'Contact NH POWER'
        c_sub = 'Send your point list or drawings: an engineer replies with a configuration proposal within one business day.'
    else:
        contact_rows = f'''
          <li><b>服务热线</b><a href="tel:{D.COMPANY['tel']}">{D.COMPANY['tel']}</a></li>
          <li><b>手机 / 微信</b><a href="tel:{D.COMPANY['mobile']}">{D.COMPANY['mobile_disp']}</a></li>
          <li><b>邮箱</b><a href="mailto:{T.enc_mail(D.COMPANY['email'])}">{T.enc_mail(D.COMPANY['email'])}</a></li>
          <li><b>地址</b>{D.COMPANY['addr']}</li>'''
        form = inquiry_form(False, site)
        c_title = '联系我们'
        c_sub = '发点位表或系统图，工程师 1 个工作日内回复选型配置与报价。'
    contact_sec = f'''
<section class="sct-contact" id="contact">
  <div class="container sct-contact-inner">
    <div class="sct-contact-copy">
      <div class="sct-contact-en">CONTACT US</div>
      <h2>{c_title}</h2>
      <p>{c_sub}</p>
      <ul class="sct-contact-rows">{contact_rows}</ul>
      <div class="sct-contact-qr"><img src="{{{{assets/img/wechat-qr.jpg}}}}" alt="{'WeChat QR code' if en else '能华机电客服微信二维码'}" width="120" height="124" loading="lazy"><span>{'Scan WeChat · sizing engineer' if en else '微信扫码 · 选型工程师'}</span></div>
    </div>
    <div class="sct-contact-form"><h3>{'Send an inquiry' if en else '在线留言'}</h3>{form}</div>
  </div>
</section>'''

    if en:
        org_extra = {
            "@context": "https://schema.org", "@type": "WebPage", "name": common._fit_en_title(site["home_en_title"]), "url": site["base_url"] + "/en/",
            "isPartOf": {"@id": site["base_url"] + "/#website"}, "about": {"@id": site["base_url"] + "/#organization"},
            "description": common._fit_en_desc(site["home_en_desc"]), "inLanguage": "en",
        }
    else:
        org_extra = {
            "@context": "https://schema.org", "@type": "WebPage", "name": zh["title"], "url": site["base_url"] + "/",
            "isPartOf": {"@id": site["base_url"] + "/#website"}, "about": {"@id": site["base_url"] + "/#organization"},
            "description": zh["desc"], "inLanguage": "zh-CN",
        }
    return make_page(site, zh, lang, title=common._fit_en_title(site["home_en_title"]) if en else None, desc=common._fit_en_desc(site["home_en_desc"]) if en else None,
                     keywords=("DC remote power, remote power supply, " + site["short_en"].lower() + ", NH POWER, Jinan Nenghua") if en else None,
                     content=hero + products_sec + about_sec + scenes_sec + news_sec + contact_sec, banner=None,
                     schema=[org_extra], priority="1.0", changefreq="daily", og_image="assets/img/og-cover.jpg")


def news_card(p, lang="zh"):
    md, y = p["date"][5:], p["date"][:4]
    cat = p.get("cat_zh", p.get("cat", ""))
    more = "查看详情" if lang == "zh" else "Read more"
    return (f'<article class="news-card" data-cat="{p.get("cat","")}">'
            f'<div class="nc-date"><b>{md}</b><span>{y}</span><span class="nc-cat">{esc(cat if lang == "zh" else p.get("cat","technical"))}</span></div>'
            f'<h3 class="nc-title"><a href="{{{{{p["rel"]}}}}}">{esc(p["title"])}</a></h3>'
            f'<a class="nc-cover" href="{{{{{p["rel"]}}}}}" aria-label="{esc(p["title"])}"><img src="{{{{{p["cover"]}}}}}" alt="{esc(p["title"])}" loading="lazy"></a>'
            f'<p class="nc-excerpt">{esc(p["excerpt"])}</p>'
            f'<div class="nc-foot"><a class="news-more" href="{{{{{p["rel"]}}}}}">{more} {icon("arrow", "ico ico-xs")}</a></div></article>')


# ---------------------------------------------------------------------------
# 产品中心
# ---------------------------------------------------------------------------
def products_overview(site, zh, lang):
    en = lang == "en"
    prods = site["products"]
    cats = site["categories"]
    cat_cards = ""
    for c in cats:
        p0 = c["products"][0] if c["products"] else None
        if not p0:
            continue
        cat_cards += (f'<article class="cat-card"><a class="cat-img" href="{{{{{en_prefix(lang, c["rel"])}}}}}">'
                      f'<img src="{{{{{p0["img"]}}}}}" alt="{esc(c["name_en"] if en else c["name"])}" loading="lazy" width="360" height="300"></a>'
                      f'<div class="cat-body"><h3><a href="{{{{{en_prefix(lang, c["rel"])}}}}}">{esc(c["name_en"] if en else c["name"])}</a></h3>'
                      f'<p>{esc(c["desc_en"] if en else c["desc"])}</p><span class="cat-count">{len(c["products"])} {"models" if en else "款产品"}</span></div></article>')
    flow_parts = ([("Head-end", "Mains → DC 400–1500 V"), ("DC feeder", "3–20 km protected route"), ("Isolation", "1:1 or section step-down"), ("Terminal", "DC 48 V / AC 220 V"), ("Load", "Cameras, RAN, RSU, sensors")] if en else
                  [("局端发生", "市电升为 DC 400–1500 V"), ("直流母线", "3–20 km 受保护线路"), ("隔离/分段", "1:1 隔离或分段降压"), ("末端转换", "DC 48 V / AC 220 V"), ("现场负载", "摄像机、RAN、RSU、传感器")])
    lead = ("The product range follows the physical chain of a remote power system. Choose the head-end by total load and headroom, the cable and isolation by distance and voltage drop, and the terminal or outdoor cabinet by load voltage and environment." if en else
            f"{site['short']}设备不是简单罗列，而是按系统链路组织：局端负责集中升压，线路负责远距离输送与隔离，末端负责把直流母线转换成设备可用的 48 V / 220 V，户外柜与模块负责恶劣环境下的防护与配电。")
    content = (
        T.section("", T.lead(lead) + T.flow(flow_parts, lang), kicker="SYSTEM ARCHITECTURE") +
        T.section("Product categories" if en else "四大产品分类", T.cards_grid([cat_cards.split("</article>")[i] + "</article>" for i in range(len(cats)) if "</article>" in cat_cards and i < len(cat_cards.split("</article>")) - 1], 4, "cat-grid"),
                  sub="Each category page explains where the equipment sits in the system, which models fit which load and environment, and how to size it." if en else "每个分类页说明设备在系统中的位置、型号与负载/环境的对应关系，以及容量和防护等级怎么选。", kicker="PRODUCT CATEGORIES", alt=True) +
        T.section("All products" if en else "全系产品与型号", T.cards_grid([T.product_card(p, en_prefix(lang, p["route"]), lang) for p in prods], 4, "product-grid"),
                  sub="Click any product for the full specification table, model matrix, protection, FAQ and related solutions." if en else "点击任意产品查看完整技术参数表、型号选型表、保护配置、常见问题与关联方案。", kicker="PRODUCT RANGE") +
        T.section("Not sure where to start?" if en else "不知道从哪款开始？", T.cards_grid([
            T.icon_card("ruler", "By distance & load" if en else "按距离与负载", "Check the farthest point and total load first, then pick the head-end and terminal." if en else "先算最远点距离与总负载，再确定局端容量、送出电压与末端设备。", en_prefix(lang, site["selection"]["guide"]["rel"]), "Read the sizing guide" if en else "查看选型指南", lang),
            T.icon_card("calc", "Calculate voltage drop" if en else "先算压降", "Model current, voltage drop, end voltage and line loss before fixing the cable size." if en else "在定电缆截面之前，先算电流、压降、末端电压与线损。", en_prefix(lang, site["selection"]["calc"]["rel"]), "Open calculator" if en else "打开计算器", lang, accent=True),
            T.icon_card("headset", "Send the point list" if en else "发点位表拿配置", "Send the site list and our engineer will return a configuration proposal in one business day." if en else "发来点位表、距离与负载，工程师 1 个工作日内回复配置清单与报价。", en_prefix(lang, "support/inquiry-checklist.html"), "Request a quote" if en else "提交询价", lang),
        ], 3), kicker="HOW TO CHOOSE") +
        T.cta("Need a full bill of materials?" if en else "需要一份完整的设备配置清单？",
              "Tell us the point list, distances, loads and installation environment. We will size the head-end, cable, terminal and enclosures together." if en else "把点位表、距离、负载与安装环境发给我们，局端、线缆、末端与户外柜一次配齐并给出分项报价。",
              [("Request a quote", "en/support/inquiry-checklist.html", "primary"), ("Call 0531-68684888", "tel:0531-68684888", "ghost-light")] if en else
              [("在线询价", "support/inquiry-checklist.html", "primary"), ("拨打 0531-68684888", "tel:0531-68684888", "ghost-light")], lang)
    )
    itemlist = {
        "@context": "https://schema.org", "@type": "ItemList", "name": site["name_en"] if en else site["brand_zh"] + "产品中心",
        "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": p["name_en"] if en else p["name"], "url": T.url_for(site["base_url"], en_prefix(lang, p["route"]))} for i, p in enumerate(prods)],
    }
    banner = bn("Product Center" if en else "产品中心", "Head-end generators, isolation converters, remote terminals, outdoor cabinets and IP-rated modules for 3–20 km DC remote power." if en else "局端电源发生器、模块化机架、隔离转换器、远端机与户外电源柜，覆盖 3–20 km 直流远供全链路。",
                [D.CUT["co-generator"], D.CUT["remote-terminal"]], "PRODUCTS", img_alt="NH POWER remote power equipment")
    crumbs = [("Products" if en else "产品中心", None)]
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=crumbs, schema=[itemlist], priority="0.95", changefreq="weekly")


def category_page(site, zh, cat, lang):
    en = lang == "en"
    prods = cat["products"]
    p0 = prods[0]
    intro = (f"{cat['name_en']} sits in the {site['short_en'].lower()} chain and covers {len(prods)} model family(ies) in this range. "
             f"{cat['desc_en']} Select by system voltage, power rating and installation environment; all models can be integrated into a complete bill of materials." if en else
             f"{cat['name']}位于{site['short']}链路的关键位置，本页覆盖 {len(prods)} 款产品。{cat['desc']}")
    q_specs = prods[0]["specs_en"] if en else prods[0]["specs"]
    kpis = [q_specs[2][1] if len(q_specs) > 2 else "", q_specs[3][1] if len(q_specs) > 3 else "", q_specs[6][1] if len(q_specs) > 6 else "", q_specs[5][1] if len(q_specs) > 5 else ""]
    kpi_html = "".join(f'<div class="quick-spec"><b>{esc(k)}</b><span>{"Typical spec" if en else "典型规格"}</span></div>' for k in kpis if k)
    four_q = [
        ("容量怎么定？" if not en else "Power rating", "按最高负载与同时率计算，预留 20%–30% 余量，并兼顾后期扩容。" if not en else "Size from peak coincident load, keep 20%–30% headroom and leave room for expansion."),
        ("距离与压降？" if not en else "Distance & drop", "先核算最远点压降，再确定送出电压、线径与是否分段。" if not en else "Calculate farthest-point drop before fixing bus voltage, cable size and segmentation."),
        ("装在哪里？" if not en else "Installation", "机房内、户外落地、壁挂或抱杆，对应不同的防护等级与散热方式。" if not en else "Indoor room, outdoor floor, wall or pole determines IP rating and cooling."),
        ("怎么监控？" if not en else "Monitoring", "优先选择带 RS485/Modbus、干接点与远程告警的型号，减少现场巡检。" if not en else "Prefer RS485/Modbus, dry contacts and remote alarms to reduce site visits."),
    ]
    faqs = [
        (f"{cat['name']}怎么选型？" if not en else f"How do I select {cat['name_en'].lower()}?", f"先确认系统电压与负载类型，再按容量、距离和安装环境选择具体型号；不确定时可把点位表发给能华工程师复核。" if not en else "Confirm system voltage and load type first, then choose the model by capacity, distance and environment. Send the point list for a second check."),
        ("可以按项目非标定制吗？" if not en else "Can you customize for a project?", "可以。输出电压、容量、柜体尺寸、IP 等级、通讯接口与旁路等都可按技术协议调整。" if not en else "Yes. Output voltage, capacity, enclosure size, IP rating, communication and bypass can be customised by technical agreement."),
        ("交货周期一般多久？" if not en else "What is the typical lead time?", "标准配置通常 2–4 周，非标与成套柜按技术协议确认；具体以合同与排产为准。" if not en else "Standard configurations typically take 2–4 weeks; custom and integrated cabinets are confirmed by technical agreement."),
    ]
    content = (
        T.section("", T.lead(intro) + f'<div class="quick-specs">{kpi_html}</div>', kicker="CATEGORY OVERVIEW") +
        T.section("Models in this category" if en else "本分类产品", T.cards_grid([T.product_card(p, en_prefix(lang, p["route"]), lang) for p in prods], 4 if len(prods) > 3 else 3, "product-grid"),
                  kicker="PRODUCTS", alt=False) +
        T.section("Four selection questions" if en else "选型先问四件事", T.cards_grid([T.icon_card(i, t, d, None, lang=lang) for i, (t, d) in zip(["bolt", "ruler", "pin", "chip"], four_q)], 4),
                  kicker="SELECTION NOTES", alt=True) +
        T.section("FAQ" if en else "常见问题", T.faq_list(faqs, lang, True), kicker="FAQ") +
        T.cta("Need help choosing a model?" if en else "需要工程师帮你选型号？",
              "Send the load, distance and installation environment; we will recommend a model and quantity." if en else "把负载、距离与安装环境发给我们，工程师会给出型号、数量与配套建议。",
              [("Request a quote", "en/support/inquiry-checklist.html", "primary"), ("Call 0531-68684888", "tel:0531-68684888", "ghost-light")] if en else
              [("在线询价", "support/inquiry-checklist.html", "primary"), ("拨打 0531-68684888", "tel:0531-68684888", "ghost-light")], lang) +
        T.section("Related pages" if en else "相关页面", f'<div class="link-chips"><a href="{{{{{en_prefix(lang, "products/")}}}}}">{"All products" if en else "产品总览"}</a><a href="{{{{{en_prefix(lang, site["selection"]["guide"]["rel"])}}}}}">{"Sizing guide" if en else "选型指南"}</a><a href="{{{{{en_prefix(lang, site["selection"]["calc"]["rel"])}}}}}">{"Voltage-drop calculator" if en else "压降计算器"}</a><a href="{{{{{en_prefix(lang, "solutions/")}}}}}">{"Solutions" if en else "解决方案"}</a></div>', alt=True)
    )
    banners = {
        "headend": [D.CUT["co-generator"], D.CUT["rack-4u"]],
        "transmission": [D.CUT["isolate-cabinet"], D.CUT["isolate-pair"]],
        "terminal": [D.CUT["stainless-cabinet"], D.CUT["remote-terminal"]],
        "outdoor": [D.CUT["outdoor-pair"], D.CUT["distribution-open"]],
    }
    banner = bn(cat["name_en"] if en else cat["name"],
                (cat["desc_en"] if en else cat["desc"]),
                banners.get(cat["slug"], [p0["img"]]), "PRODUCT CATEGORY", img_alt=cat["name_en"] if en else cat["name"])
    crumbs = [("Products" if en else "产品中心", "products/"), (cat["name_en"] if en else cat["name"], None)]
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=crumbs, priority="0.85", changefreq="weekly")


# ---------------------------------------------------------------------------
# 产品详情
# ---------------------------------------------------------------------------
SERIES_ICON = {"p04": "bolt", "p08": "layers", "p05": "shield", "p06": "shield", "p01": "gear", "p07": "target",
               "p02": "drop", "p03": "drop", "p09": "chart", "p10": "shield", "p11": "layers"}


def product_page(site, zh, prod, lang):
    en = lang == "en"
    name = prod["name_en"] if en else prod["name"]
    tagline = prod["tagline_en"] if en else prod["tagline"]
    specs = prod["specs_en"] if en else prod["specs"]
    models = prod["models_en"] if en else prod["models"]
    features = prod["features"] if not en else [
        (specs[i][0], specs[i][1]) for i in [3, 2, 6, 9, 7, 4] if i < len(specs)
    ]
    intros = ([f"<p>{tagline}</p>", f"<p>The {prod['series']} is part of NH POWER's {site['short_en'].lower()} range. It is selected together with the head-end, cable and terminal equipment so that the farthest load remains inside its input window at minimum mains voltage.</p>", "<p>All equipment is produced in our Jinan factory with routine insulation, load, protection and burn-in checks. Send the project point list for a model recommendation and formal datasheet.</p>"] if en else
              [f"<p>{x}</p>" for x in (prod.get("intro") or [tagline])])
    kpi_idx = [3, 2, 6, 5]
    kpis = [(specs[i][0], specs[i][1]) for i in kpi_idx if i < len(specs)]
    kpi_html = "".join(f'<div class="quick-spec"><b>{esc(v)}</b><span>{esc(k)}</span></div>' for k, v in kpis)

    # 系统位置
    sys_map = {
        "headend": ([("Head-end", "Mains → DC bus"), ("DC feeder", "3–20 km"), ("Terminal", "48 V / 220 V"), ("Load", "Site equipment")] if en else
                    [("局端发生", "市电升为 DC 母线"), ("远供线路", "3–20 km 输送"), ("末端转换", "48 V / 220 V"), ("现场负载", "前端设备")]),
        "transmission": ([("Head-end", "DC 400–1500 V"), ("Isolation", "1:1 separation"), ("DC feeder", "Protected route"), ("Terminal", "48 V / 220 V")] if en else
                         [("局端发生", "DC 400–1500 V"), ("隔离/转换", "1:1 电气隔离"), ("远供线路", "受保护敷设"), ("末端转换", "48 V / 220 V")]),
        "terminal": ([("Head-end", "DC bus"), ("DC feeder", "3–20 km"), ("Terminal", "48 V / 220 V"), ("Load", "Cameras / RSU / RAN")] if en else
                     [("局端发生", "直流母线"), ("远供线路", "3–20 km"), ("末端转换", "48 V / 220 V"), ("现场负载", "摄像机 / RSU / RAN")]),
        "outdoor": ([("Head-end", "DC bus"), ("DC feeder", "Protected route"), ("Outdoor cabinet", "Conversion + distribution"), ("Load", "Multi-point loads")] if en else
                    [("局端发生", "直流母线"), ("远供线路", "受保护敷设"), ("户外柜/模块", "转换 + 配电"), ("现场负载", "多路末端")]),
    }
    flow_parts = sys_map.get(prod["cat"], sys_map["terminal"])

    # 安装要点
    install = ([
        "Mount the enclosure on a flat, ventilated surface or pole; keep the front service clearance and respect the weight.",
        "Separate DC feeder and signal cables; terminate with the specified lugs and torque, and check polarity before energising.",
        "Connect protective earth and equipotential bonding first; fit the specified SPD and check its status indicator after installation.",
        "Set communication address and protection parameters, then record no-load voltage, load voltage, current and alarm tests at handover.",
    ] if en else [
        "柜体/模块应安装在平整、通风的墙面、地面或抱杆上，正面预留检修空间，禁止遮挡进出风口。",
        "直流母线正负极与信号线分槽敷设，按端子规格压接并核对极性；送电前先测绝缘。",
        "先做保护接地与等电位连接，按设计配置 SPD，安装后检查指示窗口并记录。",
        "设置通讯地址与保护定值，逐项记录空载电压、带载电压、电流与告警测试，作为交付资料。",
    ])
    faqs = prod["faqs"] if not en else [
        (f"What are the input and output of the {prod['series']}?", f"{specs[0][0]}: {specs[0][1]}; {specs[2][0]}: {specs[2][1]}; {specs[3][0]}: {specs[3][1]}."),
        ("What protection is included?", f"{specs[5][0]}: {specs[5][1]}; {specs[7][0]}: {specs[7][1]}."),
        ("Which model should I choose?", f"Start from the load and distance, then choose capacity from the model table ({models[0][0]} to {models[-1][0]}). We will confirm the final model from your point list."),
        ("Can it be customized for a project?", "Yes. Output voltage, capacity, enclosure, IP rating, communication and bypass options can be configured by technical agreement."),
    ]

    schema = [{
        "@context": "https://schema.org", "@type": "Product", "name": name, "mpn": prod["series"],
        "brand": {"@type": "Brand", "name": "NH POWER"}, "manufacturer": {"@id": site["base_url"] + "/#organization"},
        "description": tagline, "image": site["base_url"] + "/" + prod["img"],
        "category": prod["cat_en_name"],
        "additionalProperty": [{"@type": "PropertyValue", "name": k, "value": v} for k, v in specs[:8]],
    }]

    related = [x for x in site["products"] if x["cat"] == prod["cat"] and x["id"] != prod["id"]][:3]
    if len(related) < 3:
        related += [x for x in site["products"] if x["id"] != prod["id"] and x not in related][:3 - len(related)]
    rel_sols = site["solutions"][:3]
    rel_prod_html = "".join(T.product_card(p, en_prefix(lang, p["route"]), lang) for p in related)
    rel_sol_html = "".join(f'<li><a class="text-link" href="{{{{{en_prefix(lang, s["rel"])}}}}}">{esc(s["name_en"] if en else s["name"])} {icon("arrow", "ico ico-sm")}</a></li>' for s in rel_sols)

    content = (
        T.section("", T.lead(f"{tagline} " + ("The table below lists the standard configuration; confirm the final model against your point list, cable route and ambient conditions." if en else "以下为系列标准配置，具体型号需结合点位表、线路距离与环境条件确认。")) + f'<div class="quick-specs">{kpi_html}</div>', kicker=f"{prod['series']} · {prod['cat_en_name'] if en else prod['cat_zh']}") +
        T.section("Product introduction" if en else "产品简介", "".join(intros), kicker="OVERVIEW") +
        T.section("Key features" if en else "核心特点", T.cards_grid([T.icon_card(SERIES_ICON.get(prod["id"], "bolt") if i == 0 else ["bolt", "shield", "gear", "chart", "drop", "refresh"][i % 6], f[0], f[1], None, lang=lang) for i, f in enumerate(features[:6])], 3),
                  kicker="FEATURES", alt=True) +
        T.section("Where it sits in the system" if en else "在系统链路中的位置", T.flow(flow_parts, lang),
                  sub="Remote power is a chain: the weakest voltage or protection point determines the whole system. Size adjacent equipment together." if en else "远供是完整链路：最远点电压与最薄弱保护点决定系统上限，相邻设备应一起核算。", kicker="SYSTEM POSITION") +
        T.section("Technical specifications" if en else "技术参数", T.spec_table(specs, lang), kicker="SPECIFICATIONS", alt=True) +
        T.section("Model selection" if en else "型号选型表",
                  T.data_table(["Model", "Power / capacity", "Input", "Output", "Distance", "Protection", "Typical use"] if en else ["型号", "功率/容量", "输入", "输出", "距离", "防护", "典型场景"], models),
                  sub="Models shown are standard combinations; parallel, bypass, custom voltage and enclosure options are available by technical agreement." if en else "表内为标准组合，可扩展并机、旁路、定制电压与柜体，具体以技术协议为准。", kicker="MODEL MATRIX") +
        T.section("Applications" if en else "适用场景",
                  '<div class="link-chips">' + "".join(f"<span>{esc(a)}</span>" for a in (["Highway ETC gantry", "Tunnel & portal", "CCTV poles", "Telecom sites", "Ports & yards", "Industrial campus"] if en else (prod.get("apps") or []))) + "</div>" +
                  f'<div class="related-links" style="margin-top:22px"><h3 style="margin-bottom:10px">{"Recommended solutions" if en else "推荐解决方案"}</h3><ul class="aside-links">{rel_sol_html}</ul></div>',
                  kicker="APPLICATIONS", alt=True) +
        T.section("Installation & commissioning" if en else "安装与接线要点", '<ul class="check-list">' + "".join(f"<li>{icon('check-simple', 'ico ico-sm')}<span>{x}</span></li>" for x in install) + "</ul>", kicker="INSTALLATION") +
        T.section("FAQ" if en else "常见问题", T.faq_list(faqs, lang, True), kicker="FAQ", alt=True) +
        T.section("Related products" if en else "相关产品", T.cards_grid([rel_prod_html.split("</article>")[i] + "</article>" for i in range(len(related))], 3, "product-grid"), kicker="RELATED PRODUCTS") +
        T.cta(f"Get a model recommendation for the {prod['series']}" if en else f"让工程师帮你确认 {prod['series']} 型号",
              "Send the farthest distance, total load and installation environment; we will reply with a model, quantity and quotation within one business day." if en else "把最远距离、总负载与安装环境发给我们，1 个工作日内回复型号、数量与报价。",
              [("Request a quote", "en/support/inquiry-checklist.html", "primary"), ("Call 0531-68684888", "tel:0531-68684888", "ghost-light")] if en else
              [("获取报价", "support/inquiry-checklist.html", "primary"), ("拨打 0531-68684888", "tel:0531-68684888", "ghost-light")], lang)
    )
    banner = bn(name, tagline, [prod["img"]], f"{prod['series']} · {prod['cat_en_name'] if en else prod['cat_zh']}", cls="compact product-banner", img_alt=name)
    crumbs = [("Products" if en else "产品中心", "products/"), (prod["cat_en_name"] if en else prod["cat_zh"], "products/" + prod["cat"] + "/"), (name, None)]
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=crumbs, schema=schema, priority="0.9", changefreq="monthly", og_image=prod["img"])


# ---------------------------------------------------------------------------
# 解决方案
# ---------------------------------------------------------------------------
def solutions_overview(site, zh, lang):
    en = lang == "en"
    cards = ""
    for i, s in enumerate(site["solutions"]):
        b = s["base"]
        cards += (f'<article class="solution-card"><a class="sol-img" href="{{{{{en_prefix(lang, s["rel"])}}}}}">'
                  f'<img src="{{{{{D.SCENE["row"] if i % 3 == 0 else D.SCENE["cabinet"] if i % 3 == 1 else D.SCENE["montage"]}}}}}" alt="{esc(s["name_en"] if en else s["name"])}" loading="lazy" width="480" height="300"></a>'
                  f'<div class="sol-body"><div class="sol-kicker">{"SOLUTION" if en else "应用方案"} · {s["slug"].upper().replace("-", " ")}</div>'
                  f'<h3><a href="{T.tpl(en_prefix(lang, s["rel"]))}">{esc(s["name_en"] if en else s["name"])}</a></h3>'
                  f'<p>{esc(b["short"] if not en else common.sol_short_en(s))}</p>'
                  f'<a class="text-link" href="{{{{{en_prefix(lang, s["rel"])}}}}}">{"View solution" if en else "查看方案"} {icon("arrow", "ico ico-sm")}</a></div></article>')
    content = (
        T.section("", T.lead("Solutions are organised by the site you are building, not by product. Each page starts with the site challenge, then gives the system architecture, equipment configuration table, design points and FAQs." if en else "方案按您要建设的现场组织，而不是按产品罗列。每页先讲清场景挑战，再给出系统架构、设备配置表、设计要点与常见问题。"), kicker="SOLUTIONS BY APPLICATION") +
        T.section("Solutions" if en else "行业场景方案", f'<div class="solution-grid">{cards}</div>', kicker="APPLICATIONS") +
        T.section("How to use a solution page" if en else "如何用方案页做选型", T.steps([
            ("Check the site fit" if en else "先看场景是否匹配", "Compare point count, distance, load type and existing supply with your project." if en else "对照点位数量、最远距离、负载类型与现有取电条件，判断是否属于同类现场。"),
            ("Review the architecture" if en else "再看系统架构", "Confirm where the head-end sits, how the feeder is routed and where step-down happens." if en else "确认局端放在哪里、母线如何敷设、在哪些位置降压或配电。"),
            ("Adjust the equipment" if en else "调整设备配置", "Use the configuration table as a starting point and replace values with your point list." if en else "以配置表为起点，用实际点位表替换容量、数量与线缆规格。"),
            ("Get a check" if en else "发给工程师复核", "Send the point list and single-line diagram; we return a checked configuration and quote." if en else "发点位表与系统图，工程师复核压降、保护与扩容后给出配置与报价。"),
        ], lang), kicker="HOW TO USE", alt=True) +
        T.cta("Tell us about your site" if en else "说说你的现场，我们给配置清单",
              "Point list, distances, load power and environment are enough to start." if en else "有点位表、距离、负载功率与安装环境，就可以开始做配置。",
              [("Request a quote", "en/support/inquiry-checklist.html", "primary"), ("Sizing guide", "en/" + site["selection"]["guide"]["rel"], "ghost-light")] if en else
              [("提交选型需求", "support/inquiry-checklist.html", "primary"), ("查看选型指南", site["selection"]["guide"]["rel"], "ghost-light")], lang)
    )
    banner = bn("Solutions" if en else "解决方案", "Remote power configurations for highways, tunnels, CCTV, telecom sites and other scattered loads." if en else "面向高速公路、隧道、视频监控、通信基站等分散负载的远供配置，按现场距离与负载成套选型。",
                [D.CUT["co-generator"], D.CUT["outdoor-pair"]], "SOLUTIONS")
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=[("Solutions" if en else "解决方案", None)], priority="0.9", changefreq="weekly")


def _solution_products(site, base):
    txt = " ".join([" ".join(x) if isinstance(x, list) else str(x) for x in (base.get("configs", []) + base.get("scheme", []))])
    series_found = re.findall(r"ZGY-[A-Z]+", txt)
    out = []
    for ser in series_found:
        for p in site["products"]:
            if p["series"] == ser and p not in out:
                out.append(p)
    for p in site["products"]:
        if len(out) >= 4:
            break
        if p not in out:
            out.append(p)
    return out[:4]


def solution_page(site, zh, sol, lang):
    en = lang == "en"
    base = sol["base"]
    name = sol["name_en"] if en else sol["name"]
    ex = site["example"]
    challenges = base["challenges"]
    scheme = base["scheme"]
    configs = base["configs"]
    points = base["points"]
    faqs = base["faqs"]
    if en:
        challenges_en = [
            "Loads are scattered and a separate mains connection at every point is slow or costly.",
            "Long cable runs cause voltage drop and line loss; the farthest point sets the design limit.",
            "Outdoor cabinets face heat, humidity, lightning surges and dust; protection must match the site.",
            "A power fault can interrupt service; remote alarms and clear isolation reduce downtime.",
        ]
        challenges = challenges_en
        # 英文方案正文使用通用英文而不是中文
        scheme = [f"Head-end: ZGY-SG or ZGY-RM generator/rack, sized from total load with 20%–30% headroom.",
                  f"Feeder: DC 400–1500 V bus over the real cable route, split into circuits by section; check farthest-point voltage drop.",
                  f"Line conditioning: ZGY-IT/ZGY-ITB isolation or section step-down where earth potential difference or long runs require it.",
                  f"Terminal: ZGY-RT remote terminal or ZGY-ATS terminal cabinet to deliver DC 48 V / AC 220 V at the load."]
        configs = [
            ["Head-end room", "ZGY-SG / ZGY-RM", f"{ex['load']}–{ex['load']+10} kW", "DC 400–1500 V", "By circuit count and headroom"],
            ["Feeder route", "DC cable + SPD", "—", "DC 400–1500 V", f"Farthest point about {ex['dist']} km"],
            ["Site / pole", "ZGY-RT / ZGY-OTS", "5–10 kW", "DC 48 V / AC 220 V", "One unit per point or group"],
            ["Terminal distribution", "ZGY-ATS", "10–15 kVA", "AC 220 V / DC 48 V", "Breakers, metering and surge protection"],
            ["Monitoring", "RS485 / optional 4G", "—", "—", "Voltage, current, insulation and door alarms"],
        ]
        points = [
            "Calculate voltage drop at the farthest point; keep end voltage above terminal minimum input.",
            "Use 20%–30% power headroom and split circuits by route section or fire zone.",
            "Provide class-1 SPD at the head-end, class-2 at site cabinets and equipotential earthing.",
            "Use RS485/Modbus and dry-contact alarms; record commissioning values for handover.",
            "Leave spare circuits and cable capacity for later expansion without replacing the main feeder.",
        ]
        faqs = [
            ("What is the practical reach of this solution?", f"A 400–1500 V DC feeder commonly covers 3–20 km depending on cable size and load. This configuration example uses {ex['dist']} km and {ex['load']} kW as a starting point."),
            ("Can existing cables be reused?", "Yes, subject to insulation condition, cable size and voltage-drop verification; we will check the measured route and existing cable data."),
            ("Which equipment is recommended?", "A head-end generator or modular rack, isolation converter where needed, remote terminals at the load and outdoor cabinets for harsh sites. Final models follow the point list."),
            ("What do you need for a quotation?", "Farthest distance, total load, load voltage, number of points, installation environment and existing supply conditions."),
        ]
        lead = (f"{name} is configured around a {ex['volt']} V DC feeder: central step-up at the head-end, a protected route and local step-down at the load. "
                f"The reference layout below uses {ex['dist']} km and {ex['load']} kW so you can replace each parameter with your own point list.")
        intro_html = f"<p>{lead}</p><p>{base['fit'][:120] if not re.search(r'[\u4e00-\u9fff]', base['fit'][:40]) else 'Each site has its own distance, load profile and environment; use this page as a checklist for the site survey and final proposal.'}</p>"
    else:
        intro_html = "".join(f"<p>{x}</p>" for x in base["intro"][:2])
        lead = f"本方案面向{sol['name']}：以 {ex['volt']} V 直流母线为主线，按最远点距离 {ex['dist']} km、负载 {ex['load']} kW 做示例核算，您可替换为实际点位表参数。"
    kpis = [("3–20 km", "参考距离" if not en else "Reference span"), (f"{ex['volt']} V", "DC 母线" if not en else "DC bus"),
            ("IP65 / IP67", "户外与模块防护" if not en else "Outdoor & module IP"), ("≤1 day" if en else "≤1 天", "Proposal reply" if en else "配置回复")]
    kpi_html = "".join(f'<div class="quick-spec"><b>{b}</b><span>{l}</span></div>' for b, l in kpis)
    flow_parts = ([("Head-end", "Central step-up"), ("DC feeder", "Protected route"), ("Isolation / section", "Step-down & isolation"), ("Terminal", "48 V / 220 V"), ("Load", "Site equipment")] if en else
                  [("集中电源点", "局端升压"), ("直流母线", "受保护线路"), ("隔离/分段", "降压与隔离"), ("末端转换", "48 V / 220 V"), ("现场负载", "站点设备")])
    ch_cards = "".join(T.icon_card(ico, f"{i+1:02d}", c, None, lang=lang) for i, (ico, c) in enumerate(zip(["target", "ruler", "drop", "shield"], challenges)))
    scheme_html = T.steps([(f"{i+1:02d}", s) for i, s in enumerate(scheme)], lang)
    config_headers = ["Location", "Equipment / model", "Capacity", "Output", "Notes"] if en else ["位置", "设备/型号", "容量", "输出", "配置说明"]
    config_html = T.data_table(config_headers, configs)
    points_html = '<ul class="check-list">' + "".join(f"<li>{icon('check-simple', 'ico ico-sm')}<span>{x}</span></li>" for x in points) + "</ul>"
    prods = _solution_products(site, base)
    prods_html = "".join(T.product_card(p, en_prefix(lang, p["route"]), lang) for p in prods)
    rel_case = site["cases"][0] if site["cases"] else None
    case_link = ""
    if rel_case:
        case_link = (f'<p style="margin-top:18px"><a class="text-link" href="{{{{{en_prefix(lang, rel_case["rel"])}}}}}">{"View a reference case template" if en else "查看同类案例模板"} {icon("arrow", "ico ico-sm")}</a></p>')
    content = (
        T.section("", T.lead(lead) + intro_html + f'<div class="quick-specs">{kpi_html}</div>', kicker="SOLUTION OVERVIEW") +
        T.section("Site challenges" if en else "场景挑战", T.cards_grid([ch_cards.split("</article>")[i] + "</article>" for i in range(len(challenges[:4]))], 4), kicker="CHALLENGES", alt=True) +
        T.section("System architecture" if en else "系统架构与配置思路", T.flow(flow_parts, lang) + '<div style="margin-top:26px">' + scheme_html + "</div>", kicker="ARCHITECTURE") +
        T.section("Equipment configuration" if en else "设备配置表", config_html, sub="Example configuration for a typical site; replace with your point list and cable route before ordering." if en else "以下是典型点位配置示例，下单前请用实际点位表、线路长度与负载替换核算。", kicker="CONFIGURATION", alt=True) +
        T.section("Design points" if en else "设计要点", points_html, kicker="DESIGN NOTES") +
        T.section("Recommended products" if en else "推荐产品", T.cards_grid([prods_html.split("</article>")[i] + "</article>" for i in range(len(prods))], 4, "product-grid"), kicker="RECOMMENDED PRODUCTS", alt=True) +
        T.section("FAQ" if en else "常见问题", T.faq_list(faqs, lang, True) + case_link, kicker="FAQ") +
        T.cta("Send the point list for a configuration proposal" if en else "发点位表，拿配置清单",
              "We will check voltage drop, circuit split, protection and expansion, then return a bill of materials and quotation." if en else "工程师会复核最远点压降、回路划分、保护配置与扩容余量，并给出设备清单与报价。",
              [("Request a quote", "en/support/inquiry-checklist.html", "primary"), ("Call 0531-68684888", "tel:0531-68684888", "ghost-light")] if en else
              [("获取配置清单", "support/inquiry-checklist.html", "primary"), ("拨打 0531-68684888", "tel:0531-68684888", "ghost-light")], lang)
    )
    banner = bn(name, (f"{ex['dist']} km reference span · {ex['load']} kW example load · DC {ex['volt']} V bus" if en else f"示例工况：{ex['dist']} km · {ex['load']} kW · DC {ex['volt']} V 母线；按现场点位表可替换核算。"),
                [D.CUT["co-generator"], D.CUT["remote-terminal"]], "APPLICATION SOLUTION", img_alt=name)
    crumbs = [("Solutions" if en else "解决方案", "solutions/"), (name, None)]
    schema = [{"@context": "https://schema.org", "@type": "Service", "name": name,
               "serviceType": site["short_en"] if en else site["short"], "provider": {"@id": site["base_url"] + "/#organization"},
               "areaServed": "Worldwide" if en else "全国", "description": lead}]
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=crumbs, schema=schema, priority="0.88", changefreq="monthly")


# ---------------------------------------------------------------------------
# 案例中心
# ---------------------------------------------------------------------------
def _case_info(site, case, en=False):
    ex = site["example"]
    slug = case["rel"].split("/")[-1].replace(".html", "")
    name = case["name"].replace("案例：", "").replace("案例", "").strip("： ") or case["name"]
    if en:
        name = common.case_name_en(slug)
    return {"slug": slug, "name": name, "dist": ex["dist"], "load": ex["load"], "volt": ex["volt"],
            "points": {"zhiliu": 24, "suidao": 18, "gaosu": 14, "cctv": 36, "tongxin": 10}.get(site["key"], 20),
            "save": {"zhiliu": 32, "suidao": 28, "gaosu": 35, "cctv": 40, "tongxin": 30}.get(site["key"], 30)}


def case_overview(site, zh, lang):
    en = lang == "en"
    cards = ""
    for i, c in enumerate(site["cases"]):
        info = _case_info(site, c, en)
        cards += (f'<article class="solution-card"><a class="sol-img" href="{{{{{en_prefix(lang, c["rel"])}}}}}">'
                  f'<img src="{{{{{D.SCENE["row"] if i % 2 == 0 else D.SCENE["cabinet"]}}}}}" alt="{esc(info["name"])}" loading="lazy" width="480" height="300"></a>'
                  f'<div class="sol-body"><div class="sol-kicker">CASE TEMPLATE · {info["slug"].upper().replace("-", " ")}</div>'
                  f'<h3><a href="{{{{{en_prefix(lang, c["rel"])}}}}}">{esc(info["name"])}</a></h3>'
                  f'<p>{"Reference case layout to be replaced with verified project data before publication." if en else "案例模板：展示项目背景、负载清单、配置表、实施要点与验收指标的写法，正式上线前用真实项目资料替换。"}</p>'
                  f'<a class="text-link" href="{{{{{en_prefix(lang, c["rel"])}}}}}">{"View template" if en else "查看案例模板"} {icon("arrow", "ico ico-sm")}</a></div></article>')
    content = (
        T.section("", T.lead("The case pages below are structured reference templates. Every figure is marked as an example; before launch or customer publication, replace them with verified project records authorised by the customer." if en else "下面案例页为结构化模板，所有数据均标注为示例；正式上线或对外发布前，请替换为经客户确认的真实项目资料与现场照片。") +
                  T.notice("Example / template content only — not a verified customer case." if en else "当前内容为案例模板示例，不代表已完工的真实项目；正式上线前须替换为经客户确认的项目数据。", "info"), kicker="CASE STUDIES") +
        T.section("Reference case templates" if en else "案例模板", f'<div class="solution-grid">{cards}</div>', kicker="CASE TEMPLATES", alt=True) +
        T.cta("Have a similar project?" if en else "我的项目类似，怎么配置？",
              "Send the site conditions and we will propose a configuration that you can check against these templates." if en else "把现场条件发给我们，工程师按同类项目思路给出配置清单，供您与模板逐项对照。",
              [("Request a quote", "en/support/inquiry-checklist.html", "primary"), ("Contact us", "en/contact/", "ghost-light")] if en else
              [("获取配置", "support/inquiry-checklist.html", "primary"), ("联系我们", "contact/", "ghost-light")], lang)
    )
    banner = bn("Case Studies" if en else "案例中心", "Reference project layouts for remote power systems; example data is marked and must be replaced with verified records." if en else "按「背景—负载—架构—配置—实施—结果」整理的远供项目模板，当前为示例数据，正式上线前替换为真实案例。",
                [D.CUT["co-generator"], D.CUT["outdoor-pair"]], "CASE STUDIES")
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=[("Cases" if en else "案例中心", None)], priority="0.75", changefreq="monthly")


def case_page(site, zh, case, lang):
    en = lang == "en"
    info = _case_info(site, case, en)
    name = info["name"]
    base = site["solutions"][0]["base"] if site["solutions"] else None
    ex = site["example"]
    pts = info["points"]
    load_list = [["01", "ETC gantry / roadside point" if en else "门架 / 路侧点位", f"{pts} groups" if en else f"{pts} 组", f"{ex['load']} kW", "DC 48 V / AC 220 V", "IP65 cabinet"],
                 ["02", "CCTV pole" if en else "监控立杆", f"{pts*2} poles" if en else f"{pts*2} 根", f"{ex['load']*0.6:.1f} kW", "DC 48 V", "IP67 module"],
                 ["03", "Sensor / RSU" if en else "传感 / 通信设备", f"{pts} points" if en else f"{pts} 点", f"{ex['load']*0.3:.1f} kW", "DC 48 V", "IP65 box"],
                 ["04", "Control room" if en else "控制室 / 机房", "1 room" if en else "1 处", "10 kW", "AC 220 V", "ZGY-ATS"]]
    config_rows = [
        ["Head-end" if en else "局端", "ZGY-SG-40" if info["load"] >= 30 else "ZGY-SG-30", f"{info['load']} kW", f"DC {ex['volt']} V", f"{max(2, pts//8)} circuits" if en else f"{max(2, pts//8)} 个回路"],
        ["Feeder" if en else "主干线缆", f"Cu {ex['section']} mm²", "—", f"DC {ex['volt']} V", f"≈{info['dist']} km" if en else f"约 {info['dist']} km"],
        ["Site terminal" if en else "点位末端", "ZGY-RT-5 / ZGY-M-10", "5–10 kW", "DC 48 V", "IP65/IP67"],
        ["Distribution" if en else "末端配电", "ZGY-ATS-15", "15 kVA", "AC 220 V / DC 48 V", "Breakers + SPD" if en else "断路器 + SPD"],
        ["Monitoring" if en else "监控", "RS485 / optional 4G", "—", "—", "Voltage, current, door, SPD" if en else "电压、电流、门开、SPD"],
    ]
    results = [
        ("≤10%" if en else "≤10%", "Farthest-point voltage drop" if en else "最远点压降"),
        (f"{info['save']}%" if en else f"{info['save']}%", "Fewer local mains connections" if en else "减少单独市电报装点"),
        ("< 1 s" if en else "< 1 s", "Remote alarm response" if en else "远程告警响应"),
        ("≥98%" if en else "≥98%", "Recorded online availability" if en else "记录期内在线率"),
    ]
    result_html = "".join(f'<div class="about-stat"><b>{b}</b><span>{l}</span></div>' for b, l in results)
    content = (
        T.section("", T.notice("This is a reference case template using example data, not a verified customer project. Replace every figure and photo with authorised project records before publishing." if en else "本页为案例模板示例，以下距离、负载、数量与效果数据均为演示用示例，不代表已完工的真实项目；正式上线前须替换为经客户确认的项目资料。", "info") +
                  T.lead(f"Reference layout for a {name} project. Use it as a checklist for the site survey, equipment list, commissioning records and handover report." if en else f"本页以「{name}」为例，演示远供项目从背景、负载清单、系统架构到设备配置与验收指标的完整写法。"), kicker="CASE TEMPLATE") +
        T.section("Project background & challenges" if en else "项目背景与挑战", T.cards_grid([
            T.icon_card("target", "Scattered points" if en else "点位分散", "Loads are spread over a long route; individual mains connections are slow and costly." if en else "点位沿长距离分布，单独报装市电周期长、协调成本高。", None, lang=lang),
            T.icon_card("drop", "Voltage drop" if en else "末端压降", f"The farthest point is about {info['dist']} km from the head-end; end voltage must stay in range." if en else f"最远点距机房约 {info['dist']} km，末端电压必须保持在设备输入范围内。", None, lang=lang),
            T.icon_card("shield", "Harsh environment" if en else "环境防护", "Outdoor heat, humidity, dust and lightning surges require matched IP rating and SPD." if en else "户外高温、潮湿、粉尘与雷击浪涌，需要匹配 IP 等级与分级 SPD。", None, lang=lang),
            T.icon_card("headset", "Remote O&M" if en else "运维距离远", "Clear alarms, remote restart and module hot-swap reduce site visits." if en else "告警清晰、支持远程重启与模块更换，可减少现场巡检次数。", None, lang=lang),
        ], 4), kicker="BACKGROUND", alt=True) +
        T.section("Distance & load list (example)" if en else "供电距离与负载清单（示例）",
                  T.data_table(["No.", "Point type", "Quantity", "Load", "Voltage", "Enclosure"] if en else ["序号", "点位类型", "数量", "负载", "电压", "安装方式"], load_list) +
                  f'<p style="margin-top:14px;color:var(--muted)">{"Farthest distance" if en else "最远距离"}：≈ {info["dist"]} km · {"Total example load" if en else "示例总负载"}：{info["load"]} kW · {"Bus voltage" if en else "母线电压"}：DC {info["volt"]} V</p>', kicker="LOAD LIST") +
        T.section("System architecture" if en else "系统架构", T.flow([("Head-end", "Central step-up") if en else ("局端", "集中升压"), ("DC feeder", "Protected route") if en else ("直流母线", "受保护线路"), ("Site terminal", "48 V / 220 V") if en else ("点位降压", "48 V / 220 V"), ("Load", "Site devices") if en else ("负载", "现场设备")], lang), kicker="ARCHITECTURE", alt=True) +
        T.section("Equipment configuration (example)" if en else "设备配置清单（示例）",
                  T.data_table(["Location", "Model", "Capacity", "Output", "Notes"] if en else ["位置", "型号", "容量", "输出", "配置说明"], config_rows), kicker="EQUIPMENT") +
        T.section("Implementation & commissioning" if en else "实施要点",
                  T.steps([("Survey" if en else "现场勘查", "Measure the real route, record pole/gantry positions and existing supply." if en else "实测线路路径，记录立杆/门架位置与现有供电条件。"),
                           ("Install" if en else "安装接线", "Fix cabinets and modules, separate power/signal cables, connect earthing and SPD." if en else "固定柜体与模块，强弱电分槽，先做接地与等电位，再接入 SPD。"),
                           ("Commission" if en else "通电调试", "Check polarity and insulation, then set protection and communication parameters." if en else "核对极性与绝缘，设置保护定值、通讯地址并逐点带载测试。"),
                           ("Handover" if en else "验收交付", "Submit as-built drawings, test records, spare parts list and O&M checklist." if en else "提交竣工图、测试记录、备件清单与运维手册，完成培训。")], lang), kicker="IMPLEMENTATION", alt=True) +
        T.section("Recorded results (example)" if en else "运行效果（示例指标）", f'<div class="about-stats" style="margin-top:0">{result_html}</div>', kicker="RESULTS") +
        T.section("Related solution & products" if en else "关联方案与产品",
                  T.cards_grid([T.product_card(p, en_prefix(lang, p["route"]), lang) for p in site["products"][:3]], 3, "product-grid") +
                  f'<p style="margin-top:20px"><a class="text-link" href="{{{{{en_prefix(lang, site["solutions"][0]["rel"])}}}}}">{"View the matching solution" if en else "查看对应解决方案"} {icon("arrow", "ico ico-sm")}</a></p>', kicker="RELATED", alt=True) +
        T.cta("Have a similar project?" if en else "我的项目类似，获取配置",
              "Replace the example values with your point list and we will return a checked configuration proposal." if en else "把示例参数替换成您的点位表，工程师会给出可复核的配置清单与报价。",
              [("Request a quote", "en/support/inquiry-checklist.html", "primary"), ("Call 0531-68684888", "tel:0531-68684888", "ghost-light")] if en else
              [("提交项目需求", "support/inquiry-checklist.html", "primary"), ("拨打 0531-68684888", "tel:0531-68684888", "ghost-light")], lang)
    )
    banner = bn(name, "Case template · example data only" if en else "案例模板 · 示例数据，正式上线前替换为真实项目资料", [D.CUT["co-generator"], D.CUT["remote-terminal"]], "CASE TEMPLATE", cls="compact", img_alt=name)
    crumbs = [("Cases" if en else "案例中心", "cases/"), (name, None)]
    page_zh = zh
    if en:
        page_zh = dict(zh); page_zh["name"] = name
        page_zh["title"] = f"{site['short_en']} Case Reference: {name} | NH POWER"
        page_zh["desc"] = f"Reference case layout for a {site['short_en'].lower()} project: site challenges, load and distance, equipment configuration, commissioning notes and results. Example data is marked as a template."
    return make_page(site, page_zh, lang, content=content, banner=banner, crumbs=crumbs, priority="0.65", changefreq="monthly")


# ---------------------------------------------------------------------------
# 关于 / 联系 / 隐私 / 网站地图
# ---------------------------------------------------------------------------
def about_page(site, zh, lang):
    en = lang == "en"
    is_factory = zh["rel"].endswith("factory.html")
    is_quality = zh["rel"].endswith("quality.html")
    stats = site["stats_zh"] if not en else site["stats_en"]
    stats_html = "".join(f'<div class="about-stat"><b>{b}</b><span>{l}</span></div>' for b, l in stats)
    overview = (
        T.section("", T.lead(site["about_en"] if en else site["about_zh"]) +
                  f'<div class="quick-specs"><div class="quick-spec"><b>{D.COMPANY["founded"]}</b><span>{"Founded" if en else "成立年份"}</span></div>'
                  f'<div class="quick-spec"><b>{D.COMPANY["area"]} m²</b><span>{"Workshop area" if en else "生产与办公面积"}</span></div>'
                  f'<div class="quick-spec"><b>{D.COMPANY["staff"]}+</b><span>{"Team members" if en else "团队规模"}</span></div>'
                  f'<div class="quick-spec"><b>11</b><span>{"Remote power models" if en else "远供产品型号"}</span></div></div>', kicker="ABOUT NH POWER") +
        T.section("What we do" if en else "我们做什么",
                  T.cards_grid([
                      T.icon_card("bolt", "R&D and design" if en else "研发与设计", "Power conversion, control, thermal design and system sizing for long-distance DC feeders." if en else "围绕直流远供做功率变换、控制、散热与系统核算，按距离与负载配置整站方案。", None, lang=lang),
                      T.icon_card("factory", "Manufacturing" if en else "生产制造", "Sheet-metal, assembly, wiring, testing and burn-in in our Jinan factory." if en else "济南工厂完成钣金、装配、接线、测试与老化，柜体与模块按统一工艺生产。", None, lang=lang),
                      T.icon_card("headset", "Engineering support" if en else "技术支持", "Selection calculation, drawings, commissioning guidance and spare-parts support." if en else "提供选型计算、图纸确认、调试指导与备件支持，工程师直接对接项目。", None, lang=lang),
                  ], 3), kicker="CAPABILITIES", alt=True) +
        T.section("Company facts" if en else "企业信息", f'<div class="about-stats" style="margin-top:0">{stats_html}</div>' +
                  '<p style="margin-top:20px;color:var(--muted)">' + ("Address: " + D.COMPANY["addr_en"] if en else "地址：" + D.COMPANY["addr"]) + '</p>', kicker="AT A GLANCE")
    )
    if is_factory:
        steps_html = T.steps([
            ("Sheet metal" if en else "钣金与柜体", "Cutting, bending, welding, powder coating and stainless-steel options." if en else "下料、折弯、焊接、喷塑，可按项目选 304 不锈钢柜体。"),
            ("Assembly" if en else "装配与接线", "Component mounting, busbars, wiring, labelling and torque checks." if en else "器件安装、铜排制作、线束压接、标识与力矩复核。"),
            ("Electrical test" if en else "电气测试", "Insulation, withstand, no-load, load, protection and communication tests." if en else "绝缘、耐压、空载、带载、保护动作与通讯测试逐台记录。"),
            ("Burn-in & packing" if en else "老化与包装", "Rated-load burn-in, final inspection, documents and export packing." if en else "额定负载老化、出厂终检，随箱提供图纸、测试记录与装箱单。"),
        ], lang)
        overview += T.section("Factory & production" if en else "工厂与生产流程", steps_html + '<div class="solution-grid" style="margin-top:24px">' +
                              f'<article class="solution-card"><div class="sol-img"><img src="{{{{{D.SCENE["workshop"]}}}}}" alt="{"NH POWER workshop" if en else "能华生产车间"}" loading="lazy"></div><div class="sol-body"><h3>{"Assembly & wiring" if en else "装配与接线"}</h3><p>{"Standardised assembly and wiring with torque and label checks." if en else "按工艺文件装配接线，关键端子做力矩与标识复核。"}</p></div></article>' +
                              f'<article class="solution-card"><div class="sol-img"><img src="{{{{{D.SCENE["row"]}}}}}" alt="{"Finished cabinets" if en else "成品柜体"}" loading="lazy"></div><div class="sol-body"><h3>{"Finished products" if en else "成品与待检区"}</h3><p>{"Each unit is tested and burn-in checked before packing." if en else "每台设备完成测试与老化后才进入包装区。"}</p></div></article></div>', kicker="FACTORY", alt=True)
    if is_quality:
        overview += T.section("Quality & testing" if en else "质量控制与出厂测试", T.data_table(
            ["Stage", "Checks", "Record"] if en else ["环节", "检查内容", "记录"],
            [["Incoming", "Components, boards, sheet metal, labels", "Incoming inspection sheet"] if en else ["来料", "器件、板件、钣金与标识", "来料检验单"],
             ["Assembly", "Torque, wiring, clearance, labels", "Assembly checklist"] if en else ["装配", "力矩、接线、间距、标识", "装配检查表"],
             ["Electrical", "Insulation, withstand, no-load, load, protection", "Test report"] if en else ["电气", "绝缘、耐压、空载、带载、保护", "出厂测试报告"],
             ["Burn-in", "Rated-load burn-in and final inspection", "Burn-in record"] if en else ["老化", "额定负载老化与终检", "老化记录"],
             ["Packing", "Accessories, drawings, packing list", "Packing list"] if en else ["包装", "附件、图纸、装箱单", "装箱单"]]) +
            T.notice("Certification numbers are provided with the contract or technical agreement where applicable; this page does not claim unverified certificates." if en else "涉及认证型号的证书编号以合同或技术协议附件为准；本页不展示未经核实的认证编号。", "info"), kicker="QUALITY", alt=True)
    content = overview + T.cta("Talk to our engineering team" if en else "来和人聊聊需求",
                               "We will answer in Chinese or English by phone, WeChat, WhatsApp or email." if en else "电话、微信、WhatsApp 或邮件均可，工程师直接对接选型与报价。",
                               [("Contact us", "en/contact/", "primary"), ("Request a quote", "en/support/inquiry-checklist.html", "ghost-light")] if en else
                               [("联系我们", "contact/", "primary"), ("提交询价", "support/inquiry-checklist.html", "ghost-light")], lang)
    if en:
        banner_title = "Factory & Production" if is_factory else ("Quality & Testing" if is_quality else "About NH POWER")
    else:
        banner_title = zh.get("name", "关于我们")
    banner = bn(banner_title, site["name_en"] if en else "济南能华机电设备有限公司 · 专注电源设备研发与制造", [D.CUT["co-generator"], D.SCENE["workshop"]], "ABOUT US", cls="compact")
    if en:
        sub_crumb = "Factory & production" if is_factory else ("Quality & testing" if is_quality else "About")
    else:
        sub_crumb = zh.get("name", "关于我们")
    crumbs = [("About" if en else "关于我们", "about/"), (sub_crumb, None)] if zh["rel"] != "about/" else [("About" if en else "关于我们", None)]
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=crumbs, priority="0.7", changefreq="monthly")


def contact_page(site, zh, lang):
    en = lang == "en"
    form_target = "en/support/inquiry-checklist.html" if en else "support/inquiry-checklist.html"
    info_cards = T.cards_grid([
        T.icon_card("phone", "Phone / WeChat" if en else "电话 / 微信", f'{D.COMPANY["tel"]} · {D.COMPANY["mobile_disp_en"] if en else D.COMPANY["mobile_disp"]}<br>WhatsApp: {D.COMPANY["whatsapp"]}', None, lang=lang, accent=True),
        T.icon_card("mail", "Email" if en else "邮箱", f'<a href="mailto:{T.enc_mail(D.COMPANY["email"])}">{T.enc_mail(D.COMPANY["email"])}</a><br>{"Send drawings, point lists or inquiry lists." if en else "可发送点位表、系统图与询价清单。"}', None, lang=lang),
        T.icon_card("pin", "Address" if en else "地址", D.COMPANY["addr_en"] if en else D.COMPANY["addr"], None, lang=lang),
        T.icon_card("clock", "Working hours" if en else "工作时间", D.COMPANY["hours_en"] if en else D.COMPANY["hours"], None, lang=lang),
    ], 4)
    form = inquiry_form(en, site)
    content = (
        T.section("", T.lead("Choose phone, WeChat, WhatsApp, email or the form below. Send your point list or drawings and an engineer will reply with a configuration proposal within one business day." if en else "电话、微信、WhatsApp、邮件或下方表单任选其一。发送点位表或系统图，工程师在 1 个工作日内回复配置建议与报价。"), kicker="CONTACT") +
        T.section("Contact details" if en else "联系方式", info_cards, alt=True) +
        T.section("Send an inquiry" if en else "在线留言", f'<div class="contact-layout"><div class="form-card">{form}</div>'
                  f'<aside class="contact-aside"><div class="side-card blue"><h3>{"Scan WeChat" if en else "扫码加微信"}</h3><div class="aside-contact"><img src="{{{{assets/img/wechat-qr.jpg}}}}" alt="{"WeChat QR" if en else "能华机电客服微信二维码"}" width="150" height="155" loading="lazy"><span>{"Send your point list for a quick check." if en else "发点位表或现场照片，工程师快速评估。"}<b>{D.COMPANY["mobile_disp_en"] if en else D.COMPANY["mobile_disp"]}</b></span></div></div>'
                  f'<div class="side-card"><h3>{"Before you send" if en else "发资料前可以先看"}</h3><ul class="aside-links"><li><a class="text-link" href="{{{{{form_target}}}}}">{"Inquiry checklist" if en else "选型询价清单"}</a></li><li><a class="text-link" href="{T.tpl(('en/' if en else '') + site['selection']['guide']['rel'])}">{"Sizing guide" if en else "五步选型指南"}</a></li><li><a class="text-link" href="{T.tpl(('en/' if en else '') + site['selection']['calc']['rel'])}">{"Voltage-drop calculator" if en else "压降计算器"}</a></li></ul></div></aside></div>', kicker="INQUIRY") +
        T.section("Visit us" if en else "到访路线", '<div class="map-placeholder"><div class="mp-pin">' + icon("pin", "ico") + '</div><div><h3>' + D.COMPANY['name'] + '</h3><p>' + (D.COMPANY['addr_en'] if en else D.COMPANY['addr']) + '</p><p>' + ("High-tech Zone, Jinan — please call ahead to arrange a visit and factory tour." if en else "济南高新区联合财富广场；到访前请致电预约，可安排工厂参观与样机演示。") + '</p></div></div>', kicker="LOCATION", alt=True)
    )
    schema = [{"@context": "https://schema.org", "@type": "ContactPage", "name": site["name_en"] if en else "联系我们",
               "mainEntity": {"@id": site["base_url"] + "/#organization"}}]
    banner = bn("Contact NH POWER" if en else "联系我们", "Talk to an engineer directly about sizing, quotation or project support." if en else "直接找工程师：选型、报价、技术协议与项目支持，一个工作日内回复。", [D.CUT["remote-terminal"]], "CONTACT", cls="compact")
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=[("Contact" if en else "联系我们", None)], schema=schema, priority="0.75")


INQUIRY_ENDPOINT = "https://api.web3forms.com/submit"


def inquiry_access_key():
    """Web3Forms Access Key（表单收件邮箱 18766446695@163.com）。留空时回退为本地邮件客户端。"""
    return (D.COMPANY.get("inquiry_access_key") or "").strip()


def inquiry_form(en, site):
    product_opts = "".join(f'<option value="{esc(p["name_en"] if en else p["name"])}">{esc(p["name_en"] if en else p["name"])}</option>' for p in site["products"])
    key = inquiry_access_key()
    live = bool(key)
    form_attr = f' action="{INQUIRY_ENDPOINT}" method="POST"' if live else ""
    from_name = "NH POWER Website Inquiry" if en else "能华官网站内询盘"
    subject = (f"[Website Inquiry] {site.get('name_en', '')}" if en else f"【官网询盘】{site.get('brand_zh') or site.get('name_zh') or '能华机电'}")
    extra = ""
    if live:
        extra = (f'\n  <input type="hidden" name="access_key" value="{esc(key)}">'
                 f'\n  <input type="hidden" name="from_name" value="{esc(from_name)}">'
                 f'\n  <input type="hidden" name="subject" value="{esc(subject)}">'
                 f'\n  <input type="checkbox" name="botcheck" class="hp-field" style="display:none !important" tabindex="-1" autocomplete="off" aria-hidden="true">')
    if live:
        note = ("Sent straight to " + D.COMPANY["email"] + " — an engineer replies within one business day." if en else "提交后直接发送至 " + D.COMPANY["email"] + "，工程师 1 个工作日内回复。")
    else:
        note = ("Static site: opens your email client; or call / WhatsApp us directly." if en else "静态站将打开邮件客户端发送；也可直接电话或微信联系。")
    return f'''
<form class="inquiry-form" id="inquiryForm" data-endpoint="{INQUIRY_ENDPOINT}"{form_attr} novalidate>{extra}
  <div class="form-grid">
    <label class="field"><span>{"Your name *" if en else "您的称呼 *"}</span><input name="name" type="text" autocomplete="name" placeholder="{"Mr / Ms / Company contact" if en else "先生/女士/公司对接人"}" required></label>
    <label class="field"><span>{"Phone / WeChat *" if en else "联系电话 / 微信 *"}</span><input name="phone" type="tel" autocomplete="tel" placeholder="{"Phone or WeChat ID" if en else "手机号或微信号"}" required></label>
    <label class="field"><span>{"Company / Organisation" if en else "公司 / 单位"}</span><input name="company" type="text" placeholder="{"Optional" if en else "选填"}" autocomplete="organization"></label>
    <label class="field"><span>Email</span><input name="email" type="email" placeholder="{"Optional" if en else "选填"}" autocomplete="email"></label>
    <label class="field"><span>{"Product / solution" if en else "感兴趣的产品 / 方案"}</span><select name="product"><option value="">{"Please select" if en else "请选择"}</option>{product_opts}</select></label>
    <label class="field"><span>{"Site / application" if en else "应用场景 / 项目类型"}</span><input name="application" type="text" placeholder="{"Highway / tunnel / CCTV / telecom" if en else "高速 / 隧道 / 监控 / 通信 / 园区"}"></label>
    <label class="field"><span>{"Farthest distance & total load" if en else "最远距离与总负载"}</span><input name="capacity" type="text" placeholder="{"e.g. 8 km, 30 kW, 24 points" if en else "如：8 km、30 kW、24 个点位"}"></label>
    <label class="field full"><span>{"Requirements" if en else "需求说明"}</span><textarea name="message" rows="5" placeholder="{"Cable route, load voltage, existing supply, delivery date, etc." if en else "线路路径、负载电压、现有供电条件、期望交期等"}"></textarea></label>
    <label class="field full"><span>{"WeChat / WhatsApp" if en else "微信 / WhatsApp"}</span><input name="im" type="text" placeholder="{"Optional" if en else "选填"}"></label>
  </div>
  <label class="consent"><input type="checkbox" name="consent" required> <span>{"I agree that my information will be used only to respond to this inquiry." if en else "我同意将信息用于本次询价沟通，并已阅读"}{" " if en else " "}<a href="{T.tpl(('en/' if en else '') + 'privacy/')}">{"Privacy Policy" if en else "隐私政策"}</a>{"." if en else "。"}</span></label>
  <div class="form-actions"><button class="btn btn-primary" type="submit">{"Send inquiry" if en else "提交询价"}</button><span class="form-note">{note}</span></div>
  <div class="form-message" id="formMessage" role="status" aria-live="polite"></div>
</form>'''


def privacy_page(site, zh, lang):
    en = lang == "en"
    content = T.section("", f'''<div class="prose" style="max-width:860px">
<p>{'This website is a static product information site maintained by ' + D.COMPANY['name_en'] + '. We only collect the inquiry information you choose to send us (such as name, phone, company, email and project requirements).' if en else '本网站为' + D.COMPANY['name'] + '维护的静态产品信息网站。我们仅收集您主动提交的询价信息（如称呼、电话、公司、邮箱与项目需求）。'}</p>
<h2>{'How we use information' if en else '信息使用方式'}</h2>
<p>{'Inquiry information is used only to respond to your request, prepare a configuration proposal and follow up on project communication. We do not sell or rent personal information.' if en else '询价信息仅用于回复您的咨询、准备配置方案与后续项目沟通；我们不会出售或出租个人信息。'}</p>
<h2>{'Forms and email' if en else '表单与邮件'}</h2>
<p>{('The inquiry form is delivered to ' + D.COMPANY['email'] + ' through a third-party form relay (Web3Forms); nothing is stored on this static website.' if inquiry_access_key() else 'The inquiry form opens your local email client and sends the message to ' + D.COMPANY['email'] + '. Nothing is stored on this static website.') if en else ('在线询价表单经第三方表单转发服务 Web3Forms 直接发送至 ' + D.COMPANY['email'] + '，本静态网站不存储表单内容。' if inquiry_access_key() else '在线询价表单通过您的本地邮件客户端发送至 ' + D.COMPANY['email'] + '，本静态网站不存储表单内容。')}</p>
<h2>{'Analytics and logs' if en else '访问统计与日志'}</h2>
<p>{'Like most websites, the hosting provider may keep basic access logs (IP address, browser type, requested page) for security and performance. We do not use them to identify individuals.' if en else '与多数网站一样，托管服务商可能保留基本访问日志（IP 地址、浏览器类型、访问页面）用于安全与性能分析，不用于识别个人身份。'}</p>
<h2>{'Contact' if en else '联系我们'}</h2>
<p>{'For privacy questions, email ' + D.COMPANY['email'] + ' or call ' + D.COMPANY['tel'] + '.' if en else '如对隐私政策有疑问，请发送邮件至 ' + D.COMPANY['email'] + ' 或致电 ' + D.COMPANY['tel'] + '。'}</p>
</div>''', kicker="PRIVACY")
    banner = bn("Privacy Policy" if en else "隐私政策", "How inquiry information is handled." if en else "询价信息与访问日志的处理方式。", None, "PRIVACY", cls="compact")
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=[("Privacy Policy" if en else "隐私政策", None)], priority="0.3")


def sitemap_page(site, zh, lang, all_rels):
    en = lang == "en"
    group_titles = []
    if not en:
        groups = [("首页", [""]), ("产品中心", [p["rel"] for p in site["pages"] if p["rel"].startswith("products")]),
                  ("解决方案", [p["rel"] for p in site["pages"] if p["rel"].startswith("solutions")]),
                  ("选型与计算", [p["rel"] for p in site["pages"] if p["rel"].startswith("selection")]),
                  ("案例中心", [p["rel"] for p in site["pages"] if p["rel"].startswith("cases")]),
                  ("服务支持", [p["rel"] for p in site["pages"] if p["rel"].startswith("support")]),
                  ("新闻资讯", ["news/"] + [p["rel"] for p in site["posts"]]),
                  ("关于我们", ["about/"] + [p["rel"] for p in site["about_pages"] if p["rel"] != "about/"]),
                  ("联系我们", ["contact/"]), ("其他", ["privacy/", "sitemap/", "en/"])]
    else:
        groups = [("Home", ["en/"]), ("Products", [r for r in all_rels if r.startswith("en/products")]),
                  ("Solutions", [r for r in all_rels if r.startswith("en/solutions")]),
                  ("Sizing & Tools", [r for r in all_rels if r.startswith("en/selection")]),
                  ("Cases", [r for r in all_rels if r.startswith("en/cases")]),
                  ("Support", [r for r in all_rels if r.startswith("en/support")]),
                  ("News", ["en/news/"] + [p["rel"] for p in site["en_posts"]]),
                  ("About", [r for r in all_rels if r.startswith("en/about")]),
                  ("Contact", ["en/contact/"]), ("Other", ["en/privacy/", "en/sitemap/", ""])]
    by_rel = {p["rel"]: p for p in site["pages"]}
    en_by_zh = {common.en_rel_of(p["rel"]): p for p in site["pages"]}
    html = ""
    for title, rels in groups:
        lis = ""
        for r in rels:
            label = None
            if r == "":
                label = "中文首页"
            elif r == "en/":
                label = "English Home"
            elif r in ("news/", "en/news/"):
                label = site["news_page"]["name"] if site["news_page"] else ("News" if en else "新闻资讯")
            elif r.startswith("news/"):
                label = site["posts_by_key"].get(r.split("/")[1], {}).get("title", r)
            elif r.startswith("en/news/"):
                k = r.split("/")[2]
                label = next((x["title"] for x in site["en_posts"] if x["key"] == k), r)
            elif en:
                z = en_by_zh.get(r)
                if z:
                    label = common.en_title_desc(site, z)[0].split("|")[0].strip()
            else:
                z = by_rel.get(r)
                label = z["name"] if z else {"privacy/": "隐私政策", "sitemap/": "网站地图"}.get(r, r)
            html += f'<li><a href="{{{{{r}}}}}">{esc(label)}</a></li>'
        html = html  # keep sequence
        group_titles.append(f'<div class="sitemap-group"><h2>{esc(title)}</h2><ul class="sitemap-list">{lis}</ul></div>')
    content = T.section("", T.lead("All pages on this site, grouped by section. For search engines, use sitemap.xml." if en else "本站全部页面按栏目列出；搜索引擎请使用 sitemap.xml。") + '<div class="sitemap-groups">' + "".join(group_titles) + "</div>", kicker="SITE MAP")
    banner = bn("Site Map" if en else "网站地图", "Complete index of Chinese and English pages." if en else "中英文页面完整索引。", None, "SITE MAP", cls="compact")
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=[("Site Map" if en else "网站地图", None)], priority="0.4")