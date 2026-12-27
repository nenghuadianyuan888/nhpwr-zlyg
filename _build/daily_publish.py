# -*- coding: utf-8 -*-
"""每日 URL 推送：把当天新增文章 URL 实时推送到 IndexNow（Bing/Yandex/Seznam/Naver 等共享接口）。
用法：python3 _build/daily_publish.py --site zhiliu [--date YYYY-MM-DD] [--dry-run]
环境变量：INDEXNOW_KEY / BASE_URL 可覆盖 site_defs 中配置；INDEXNOW_ENDPOINT 可覆盖推送端点。"""
import argparse
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import site_defs as D

BJ = datetime.timezone(datetime.timedelta(hours=8))
ENDPOINTS = [
    "https://api.indexnow.org/indexnow",
    "https://www.bing.com/indexnow",
]


def today_bj():
    return datetime.datetime.now(BJ).date().isoformat()


def check_live(url, timeout=12):
    """上线前检查：站点必须能正常返回 IndexNow 密钥文件，否则跳过推送，避免把未解析域名提交给搜索引擎。"""
    req = urllib.request.Request(url, method="GET", headers={
        "Cache-Control": "no-cache",
        "User-Agent": "NH-POWER-IndexNow/1.0 (+https://www.nhpwr.com/)",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = (r.read(120) or b"").decode("utf-8", "ignore").strip()
            return r.status, body
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return 0, str(e)[:120]


def post_json(url, payload, timeout=20):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST", headers={
        "Content-Type": "application/json; charset=utf-8",
        "User-Agent": "NH-POWER-IndexNow/1.0 (+https://www.nhpwr.com/)",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, (r.read(300) or b"").decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, (e.read(300) or b"").decode("utf-8", "ignore")
    except Exception as e:
        return 0, str(e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True, choices=D.SITE_ORDER)
    ap.add_argument("--date", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    key = args.site
    host = os.environ.get("SITE_HOST") or D.SITES[key]["domain"]
    base_url = (os.environ.get("BASE_URL") or f"https://{host}").rstrip("/")
    index_key = os.environ.get("INDEXNOW_KEY") or D.SITES[key]["indexnow_key"]
    date_str = args.date or today_bj()

    extra_path = os.path.join(HERE, f"posts_extra_{key}.json")
    posts = []
    if os.path.exists(extra_path):
        try:
            posts = json.load(open(extra_path, encoding="utf-8"))
        except Exception:
            posts = []
    todays = [p for p in posts if p.get("date") == date_str and p.get("key")]
    urls = [f"{base_url}/news/{p['key']}/" for p in todays]
    if urls:
        urls.append(f"{base_url}/news/")
    # 英文 sitemap/首页不重复推送，仅推新增中文文章与新闻列表

    record = {"site": key, "date": date_str, "urls": urls, "host": host,
              "run_at": datetime.datetime.now(BJ).strftime("%Y-%m-%d %H:%M:%S +0800"), "results": []}
    if not urls:
        print(f"PUBLISHED=")
        print(f"Nothing new for {key} on {date_str}; skip IndexNow.")
    elif args.dry_run:
        print("DRY-RUN", host, index_key, urls[:3], "…", len(urls))
        print("PUBLISHED=" + " ".join(urls))
    else:
        key_url = f"{base_url}/{index_key}.txt"
        live_status, live_body = check_live(key_url)
        if live_status != 200 or live_body != index_key:
            msg = f"SKIP IndexNow: {key_url} not live yet (HTTP {live_status}); will not submit URLs."
            print(msg)
            record["skipped"] = msg
            record["key_url"] = key_url
            record["key_status"] = live_status
            print("PUBLISHED=")
            log_path = os.path.join(HERE, f"publish_log_{key}.json")
            try:
                log = json.load(open(log_path, encoding="utf-8")) if os.path.exists(log_path) else []
            except Exception:
                log = []
            log.append(record)
            json.dump(log[-60:], open(log_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            return
        payload = {"host": host, "key": index_key,
                   "keyLocation": key_url,
                   "urlList": urls}
        for ep in ENDPOINTS:
            status, body = post_json(ep, payload)
            record["results"].append({"endpoint": ep, "status": status, "body": body[:200]})
            print(f"IndexNow {ep} -> HTTP {status} {body[:120]}")
        print("PUBLISHED=" + " ".join(urls))

    log_path = os.path.join(HERE, f"publish_log_{key}.json")
    try:
        log = json.load(open(log_path, encoding="utf-8")) if os.path.exists(log_path) else []
    except Exception:
        log = []
    log.append(record)
    json.dump(log[-60:], open(log_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()