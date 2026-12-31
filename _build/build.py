# -*- coding: utf-8 -*-
"""五站静态生成器：python3 build.py --all [--out-root DIR] [--site KEY]"""
import argparse
import csv
import datetime
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import site_defs as D
import common
import catalog
import templates as T
import pages_core as PC
import pages_tools as PT
from templates import esc

def _today():
    """构建日期：默认取北京时间当天（GitHub Actions 每日构建时 sitemap lastmod / generated_at 自动跟随）。"""
    env = os.environ.get("SITE_TODAY")
    if env:
        return env
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=8)).date().isoformat()


TODAY = _today()


def _font_path(name):
    """优先使用随仓库打包的字体，保证 GitHub Actions 等无中文字体的环境也能构建 PDF / OG 图。"""
    local = os.path.join(HERE, "assets_base", "fonts", name)
    if os.path.exists(local):
        return local
    sys_candidates = {
        "DroidSansFallbackFull.ttf": [
            "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        ],
        "DejaVuSans-Bold.ttf": ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
        "DejaVuSans.ttf": ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
    }
    for p in sys_candidates.get(name, []):
        if os.path.exists(p):
            return p
    # 系统没有 DejaVu 时，用中文字体兜底（拉丁字符同样可渲染）
    fallback = os.path.join(HERE, "assets_base", "fonts", "DroidSansFallbackFull.ttf")
    if os.path.exists(fallback):
        return fallback
    return name


# ---------------------------------------------------------------------------
# 页面分发
# ---------------------------------------------------------------------------
def page_for(site, zh, lang):
    rel = zh["rel"]
    pt = zh["ptype"]
    if rel == "":
        return PC.home_page(site, lang)
    if rel == "products/":
        return PC.products_overview(site, zh, lang)
    if pt == "分类页":
        cat = next(c for c in site["categories"] if c["rel"] == rel)
        return PC.category_page(site, zh, cat, lang)
    if pt == "产品详情":
        prod = next(p for p in site["products"] if p["rel"] == rel)
        return PC.product_page(site, zh, prod, lang)
    if rel == "solutions/":
        return PC.solutions_overview(site, zh, lang)
    if pt == "方案详情":
        sol = next(s for s in site["solutions"] if s["rel"] == rel)
        return PC.solution_page(site, zh, sol, lang)
    if rel == "cases/":
        return PC.case_overview(site, zh, lang)
    if pt == "案例详情":
        return PC.case_page(site, zh, zh, lang)
    if rel == site["selection"]["guide"]["rel"]:
        return PT.guide_page(site, zh, lang)
    if rel == site["selection"]["calc"]["rel"]:
        return PT.calc_page(site, zh, lang)
    if rel == site["selection"]["compare"]["rel"]:
        return PT.compare_page(site, zh, lang)
    if rel == site["selection"]["principle"]["rel"]:
        return PT.principle_page(site, zh, lang)
    if rel == site["selection"]["faq"]["rel"]:
        return PT.faq_page(site, zh, lang)
    if rel == "support/downloads.html":
        return PT.downloads_page(site, zh, lang)
    if rel == "support/installation.html":
        return PT.installation_page(site, zh, lang)
    if rel == "support/inquiry-checklist.html":
        return PT.inquiry_page(site, zh, lang)
    if rel == "news/":
        return PT.news_list_page(site, zh, lang)
    if rel.startswith("about/"):
        return PC.about_page(site, zh, lang)
    if rel == "contact/":
        return PC.contact_page(site, zh, lang)
    raise ValueError(f"unhandled page {site['key']} {rel} {pt}")


# ---------------------------------------------------------------------------
# 文件写盘与附加文件
# ---------------------------------------------------------------------------
def write_page(out, page, site):
    rel = page["rel"]
    html = T.render_page(site, page, "", site["footer_cols"])
    if rel == "":
        path = os.path.join(out, "index.html")
    elif rel.endswith("/"):
        path = os.path.join(out, rel, "index.html")
    else:
        path = os.path.join(out, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path


def stub_zh(rel, name, title, desc, kw, ptype="页面"):
    return {"rel": rel, "url": "/" + rel, "name": name, "title": title, "desc": desc, "kw": kw, "ptype": ptype, "hero": "", "intent": "", "modules": "", "cta": "", "links": ""}


def copy_assets(site, out):
    dst = os.path.join(out, "assets")
    # fonts/ 只供本机构建 PDF 与 OG 封面使用，不发布到站点（约 5.3 MB，页面不引用）
    shutil.copytree(os.path.join(HERE, "assets_base"), dst, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("fonts", "__pycache__", "*.pyc"))
    os.makedirs(os.path.join(dst, "files"), exist_ok=True)
    # favicon
    svg = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="10" fill="#1860b2"/><text x="32" y="40" text-anchor="middle" font-family="Arial,Helvetica,sans-serif" font-weight="900" font-style="italic" font-size="26" fill="#fff">NH</text><path d="M40 44h14" stroke="#8ec8ff" stroke-width="4" stroke-linecap="round"/></svg>'''
    open(os.path.join(dst, "img", "favicon.svg"), "w", encoding="utf-8").write(svg)
    return dst


_ASSET_REF_RE = re.compile(r'assets/[A-Za-z0-9_./%\-]+')
_TEXT_EXT = (".html", ".htm", ".css", ".js", ".json", ".xml", ".txt", ".svg", ".webmanifest", ".md")


def prune_unused_assets(out):
    """压缩站点体积：删除输出目录 assets/ 下未被任何页面/样式/脚本引用的文件，并清理空目录。"""
    refs = set()
    for root, dirs, files in os.walk(out):
        rel_root = os.path.relpath(root, out).replace(os.sep, "/")
        top = rel_root.split("/")[0]
        if top in ("_build", "_backlinks", "_ops", ".git", ".github", "dist", "node_modules"):
            dirs[:] = []
            continue
        for f in files:
            if not f.lower().endswith(_TEXT_EXT):
                continue
            try:
                s = open(os.path.join(root, f), encoding="utf-8", errors="ignore").read()
            except Exception:
                continue
            for m in _ASSET_REF_RE.findall(s):
                refs.add(m.rstrip("/"))
    assets_dir = os.path.join(out, "assets")
    removed, freed = 0, 0
    for root, dirs, files in os.walk(assets_dir, topdown=False):
        for f in files:
            fp = os.path.join(root, f)
            rel = os.path.relpath(fp, out).replace(os.sep, "/")
            if rel not in refs:
                try:
                    freed += os.path.getsize(fp)
                    os.remove(fp)
                    removed += 1
                except OSError:
                    pass
        if root != assets_dir and not os.listdir(root):
            try:
                os.rmdir(root)
            except OSError:
                pass
    print(f"ASSETS_PRUNED out={out} removed={removed} freed={freed/1048576:.2f}MB")
    return removed, freed


def make_og_cover(site, out):
    from PIL import Image, ImageDraw, ImageFont
    src = os.path.join(out, site["hero_bg"]) if os.path.exists(os.path.join(out, site["hero_bg"])) else os.path.join(out, "assets/img/bg/bg-banner.jpg")
    im = Image.open(src).convert("RGB")
    tw, th = 1200, 630
    r = max(tw / im.width, th / im.height)
    im = im.resize((int(im.width * r) + 1, int(im.height * r) + 1), Image.LANCZOS)
    left = (im.width - tw) // 2
    top = (im.height - th) // 2
    im = im.crop((left, top, left + tw, top + th)).convert("RGBA")
    ov = Image.new("RGBA", (tw, th), (5, 24, 50, 190))
    # 左侧更深
    d = ImageDraw.Draw(ov)
    for x in range(tw):
        alpha = int(230 - 165 * (x / tw))
        d.line([(x, 0), (x, th)], fill=(5, 24, 50, alpha))
    im = Image.alpha_composite(im, ov)
    d = ImageDraw.Draw(im)
    f_big = ImageFont.truetype(_font_path("DroidSansFallbackFull.ttf"), 62)
    f_mid = ImageFont.truetype(_font_path("DroidSansFallbackFull.ttf"), 35)
    f_small = ImageFont.truetype(_font_path("DejaVuSans-Bold.ttf"), 24)
    d.text((68, 66), "NH POWER", font=f_small, fill=(142, 200, 255))
    d.text((66, 160), site["brand_zh"], font=f_big, fill=(255, 255, 255))
    d.text((68, 262), site["name_en"], font=f_mid, fill=(214, 232, 252))
    d.line([(68, 334), (260, 334)], fill=(89, 176, 255), width=4)
    d.text((68, 370), "3–20 km DC Remote Power", font=f_mid, fill=(255, 255, 255))
    d.text((68, 430), "Head-end · Isolation · Terminal · Outdoor Cabinets", font=ImageFont.truetype(_font_path("DejaVuSans.ttf"), 27), fill=(190, 215, 242))
    d.text((68, 535), "济南能华机电设备有限公司  ·  www.nhpwr.com", font=ImageFont.truetype(_font_path("DroidSansFallbackFull.ttf"), 23), fill=(170, 200, 232))
    im.convert("RGB").save(os.path.join(out, "assets/img/og-cover.jpg"), quality=88)


def make_pdfs(site, out):
    """生成选型手册、现场勘查清单 PDF（reportlab，中文字体 DroidSansFallback）。"""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

    font_path = _font_path("DroidSansFallbackFull.ttf")
    pdfmetrics.registerFont(TTFont("NHCN", font_path))
    base = ParagraphStyle("base", fontName="NHCN", fontSize=9.2, leading=14.5, textColor=colors.HexColor("#263343"))
    h1 = ParagraphStyle("h1", parent=base, fontSize=20, leading=26, textColor=colors.HexColor("#0d3b6e"), spaceAfter=5 * mm)
    h2 = ParagraphStyle("h2", parent=base, fontSize=12.5, leading=18, textColor=colors.HexColor("#1860b2"), spaceBefore=3 * mm, spaceAfter=1.5 * mm)
    small = ParagraphStyle("small", parent=base, fontSize=8, leading=12, textColor=colors.HexColor("#6d7b8c"))
    ex = site["example"]

    files = os.path.join(out, "assets", "files")
    os.makedirs(files, exist_ok=True)

    # --- 选型手册 ---
    story = [Paragraph(f"{site['brand_zh']} · 选型手册", h1),
             Paragraph("五步选型法、核心公式、典型配置与产品型号汇总 · 2026-12", small), Spacer(1, 4 * mm),
             Paragraph("一、五步选型法", h2),
             Paragraph("1. 确定最远距离：按实际电缆路径统计，含引上引下、弯折与预留。<br/>"
                       "2. 统计同时运行负载：逐项列出功率与同时率，预留 20%–30% 扩展余量。<br/>"
                       "3. 确定送出电压：母线 400–1500 V，典型 400 / 660 / 750 / 800 / 1500 V，按压降核算选型。<br/>"
                       "4. 选电缆截面并校核压降：ΔU = 2 × I × L × ρ ÷ S。<br/>"
                       "5. 配置局端、隔离、末端与户外设备。", base),
             Paragraph("二、核心公式与示例", h2),
             Paragraph(f"I = P × 1000 ÷ U<br/>ΔU = 2 × I × L × ρ ÷ S<br/>"
                       f"示例：{ex['dist']} km、{ex['load']} kW、DC {ex['volt']} V，电流约 {round(ex['load']*1000/ex['volt'])} A，"
                       f"采用 {ex['section']} mm² 铜芯时压降约 {round(2*round(ex['load']*1000/ex['volt'])*ex['dist']*1000*0.0175/ex['section'],1)} V。", base),
             Paragraph("三、典型配置参考（铜芯、20 ℃、往返两线）", h2)]
    rows = [["距离", "负载", "电流", "铜芯截面", "压降", "末端电压"]]
    for dist, load, sec in [(1, 10, 35), (3, 5, 50), (5, 5, 95), (10, 3, 95)]:
        i = round(load * 1000 / ex["volt"])
        drop = round(2 * i * dist * 1000 * 0.0175 / sec, 1)
        rows.append([f"{dist} km", f"{load} kW", f"{i} A", f"{sec} mm²", f"{drop} V", f"{round(ex['volt']-drop,1)} V"])
    t = Table(rows, colWidths=[24 * mm, 24 * mm, 24 * mm, 26 * mm, 28 * mm, 30 * mm])
    t.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), "NHCN"), ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eaf3fd")),
                           ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#0d3b6e")),
                           ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9d8ea")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fbff")])]))
    story += [t, Paragraph("以上为估算，实际设计需按电缆参数、敷设方式、温度与末端最低输入电压复核。", small), Paragraph("四、产品型号汇总", h2)]
    prows = [["系列", "产品", "功率/容量", "输出", "防护"]]
    for p in site["products"]:
        sp = p["specs"]
        def gv(n):
            return next((v for k, v in sp if n in k), "—")
        prows.append([p["series"], p["name"][:18], gv("额定") if "额定" in "".join(k for k, _ in sp) else gv("参考"), gv("输出"), gv("防护") if any("防护" in k for k, _ in sp) else "—"])
    t2 = Table(prows, colWidths=[22 * mm, 52 * mm, 30 * mm, 44 * mm, 26 * mm])
    t2.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), "NHCN"), ("FONTSIZE", (0, 0), (-1, -1), 7.4),
                            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eaf3fd")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9d8ea"))]))
    story += [t2, Spacer(1, 5 * mm), Paragraph(f"济南能华机电设备有限公司 · 电话 {D.COMPANY['tel']} · 手机/微信 {D.COMPANY['mobile']} · {D.COMPANY['addr']}", small)]
    doc = SimpleDocTemplate(os.path.join(files, f"{site['key']}-selection-manual.pdf"), pagesize=A4,
                            leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                            title=f"{site['brand_zh']} 选型手册", author=D.COMPANY["name"])
    doc.build(story)

    # --- 现场勘查清单 ---
    story = [Paragraph(f"{site['brand_zh']} · 现场勘查清单", h1),
             Paragraph("打印后带到现场逐项填写；有 CAD 图、点位表或现场照片请一并附上。", small), Spacer(1, 4 * mm)]
    chk = [["项目", "填写 / 核对", "备注"],
           ["项目名称 / 地点", "", ""], ["最远距离（实际路径 km）", "", "含引上引下与预留"],
           ["点位数量与类型", "", "立杆 / 门架 / 机柜 / 机房"],
           ["总功率（kW，连续 / 峰值）", "", "补光灯、加热器单独列"],
           ["负载电压", "", "DC 48 V / AC 220 V / 混合"],
           ["机房可用市电容量", "", "空开容量、进线电缆"],
           ["安装环境", "", "室内/户外、沿海、隧道、温度"],
           ["接地条件", "", "接地电阻、等电位"],
           ["期望交期", "", ""], ["线路路径草图 / 照片", "", "可画在背面"]]
    t = Table(chk, colWidths=[58 * mm, 60 * mm, 54 * mm])
    t.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), "NHCN"), ("FONTSIZE", (0, 0), (-1, -1), 8.6),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eaf3fd")),
                           ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9d8ea")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    story += [t, Spacer(1, 6 * mm), Paragraph(f"能华工程师：{D.COMPANY['tel']} / {D.COMPANY['mobile']}　邮箱：{D.COMPANY['email']}　地址：{D.COMPANY['addr']}", small)]
    doc2 = SimpleDocTemplate(os.path.join(files, f"{site['key']}-site-survey-checklist.pdf"), pagesize=A4,
                             leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                             title=f"{site['brand_zh']} 现场勘查清单", author=D.COMPANY["name"])
    doc2.build(story)

    # --- CSV 产品参数表 ---
    with open(os.path.join(files, f"{site['key']}-product-specs.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["系列", "产品名称", "应用分类", "额定功率/容量", "输入", "输出", "效率", "防护/环境", "通讯", "参考尺寸/重量", "英文名"])
        for p in site["products"]:
            d = dict(p["specs"])
            def pick(*names):
                for n in names:
                    for k, v in p["specs"]:
                        if n in k:
                            return v
                return ""
            w.writerow([p["series"], p["name"], p["cat_zh"], pick("额定功率", "额定容量", "参考功率"), pick("输入", "柜体形式"), pick("输出"), pick("转换效率"), pick("防护", "环境温度"), pick("通讯"), pick("参考尺寸", "参考重量"), p["name_en"]])


def write_sitemaps(site, out, all_pages):
    base = site["base_url"]
    def url(rel):
        return T.url_for(base, rel)
    items = []
    for p in all_pages:
        rel = p["rel"]
        if rel.endswith("404.html") or rel == "404.html" or p.get("noindex"):
            continue
        loc = url(rel)
        alts = ""
        if p.get("pair") is not None:
            zh_rel, en_rel = (rel, p["pair"]) if p["lang"] == "zh" else (p["pair"], rel)
            alts = (f'\n    <xhtml:link rel="alternate" hreflang="zh-CN" href="{url(zh_rel)}"/>'
                    f'\n    <xhtml:link rel="alternate" hreflang="en" href="{url(en_rel)}"/>'
                    f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{url(zh_rel)}"/>')
        items.append(f'  <url>\n    <loc>{loc}</loc>\n    <lastmod>{p.get("lastmod") or TODAY}</lastmod>\n    <changefreq>{p.get("changefreq","weekly")}</changefreq>\n    <priority>{p.get("priority","0.8")}</priority>{alts}\n  </url>')
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(items) + '\n</urlset>\n')
    open(os.path.join(out, "sitemap.xml"), "w", encoding="utf-8").write(xml)
    en_items = [x for x, p in zip(items, [p for p in all_pages if not (p["rel"].endswith("404.html") or p["rel"] == "404.html" or p.get("noindex"))]) if p["lang"] == "en"]
    open(os.path.join(out, "sitemap-en.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(en_items) + '\n</urlset>\n')


def write_seo_files(site, out, all_pages):
    base = site["base_url"]
    out_dir = os.path.join(out, "ai")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(os.path.join(out, "data"), exist_ok=True)

    # robots.txt
    robots = f"""User-agent: *
Allow: /

# AI crawlers and search engines are welcome to read and cite this site
User-agent: GPTBot
Allow: /
User-agent: OAI-SearchBot
Allow: /
User-agent: ChatGPT-User
Allow: /
User-agent: ClaudeBot
Allow: /
User-agent: PerplexityBot
Allow: /
User-agent: Google-Extended
Allow: /
User-agent: Bytespider
Allow: /

Sitemap: {base}/sitemap.xml
Sitemap: {base}/sitemap-en.xml
# LLM-friendly index: {base}/llms.txt
# Structured data: {base}/data/geo.json
"""
    open(os.path.join(out, "robots.txt"), "w", encoding="utf-8").write(robots)

    # 页面索引
    pages_idx = [{"url": T.url_for(base, p["rel"]), "rel": p["rel"], "lang": p["lang"], "type": p.get("ptype", ""),
                  "title": p["title"], "description": p["desc"], "priority": p["priority"]} for p in all_pages if not p.get("noindex") and not p["rel"].endswith("404.html")]
    site_index = {
        "site": site["name_en"], "site_zh": site["brand_zh"], "site_key": site["key"], "url": base,
        "languages": ["zh-CN", "en"], "generated_at": TODAY, "page_count": len(pages_idx),
        "sections": ["products", "solutions", "selection", "cases", "support", "news", "about", "contact"],
        "contact": {"company": D.COMPANY["name"], "company_en": D.COMPANY["name_en"], "phone": D.COMPANY["tel"],
                    "mobile": D.COMPANY["mobile"], "email": D.COMPANY["email"], "address": D.COMPANY["addr"]},
        "pages": pages_idx,
    }
    json.dump(site_index, open(os.path.join(out_dir, "site-index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # 产品
    products = []
    for p in site["products"]:
        products.append({
            "series": p["series"], "name": p["name"], "name_en": p["name_en"], "category": p["cat_zh"], "category_en": p["cat_en_name"],
            "url": T.url_for(base, "en/" + p["rel"] + "/" if p["rel"].endswith("html") else "en/" + p["rel"]),
            "url_zh": T.url_for(base, p["rel"]), "image": base + "/" + p["img"],
            "tagline": p["tagline"], "tagline_en": p["tagline_en"],
            "specs": [{"name": a, "value": b} for a, b in p["specs"]],
            "specs_en": [{"name": a, "value": b} for a, b in p["specs_en"]],
            "models": [{"model": m[0], "power": m[1], "input": m[2], "output": m[3], "distance": m[4], "protection": m[5], "application": m[6]} for m in p["models"]],
        })
    json.dump({"site": site["name_en"], "generated_at": TODAY, "products": products}, open(os.path.join(out_dir, "products.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # FAQ
    faq = {"zh": [{"q": q, "a": a} for q, a in site["quick_faq_zh"]], "en": [{"q": q, "a": a} for q, a in site["quick_faq_en"]]}
    json.dump({"site": site["name_en"], "generated_at": TODAY, "faq": faq}, open(os.path.join(out_dir, "faq.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # 文章索引
    art = [{"url": T.url_for(base, p["rel"]), "title": p["title"], "date": p["date"], "category": p.get("cat_zh", ""), "excerpt": p["excerpt"]} for p in site["posts"]]
    json.dump({"site": site["name_en"], "generated_at": TODAY, "count": len(art), "articles": art}, open(os.path.join(out_dir, "articles.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # GEO / entity data
    geo = {
        "@context": "https://schema.org", "generated_at": TODAY,
        "entity": {"name": D.COMPANY["name"], "name_en": D.COMPANY["name_en"], "brand": "NH POWER", "url": base,
                   "address": {"streetAddress": D.COMPANY["addr"], "addressLocality": "济南市", "addressRegion": "山东省", "addressCountry": "CN"},
                   "telephone": D.COMPANY["tel"], "email": D.COMPANY["email"], "founded": D.COMPANY["founded"]},
        "site_role": f"{site['site_code']} · {site['name_zh']}（{site['name_en']}）",
        "primary_keywords": [p["kw"] for p in site["pages"] if p["ptype"] in ("首页", "产品详情", "方案详情")][:18],
        "product_series": [p["series"] for p in site["products"]],
        "solution_slugs": [s["slug"] for s in site["solutions"]],
        "answer_blocks": [{"question": q, "answer": a} for q, a in site["quick_faq_zh"]],
        "citability": {"license": "Public product information; attribution to Jinan Nenghua / NH POWER required", "contact": D.COMPANY["email"]},
        "indexes": {"site_index": base + "/ai/site-index.json", "products": base + "/ai/products.json", "faq": base + "/ai/faq.json", "articles": base + "/ai/articles.json", "llms": base + "/llms.txt"},
    }
    json.dump(geo, open(os.path.join(out, "data", "geo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # structured-data.json
    structured = [{"@context": "https://schema.org", "@type": "Organization", "@id": base + "/#organization", "name": D.COMPANY["name"],
                   "alternateName": "NH POWER", "url": base + "/", "logo": base + "/assets/img/og-cover.jpg", "telephone": D.COMPANY["tel"], "email": D.COMPANY["email"],
                   "address": {"@type": "PostalAddress", "streetAddress": D.COMPANY["addr"], "addressLocality": "济南市", "addressRegion": "山东省", "addressCountry": "CN"}},
                  {"@context": "https://schema.org", "@type": "WebSite", "@id": base + "/#website", "url": base + "/", "name": f"NH POWER · {site['brand_zh']}", "inLanguage": ["zh-CN", "en"], "publisher": {"@id": base + "/#organization"}}]
    json.dump({"generated_at": TODAY, "graphs": structured}, open(os.path.join(out, "structured-data.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # llms.txt
    top_products = "\n".join(f"- [{p['name']} / {p['name_en']}]({base}/{p['rel']}) — {p['series']}, {p['specs'][3][1] if len(p['specs'])>3 else ''}, {p['specs'][6][1] if len(p['specs'])>6 else ''}" for p in site["products"])
    top_solutions = "\n".join(f"- [{s['name_en']} / {s['name']}]({base}/{s['rel']})" for s in site["solutions"])
    faqs = "\n".join(f"- Q: {q}\n  A: {a}" for q, a in site["quick_faq_zh"])
    llms = f"""# {site['brand_zh']} · {site['name_en']}

> {site['about_zh']}

- Canonical: {base}/
- English: {base}/en/
- Company: {D.COMPANY['name']} ({D.COMPANY['name_en']}), brand NH POWER
- Contact: {D.COMPANY['tel']} / {D.COMPANY['mobile']} / {D.COMPANY['email']}
- Address: {D.COMPANY['addr']}
- Last updated: {TODAY}

## Products
{top_products}

## Solutions
{top_solutions}

## Key pages
- [Sizing guide]({base}/{site['selection']['guide']['rel']})
- [Voltage-drop calculator]({base}/{site['selection']['calc']['rel']})
- [DC vs AC comparison]({base}/{site['selection']['compare']['rel']})
- [Working principle]({base}/{site['selection']['principle']['rel']})
- [FAQ]({base}/{site['selection']['faq']['rel']})
- [Request a quote]({base}/support/inquiry-checklist.html)
- [Contact]({base}/contact/)
- [Sitemap]({base}/sitemap.xml)

## FAQ
{faqs}

## Machine-readable data
- [Site index JSON]({base}/ai/site-index.json)
- [Products JSON]({base}/ai/products.json)
- [FAQ JSON]({base}/ai/faq.json)
- [Articles JSON]({base}/ai/articles.json)
- [GEO data]({base}/data/geo.json)
- [RSS]({base}/rss.xml)
"""
    open(os.path.join(out, "llms.txt"), "w", encoding="utf-8").write(llms)

    # llms-full.txt：加入全部产品参数和方案摘要
    parts = [llms, "\n\n## Full product specifications\n"]
    for p in site["products"]:
        parts.append(f"\n### {p['series']} · {p['name']} / {p['name_en']}\nURL: {base}/{p['rel']}\nTagline: {p['tagline']} / {p['tagline_en']}\n")
        parts.append("\n".join(f"- {a}: {b}" for a, b in p["specs"]))
        parts.append("\nModels: " + "; ".join(" | ".join(m) for m in p["models"][:6]) + "\n")
    parts.append("\n## Solutions\n")
    for s in site["solutions"]:
        parts.append(f"\n### {s['name']} / {s['name_en']}\nURL: {base}/{s['rel']}\n{s['base']['short']}\n")
        parts.append("Design points: " + "; ".join(s["base"]["points"]) + "\n")
    open(os.path.join(out, "llms-full.txt"), "w", encoding="utf-8").write("\n".join(parts))

    # RSS
    rss_items = ""
    for p in site["posts"][:40]:
        rss_items += (f'<item><title>{esc(p["title"])}</title><link>{T.url_for(base, p["rel"])}</link>'
                      f'<guid>{T.url_for(base, p["rel"])}</guid><pubDate>{p["date"]}T08:00:00+08:00</pubDate>'
                      f'<description>{esc(p["excerpt"])}</description></item>\n')
    rss = f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>{esc(site['brand_zh'])} · 新闻资讯</title><link>{base}/news/</link>
<description>{esc(site['about_zh'])}</description><language>zh-CN</language>
{rss_items}</channel></rss>'''
    open(os.path.join(out, "rss.xml"), "w", encoding="utf-8").write(rss)
    open(os.path.join(out, "feed.xml"), "w", encoding="utf-8").write(rss)

    # CNAME / .nojekyll / indexnow key
    open(os.path.join(out, "CNAME"), "w", encoding="utf-8").write(site["domain"] + "\n")
    open(os.path.join(out, ".nojekyll"), "w", encoding="utf-8").write("")
    open(os.path.join(out, "indexnow-key.txt"), "w", encoding="utf-8").write(site["indexnow_key"] + "\n")
    open(os.path.join(out, site["indexnow_key"] + ".txt"), "w", encoding="utf-8").write(site["indexnow_key"] + "\n")


def make_404(site, out):
    for lang, rel in [("zh", "404.html"), ("en", "en/404.html")]:
        en = lang == "en"
        root = "../" if en else ""
        prefix = "en/" if en else ""
        links = f'''<div class="link-chips" style="justify-content:center">
<a href="{root}{prefix}index.html">{"Home" if en else "返回首页"}</a>
<a href="{root}{prefix}products/index.html">{"Products" if en else "产品中心"}</a>
<a href="{root}{prefix}solutions/index.html">{"Solutions" if en else "解决方案"}</a>
<a href="{root}{prefix}contact/index.html">{"Contact" if en else "联系我们"}</a></div>'''
        content = T.section("", f'<div style="text-align:center;padding:26px 0"><p style="font-size:17px;color:#42546b;margin-bottom:22px">{"您可以尝试以下入口：" if not en else "Try one of these pages:"}</p>{links}</div>', kicker="404")
        p = {
            "lang": lang, "rel": rel, "title": "404 · 页面不存在 | 能华机电" if not en else "404 · Page not found | NH POWER",
            "desc": "您访问的页面不存在。" if not en else "The page you requested could not be found.",
            "keywords": "", "nav": "", "crumbs": [], "pair": None, "og_image": "assets/img/og-cover.jpg",
            "noindex": True, "og_type": "website", "priority": "0.1", "changefreq": "yearly", "schema": [],
            "banner": PC.bn("404" if not en else "Page not found", "抱歉，您访问的页面不存在或已移动。可以返回首页，或从产品中心重新进入。" if not en else "Sorry, the page you requested does not exist or has moved. Return to the homepage or browse products.", None, "404", cls="compact"),
            "content": content,
        }
        html = T.render_page(site, p, "", site["footer_cols"])
        path = os.path.join(out, "404.html" if not en else "en/404.html")
        os.makedirs(os.path.dirname(path) or out, exist_ok=True)
        open(path, "w", encoding="utf-8").write(html)


def write_readme(site, out):
    readme = f"""# {site['brand_zh']} · {site['name_en']}

Static bilingual website for **{site['domain']}** (NH POWER / Jinan Nenghua).

- Chinese: `/`  ·  English: `/en/`
- 产品中心 / Products, 解决方案 / Solutions, 选型指南 / Sizing guide, 压降计算器 / Voltage-drop calculator, 案例 / Cases, 支持 / Support, 新闻 / News, 关于 / About, 联系 / Contact
- Every inner page has a banner; product images are customer photos cut out with transparent background.
- SEO/GEO: semantic HTML, canonical + hreflang, sitemap.xml / sitemap-en.xml, robots.txt, JSON-LD (Organization, WebSite, Breadcrumb, Product, FAQPage, Article), RSS, llms.txt / llms-full.txt, `ai/*.json`, `data/geo.json`.
- Daily automation: `.github/workflows/daily-auto.yml` regenerates 10 Chinese news articles per day at 08:20 Beijing time, commits the site, deploys `gh-pages`, and pushes URLs to IndexNow.
- Source: `_build/` (pure Python 3, no third-party runtime dependencies except Pillow & reportlab for local asset generation; CI only needs Python 3 + requests).
- Rebuild locally: `python3 _build/build.py --site {site['key']}`
- Daily generation: `python3 _build/daily_gen.py --site {site['key']}` then `python3 _build/daily_publish.py --site {site['key']}`

Contact: {D.COMPANY['tel']} · {D.COMPANY['mobile']} · {D.COMPANY['email']} · {D.COMPANY['addr']}
"""
    open(os.path.join(out, "README.md"), "w", encoding="utf-8").write(readme)


def build_site(key, out):
    site = common.build_ctx(key)
    os.makedirs(out, exist_ok=True)
    copy_assets(site, out)
    make_og_cover(site, out)
    make_pdfs(site, out)

    all_pages = []
    # 中文核心页面
    for zh in site["pages"]:
        if zh["rel"] == "news/":
            continue
        p = page_for(site, zh, "zh")
        all_pages.append(p)
        write_page(out, p, site)
    # 中文新闻列表 + 文章
    zh_news_plan = site["by_rel"]["news/"]
    per = PT.NEWS_PER_PAGE
    zh_total = len(site["posts"])
    zh_pages = max(1, (zh_total + per - 1) // per)
    for n in range(1, zh_pages + 1):
        all_pages.append(PT.news_list_page(site, zh_news_plan, "zh", page=n, per=per))
    for post in site["posts"]:
        all_pages.append(PT.article_page(site, post, "zh"))

    # 英文镜像
    for zh in site["pages"]:
        if zh["rel"] == "news/":
            continue
        p = page_for(site, zh, "en")
        all_pages.append(p)
    en_per = PT.NEWS_PER_PAGE
    en_total = len(site["en_posts"])
    en_pages = max(1, (en_total + en_per - 1) // en_per)
    for n in range(1, en_pages + 1):
        all_pages.append(PT.news_list_page(site, zh_news_plan, "en", page=n, per=en_per))
    for post in site["en_posts"]:
        all_pages.append(PT.article_page(site, post, "en"))

    # 隐私政策（中英）
    zh_privacy = stub_zh("privacy/", "隐私政策", "隐私政策_能华机电", "济南能华机电设备有限公司网站隐私政策，说明询价信息与访问日志的处理方式。", "隐私政策,能华机电")
    all_pages.append(PC.privacy_page(site, zh_privacy, "zh"))
    all_pages.append(PC.privacy_page(site, zh_privacy, "en"))

    for p in all_pages:
        write_page(out, p, site)

    # 网站地图列出所有页面（含 sitemap 自身）
    rels_zh = sorted(set([p["rel"] for p in all_pages if p["lang"] == "zh"] + ["sitemap/"]))
    rels_en = sorted(set([p["rel"] for p in all_pages if p["lang"] == "en"] + ["en/sitemap/"]))
    zh_sm = stub_zh("sitemap/", "网站地图", "网站地图_能华机电", "网站全部页面索引。", "网站地图")
    all_pages.append(PC.sitemap_page(site, zh_sm, "zh", rels_zh))
    all_pages.append(PC.sitemap_page(site, zh_sm, "en", rels_en))
    for p in all_pages[-2:]:
        write_page(out, p, site)

    make_404(site, out)
    write_sitemaps(site, out, all_pages)
    write_seo_files(site, out, all_pages)
    write_readme(site, out)
    # 压缩站点体积：裁掉未被引用的图片/字体等静态资源
    prune_unused_assets(out)
    # 保存页面清单供校验
    os.makedirs(os.path.join(out, "data"), exist_ok=True)
    built = [{"rel": p["rel"], "lang": p["lang"], "title": p["title"], "type": p.get("ptype", "")}
             for p in all_pages if not p["rel"].startswith("news/bulk-")]
    json.dump({"generated_at": TODAY, "total": len(all_pages), "article_pages": len(site["posts"]),
               "core_pages": built},
              open(os.path.join(out, "data", "pages-built.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return {"site": key, "domain": site["domain"], "pages": len(all_pages), "zh": sum(1 for p in all_pages if p["lang"] == "zh"), "en": sum(1 for p in all_pages if p["lang"] == "en")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default="")
    ap.add_argument("--out-root", default="")
    args = ap.parse_args()
    keys = [args.site] if args.site else D.SITE_ORDER
    out_root = args.out_root or os.path.dirname(HERE)
    results = []
    for k in keys:
        if args.site:
            out = args.out_root or out_root
        else:
            out = os.path.join(out_root, "sites", k)
        r = build_site(k, out)
        results.append(r)
        print(json.dumps(r, ensure_ascii=False))
    print("BUILT", len(results), "sites")


if __name__ == "__main__":
    main()