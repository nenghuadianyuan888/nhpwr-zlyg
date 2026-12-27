# -*- coding: utf-8 -*-
"""能华能华直流远供电源站（https://zlyg.nhpwr.com）免登录目录站外链发布器。

设计（复用脉冲电源站 maichongdy 已验证的同一套 5 个免登录目录站流程）：
  - 只做已认可的 5 个免登录目录站：TerraLink / MeWebLink / ChipJourney / Zearches / DevElif。
  - 每个目录站、每个网站只提交一次，状态持久化在 _backlinks/logs/backlinks_state.json。
  - 每天定时任务按队列顺序提交 1 个待办站点；全部跑完后安全空跑，不重复提交。
  - 新增目录站时，在 TARGETS 中追加一项并实现对应 submit 函数即可扩展。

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
    {"key": "terralink", "name": "TerraLink", "home": "https://rjcwild.xyz/"},
    {"key": "meweblink", "name": "MeWebLink", "home": "https://meweblink.com/"},
    {"key": "chipjourney", "name": "ChipJourney", "home": "https://chipjourney.com/directory/"},
    {"key": "zearches", "name": "Zearches", "home": "https://zearches.com/"},
    {"key": "develif", "name": "DevElif", "home": "https://develif.com/"},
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


SUBMITTERS = {
    "terralink": submit_terralink,
    "meweblink": submit_meweblink,
    "chipjourney": submit_chipjourney,
    "zearches": submit_zearches,
    "develif": submit_develif,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=1, help="本次最多处理几个待办目录站；0 表示全部")
    ap.add_argument("--site", default="", help="只处理指定目录站 key")
    ap.add_argument("--state", default=STATE_PATH)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--retry-failed", action="store_true")
    a = ap.parse_args()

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
            if st is None or (st == "failed" and (a.retry_failed or attempts < 3)):
                todo.append(t)
        if a.limit and a.limit > 0:
            todo = todo[:a.limit]

    if a.dry_run:
        print(json.dumps({
            "dry_run": True,
            "site": SITE_URL,
            "copy_lengths": {
                "title": len(TITLE), "description": len(DESC), "full_description": len(FULL),
                "features": len(FEATURES), "audience": len(AUDIENCE), "use_case": len(USE_CASE),
                "differentiator": len(DIFFERENTIATOR),
            },
            "todo": [{"key": t["key"], "name": t["name"]} for t in todo],
            "state": {k: v.get("status") for k, v in done.items()},
        }, ensure_ascii=False, indent=2))
        return 0

    if not todo:
        print("backlinks queue exhausted: no pending targets (%d/%d attempted)" % (len(done), len(TARGETS)))
        return 0

    state["last_run"] = {"at": now_iso(), "processed": []}
    for t in todo:
        key = t["key"]
        print("[backlinks] submitting", key, t["name"], flush=True)
        try:
            res = SUBMITTERS[key]()
        except Exception as e:
            res = {"status": "failed", "detail": "exception: %s" % short(e, 200)}
        res["attempts"] = done.get(key, {}).get("attempts", 0) + 1
        res["at"] = now_iso()
        res["name"] = t["name"]
        done[key] = res
        state["targets"] = done
        state["last_run"]["processed"].append({"key": key, "status": res.get("status"), "detail": short(res.get("detail"), 160)})
        print("[backlinks]", key, json.dumps(res, ensure_ascii=False)[:500], flush=True)
        save_state(a.state, state)
        if key != todo[-1]["key"]:
            time.sleep(2)

    return 0


if __name__ == "__main__":
    sys.exit(main())
