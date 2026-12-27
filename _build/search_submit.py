# -*- coding: utf-8 -*-
"""向 Bing / IndexNow 与 Google 提交站点地图与全量 URL（仅站点真实上线后执行）。

用法：python3 _build/search_submit.py --site zhiliu [--force] [--dry-run]
"""
import argparse
import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import site_defs as D

BJ = datetime.timezone(datetime.timedelta(hours=8))
UA = "NH-POWER-SearchSubmit/1.0 (+https://www.nhpwr.com/)"


def now_iso():
    return datetime.datetime.now(BJ).strftime("%Y-%m-%d %H:%M:%S +0800")


def http_get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, (r.read(160) or b"").decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return 0, str(e)[:120]


def post_json(url, payload, timeout=25):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST", headers={
        "Content-Type": "application/json; charset=utf-8", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, (r.read(160) or b"").decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return 0, str(e)[:120]


def sitemap_urls(path):
    try:
        txt = open(path, encoding="utf-8").read()
    except Exception:
        return []
    return re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", txt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True, choices=D.SITE_ORDER)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    key = a.site
    meta = D.SITES[key]
    host = meta["domain"]
    base = f"https://{host}"
    index_key = meta["indexnow_key"]
    key_url = f"{base}/{index_key}.txt"
    state_path = os.path.join(HERE, f"search_submit_state_{key}.json")
    state = {}
    if os.path.exists(state_path):
        try:
            state = json.load(open(state_path, encoding="utf-8"))
        except Exception:
            state = {}

    urls = []
    for fn in ("sitemap.xml", "sitemap-en.xml"):
        for u in sitemap_urls(os.path.join(ROOT, fn)):
            if u not in urls:
                urls.append(u)
    if a.dry_run:
        print(json.dumps({"site": key, "key_url": key_url, "sitemap_urls": len(urls), "state": state}, ensure_ascii=False, indent=2))
        return 0

    live_status, live_body = http_get(key_url, timeout=12)
    if live_status != 200 or live_body.strip() != index_key:
        msg = f"SKIP search submit: {key_url} not live yet (HTTP {live_status})"
        print(msg)
        return 0

    result = {"at": now_iso(), "site": key, "host": host, "url_count": len(urls)}
    # 1) Bing / IndexNow full sitemap URL set once (daily new URLs are handled by daily_publish.py)
    if a.force or not state.get("full_indexnow_at"):
        payload = {"host": host, "key": index_key, "keyLocation": key_url, "urlList": urls}
        res = []
        for ep in ("https://api.indexnow.org/indexnow", "https://www.bing.com/indexnow"):
            st, body = post_json(ep, payload)
            res.append({"endpoint": ep, "status": st, "body": body})
            print(f"IndexNow full {ep} -> HTTP {st} {body[:100]}")
        result["indexnow_full"] = res
        if any(x["status"] in (200, 202) for x in res):
            state["full_indexnow_at"] = now_iso()
            state["full_indexnow_count"] = len(urls)

    # 2) Sitemap pings (Bing + Google; Google may ignore the legacy endpoint, but robots.txt also lists sitemap)
    for name, endpoint in (("bing", "https://www.bing.com/ping?sitemap="), ("google", "https://www.google.com/ping?sitemap=")):
        ping_urls = [base + "/sitemap.xml", base + "/sitemap-en.xml"]
        out = []
        for sm in ping_urls:
            st, body = http_get(endpoint + urllib.parse.quote(sm, safe=""), timeout=15)
            out.append({"sitemap": sm, "status": st})
            print(f"{name} sitemap ping {sm} -> HTTP {st}")
        result[name + "_sitemap_ping"] = out
        state[name + "_sitemap_ping_at"] = now_iso()

    state["last_run"] = result
    json.dump(state, open(state_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("SEARCH_SUBMIT_DONE", json.dumps(result, ensure_ascii=False)[:600])
    return 0


if __name__ == "__main__":
    sys.exit(main())