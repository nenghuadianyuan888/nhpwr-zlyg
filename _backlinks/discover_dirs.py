#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自动探测新的免登录外链目录站，并把确认「有 URL 提交表单」的站追加进 backlinks.py 的 TARGETS。

流程：抓公开的「目录提交站清单」页 → 提取新域名 → 探测首页/常见提交路径/站内 submit 链接是否含 URL 字段
     → 无验证码的候选按 d_<slug> 追加到 TARGETS 末尾（每轮最多 MAX_ADD 个）→ 由 workflow 提交回 main。
已探测过的域名记在 _backlinks/logs/discover_seen.json，不会重复探测。
用法：python3 _backlinks/discover_dirs.py [--max-add 15] [--dry-run]
"""
import argparse
import concurrent.futures as cf
import datetime
import json
import os
import re
import sys
import urllib.parse

import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
BL = os.path.join(HERE, "backlinks.py")
SEEN = os.path.join(HERE, "logs", "discover_seen.json")

SOURCES = [
    "https://submitator.com/blog/website-submission-sites",
    "https://theguidex.com/insights/directory-submission-sites",
    "https://launchdirectories.com/free-web-directories",
    "https://seosandwitch.com/high-domain-authority-directory-submission-sites/",
    "https://courseunbox.com/blogs/list-of-free-directory-submission-websites",
    "https://submitator.com/blog/directory-submission-sites",
    "https://www.theguidex.com/insights/free-directory-submission-sites/",
]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9"}
TLD = r"(?:com|net|org|io|ai|co|info|us|uk|de|app|dev|tools|directory|xyz|site|tech|pro|cc|me|online|top)"
DOM_RE = re.compile(r"\b((?:[a-z0-9][a-z0-9-]{1,}\.){1,3}" + TLD + r")\b")
BLOCK = {"google.com", "facebook.com", "twitter.com", "x.com", "github.com", "youtube.com", "apple.com",
         "wordpress.org", "schema.org", "indexnow.org", "yahoo.com", "bing.com", "amazon.com", "linkedin.com",
         "instagram.com", "medium.com", "dev.to", "producthunt.com", "news.ycombinator.com", "gravatar.com",
         "semrush.com", "ahrefs.com", "cloudflare.com", "w3.org", "mozilla.org", "gstatic.com", "googleusercontent.com",
         "develif.com", "zearches.com", "rjcwild.xyz", "meweblink.com", "chipjourney.com"}
COMMON_PATHS = ["/submit", "/submit/", "/submit-url", "/submit-site", "/add", "/add-url", "/add-site", "/add-website",
                "/submit-website", "/directory/submit", "/suggest", "/submit.php", "/add.php"]
URL_NAME = re.compile(r"(url|site|website|web|link|domain|homepage|home|uri|page|addr|address)", re.I)
CAPTCHA = re.compile(r"(captcha|turnstile|recaptcha|hcaptcha)", re.I)
HINT = re.compile(r"submit|add.?url|add.?site|add.?link|add.?website|suggest", re.I)


def load_text():
    with open(BL, encoding="utf-8") as f:
        return f.read()


def existing_names(text):
    return set(re.findall(r'"name": "([^"]+)"', text))


def load_seen():
    try:
        with open(SEEN, encoding="utf-8") as f:
            return set(json.load(f).get("domains", []))
    except Exception:
        return set()


def save_seen(domains):
    os.makedirs(os.path.dirname(SEEN), exist_ok=True)
    with open(SEEN, "w", encoding="utf-8") as f:
        json.dump({"updated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                   "domains": sorted(domains)}, f, ensure_ascii=False, indent=0)


def fetch(s, url, timeout=15):
    try:
        r = s.get(url, timeout=timeout, allow_redirects=True)
        if r.status_code == 200 and len(r.text) > 400:
            return r.text
    except Exception:
        pass
    return None


def extract_domains(text):
    out = set()
    for d in DOM_RE.findall(text.lower()):
        d = d.strip(".")
        if d.startswith("www."):
            d = d[4:]
        if d in BLOCK or len(d) > 40:
            continue
        out.add(d)
    return out


def has_url_form(html_text):
    """返回 (ok, captcha)"""
    try:
        soup = BeautifulSoup(html_text, "html.parser")
    except Exception:
        return False, False
    for f in soup.find_all("form"):
        fields = [e for e in f.find_all(["input", "textarea"]) if e.get("name") or (e.get("type") or "") in ("url", "text")]
        if not fields:
            continue
        if any((e.get("type") or "").lower() == "password" for e in fields):
            continue
        _nm = [(e.get("name") or "").lower() for e in fields]
        if "comment" in _nm or "comment_post_id" in _nm or "wp-comments" in (f.get("action") or "").lower():
            continue  # 博客评论表单，不是目录收录
        for e in fields:
            typ = (e.get("type") or "text").lower()
            nm = " ".join([e.get("name") or "", e.get("id") or "", e.get("placeholder") or ""])
            if typ == "url" or (typ == "text" and URL_NAME.search(nm)):
                return True, bool(CAPTCHA.search(str(f)))
    return False, False


def probe(dom):
    """探测一个域名，返回 {domain, ok, page, captcha}"""
    s = requests.Session()
    s.headers.update(UA)
    out = {"domain": dom, "ok": False, "page": None, "captcha": False}
    home = None
    for u in ("https://" + dom + "/", "http://" + dom + "/"):
        t = fetch(s, u)
        if t:
            home = u
            ok, cap = has_url_form(t)
            if ok:
                out.update(ok=True, page=u, captcha=cap)
                return out
            break
    if not home:
        return out
    pages = []
    t = fetch(s, home)
    if t:
        try:
            soup = BeautifulSoup(t, "html.parser")
            for a in soup.find_all("a", href=True):
                href = urllib.parse.urljoin(home, a["href"])
                if urllib.parse.urlparse(href).netloc.replace("www.", "") != urllib.parse.urlparse(home).netloc.replace("www.", ""):
                    continue
                if HINT.search(a.get_text(" ", strip=True) + " " + a["href"]):
                    pages.append(href)
        except Exception:
            pass
    for p in COMMON_PATHS[:6]:
        pages.append(urllib.parse.urljoin(home, p))
    seen = set()
    for u in pages:
        if u in seen:
            continue
        seen.add(u)
        if len(seen) > 10:
            break
        t2 = fetch(s, u, timeout=12)
        if not t2:
            continue
        ok, cap = has_url_form(t2)
        if ok:
            out.update(ok=True, page=u, captcha=cap)
            return out
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-add", type=int, default=15)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    text = load_text()
    have = existing_names(text) | set(re.findall(r'"name": "([^"]+)"', text))
    seen = load_seen() | have
    s = requests.Session()
    s.headers.update(UA)
    domains = set()
    for src in SOURCES:
        t = fetch(s, src, timeout=25)
        if t:
            domains |= extract_domains(t)
    todo = sorted(d for d in domains if d not in seen)
    print("[discover] sources=%d new_domains=%d" % (len(SOURCES), len(todo)))

    results = []
    with cf.ThreadPoolExecutor(16) as ex:
        for r in ex.map(probe, todo):
            results.append(r)
    ok = [r for r in results if r["ok"] and not r["captcha"] and r["page"]]
    print("[discover] probed=%d with_form=%d usable=%d" % (len(results), sum(1 for r in results if r["ok"]), len(ok)))

    added = []
    for r in ok[:args.max_add]:
        key = "d_" + re.sub(r"[^a-z0-9]", "_", r["domain"])
        if key in text:
            continue
        added.append({"key": key, "name": r["domain"], "target": r["page"], "kind": "generic"})

    if added and not args.dry_run:
        block = "".join('    {"key": "%s", "name": "%s", "target": "%s", "kind": "generic"},\n' % (e["key"], e["name"], e["target"]) for e in added)
        i = text.find("TARGETS = [")
        j = text.find("\n]", i)
        text = text[:j] + "\n" + block.rstrip("\n") + text[j:]
        with open(BL, "w", encoding="utf-8") as f:
            f.write(text)
        print("[discover] appended %d targets to backlinks.py" % len(added))

    new_seen = load_seen() | {r["domain"] for r in results}
    if not args.dry_run:
        save_seen(new_seen)
    for e in added:
        print("[discover] +", e["name"], e["target"])


if __name__ == "__main__":
    main()
