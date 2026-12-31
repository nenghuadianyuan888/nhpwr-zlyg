# -*- coding: utf-8 -*-
"""页面骨架、Banner、面包屑、页脚、客服浮窗与 JSON-LD（套用 szwinline 版式）。"""
import json
import re
from html import escape

import site_defs as D
from icons import icon

C = D.COMPANY


def tpl(route):
    """在 f-string 中安全输出 {{route}} 占位符。"""
    return "{{" + str(route) + "}}"


def esc(s):
    return escape(str(s), quote=True)


def enc_mail(s):
    """数字实体编码邮箱：避免 Cloudflare Email Obfuscation 把 mailto 改写为 /cdn-cgi/l/email-protection 断链。"""
    return ''.join(f'&#{ord(c)};' for c in str(s))


def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + '</script>'


def href(root, target):
    if target is None:
        return '#'
    target = target.lstrip('/')
    if target == '':
        return root + 'index.html'
    if target.endswith('/'):
        return root + target + 'index.html'
    return root + target


def url_for(base_url, rel):
    rel = (rel or '').lstrip('/')
    if rel == '':
        return base_url + '/'
    if rel.endswith('/'):
        return base_url + '/' + rel
    return base_url + '/' + rel


def resolve_refs(html, root):
    def repl(m):
        v = m.group(1).strip()
        if v == '':
            return href(root, '')
        if v.startswith(('http://', 'https://', 'mailto:', 'tel:', '#')):
            return v
        if (v.startswith('assets/') or v.startswith('ai/') or v.startswith('data/')
                or v in ('llms.txt', 'llms-full.txt', 'robots.txt', 'sitemap.xml', 'rss.xml')):
            return root + v
        return href(root, v)
    return re.sub(r'\{\{([^}]*)\}}', repl, html)


# ---------------------------------------------------------------------------
# 内容组件
# ---------------------------------------------------------------------------
def section(title, inner, sub='', kicker='', alt=False, center=False, cls='', sid=''):
    classes = 'section' + (' alt' if alt else '') + (' center-head' if center else '') + (' ' + cls if cls else '')
    sid_attr = f' id="{sid}"' if sid else ''
    head = ''
    if title or kicker or sub:
        head = '<div class="section-head">'
        if kicker:
            head += f'<div class="kicker">{kicker}</div>'
        if title:
            head += f'<h2>{title}</h2>'
        if sub:
            head += f'<p class="section-sub">{sub}</p>'
        head += '</div>'
    return f'<section class="{classes}"{sid_attr}><div class="container">{head}{inner}</div></section>'


def btn(label, route, style='primary'):
    return f'<a class="btn btn-{style}" href="{{{{{route}}}}}">{label}</a>'


def text_link(label, route):
    return f'<a class="text-link" href="{{{{{route}}}}}">{label} {icon("arrow", "ico ico-sm")}</a>'


def cta(title, text, buttons=None, lang='zh'):
    if buttons is None:
        buttons = ([('获取选型方案', 'support/inquiry-checklist.html', 'primary'), ('拨打 0531-68684888', 'tel:0531-68684888', 'ghost-light')]
                   if lang == 'zh' else
                   [('Get a sizing proposal', 'en/support/inquiry-checklist.html', 'primary'), ('Call 0531-68684888', 'tel:0531-68684888', 'ghost-light')])
    btns = ''
    for b in buttons:
        label, route = b[0], b[1]
        style = b[2] if len(b) > 2 else 'primary'
        if route.startswith('tel:') or route.startswith('mailto:'):
            btns += f'<a class="btn btn-{style}" href="{route}">{label}</a>'
        else:
            btns += btn(label, route, style)
    return (f'<section class="cta-band"><div class="container cta-inner">'
            f'<div class="cta-copy"><h2>{title}</h2><p>{text}</p></div>'
            f'<div class="cta-actions">{btns}</div></div></section>')


def cards_grid(items, cols=3, cls=''):
    return f'<div class="card-grid cols-{cols} {cls}">' + ''.join(items) + '</div>'


def icon_card(ico, title, text, route=None, label_zh='了解更多', label_en='Learn more', lang='zh', accent=False):
    cta_html = ''
    if route:
        label = label_zh if lang == 'zh' else label_en
        cta_html = f'<a class="text-link" href="{{{{{route}}}}}">{label} {icon("arrow", "ico ico-sm")}</a>'
    return (f'<article class="icon-card{" accent" if accent else ""}">'
            f'<div class="ico-badge">{icon(ico, "ico")}</div>'
            f'<h3>{title}</h3><p>{text}</p>{cta_html}</article>')


def product_card(p, route, lang='zh'):
    name = p['name'] if lang == 'zh' else p['name_en']
    tag = p['tagline'] if lang == 'zh' else p['tagline_en']
    if len(tag) > 76:
        tag = tag[:74].rstrip('，, ') + ('…' if lang == 'zh' else '…')
    more = '查看详情' if lang == 'zh' else 'View details'
    sub = p['series']
    if lang == 'zh' and len(p.get('specs', [])) > 2:
        sub += ' · ' + p['specs'][2][1].replace('DC ', '').split('（')[0]
    img = D.CUT[D.PRODUCT_IMG[p['id']]]
    return (f'<article class="product-card"><a class="pc-img" href="{{{{{route}}}}}">'
            f'<img src="{{{{{img}}}}}" alt="{esc(name)}" loading="lazy" width="480" height="420"></a>'
            f'<div class="pc-body"><div class="pc-sub">{esc(sub)}</div><h3><a href="{{{{{route}}}}}">{esc(name)}</a></h3>'
            f'<p>{esc(tag)}</p><div class="pc-foot"><a class="text-link" href="{{{{{route}}}}}">{more} {icon("arrow", "ico ico-sm")}</a></div></div></article>')


def data_table(headers, rows, cls=''):
    th = ''.join(f'<th>{esc(h)}</th>' for h in headers)
    body = ''
    for r in rows:
        body += '<tr>' + ''.join(f'<td>{c if isinstance(c, str) and c.startswith("<") else esc(c)}</td>' for c in r) + '</tr>'
    return f'<div class="table-wrap"><table class="data-table {cls}"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def spec_table(rows, lang='zh'):
    head = ('参数', '规格') if lang == 'zh' else ('Parameter', 'Specification')
    return data_table(list(head), [[a, b] for a, b in rows])


def faq_list(items, lang='zh', open_first=False):
    out = ''
    for i, (q, a) in enumerate(items):
        op = ' open' if (open_first and i == 0) else ''
        out += (f'<details class="faq-item"{op}><summary>{q}</summary><div class="faq-a">{a}</div></details>')
    return f'<div class="faq-list">' + out + '</div>'


def faq_schema(items, lang='zh'):
    qs = []
    for q, a in items:
        text = re.sub(r'<[^>]+>', '', a).replace('&nbsp;', ' ').strip()
        qs.append({'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': text}})
    return {'@context': 'https://schema.org', '@type': 'FAQPage',
            'inLanguage': 'zh-CN' if lang == 'zh' else 'en', 'mainEntity': qs}


def steps(items, lang='zh'):
    out = ''
    for i, item in enumerate(items):
        if len(item) == 3:
            no, t, d = item
        else:
            t, d = item
            no = f"{i + 1:02d}"
        out += f'<div class="step"><div class="step-no">{no}</div><h3>{t}</h3><p>{d}</p></div>'
    return f'<div class="steps-grid cols-{min(len(items), 5)}">{out}</div>'


def flow(parts, lang='zh'):
    """横向系统链路图（纯 HTML/SVG 风格），parts: [(title, sub)]"""
    out = ''
    for i, (t, s) in enumerate(parts):
        if i:
            out += '<div class="flow-arrow" aria-hidden="true">→</div>'
        out += f'<div class="flow-node"><strong>{t}</strong><span>{s}</span></div>'
    return f'<div class="flow-strip">' + out + '</div>'


def lead(text):
    return f'<p class="page-lead">{text}</p>'


def notice(text, kind='info'):
    ico = 'check-simple' if kind == 'ok' else 'target'
    return f'<div class="notice notice-{kind}">{icon(ico, "ico notice-ico")}<div>{text}</div></div>'


# ---------------------------------------------------------------------------
# 页头 / banner / 面包屑 / 页脚 / 浮窗
# ---------------------------------------------------------------------------
def logo_svg(site, light=False):
    c1 = '#ffffff' if light else '#1860B2'
    c2 = '#8fc6ff' if light else '#2f7ad6'
    c3 = '#ffffff' if light else '#0d3b6e'
    c5 = '#a9c6e8' if light else '#5c7fa6'
    sub = 'REMOTE POWER SYSTEMS'
    return (
        f'<svg class="logo-svg" viewBox="0 0 236 48" role="img" aria-label="NH POWER 能华机电 {esc(site["name_en"])}">'
        f'<text x="0" y="27" font-family="Arial, Helvetica, sans-serif" font-weight="900" font-style="italic" font-size="27" fill="{c1}">NH<tspan fill="{c2}">POWER</tspan></text>'
        f'<line x1="151" y1="4" x2="151" y2="31" stroke="{c5}" stroke-width="1.4"/>'
        f'<text x="160" y="25" font-family="\'Noto Sans SC\',\'Microsoft YaHei\',sans-serif" font-weight="700" font-size="19" fill="{c3}">能华机电</text>'
        f'<text x="0" y="43" font-family="Arial, Helvetica, sans-serif" font-weight="600" font-size="8.3" letter-spacing="1.45" fill="{c5}">{sub}</text>'
        '</svg>'
    )


NAV = [
    ('home', '首页', 'Home', ''),
    ('products', '产品中心', 'Products', 'products/'),
    ('solutions', '解决方案', 'Solutions', 'solutions/'),
    ('selection', '选型与计算', 'Sizing & Tools', 'selection/guide.html'),
    ('cases', '案例中心', 'Cases', 'cases/'),
    ('support', '服务支持', 'Support', 'support/downloads.html'),
    ('news', '新闻资讯', 'News', 'news/'),
    ('about', '关于我们', 'About', 'about/'),
    ('contact', '联系我们', 'Contact', 'contact/'),
]


def render_header(site, lang, active, root, lang_href):
    links = ''
    for key, zh, en, route in NAV:
        label = zh if lang == 'zh' else en
        r = '' if key == 'home' else (route if lang == 'zh' else 'en/' + route)
        cls = ' active' if active == key else ''
        links += f'<a class="nav-link{cls}" href="{href(root, r)}">{label}</a>'
    lang_label = 'EN' if lang == 'zh' else '中文'
    lang_aria = 'Switch to English' if lang == 'zh' else '切换到中文'
    skip = '跳到主要内容' if lang == 'zh' else 'Skip to main content'
    home_route = '' if lang == 'zh' else 'en/'
    return f'''
<a class="skip-link" href="#main">{skip}</a>
<header class="site-header" id="siteHeader">
  <div class="header-accent"></div>
  <div class="container header-inner">
    <a class="logo" href="{href(root, home_route)}" aria-label="{C['name']} NH POWER">{logo_svg(site)}</a>
    <nav class="main-nav" id="mainNav" aria-label="{'主导航' if lang == 'zh' else 'Main navigation'}">
      {links}
      <a class="nav-link lang-link" href="{lang_href}" hreflang="{'en' if lang == 'zh' else 'zh-CN'}" aria-label="{lang_aria}"><span class="lang-globe">{icon("globe", "ico ico-sm")}</span>{lang_label}</a>
    </nav>
    <button class="nav-toggle" id="navToggle" aria-label="{'打开导航菜单' if lang == 'zh' else 'Open menu'}" aria-expanded="false" aria-controls="mainNav">
      <span></span><span></span><span></span>
    </button>
  </div>
</header>'''


def render_banner(page, site, root):
    b = page.get('banner') or {}
    lang = page['lang']
    title = b.get('title') or page.get('h1') or page.get('title', '').split('_')[0]
    sub = b.get('sub', '')
    kicker = b.get('kicker', '')
    bg = b.get('bg', 'assets/img/bg/bg-banner.jpg')
    imgs = b.get('imgs') or []
    cls = b.get('class', '')
    imgs_html = ''
    if imgs:
        imgs_html = '<div class="banner-product">' + ''.join(
            f'<img src="{root}{i}" alt="{esc(b.get("img_alt", title))}" width="220" height="220">' for i in imgs) + '</div>'
    sub_html = f'<p>{sub}</p>' if sub else ''
    kicker_html = f'<div class="banner-kicker">{kicker}</div>' if kicker else ''
    if lang == 'en':
        cls += ' banner-en'
    return f'''
<section class="page-banner {cls}" aria-label="{esc(title)}">
  <div class="banner-bg" style="background-image:url('{root}{bg}')"></div>
  <div class="container banner-inner">
    <div class="banner-copy">{kicker_html}<h1>{title}</h1>{sub_html}</div>
    {imgs_html}
  </div>
</section>'''


def render_breadcrumb(page, root, site):
    crumbs = page.get('crumbs') or []
    if page.get('rel') in ('', 'en/'):
        return ''
    lang = page['lang']
    home_route = '' if lang == 'zh' else 'en/'
    items = [f'<a class="crumb-home" href="{href(root, home_route)}" aria-label="{"首页" if lang == "zh" else "Home"}">{icon("home", "ico ico-sm")}</a>']
    for c in crumbs:
        label, route = c[0], c[1]
        if route:
            r = route if lang == 'zh' else ('en/' + route.lstrip('/'))
            items.append(f'<span class="crumb-sep">›</span><a href="{href(root, r)}">{label}</a>')
        else:
            items.append(f'<span class="crumb-sep">›</span><span class="crumb-current" aria-current="page">{label}</span>')
    if not crumbs:
        items.append(f'<span class="crumb-sep">›</span><span class="crumb-current">{page.get("crumb_title", "")}</span>')
    return f'<nav class="crumb" aria-label="{"面包屑" if lang == "zh" else "Breadcrumb"}"><div class="container crumb-inner">{"".join(items)}</div></nav>'


def render_footer(page, site, root, footer_cols):
    lang = page['lang']
    cols = footer_cols[lang]
    col_html = ''
    for title, links in cols:
        lis = ''
        for t, r in links:
            if lang == 'en' and r and not r.startswith(('http', 'tel:', 'mailto:')):
                r = 'en/' + r.lstrip('/')
            lis += f'<li><a href="{href(root, r)}">{t}</a></li>'
        col_html += f'<div class="f-col"><h4>{title}</h4><ul>{lis}</ul></div>'
    if lang == 'zh':
        contact_rows = f'''
          <li>{icon("pin", "ico ico-sm")}<span>{C['addr']}</span></li>
          <li>{icon("phone", "ico ico-sm")}<span>电话：<a href="tel:{C['tel']}">{C['tel']}</a><br>手机/微信：<a href="tel:{C['mobile']}">{C['mobile_disp']}</a></span></li>
          <li>{icon("mail", "ico ico-sm")}<span><a href="mailto:{enc_mail(C['email'])}">{enc_mail(C['email'])}</a></span></li>'''
        qr_cap = '客服微信 · 扫码咨询'
        index_title = 'AI / GEO / SEO 数据索引'
        index_text = '本网站提供语义化 HTML、Schema.org / JSON-LD 结构化数据、llms.txt 与公开 JSON 数据索引，便于 Google、Bing、百度及 AI 搜索检索与引用。'
        copyright_text = f'© 2026 {C["name"]} 版权所有'
        links_bottom = [('隐私政策', 'privacy/'), ('网站地图', 'sitemap/'), ('联系我们', 'contact/'), ('在线询价', 'support/inquiry-checklist.html')]
        icp = 'ICP备案号：以工信部公示为准'
        slogan = site.get('footer_slogan_zh') or f'{site["short"]} · 远供电源成套设备与选型支持'
    else:
        contact_rows = f'''
          <li>{icon("pin", "ico ico-sm")}<span>{C['addr_en']}</span></li>
          <li>{icon("phone", "ico ico-sm")}<span>Tel: <a href="tel:{C['tel']}">{C['tel']}</a><br>Mobile / WeChat: <a href="tel:{C['mobile']}">{C['mobile_disp_en']}</a></span></li>
          <li>{icon("mail", "ico ico-sm")}<span><a href="mailto:{enc_mail(C['email'])}">{enc_mail(C['email'])}</a></span></li>'''
        qr_cap = 'WeChat · Scan to chat'
        index_title = 'AI / GEO / SEO Data Index'
        index_text = 'This site provides semantic HTML, Schema.org / JSON-LD structured data, llms.txt and open JSON data indexes for Google, Bing, Baidu and AI search engines to retrieve and cite.'
        copyright_text = f'© 2026 {C["name_en"]} All rights reserved.'
        links_bottom = [('Privacy Policy', 'privacy/'), ('Site Map', 'sitemap/'), ('Contact', 'contact/'), ('Request a Quote', 'support/inquiry-checklist.html')]
        icp = 'ICP filing number to be confirmed'
        slogan = site.get('footer_slogan_en') or f'{site["short_en"]} · remote power supply systems and sizing support'
    bottom_links = ' · '.join(f'<a href="{href(root, ("en/" + r.lstrip("/")) if (lang == "en" and not r.startswith(("http", "tel:", "mailto:"))) else r)}">{t}</a>' for t, r in links_bottom)
    idx_links = [('llms.txt', 'llms.txt'), ('site-index.json', 'ai/site-index.json'), ('products.json', 'ai/products.json'),
                 ('faq.json', 'ai/faq.json'), ('geo.json', 'data/geo.json'), ('sitemap.xml', 'sitemap.xml'),
                 ('rss.xml', 'rss.xml'), ('robots.txt', 'robots.txt')]
    idx_html = ''.join(f'<a href="{href(root, r)}">{t}</a>' for t, r in idx_links)
    footer_home = '' if lang == 'zh' else 'en/'
    return f'''
<footer class="site-footer">
  <div class="container footer-main">
    <div class="f-brand">
      <a class="f-logo" href="{href(root, footer_home)}" aria-label="{C['name']}">{logo_svg(site, light=True)}</a>
      <p class="f-slogan">{slogan}</p>
      <ul class="f-contact">{contact_rows}</ul>
    </div>
    <div class="f-cols">{col_html}</div>
    <div class="f-qr">
      <img src="{root}assets/img/wechat-qr.jpg" alt="{'能华机电客服微信二维码' if lang == 'zh' else 'WeChat QR code'}" width="128" height="132" loading="lazy">
      <span>{qr_cap}</span>
    </div>
  </div>
  <div class="seo-index">
    <div class="container">
      <div class="seo-index-head"><span class="seo-badge">AI</span><span class="seo-badge">GEO</span><span class="seo-badge">SEO</span><strong>{index_title}</strong></div>
      <div class="seo-index-links">{idx_html}</div>
      <p>{index_text}</p>
    </div>
  </div>
  <div class="footer-bottom">
    <div class="container fb-inner">
      <span>{copyright_text}</span>
      <span class="fb-links">{bottom_links}</span>
      <span class="fb-icp">{icp}</span>
    </div>
  </div>
</footer>'''


def render_float_widget(site, lang, root):
    t = {
        'tab': '在线咨询' if lang == 'zh' else 'Chat',
        'title': '联系能华机电' if lang == 'zh' else 'Contact NH POWER',
        'sub': '工作日 2 小时内响应' if lang == 'zh' else 'Reply within 2 business hours',
        'tel_label': '服务热线' if lang == 'zh' else 'Service hotline',
        'mob_label': '手机 / 微信' if lang == 'zh' else 'Mobile / WeChat',
        'wa_label': 'WhatsApp',
        'mail_label': '邮箱' if lang == 'zh' else 'Email',
        'qr_cap': '微信扫码 · 选型工程师' if lang == 'zh' else 'Scan WeChat · Sizing engineer',
        'quote': '在线询价' if lang == 'zh' else 'Request a Quote',
        'close': '关闭' if lang == 'zh' else 'Close',
    }
    quote = 'support/inquiry-checklist.html' if lang == 'zh' else 'en/support/inquiry-checklist.html'
    return f'''
<div class="float-consult" id="floatConsult">
  <button class="float-tab" id="floatTab" type="button" aria-expanded="false" aria-controls="floatPanel" aria-label="{t['title']}">
    {icon("chat", "ico float-ico")}<span class="float-tab-text">{t['tab']}</span><span class="float-tab-phone">{C['mobile_disp'] if lang == "zh" else C['mobile_disp_en']}</span>
  </button>
  <div class="float-panel" id="floatPanel" role="dialog" aria-modal="false" aria-label="{t['title']}">
    <div class="fp-head"><div><strong>{t['title']}</strong><span>{t['sub']}</span></div>
      <button class="fp-close" id="floatClose" type="button" aria-label="{t['close']}">×</button></div>
    <div class="fp-body">
      <div class="fp-rows">
        <a class="fp-row" href="tel:{C['mobile']}">{icon("phone", "ico ico-sm")}<div><small>{t['mob_label']}</small><b>{C['mobile_disp'] if lang == "zh" else C['mobile_disp_en']}</b></div></a>
        <a class="fp-row" href="tel:{C['tel']}">{icon("headset", "ico ico-sm")}<div><small>{t['tel_label']}</small><b>{C['tel']}</b></div></a>
        <a class="fp-row" href="{C['whatsapp_url']}" target="_blank" rel="noopener">{icon("whatsapp", "ico ico-sm")}<div><small>{t['wa_label']}</small><b>{C['whatsapp']}</b></div></a>
        <a class="fp-row" href="mailto:{enc_mail(C['email'])}">{icon("mail", "ico ico-sm")}<div><small>{t['mail_label']}</small><b>{enc_mail(C['email'])}</b></div></a>
      </div>
      <div class="fp-qr"><img src="{root}assets/img/wechat-qr.jpg" alt="{'能华机电客服微信二维码' if lang == 'zh' else 'WeChat QR code'}" width="132" height="136" loading="lazy"><span>{t['qr_cap']}</span></div>
      <a class="btn btn-primary fp-btn" href="{href(root, quote)}">{t['quote']}</a>
    </div>
  </div>
  <button class="float-top" id="floatTop" type="button" aria-label="{'回到顶部' if lang == 'zh' else 'Back to top'}">↑</button>
</div>'''


# ---------------------------------------------------------------------------
# 结构化数据与整页渲染
# ---------------------------------------------------------------------------
def base_schema(site):
    base = site['base_url']
    org = {
        '@context': 'https://schema.org', '@type': 'Organization',
        '@id': base + '/#organization', 'name': C['name'], 'alternateName': 'NH POWER',
        'url': base + '/', 'logo': base + '/assets/img/og-cover.jpg',
        'telephone': C['tel'], 'email': C['email'],
        'address': {'@type': 'PostalAddress', 'streetAddress': C['addr'], 'addressLocality': '济南市', 'addressRegion': '山东省', 'addressCountry': 'CN'},
        'contactPoint': [
            {'@type': 'ContactPoint', 'telephone': C['tel'], 'contactType': 'sales', 'areaServed': 'CN', 'availableLanguage': ['zh-CN']},
            {'@type': 'ContactPoint', 'telephone': C['mobile'], 'contactType': 'sales', 'areaServed': 'Worldwide', 'availableLanguage': ['en', 'zh-CN'], 'description': 'WhatsApp / WeChat'},
        ],
    }
    website = {
        '@context': 'https://schema.org', '@type': 'WebSite', '@id': base + '/#website',
        'url': base + '/', 'name': f'NH POWER 能华机电 · {site["short"]}', 'inLanguage': ['zh-CN', 'en'],
        'publisher': {'@id': base + '/#organization'},
        'potentialAction': {'@type': 'SearchAction', 'target': base + '/sitemap/', 'query-input': 'required name=query'},
    }
    return [org, website]


def breadcrumb_schema(site, page):
    base = site['base_url']
    crumbs = page.get('crumbs') or []
    items = [{'@type': 'ListItem', 'position': 1, 'name': '首页' if page['lang'] == 'zh' else 'Home', 'item': base + '/' if page['lang'] == 'zh' else base + '/en/'}]
    pos = 2
    for label, route in crumbs:
        if route:
            r = route if page['lang'] == 'zh' else 'en/' + route.lstrip('/')
            items.append({'@type': 'ListItem', 'position': pos, 'name': label, 'item': url_for(base, r)})
        else:
            items.append({'@type': 'ListItem', 'position': pos, 'name': label, 'item': url_for(base, page['rel'])})
        pos += 1
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': items}


def render_page(site, page, root, footer_cols):
    lang = page['lang']
    rel = page['rel']
    out_file = 'index.html' if rel == '' else (rel + 'index.html' if rel.endswith('/') else rel)
    depth = out_file.count('/')
    root = '../' * depth
    html_lang = 'zh-CN' if lang == 'zh' else 'en'
    canonical = url_for(site['base_url'], rel)
    pair = page.get('pair')
    alt_links = ''
    if pair is not None:
        zh_rel, en_rel = (rel, pair) if lang == 'zh' else (pair, rel)
        alt_links = (f'\n<link rel="alternate" hreflang="zh-CN" href="{url_for(site["base_url"], zh_rel)}">'
                     f'\n<link rel="alternate" hreflang="en" href="{url_for(site["base_url"], en_rel)}">'
                     f'\n<link rel="alternate" hreflang="x-default" href="{url_for(site["base_url"], zh_rel)}">')
    if lang == 'zh':
        lang_href = href(root, pair) if pair is not None else href(root, 'en/')
    else:
        lang_href = href(root, pair) if pair is not None else href(root, '')

    schemas = base_schema(site)
    if rel not in ('', 'en/'):
        schemas.append(breadcrumb_schema(site, page))
    schemas.extend(page.get('schema') or [])
    schema_html = '\n'.join(jsonld(s) for s in schemas)

    title = page['title']
    desc = page['desc']
    keywords = page.get('keywords', '')
    content = resolve_refs(page['content'], root)
    header = render_header(site, lang, page.get('nav', ''), root, lang_href)
    banner = render_banner(page, site, root) if page.get('banner') else ''
    crumb = render_breadcrumb(page, root, site)
    footer = render_footer(page, site, root, footer_cols)
    widget = resolve_refs(render_float_widget(site, lang, root), root)
    og_image = site['base_url'] + '/' + page.get('og_image', 'assets/img/og-cover.jpg')
    kw = f'\n<meta name="keywords" content="{esc(keywords)}">' if keywords else ''
    robots = 'noindex,follow' if page.get('noindex') else 'index,follow,max-image-preview:large'
    return f'''<!DOCTYPE html>
<html lang="{html_lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">{kw}
<meta name="robots" content="{robots}">
<link rel="canonical" href="{canonical}">{alt_links}
<meta property="og:type" content="{'article' if page.get('og_type') == 'article' else 'website'}">
<meta property="og:site_name" content="{C['name']} | NH POWER">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og_image}">
<meta property="og:locale" content="{'zh_CN' if lang == 'zh' else 'en_US'}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#006ef1">
<meta name="msvalidate.01" content="6AD877B328987A6992A62F83A4A03260">
<link rel="icon" href="{root}assets/img/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{root}assets/css/style.css">
<link rel="stylesheet" href="{root}assets/css/sct.css">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": canonical, "description": desc, "inLanguage": html_lang, "isPartOf": {"@id": site['base_url'] + '/#website'}, "about": {"@id": site['base_url'] + '/#organization'}, "primaryImageOfPage": og_image}, ensure_ascii=False, separators=(',', ':'))}</script>
{schema_html}
</head>
<body class="lang-{lang} site-{site['key']}">
{header}
<main id="main">
{banner}
{crumb}
{content}
</main>
{footer}
{widget}
<script src="{root}assets/js/main.js" defer></script>
</body>
</html>
'''