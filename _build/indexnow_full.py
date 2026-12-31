# -*- coding: utf-8 -*-
"""IndexNow 全量推送：把站点 sitemap.xml 里的全部 URL 一次性推给 IndexNow 共享接口（Bing / Yandex 等）。

用法：
    python3 _build/indexnow_full.py --site zlyg [--dry-run]
说明：
  - 单次请求 ≤10,000 条 URL（接口上限），超出自动分批；同一请求内 URL 必须同 host。
  - 推送成功后回写 _build/search_submit_state_<key>.json 的 full_indexnow_at / full_indexnow_count。
"""
import argparse
import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import site_defs as D

BJ = datetime.timezone(datetime.timedelta(hours=8))
ENDPOINTS = [
    "https://api.indexnow.org/indexnow",
    "https://www.bing.com/indexnow",
    "https://yandex.com/indexnow",
]
UA = {"User-Agent": "NH-POWER-IndexNow/1.0 (+https://www.nhpwr.com/)"}


def now_iso():
    return datetime.datetime.now(BJ).strftime("%Y-%m-%d %H:%M:%S +0800")


def get(url, timeout=25):
    req = urllib.request.Request(url, headers=dict(UA, **{"Cache-Control": "no-cache"}))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, (r.read(200) or b"").decode("utf-8", "ignore").strip()
    except urllib.error.HTTPError as e:
        return e.code, (e.read(200) or b"").decode("utf-8", "ignore")
    except Exception as e:
        return 0, str(e)[:160]


def post_json(url, payload, timeout=60):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST",
                                 headers=dict(UA, **{"Content-Type": "application/json; charset=utf-8"}))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, (r.read(300) or b"").decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, (e.read(300) or b"").decode("utf-8", "ignore")
    except Exception as e:
        return 0, str(e)[:200]


def sitemap_urls(path):
    txt = open(path, encoding="utf-8").read()
    return list(dict.fromkeys(re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", txt)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True, choices=D.SITE_ORDER)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    key = args.site
    meta = D.SITES[key]
    host = meta["domain"]
    base = f"https://{host}"
    ikey = meta["indexnow_key"]
    key_url = f"{base}/{ikey}.txt"

    urls = []
    for fn in ("sitemap.xml", "sitemap-en.xml"):
        p = os.path.join(ROOT, fn)
        if os.path.exists(p):
            for u in sitemap_urls(p):
                if u not in urls:
                    urls.append(u)
    if args.dry_run:
        print(f"INDEXNOW_FULL dry-run site={key} urls={len(urls)} key={key_url}")
        return 0
    st, body = get(key_url)
    if st != 200 or body != ikey:
        print(f"SKIP IndexNow: key file {key_url} not live (HTTP {st})")
        return 1
    results = []
    ok = False
    for i in range(0, len(urls), 10000):
        batch = urls[i:i + 10000]
        payload = {"host": host, "key": ikey, "keyLocation": key_url, "urlList": batch}
        for ep in ENDPOINTS:
            s, b = post_json(ep, payload)
            results.append({"endpoint": ep, "http": s, "body": b[:160], "url_count": len(batch)})
            print(f"IndexNow {ep} -> HTTP {s} {b[:80]}")
            if s in (200, 202):
                ok = True
    rec = {"at": now_iso(), "site": key, "host": host, "url_count": len(urls), "results": results}
    if ok:
        sp = os.path.join(HERE, f"search_submit_state_{key}.json")
        state = {}
        if os.path.exists(sp):
            try:
                state = json.load(open(sp, encoding="utf-8"))
            except Exception:
                state = {}
        state["full_indexnow_at"] = rec["at"]
        state["full_indexnow_count"] = len(urls)
        state["last_indexnow_full"] = rec
        json.dump(state, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"INDEXNOW_FULL_OK site={key} urls={len(urls)}")
    else:
        print(f"INDEXNOW_FULL_FAIL site={key} urls={len(urls)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
