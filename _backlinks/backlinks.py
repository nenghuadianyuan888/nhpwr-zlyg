# -*- coding: utf-8 -*-
"""能华能华直流远供电源站（https://zlyg.nhpwr.com）免登录目录站外链发布器。

设计（复用脉冲电源站 maichongdy 已验证的免登录外链流程，并按用户要求尽量扩大目录站数量）：
  - 专用提交器 5 个：TerraLink / MeWebLink / ChipJourney / Zearches / DevElif。
  - 扩展免登录目录站池（见 TARGETS 中 kind=generic 的条目）：通过通用 HTTP 表单映射自动提交，
    无验证码/无密码字段的目录站直接填表提交；遇验证码、登录、付费或无表单自动标记 skipped。
  - 每个目录站、每个网站只提交一次，状态持久化在 _backlinks/logs/backlinks_state.json。
  - 每天定时任务按队列顺序推进，直到本次成功提交达到 --limit 个（skipped/failed 不占额度）；
    全部跑完后安全空跑，不重复提交。
  - 新增目录站时，在 TARGETS 中追加一项即可扩展（generic 通用或实现专用 submit 函数）。

用法：
  python3 _backlinks/backlinks.py --limit 1             # 每日定时任务：提交 1 个待办目录站
  python3 _backlinks/backlinks.py --limit 0             # 提交所有待办目录站
  python3 _backlinks/backlinks.py --site terralink      # 只处理指定目录站
  python3 _backlinks/backlinks.py --dry-run --limit 0   # 只校验文案与队列，不发请求
  python3 _backlinks/backlinks.py --retry-failed        # 允许重试此前 failed 的站点
"""
import argparse
import datetime
import html
import json
import os
import re
import sys
import time
import urllib.parse

import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATE_PATH = os.path.join(HERE, "logs", "backlinks_state.json")

SITE_URL = "https://zlyg.nhpwr.com/"
SITE_HOST = "zlyg.nhpwr.com"
EMAIL = "18766446695@163.com"

TITLE = "Nenghua DC Remote Power Supply"
DESC = (
    "Nenghua DC remote power supply steps 380 V mains up to a 400-1500 V DC bus and delivers power 3-20 km to cameras, ETC gantries, 5G sites and tunnels, then steps down to DC 48 V or AC 220 V."
)
FULL = (
    "Jinan Nenghua Mechanical & Electrical Equipment Co., Ltd. designs and manufactures DC remote power supply systems in Jinan, China. A head-end power generator steps 380 V mains up to a 400-1500 V DC bus, delivers it over cable for 3-20 km to scattered loads, and remote terminals or intelligent conversion cabinets provide DC 48 V or AC 220 V at the point of use. Eleven devices across four categories cover head-end generators, modular racks, isolation converters, remote terminals, terminal conversion cabinets and outdoor power cabinets. The website explains voltage-drop and cable sizing, compares models with full parameter tables, provides a voltage-drop calculator and selection guide, and includes application notes for highways, tunnels, 5G base stations, ports, islands and security monitoring. Engineers can read bilingual technical articles, check FAQ answers and send distance, load and terminal voltage for a configuration and quotation."
)
FEATURES = "\n".join([
    "Head-end generators, isolation converters, remote terminals and outdoor cabinets",
    "400-1500 V DC bus over 3-20 km with voltage-drop and cable sizing guidance",
    "Eleven models across four categories with full parameter tables",
    "Voltage-drop calculator, selection guide and highway, tunnel and 5G application notes",
    "Bilingual Chinese and English technical articles with an online inquiry form",
])
AUDIENCE = (
    "Telecom operators, highway and tunnel integrators, security monitoring contractors and power engineers designing supplies for scattered or unmanned sites."
)
USE_CASE = (
    "An engineer enters the farthest distance, total load, terminal voltage and installation environment, checks voltage drop and cable size, compares head-end and terminal models, reads application notes and sends an inquiry for a configuration and quote."
)
DIFFERENTIATOR = (
    "The site is dedicated to DC remote power supply, with voltage-drop based sizing, published parameter tables for eleven devices, a cable sizing calculator and bilingual application notes from the manufacturer."
)
LANGUAGES = ["English", "Chinese (Simplified)"]

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)
HEADERS = {
    "User-Agent": UA,
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

TARGETS = [
    {"key": "terralink", "name": "TerraLink", "home": "https://rjcwild.xyz/", "kind": "custom"},
    {"key": "meweblink", "name": "MeWebLink", "home": "https://meweblink.com/", "kind": "custom"},
    {"key": "chipjourney", "name": "ChipJourney", "home": "https://chipjourney.com/directory/", "kind": "custom"},
    {"key": "zearches", "name": "Zearches", "home": "https://zearches.com/", "kind": "custom"},
    {"key": "develif", "name": "DevElif", "home": "https://develif.com/", "kind": "custom"},
    {"key": "morefunz", "name": "MoreFunz", "target": "https://morefunz.com/submit-url", "kind": "generic", "field_map": {"site": "{TITLE}", "siteurl": "{SITE_URL}", "description": "{DESC}", "name": "Nenghua Power Supply", "email": "{EMAIL}"}},
    {"key": "gainweb", "name": "GainWeb", "target": "https://gainweb.org/submit.php", "kind": "generic"},
    {"key": "dir_dir", "name": "D-I-R Directory", "target": "https://d-i-r.com/submit.php", "kind": "generic"},
    {"key": "247webdirectory", "name": "247WebDirectory", "target": "https://www.247webdirectory.com/submit", "kind": "generic"},
    {"key": "qkeen", "name": "Qkeen", "target": "https://qkeen.com/add-free-classified-ad", "kind": "generic"},
    {"key": "linkwith", "name": "LinkWith", "target": "https://linkwith.us/submit-website", "kind": "generic"},
    {"key": "suchnase", "name": "suchnase.de", "target": "https://suchnase.de/cgi-bin/add.cgi", "kind": "generic"},
    {"key": "seolisting", "name": "SEOLISTING", "target": "https://seolisting.io/add-listing", "kind": "generic"},
    {"key": "katalog6f", "name": "Katalog 6f", "target": "http://www-katalog.6f.sk/pridat_stranku/", "kind": "generic"},
    {"key": "blogosphere", "name": "Blogosphere", "target": "https://text.blogosphere.app/submit.html", "kind": "generic"},
    {"key": "mwmbl", "name": "Mwmbl", "target": "https://mwmbl.org/domain-submissions", "kind": "generic"},
    {"key": "gofindyou", "name": "Go-FindYou.de", "target": "https://www.go-findyou.de/eintrag-einreichen", "kind": "generic"},
    {"key": "freeseolink", "name": "FreeSeoLink.org", "target": "https://www.freeseolink.org/submit.php", "kind": "generic"},
    {"key": "lemon", "name": "Lemon Directory", "target": "http://www.lemon-directory.com/submit.php", "kind": "generic"},
    {"key": "redlinker", "name": "Red Linker", "target": "http://www.redlinker.com/submit.php", "kind": "generic"},
    {"key": "alivelinks", "name": "Alive Links", "target": "http://www.alivelinks.org/submit.php", "kind": "generic"},
    {"key": "kizex", "name": "Kizex", "target": "https://www.kizex.com/submit.php", "kind": "generic"},
    {"key": "poordirectory", "name": "Poor Directory", "target": "https://www.poordirectory.com/submit.php", "kind": "generic"},
    {"key": "bluesparkle", "name": "Blue Sparkle Directory", "target": "https://www.bluesparkledirectory.com/submit.php", "kind": "generic"},
    {"key": "royaldirectory", "name": "Royal Directory", "target": "https://www.royaldirectory.biz/submit.php", "kind": "generic"},
    {"key": "sublimelink", "name": "Sublime Link", "target": "http://www.sublimelink.org/submit.php", "kind": "generic"},
    {"key": "bluebook", "name": "BlueBook Directory", "target": "https://www.bluebook-directory.com/submit.php", "kind": "generic"},
    {"key": "sitepromotion", "name": "SitePromotionDirectory", "target": "https://www.sitepromotiondirectory.com/submit.php", "kind": "generic"},
    {"key": "greylinker", "name": "Grey Linker", "target": "http://www.greylinker.com/submit.php", "kind": "generic"},
    {"key": "caida", "name": "Caida", "target": "https://caida.eu/submit.php", "kind": "generic"},
    {"key": "targetlink", "name": "Target Link", "target": "http://www.targetlink.biz/submit.php", "kind": "generic"},
    {"key": "uniquelisting", "name": "Unique Listing", "target": "https://www.uniquelisting.com/submit.php", "kind": "generic"},
    {"key": "blackgreen", "name": "Black Green Directory", "target": "https://www.blackgreendirectory.com/submit.php", "kind": "generic"},
    {"key": "directory9", "name": "Directory 9", "target": "https://www.directory9.biz/submit.php", "kind": "generic"},
    {"key": "ultimatedir", "name": "Ultimate Dir", "target": "https://www.ultimatedir.com/submit.php", "kind": "generic"},
    {"key": "prolink", "name": "Pro Link Directory", "target": "https://www.prolinkdirectory.com/submit.php", "kind": "generic"},
    {"key": "trafficdirectory", "name": "Traffic Directory", "target": "https://www.trafficdirectory.org/submit.php", "kind": "generic"},
    {"key": "familydir", "name": "Family Dir", "target": "https://www.familydir.com/submit.php", "kind": "generic"},
    {"key": "yellowlinker", "name": "Yellow Linker", "target": "http://www.yellowlinker.com/submit.php", "kind": "generic"},
    {"key": "redditdirectory", "name": "Reddit Directory", "target": "https://www.reddit-directory.com/submit.php", "kind": "generic"},
    {"key": "activewebdir", "name": "Active Web Dir", "target": "https://www.activewebdir.com/submit.html", "kind": "generic"},
    {"key": "ilink", "name": "iLink Directory", "target": "https://www.ilinkdirectory.com/submit.html", "kind": "generic"},
    {"key": "qualitylinks", "name": "Quality Links Dir", "target": "https://www.qualitylinksdir.com/submit.html", "kind": "generic"},
    {"key": "elitedir", "name": "Elite Dir", "target": "https://www.elitedir.com/submit-a-listing.html", "kind": "generic"},
    {"key": "ayroo", "name": "Ayroo", "target": "https://www.ayroo.com/submit-a-listing/", "kind": "generic"},
    {"key": "acedir", "name": "Ace Dir", "target": "https://www.acedir.com/submit-a-listing/", "kind": "generic"},
    {"key": "primelinks", "name": "Prime Links Directory", "target": "https://www.primelinksdirectory.com/submit-a-link.html", "kind": "generic"},
    {"key": "apexdir", "name": "Apex Dir", "target": "https://www.apexdir.com/submit.html", "kind": "generic"},
    {"key": "bh_a2place_com", "name": "a2place.com", "target": "https://a2place.com/submit", "kind": "generic"},
    {"key": "bh_reliancedir_com", "name": "reliancedir.com", "target": "https://reliancedir.com", "kind": "generic"},
    {"key": "bh_linkforce_info", "name": "linkforce.info", "target": "https://linkforce.info", "kind": "generic"},
    {"key": "bh_seooptimizationdirectory_com", "name": "seooptimizationdirectory.com", "target": "https://seooptimizationdirectory.com/submit", "kind": "generic"},
    {"key": "bh_rakcha_com", "name": "rakcha.com", "target": "http://www.rakcha.com/new-links.html", "kind": "generic"},
    {"key": "bh_worldsiteindex_com", "name": "worldsiteindex.com", "target": "https://www.worldsiteindex.com/index.php?a=0", "kind": "generic"},
    {"key": "bh_pr3plus_com", "name": "pr3plus.com", "target": "https://pr3plus.com/listing-options/", "kind": "generic"},
    {"key": "bh_thefreewebsitedirectory_co_uk", "name": "thefreewebsitedirectory.co.uk", "target": "https://thefreewebsitedirectory.co.uk", "kind": "generic"},
    {"key": "bh_linkcentre_com", "name": "linkcentre.com", "target": "https://www.linkcentre.com/addurl/", "kind": "generic"},
    {"key": "bh_jayde_com", "name": "jayde.com", "target": "https://www.jayde.com/submit.html", "kind": "generic"},
    {"key": "bh_mediafiredirectlink_com", "name": "mediafiredirectlink.com", "target": "https://mediafiredirectlink.com/submit", "kind": "generic"},
    {"key": "bh_suggest_link_net", "name": "suggest-link.net", "target": "https://suggest-link.net", "kind": "generic"},
    {"key": "bh_monsterlinkdirectory_com", "name": "monsterlinkdirectory.com", "target": "https://monsterlinkdirectory.com", "kind": "generic"},
    {"key": "bh_activdirectory_net", "name": "activdirectory.net", "target": "https://activdirectory.net/submit", "kind": "generic"},
    {"key": "bh_simple_directory_net", "name": "simple-directory.net", "target": "https://www.simple-directory.net/how_to_submit.htm", "kind": "generic"},
    {"key": "bh_global_weblinks_com", "name": "global-weblinks.com", "target": "https://www.global-weblinks.com/addlink.asp", "kind": "generic"},
    {"key": "bh_seo_friend_com", "name": "seo-friend.com", "target": "https://seo-friend.com", "kind": "generic"},
    {"key": "bh_myseodirectory_info", "name": "myseodirectory.info", "target": "https://myseodirectory.info", "kind": "generic"},
    {"key": "bh_viesearch_com", "name": "viesearch.com", "target": "https://viesearch.com/submit", "kind": "generic"},
    {"key": "bh_freeonlinesubmitdirectory_com", "name": "freeonlinesubmitdirectory.com", "target": "https://freeonlinesubmitdirectory.com/", "kind": "generic"},
    {"key": "bh_bestdirectory4you_com", "name": "bestdirectory4you.com", "target": "http://www.bestdirectory4you.com/submit.php", "kind": "generic"},
    {"key": "bh_rdirectory_net", "name": "rdirectory.net", "target": "https://rdirectory.net", "kind": "generic"},
    {"key": "bh_exampledir_com", "name": "exampledir.com", "target": "https://exampledir.com/submit", "kind": "generic"},
    {"key": "bh_submitdirectory_org", "name": "submitdirectory.org", "target": "https://submitdirectory.org/", "kind": "generic"},
    {"key": "bh_ezilon_com", "name": "ezilon.com", "target": "https://www.ezilon.com/general_url_submission.htm", "kind": "generic"},
    {"key": "bh_ebay_dir_com", "name": "ebay-dir.com", "target": "https://ebay-dir.com/submit", "kind": "generic"},
    {"key": "bh_upsdirectory_com", "name": "upsdirectory.com", "target": "https://upsdirectory.com/submit", "kind": "generic"},
    {"key": "bh_syndirectory_com", "name": "syndirectory.com", "target": "https://syndirectory.com", "kind": "generic"},
    {"key": "bh_smoothdirectory_com", "name": "smoothdirectory.com", "target": "https://smoothdirectory.com", "kind": "generic"},
    {"key": "bh_splashdirectory_com", "name": "splashdirectory.com", "target": "https://splashdirectory.com", "kind": "generic"},
    {"key": "bh_sitedirectory_biz", "name": "sitedirectory.biz", "target": "https://www.sitedirectory.biz/post-place-2/", "kind": "generic"},
    {"key": "bh_one_sublime_directory_com", "name": "one-sublime-directory.com", "target": "https://one-sublime-directory.com/submit", "kind": "generic"},
    {"key": "bh_tkdirectory_com", "name": "tkdirectory.com", "target": "https://tkdirectory.com", "kind": "generic"},
    {"key": "bh_linkate_net", "name": "linkate.net", "target": "https://linkate.net", "kind": "generic"},
    {"key": "bh_gimpsy_com", "name": "gimpsy.com", "target": "https://gimpsy.com/plan", "kind": "generic"},
    {"key": "bh_afunnydir_com", "name": "afunnydir.com", "target": "http://www.afunnydir.com/", "kind": "generic"},
    {"key": "bh_authorizeddir_com", "name": "authorizeddir.com", "target": "http://www.authorizeddir.com/submit", "kind": "generic"},
    {"key": "bh_exactseek_com", "name": "exactseek.com", "target": "https://www.exactseek.com/add.html", "kind": "generic"},
    {"key": "bh_linksider_com", "name": "linksider.com", "target": "https://linksider.com", "kind": "generic"},
    {"key": "bh_the_free_directory_co_uk", "name": "the-free-directory.co.uk", "target": "https://the-free-directory.co.uk/submit", "kind": "generic"},
    {"key": "bh_justanotherdirectory_com", "name": "justanotherdirectory.com", "target": "https://justanotherdirectory.com", "kind": "generic"},
    {"key": "bh_goaldir_com", "name": "goaldir.com", "target": "https://goaldir.com", "kind": "generic"},
    {"key": "bh_incrawler_com", "name": "incrawler.com", "target": "https://incrawler.com/cgi-bin/dir/addurl.cgi", "kind": "generic"},
    {"key": "bh_abstractdirectory_net", "name": "abstractdirectory.net", "target": "https://abstractdirectory.net/submit", "kind": "generic"},
    {"key": "bh_sitedir_net", "name": "sitedir.net", "target": "https://sitedir.net", "kind": "generic"},
    {"key": "bh_directorycritic_com", "name": "directorycritic.com", "target": "https://directorycritic.com/add.php", "kind": "generic"},
    {"key": "bh_acedirectory_org", "name": "acedirectory.org", "target": "https://www.acedirectory.org/", "kind": "generic"},
    {"key": "bh_01webdirectory_com", "name": "01webdirectory.com", "target": "https://www.01webdirectory.com/submitguide.aspx", "kind": "generic"},
    {"key": "bh_directory4_org", "name": "directory4.org", "target": "https://directory4.org/submit", "kind": "generic"},
]

def now_iso():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(timespec="seconds")


def load_state(path):
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                state = json.load(f)
            if isinstance(state, dict) and isinstance(state.get("targets"), dict):
                return state
        except Exception:
            pass
    return {"updated_at": None, "last_run": None, "targets": {}}


def save_state(path, state):
    state["updated_at"] = now_iso()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def visible_text(resp):
    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return re.sub(r"\s+", " ", soup.get_text(" ", strip=True))


def short(s, n=280):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s[:n]


def find_error(text):
    """只匹配强错误短语，避免目录站页脚里的 anti-spam / already listed? 等通用文案误判。"""
    low = text.lower()
    patterns = [
        "invalid url", "invalid website", "please enter a valid", "not a valid url",
        "submission failed", "submission rejected", "security check failed",
        "are you a bot", "too many requests", "rate limit exceeded",
        "already listed:", "this site is already listed", "already submitted:",
    ]
    for p in patterns:
        if p in low:
            return p
    return ""


def dom_errors(resp):
    """提取服务端校验错误提示（空字段错误占位不算）。"""
    try:
        soup = BeautifulSoup(resp.text, "html.parser")
    except Exception:
        return ""
    msgs = []
    for el in soup.select("[role=alert], .field-error, .cj-field-error, .form-error, .alert-danger, .error-message, .flash-error"):
        t = re.sub(r"\s+", " ", el.get_text(" ", strip=True))
        if t and len(t) >= 3:
            msgs.append(t)
    return short(" | ".join(msgs), 240)


def find_success(text):
    low = text.lower()
    for p in ["thank you for submitting", "thank you for your submission", "submission received",
              "submitted successfully", "successfully submitted", "added successfully",
              "listed successfully", "is now listed", "pending review", "awaiting review",
              "under review", "has been received"]:
        if p in low:
            return p
    return ""


def collect_languages(soup):
    vals = set()
    for inp in soup.find_all("input", {"name": "language_choices[]"}):
        if inp.get("value"):
            vals.add(inp.get("value"))
    return [x for x in LANGUAGES if x in vals]


def common_payload(url):
    return {
        "url": url,
        "title": TITLE,
        "description": DESC,
        "full_description": FULL,
        "features": FEATURES,
        "audience": AUDIENCE,
        "use_case": USE_CASE,
        "differentiator": DIFFERENTIATOR,
        "pricing": "contact",
        "access": "none",
        "contact_email": EMAIL,
    }


def validate_copy():
    checks = [
        ("TITLE", TITLE, 2, 30),
        ("DESC", DESC, 50, 250),
        ("FULL", FULL, 300, 1000),
        ("FEATURES", FEATURES, 100, 640),
        ("AUDIENCE", AUDIENCE, 30, 200),
        ("USE_CASE", USE_CASE, 60, 260),
        ("DIFFERENTIATOR", DIFFERENTIATOR, 25, 280),
    ]
    for name, val, lo, hi in checks:
        if not (lo <= len(val) <= hi):
            raise ValueError("%s length %d outside %d-%d" % (name, len(val), lo, hi))
    lines = FEATURES.splitlines()
    if not (3 <= len(lines) <= 5):
        raise ValueError("FEATURES must have 3-5 lines")
    for line in lines:
        if not (10 <= len(line) <= 120):
            raise ValueError("feature line length %d outside 10-120: %s" % (len(line), line))


# ---------------------------------------------------------------------------
# Each submit_* returns a dict with status:
#   published | submitted | awaiting_email | failed
# ---------------------------------------------------------------------------

def submit_terralink(timeout=40):
    url = "https://rjcwild.xyz/add.php"
    s = requests.Session()
    s.headers.update(HEADERS)
    s.headers.update({"Origin": "https://rjcwild.xyz", "Referer": url})
    r = s.get(url, timeout=timeout)
    if r.status_code != 200:
        return {"status": "failed", "http": r.status_code, "detail": "GET add.php failed"}
    data = {
        "url": SITE_URL,
        "category_id": "12",  # Machinery & Plant
        "title": TITLE,
        "description": DESC,
        "email": EMAIL,
    }
    r2 = s.post(url, data=data, timeout=timeout, allow_redirects=True)
    text = visible_text(r2)
    detail = short(text)
    # Check the public listing as the authoritative verification.
    verify_url = "https://rjcwild.xyz/sites/%s" % SITE_HOST
    try:
        rv = s.get(verify_url, timeout=timeout)
        if rv.status_code == 200 and SITE_HOST in rv.text:
            return {"status": "published", "url": verify_url, "http": r2.status_code, "detail": "listing verified"}
    except Exception:
        pass
    err = dom_errors(r2) or find_error(text)
    if err:
        return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": err}
    if find_success(text):
        return {"status": "submitted", "http": r2.status_code, "url": r2.url, "detail": detail}
    return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": detail}


def submit_meweblink(timeout=40):
    url = "https://meweblink.com/submit/"
    s = requests.Session()
    s.headers.update(HEADERS)
    s.headers.update({"Origin": "https://meweblink.com", "Referer": url})
    r = s.get(url, timeout=timeout)
    if r.status_code != 200:
        return {"status": "failed", "http": r.status_code, "detail": "GET submit page failed"}
    soup = BeautifulSoup(r.text, "html.parser")
    csrf_el = soup.find("input", {"name": "csrf"})
    if not csrf_el:
        return {"status": "failed", "detail": "csrf input not found"}
    data = common_payload(SITE_URL)
    data.update({
        "csrf": csrf_el.get("value", ""),
        "title": TITLE,
        "category_id": "2",  # Technology
        "website_type": "business",
        "region": "Worldwide",
        "language_choices[]": collect_languages(soup) or LANGUAGES,
        "social_links": "",
        "company_website": "",
    })
    time.sleep(3)
    r2 = s.post(url, data=data, timeout=timeout, allow_redirects=True)
    text = visible_text(r2)
    final = r2.url
    detail = short(text)
    m = re.search(r'href="(/site/[^"]*%s[^"]*)"' % re.escape(SITE_HOST.replace(".", "-")), r2.text, re.I)
    if not m:
        m = re.search(r'href="(/site/[^"]+)"', r2.text, re.I)
    if not m:
        m2 = re.search(r'href="(https?://meweblink\.com/site/[^"]+)"', r2.text, re.I)
        if m2:
            return {"status": "published", "url": html.unescape(m2.group(1)), "http": r2.status_code, "detail": detail}
    if "/site/" in final:
        return {"status": "published", "url": final, "http": r2.status_code, "detail": detail}
    if m:
        return {"status": "published", "url": urllib.parse.urljoin("https://meweblink.com", html.unescape(m.group(1))),
                "http": r2.status_code, "detail": detail}
    if "submission-success" in final or "now listed" in text.lower() or "now in the directory" in text.lower():
        # Confirmation page did not expose the listing link; verify via public directory search.
        try:
            rq = s.get("https://meweblink.com/directory/", params={"q": SITE_HOST.split(".")[0]}, timeout=timeout)
            ms = re.search(r'href="(/site/[^"]+)"', rq.text, re.I)
            if ms:
                return {"status": "published",
                        "url": urllib.parse.urljoin("https://meweblink.com", html.unescape(ms.group(1))),
                        "http": r2.status_code, "detail": "listing verified"}
        except Exception:
            pass
        return {"status": "submitted", "http": r2.status_code, "url": final, "detail": detail}
    err = dom_errors(r2) or find_error(text)
    if err:
        return {"status": "failed", "http": r2.status_code, "url": final, "detail": err}
    if find_success(text):
        return {"status": "submitted", "http": r2.status_code, "url": final, "detail": detail}
    if r2.status_code < 400 and "submit" not in final.rstrip("/").split("/")[-1]:
        return {"status": "submitted", "http": r2.status_code, "url": final, "detail": detail}
    return {"status": "failed", "http": r2.status_code, "url": final, "detail": detail}


def submit_chipjourney(timeout=40):
    url = "https://chipjourney.com/directory/submit/"
    s = requests.Session()
    s.headers.update(HEADERS)
    s.headers.update({"Origin": "https://chipjourney.com", "Referer": url})
    r = s.get(url, timeout=timeout)
    if r.status_code != 200:
        return {"status": "failed", "http": r.status_code, "detail": "GET submit page failed"}
    soup = BeautifulSoup(r.text, "html.parser")
    csrf_el = soup.find("input", {"name": "csrf"})
    if not csrf_el:
        return {"status": "failed", "detail": "csrf input not found"}
    data = common_payload(SITE_URL)
    data.update({
        "csrf": csrf_el.get("value", ""),
        "website_company": "",  # honeypot, must stay empty
        "title": TITLE,
        "category": "technology",
        "website_type": "business",
        "region": "Worldwide",
        "language_choices[]": collect_languages(soup) or LANGUAGES,
        "social_links": "",
        "agree": "yes",
    })
    time.sleep(4)
    r2 = s.post(url, data=data, timeout=timeout, allow_redirects=True)
    text = visible_text(r2)
    detail = short(text)
    err = dom_errors(r2) or find_error(text)
    if err:
        return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": err}
    m = re.search(r'href="(/directory/[^"]+)"', r2.text, re.I)
    if m and "submit" not in m.group(1):
        return {"status": "published", "url": urllib.parse.urljoin("https://chipjourney.com", html.unescape(m.group(1))),
                "http": r2.status_code, "detail": detail}
    if find_success(text):
        return {"status": "submitted", "http": r2.status_code, "url": r2.url, "detail": detail}
    return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": detail}


def submit_zearches(timeout=40):
    url = "https://zearches.com/submit-website-free.php"
    s = requests.Session()
    s.headers.update(HEADERS)
    s.headers.update({"Origin": "https://zearches.com", "Referer": url})
    r = s.get(url, timeout=timeout)
    if r.status_code != 200:
        return {"status": "failed", "http": r.status_code, "detail": "GET submit page failed"}
    soup = BeautifulSoup(r.text, "html.parser")
    csrf_el = soup.find("input", {"name": "csrf_token"})
    started_el = soup.find("input", {"name": "form_started_at"})
    origin_el = soup.find("input", {"name": "form_origin"})
    if not csrf_el or not started_el:
        return {"status": "failed", "detail": "csrf_token/form_started_at not found"}
    data = common_payload(SITE_URL)
    data.update({
        "csrf_token": csrf_el.get("value", ""),
        "form_started_at": started_el.get("value", ""),
        "form_origin": origin_el.get("value", "submit-page") if origin_el else "submit-page",
        "title": TITLE,
        "directory": "business-company",
        "website_type": "business",
        "service_area": "Worldwide",
        "language_choices[]": collect_languages(soup) or LANGUAGES,
        "social_links": "",
        "website": "",  # honeypot, must stay empty
    })
    time.sleep(6)
    r2 = s.post("https://zearches.com/submit.php", data=data, timeout=timeout, allow_redirects=True)
    text = visible_text(r2)
    low = text.lower()
    detail = short(text)
    if "booking.php" in r2.url.lower():
        return {"status": "awaiting_email", "http": r2.status_code, "url": r2.url,
                "detail": "已提交表单并发送邮箱验证码，Zearches 需在 booking.php 验证邮箱并选档期后才会发布；请查收 " + EMAIL + " 邮件完成验证"}
    err = dom_errors(r2) or find_error(text)
    if err:
        return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": err}
    if find_success(text):
        return {"status": "submitted", "http": r2.status_code, "url": r2.url, "detail": detail}
    return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": detail}


def submit_develif(timeout=40):
    url = "https://develif.com/api/submit"
    payload = {
        "url": SITE_URL,
        "email": EMAIL,
        "name": TITLE,
        "description": DESC,
        "category": "Technology & Software",
        "locale": "en",
    }
    s = requests.Session()
    s.headers.update(HEADERS)
    s.headers.update({
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": "https://develif.com",
        "Referer": "https://develif.com/add",
    })
    try:
        r = s.post(url, data=json.dumps(payload), timeout=timeout)
    except Exception as e:
        return {"status": "failed", "detail": "request error: %s" % short(e, 160)}
    try:
        j = r.json()
    except Exception:
        j = {}
    if r.status_code == 200 and j.get("slug"):
        return {"status": "published", "url": "https://develif.com/s/%s" % j.get("slug"), "http": r.status_code,
                "detail": short(j.get("message") or "published")}
    msg = j.get("error") or j.get("message") or visible_text(r)
    return {"status": "failed", "http": r.status_code, "detail": short(msg)}


# ---------------------------------------------------------------------------
# 通用 HTTP 表单探测 / 提交（沿用脉冲电源站 maichongdy 夜间马拉松已实测的表单映射逻辑）
# 仅对无验证码、无密码字段的免登录目录自动映射字段并提交；
# 遇验证码 / 登录 / 付费 / 无表单自动标记 skipped，不重复尝试。
# ---------------------------------------------------------------------------
SHORT_DESC = DESC
LONG_DESC = FULL

URL_RE = re.compile(r"(^|_|\[)(url|website|site|site_url|siteurl|website_url|websiteurl|web|link|links|linkurl|homepage)(_|\]|$)", re.I)
TITLE_RE = re.compile(r"(^|_|\[)(title|sitename|site_title|site_name|name|name_of_site|company|business|firm|naam|titel|nom)(_|\]|$)", re.I)
DESC_RE = re.compile(r"(desc|description|omschrijving|about|message|beschreibung|opis|tagline|summary|details)", re.I)
EMAIL_RE = re.compile(r"(email|e-mail|mail)", re.I)
CAPTCHA_RE = re.compile(r"cf-turnstile|g-recaptcha|h-captcha|recaptcha/api|are you human|not a robot|Just a moment\.\.\.|Enable JavaScript and cookies|__cf_chl|cf-chl-|challenge-form", re.I)
ERROR_RE = re.compile(
    r"an error has occured|an error has occurred|error occurred|error has occurred|invalid (url|website|email|link)|"
    r"please (enter|fill|provide)|required field|missing required|captcha|security check failed|too many requests|"
    r"already (listed|submitted|exists)|submission failed|access denied|forbidden|not allowed|"
    r"错误|验证码|失败", re.I)
SUCCESS_RE = re.compile(
    r"thank you|thanks|success|submitted|submission received|pending|awaiting|under review|in the queue|"
    r"received|approved|added successfully|listing added|will be reviewed|review within|erfolgreich|überprüfung|"
    r"schválen|schvalen|thanks,|successfully", re.I)
BAD_OPTION_RE = re.compile(r"featured|paid|premium|express|ultimate|sponsor|\$|€|£", re.I)
GOOD_OPTION_RE = re.compile(
    r"industrial|electrical|electronics|electric|energy|engineering|manufactur|technology|business|"
    r"computers?|science|general|other|misc|zakelijk|energie|industrial goods", re.I)


def attr_key(e):
    return (e.get("name") or e.get("id") or e.get("placeholder") or "").strip()


def is_url_field(nm, typ):
    """判断表单字段是否为网站 URL：避免把 site_title / owner_name 之类误判成 URL。"""
    n = (nm or "").strip().lower()
    if typ == "url":
        return True
    if any(x in n for x in ("title", "name", "email", "mail", "desc", "keyword", "logo", "image", "icon")):
        return False
    if n in ("url", "website", "site", "siteurl", "websiteurl", "websitelink", "web", "link", "links",
             "linkurl", "homepage", "website_url", "site_url", "website_link", "url_link"):
        return True
    if n.endswith("url") or n.endswith("_url") or n.endswith("website") or n.endswith("_site"):
        return True
    return re.search(r"(^|_)(url|website|link|homepage)($|_)", n) is not None


def solve_math_captcha(text):
    """识别 “Verification: 8 + 1 = ?” 这类简单算术验证，返回答案字符串；找不到返回 None。"""
    m = re.search(r"(\d+)\s*([+\-*x×])\s*(\d+)\s*=\s*\?", text or "")
    if not m:
        return None
    a, op, b = int(m.group(1)), m.group(2), int(m.group(3))
    if op == "+":
        return str(a + b)
    if op == "-":
        return str(a - b)
    if op in ("*", "x", "×"):
        return str(a * b)
    return None


def decode_resp(r):
    try:
        return r.content.decode("utf-8")
    except Exception:
        try:
            return r.content.decode(r.apparent_encoding or "latin-1", errors="replace")
        except Exception:
            return r.text


def select_choice(select_el):
    opts = select_el.find_all("option")
    if not opts:
        return None
    valid = [(o.get("value"), o.get_text(" ", strip=True)) for o in opts if (o.get("value") is not None and o.get("value") != "")]
    for v, t in valid:
        if GOOD_OPTION_RE.search(t) and not BAD_OPTION_RE.search(t):
            return v
    for v, t in valid:
        if not BAD_OPTION_RE.search(t) and not re.search(r"select|choose|category|rubriek|kategorie|\[top\]", t, re.I):
            return v
    return valid[0][0] if valid else None


def try_generic(entry, timeout=25):
    url = entry["target"]
    s = requests.Session()
    s.headers.update(HEADERS)
    try:
        r = s.get(url, timeout=timeout, allow_redirects=True)
    except Exception as e:
        return {"status": "failed", "detail": "GET 失败: %s" % short(e, 180)}
    if r.status_code != 200 or not r.text:
        return {"status": "failed", "http": r.status_code, "detail": "GET HTTP %s / 空响应" % r.status_code}
    html_text = decode_resp(r)
    if CAPTCHA_RE.search(html_text):
        return {"status": "skipped", "detail": "页面含验证码/Cloudflare 防护，跳过"}
    soup = BeautifulSoup(html_text, "html.parser")
    fm = entry.get("field_map") or {}
    forms = soup.find_all("form")
    best = None
    for f in forms:
        fields = [e for e in f.find_all(["input", "textarea", "select"]) if e.get("name")]
        if not fields:
            continue
        if any((e.get("type") or "").lower() == "password" for e in fields):
            continue
        has_url = any((e.get("type") or "").lower() == "url"
                      or is_url_field(e.get("name") or "", (e.get("type") or "").lower())
                      or is_url_field(e.get("id") or "", (e.get("type") or "").lower())
                      or (e.get("name") in fm) for e in fields)
        if not has_url:
            continue
        best = f
        break
    if best is None:
        return {"status": "skipped", "detail": "未发现含 URL 字段的免登录表单"}
    form_text = str(best)
    if CAPTCHA_RE.search(form_text) or "g-recaptcha" in form_text or "cf-turnstile" in form_text or "h-captcha" in form_text:
        return {"status": "skipped", "detail": "表单含验证码，跳过"}
    math_answer = solve_math_captcha(best.get_text(" ", strip=True))
    method = (best.get("method") or "post").lower()
    action = best.get("action") or r.url
    action = urllib.parse.urljoin(r.url, action)
    enctype = (best.get("enctype") or "").lower()
    data = {}
    errors = []
    cat_selects = []
    for e in best.find_all(["input", "textarea", "select"]):
        nm = e.get("name")
        if not nm:
            continue
        typ = (e.get("type") or "text").lower()
        if typ in ("submit", "button", "image", "reset", "file"):
            continue
        if nm in fm:
            v = fm[nm]
            v = v.replace("{TITLE}", TITLE).replace("{SITE_URL}", SITE_URL).replace("{EMAIL}", EMAIL).replace("{DESC}", SHORT_DESC)
            data[nm] = v
            continue
        if typ == "hidden":
            data[nm] = e.get("value") or ""
            continue
        if typ == "checkbox":
            label = nm + " " + (e.get("id") or "")
            if re.search(r"terms|agree|rules|privacy|gdpr|confirm|consent|accept|review|acknowledge", label, re.I):
                v = e.get("value")
                data[nm] = v if v and v.lower() not in ("true", "false") else "on"
            continue
        if typ == "radio":
            if nm in data:
                continue
            group = best.find_all("input", {"name": nm, "type": "radio"})
            picks = []
            for g in group:
                gid = g.get("id") or ""
                lab = soup.find("label", {"for": gid}) if gid else None
                tr = g.find_parent("tr")
                txt = " ".join(filter(None, [
                    lab.get_text(" ", strip=True) if lab else "",
                    tr.get_text(" ", strip=True)[:220] if tr else "",
                    g.get("value") or "",
                ]))
                picks.append((g, txt))
            good = [g for g, t in picks if re.search(r"free|regular|basic|standard", t, re.I) and not BAD_OPTION_RE.search(t)]
            if good:
                data[nm] = good[0].get("value") or "on"
            elif entry.get("allow_any_radio"):
                data[nm] = picks[0][0].get("value") if picks else ""
            continue
        if e.name == "select":
            if re.search(r"cat", nm, re.I) or re.search(r"cat", e.get("id") or "", re.I):
                cat_selects.append(e)
            continue
        key = attr_key(e) or nm
        val = None
        if re.search(r"captcha|verify|answer", nm, re.I) and math_answer is not None:
            val = math_answer
        elif typ == "url" or is_url_field(nm, typ) or is_url_field(e.get("id") or "", typ):
            val = SITE_URL
        elif typ == "email" or EMAIL_RE.search(nm):
            val = EMAIL
        elif e.name == "textarea" or DESC_RE.search(nm):
            val = SHORT_DESC if len(SHORT_DESC) < 200 else LONG_DESC
        elif TITLE_RE.search(nm) or TITLE_RE.search(e.get("id") or ""):
            val = TITLE
        if val is not None:
            data[nm] = val
    for sel in cat_selects:
        v = select_choice(sel)
        if v is not None:
            data[sel.get("name")] = v
    if any(e.get("name") == "LINK_TYPE" for e in best.find_all("input")) and "LINK_TYPE" not in data:
        # 兜底：常见 phpLD 目录里 Regular/Free 档多为 value=2
        lt = best.find("input", {"name": "LINK_TYPE", "value": "2"})
        if lt is not None:
            data["LINK_TYPE"] = "2"
        else:
            return {"status": "skipped", "detail": "仅见付费/特殊链接类型，未匹配免费档"}
    if not any(v == SITE_URL for v in data.values()):
        return {"status": "skipped", "detail": "未能映射 URL 字段"}
    if not any(v == TITLE for v in data.values()):
        return {"status": "skipped", "detail": "未能映射标题字段"}
    names = {e.get("name") for e in best.find_all(["input", "textarea", "select"]) if e.get("name")}
    if "formSubmitted" in names:
        data.setdefault("formSubmitted", "1")
    if "continue" in names:
        data.setdefault("continue", "Continue...")
    if "AGREERULES" in names:
        data.setdefault("AGREERULES", "on")
    if "OWNER_NEWSLETTER_ALLOW" in names:
        data.pop("OWNER_NEWSLETTER_ALLOW", None)

    headers = {"Referer": r.url, "Origin": "https://%s" % urllib.parse.urlparse(action).netloc}
    try:
        if "multipart/form-data" in enctype or "multipart" in form_text.lower():
            r2 = s.post(action, data=data, files={"__dummy__": ("", "")}, headers=headers, timeout=timeout, allow_redirects=True)
        else:
            r2 = s.post(action, data=data, headers=headers, timeout=timeout, allow_redirects=True)
    except Exception as e:
        return {"status": "failed", "detail": "POST 失败: %s" % short(e, 180)}
    text = visible_text(r2)
    if ERROR_RE.search(text):
        return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": "提交后返回报错: %s" % short(text, 220)}
    if SUCCESS_RE.search(text) or r2.status_code in (301, 302, 303):
        return {"status": "submitted", "http": r2.status_code, "url": r2.url, "detail": "自动填表提交成功: %s" % short(text, 220)}
    return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": "未识别到成功提示: %s" % short(text, 220)}


SUBMITTERS = {
    "terralink": submit_terralink,
    "meweblink": submit_meweblink,
    "chipjourney": submit_chipjourney,
    "zearches": submit_zearches,
    "develif": submit_develif,
}


def dispatch_target(t):
    key = t["key"]
    if key in SUBMITTERS:
        return SUBMITTERS[key]()
    return try_generic(t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=1,
                    help="本次最多成功提交几个目录站（published/submitted/awaiting_email 计入）；0 表示全部待办")
    ap.add_argument("--site", default="", help="只处理指定目录站 key")
    ap.add_argument("--state", default=STATE_PATH)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--retry-failed", action="store_true")
    a = ap.parse_args()

    import signal

    validate_copy()
    state = load_state(a.state)
    done = state["targets"]

    if a.site:
        wanted = [t for t in TARGETS if t["key"] == a.site]
        if not wanted:
            print("unknown site key:", a.site)
            return 2
        todo = wanted
    else:
        todo = []
        for t in TARGETS:
            rec = done.get(t["key"], {})
            st = rec.get("status")
            attempts = rec.get("attempts", 0)
            # 未尝试的进入待办；failed 仅自动重试 1 次（第 2 次仍失败则跳过，不再占用每日额度）；
            # published / submitted / awaiting_email / skipped 不再重复尝试
            if st is None or (st == "failed" and (a.retry_failed or attempts < 2)):
                todo.append(t)

    if a.dry_run:
        counts = {}
        for v in done.values():
            counts[v.get("status", "?")] = counts.get(v.get("status", "?"), 0) + 1
        print(json.dumps({
            "dry_run": True,
            "site": SITE_URL,
            "copy_lengths": {
                "title": len(TITLE), "description": len(DESC), "full_description": len(FULL),
                "features": len(FEATURES), "audience": len(AUDIENCE), "use_case": len(USE_CASE),
                "differentiator": len(DIFFERENTIATOR),
            },
            "total_targets": len(TARGETS),
            "todo_count": len(todo),
            "todo": [{"key": t["key"], "name": t["name"]} for t in todo],
            "state_counts": counts,
        }, ensure_ascii=False, indent=2))
        return 0

    if not todo:
        print("backlinks queue exhausted: no pending targets (%d total in queue, %d recorded)" % (len(TARGETS), len(done)))
        return 0

    state["last_run"] = {"at": now_iso(), "processed": []}
    delivered = 0
    attempted = 0
    max_attempts = len(todo) if a.limit == 0 else max(6, a.limit * 4)
    for t in todo:
        if a.limit and delivered >= a.limit:
            break
        if attempted >= max_attempts:
            break
        attempted += 1
        key = t["key"]
        print("[backlinks] try", key, t["name"], flush=True)
        # 单个目标最长 70 秒（覆盖 DNS 卡死 / 慢响应），超时按 failed 记录并继续下一个
        old_handler = None
        if hasattr(signal, "SIGALRM"):
            def _alarm(signum, frame):
                raise TimeoutError("target timeout")
            old_handler = signal.signal(signal.SIGALRM, _alarm)
            signal.alarm(70)
        try:
            res = dispatch_target(t)
        except Exception as e:
            res = {"status": "failed", "detail": "exception: %s" % short(e, 200)}
        finally:
            if hasattr(signal, "SIGALRM"):
                signal.alarm(0)
                if old_handler is not None:
                    signal.signal(signal.SIGALRM, old_handler)
        res["attempts"] = done.get(key, {}).get("attempts", 0) + 1
        res["at"] = now_iso()
        res["name"] = t["name"]
        done[key] = res
        state["targets"] = done
        state["last_run"]["processed"].append({"key": key, "status": res.get("status"), "detail": short(res.get("detail"), 160)})
        print("[backlinks]", key, json.dumps(res, ensure_ascii=False)[:500], flush=True)
        save_state(a.state, state)
        if res.get("status") in ("published", "submitted", "awaiting_email"):
            delivered += 1
        time.sleep(1.5)

    print("[backlinks] run finished: delivered=%d attempted=%d remaining=%d" % (
        delivered, attempted, sum(1 for t in TARGETS if t["key"] not in done or done[t["key"]].get("status") == "failed")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
