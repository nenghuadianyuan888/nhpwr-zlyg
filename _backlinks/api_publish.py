#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""API 外链发布器：通过公开「内容发布 API」匿名发布含本站链接的文章页，为三站持续增加可收录的外链页面。

平台（无需注册账号/无 API Key）：
  - telegra.ph      Telegraph API（createAccount + createPage），独立 token，按站保存
  - graph.org       Telegraph 同构 API（独立域名），账号 token 单独保存
  - glanote.com     POST /api/articles  {title, content(markdown)} → 公开 url（每 IP 每小时 10 篇）
  - rentry.co       GET 取 csrf cookie → POST /api/new（markdown 粘贴页）

数据：_backlinks/api_kw_<site>.json（10000 条产品词库，kw/title/url/scene）+ ai/products.json
状态：_backlinks/logs/api_publish_state.json（账号 token / published / used_titles / platform_status）
用法：python3 _backlinks/api_publish.py --quota "telegraph=40,graphorg=40,glanote=8,rentry=5" --workers 4
"""
import argparse
import concurrent.futures as cf
import datetime
import json
import os
import random
import re
import sys
import threading
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
STATE = os.path.join(HERE, "logs", "api_publish_state.json")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
LOCK = threading.Lock()
GIT_LOCK = threading.Lock()


def now():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(timespec="seconds")


def load_state():
    try:
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"accounts": {}, "published": [], "used_titles": [], "platform_status": {}}


def save_state(st):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with LOCK:
        tmp = STATE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(st, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, STATE)


def git_commit_state(msg):
    """把 state 与日志提交回 main（尽力而为，失败不影响发布）。"""
    if not GIT_LOCK.acquire(timeout=90):
        return False
    try:
        import subprocess
        cmds = [
            ["git", "add", "_backlinks/logs/api_publish_state.json", "_backlinks/logs"],
            ["git", "commit", "-q", "-m", msg],
            ["git", "pull", "-q", "--rebase", "origin", "main"],
            ["git", "push", "-q", "origin", "HEAD:main"],
        ]
        for c in cmds:
            r = subprocess.run(c, cwd=REPO, capture_output=True, text=True, timeout=120)
            if c[1] == "commit" and r.returncode != 0:
                return False
        return True
    except Exception as e:
        print("[api] git commit failed:", str(e)[:120], flush=True)
        return False
    finally:
        GIT_LOCK.release()


# ---------------------------------------------------------------- site data
def load_site():
    cname = open(os.path.join(REPO, "CNAME"), encoding="utf-8").read().strip()
    key = os.path.basename(REPO).replace("nhpwr-", "")
    base = "https://" + cname
    info = {"key": key, "base": base, "name": cname}
    try:
        si = json.load(open(os.path.join(REPO, "ai", "site-index.json"), encoding="utf-8"))
        info["name"] = si.get("site_zh") or si.get("site") or cname
        info["name_en"] = si.get("site") or cname
    except Exception:
        pass
    products = []
    try:
        pj = json.load(open(os.path.join(REPO, "ai", "products.json"), encoding="utf-8"))
        for p in pj.get("products", []):
            url = p.get("url_zh") or p.get("url")
            if url and p.get("name"):
                products.append({"name": p.get("name"), "url": url, "tagline": p.get("tagline") or "", "series": p.get("series") or ""})
    except Exception:
        pass
    pool = []
    try:
        pool = json.load(open(os.path.join(HERE, "api_kw_%s.json" % key), encoding="utf-8"))
    except Exception:
        pass
    if not pool:
        try:
            kws = json.load(open(os.path.join(REPO, "_build", "kw_pool_%s.json" % key), encoding="utf-8"))
            pool = [{"kw": k["kw"], "title": k.get("title") or k["kw"], "scene": k.get("scene") or "", "url": ""} for k in kws if k.get("kw")]
        except Exception:
            pool = []
    if not pool:
        try:
            aj = json.load(open(os.path.join(REPO, "ai", "articles.json"), encoding="utf-8"))
            pool = [{"kw": re.split(r"[？?｜|]", a["title"])[0].strip(), "title": a["title"], "scene": "", "url": a["url"]} for a in aj.get("articles", []) if a.get("url")]
        except Exception:
            pool = []
    info["products"] = products
    info["kw_pool"] = pool
    return info


def build_doc(site, item, rnd):
    """返回 {"title": str, "blocks": [[segment, ...], ...], "kw": ...}；segment 为 str 或 ("a", anchor, href)。"""
    kw = item["kw"]
    scene = item.get("scene") or "工业与交通"
    prod = rnd.choice(site["products"]) if site["products"] else None
    pname = prod["name"] if prod else "直流远供电源"
    purl = prod["url"] if prod else site["base"] + "/products/"
    tagline = (prod.get("tagline") if prod else "") or "局端升压、线路传输、末端降压的成套直流远供方案"
    home = site["base"] + "/"
    title = item.get("title") or kw
    if len(title) > 60:
        title = kw[:60]
    art_url = item.get("url") or ""
    art_title = re.split(r"[？?｜|]", title)[0][:40]
    b1 = [
        "%s是%s场景中工程设计与运维经常遇到的问题。" % (kw, scene),
        "本文围绕%s，从系统构成、设备选型、施工验收与后期运维几个方面给出可直接落地的说明。" % kw,
    ]
    b2 = [
        "%s在直流远供系统中负责%s，常见规格为 %s 系列。" % (pname, tagline, (prod or {}).get("series") or "ZGY"),
        "选型时可参考产品页 ",
        ("a", pname, purl),
        " 中的参数表，重点核对输入电压、输出电压范围、额定功率与效率。",
    ]
    b3 = [
        "工程要点：一是按传输距离与末端负载核算线路压降，必要时把局端母线电压提高到 400–1500 V DC；"
        "二是按最长供电半径与最大负载选择电缆截面，并预留 20% 余量；"
        "三是末端降压模块按负载分组配置，配合绝缘监测与远程告警定位故障区间。",
    ]
    b4 = []
    if art_url:
        b4 += ["延伸阅读 ", ("a", art_title, art_url), "；"]
    b4 += ["更多产品与方案见 ", ("a", site["name"], home), "。"]
    blocks = [b1, b2, b3, b4]
    return {"title": title, "blocks": blocks, "kw": kw, "product": pname, "article": art_url}


def to_markdown(doc):
    out = ["# " + doc["title"], ""]
    for b in doc["blocks"]:
        buf = []
        for s in b:
            buf.append("[%s](%s)" % (s[1], s[2]) if isinstance(s, tuple) else s)
        out.append("".join(buf))
        out.append("")
    return "\n".join(out).strip() + "\n"


def to_telegraph(doc):
    nodes = []
    for b in doc["blocks"]:
        ch = []
        for s in b:
            if isinstance(s, tuple):
                ch.append({"tag": "a", "attrs": {"href": s[2]}, "children": [s[1]]})
            else:
                ch.append(s)
        nodes.append({"tag": "p", "children": ch})
    return nodes


# ---------------------------------------------------------------- platforms
MAX_ACCOUNTS = 40


class AccountPool:
    """Telegraph / graph.org 账号池：单账号 FLOOD_WAIT 长达 10 分钟，故按账号轮换 + 遇洪泛即冷却换号 + 不足时自动 createAccount。"""

    def __init__(self, state, platform, site):
        self.state = state
        self.platform = platform
        self.site = site
        self.lock = threading.Lock()
        acc = state.setdefault("accounts", {}).setdefault(platform, {})
        toks = acc.get("tokens")
        if not toks:
            toks = []
            if acc.get("token"):
                toks.append({"token": acc["token"], "cool_until": 0, "used": 0})
            acc["tokens"] = toks
            acc.pop("token", None)

    def _api(self):
        return "https://api.telegra.ph" if self.platform == "telegraph" else "https://api.graph.org"

    def _new_account(self):
        r = requests.get(self._api() + "/createAccount", params={
            "short_name": ("nhpwr" + self.site["key"])[:32],
            "author_name": self.site["name"][:64]}, headers=UA, timeout=25)
        j = r.json()
        if not j.get("ok"):
            raise RuntimeError("RATE_LIMIT createAccount failed: %s" % str(j)[:150])
        entry = {"token": j["result"]["access_token"], "cool_until": 0, "used": 0}
        self.state["accounts"][self.platform]["tokens"].append(entry)
        return entry

    def acquire(self, max_wait=600):
        t0 = time.time()
        while True:
            with self.lock:
                toks = self.state["accounts"][self.platform]["tokens"]
                nowt = time.time()
                avail = [x for x in toks if x.get("cool_until", 0) <= nowt]
                if avail:
                    return min(avail, key=lambda x: x.get("used", 0))
                if len(toks) < MAX_ACCOUNTS:
                    return self._new_account()
                wait = min(min(x["cool_until"] for x in toks) - nowt, 15)
            if time.time() - t0 > max_wait:
                raise RuntimeError("RATE_LIMIT all telegraph accounts cooling")
            time.sleep(max(1, wait))

    def flood(self, entry, secs):
        with self.lock:
            entry["cool_until"] = time.time() + min(secs + 2, 1200)


POOLS = {}


def get_pool(state, platform, site):
    k = (site["key"], platform)
    if k not in POOLS:
        POOLS[k] = AccountPool(state, platform, site)
    return POOLS[k]


DEADLINE = [0]


def publish_telegraph(state, site, doc, platform):
    api = "https://api.telegra.ph" if platform == "telegraph" else "https://api.graph.org"
    pool = get_pool(state, platform, site)
    last = ""
    while True:
        if DEADLINE[0] and time.time() > DEADLINE[0]:
            raise RuntimeError("RATE_LIMIT time budget exceeded")
        entry = pool.acquire(max_wait=300)
        try:
            r = requests.post(api + "/createPage", data={
                "access_token": entry["token"],
                "title": doc["title"][:128],
                "author_name": site["name"][:64],
                "content": json.dumps(to_telegraph(doc), ensure_ascii=False),
                "return_content": "true",
            }, headers=UA, timeout=30)
            j = r.json()
        except Exception as e:
            last = "createPage err: %s" % str(e)[:120]
            time.sleep(3)
            continue
        if j.get("ok"):
            with pool.lock:
                entry["used"] = entry.get("used", 0) + 1
            return j["result"]["url"]
        s = str(j)
        m = re.search(r"FLOOD_WAIT_(\d+)", s)
        if m:
            secs = int(m.group(1))
            pool.flood(entry, secs)
            last = s[:160]
            if secs > 30:
                time.sleep(min(secs, 30))
            continue
        raise RuntimeError("createPage failed: %s" % s[:200])


def publish_glanote(state, site, doc, platform):
    r = requests.post("https://glanote.com/api/articles", json={"title": doc["title"], "content": to_markdown(doc)},
                      headers={**UA, "Content-Type": "application/json"}, timeout=40)
    if r.status_code == 429:
        raise RuntimeError("RATE_LIMIT glanote HTTP 429")
    if r.status_code not in (200, 201):
        raise RuntimeError("glanote HTTP %s: %s" % (r.status_code, r.text[:200]))
    j = r.json()

    def find_url(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "url" and isinstance(v, str) and v.startswith("http"):
                    return v
                u = find_url(v)
                if u:
                    return u
        elif isinstance(o, list):
            for v in o:
                u = find_url(v)
                if u:
                    return u
        return None
    u = find_url(j)
    if not u:
        raise RuntimeError("glanote no url: %s" % str(j)[:200])
    return u


def publish_rentry(state, site, doc, platform):
    s = requests.Session()
    s.headers.update(UA)
    host = "https://rentry.co"
    r0 = s.get(host + "/", timeout=25)
    csrf = s.cookies.get("csrftoken") or ""
    if not csrf:
        m = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', r0.text or "")
        csrf = m.group(1) if m else ""
    if not csrf:
        raise RuntimeError("rentry csrf not found (HTTP %s)" % r0.status_code)
    slug = "nhpwr-%s-%s" % (site["key"], random.randint(10 ** 6, 10 ** 7 - 1))
    code = "nhpwr%s%d" % (site["key"], random.randint(100000, 999999))
    md = to_markdown(doc)
    hdr = {"Referer": host + "/", "Origin": host, "X-CSRFToken": csrf}
    r = s.post(host + "/api/new", json={"csrfmiddlewaretoken": csrf, "url": slug, "edit_code": code, "text": md}, headers=hdr, timeout=30)
    try:
        j = r.json()
    except Exception:
        j = None
    if j and (str(j.get("status")) in ("200", "201") or j.get("url")):
        return j.get("url") or ("%s/%s" % (host, slug))
    r2 = s.post(host + "/api/new", data={"csrfmiddlewaretoken": csrf, "url": slug, "edit_code": code, "text": md}, headers=hdr, timeout=30)
    try:
        j2 = r2.json()
    except Exception:
        j2 = None
    if j2 and (str(j2.get("status")) in ("200", "201") or j2.get("url")):
        return j2.get("url") or ("%s/%s" % (host, slug))
    raise RuntimeError("rentry failed json=%s form=%s" % (str(j)[:120], (r2.text or "")[:120]))


PLATFORMS = {"telegraph": publish_telegraph, "graphorg": publish_telegraph, "glanote": publish_glanote, "rentry": publish_rentry}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quota", default="", help='每平台本次份额，如 "telegraph=40,graphorg=40,glanote=8,rentry=5"')
    ap.add_argument("--per-platform", type=int, default=4, help="未指定 --quota 时各平台份额")
    ap.add_argument("--workers", type=int, default=4, help="每个平台的并发线程数（telegraph/graph.org 用 4-6，glanote/rentry 用 1）")
    ap.add_argument("--docs", type=int, default=0, help="本次最多处理多少个关键词（默认=各平台最大份额）")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-seconds", type=int, default=2700, help="本次运行最长时间预算（秒），到点后保存并退出")
    ap.add_argument("--commit-every", type=int, default=500, help="每发布多少页增量提交一次 state")
    args = ap.parse_args()
    t_start = time.time()
    DEADLINE[0] = t_start + args.max_seconds

    quota = {}
    if args.quota:
        for part in args.quota.split(","):
            if "=" in part:
                k, v = part.split("=", 1)
                quota[k.strip()] = int(v)
    if not quota:
        quota = {p: args.per_platform for p in ("telegraph", "graphorg", "glanote", "rentry")}

    site = load_site()
    state = load_state()
    used = set(state.get("used_titles") or [])
    pool = [k for k in site["kw_pool"] if k["kw"] not in used]
    need = args.docs or max(quota.values())
    picked = pool[:need]
    rnd = random.Random(int(time.time() // 600))
    docs = [build_doc(site, k, rnd) for k in picked]
    print("[api] site=%s pool=%d used=%d picked=%d quota=%s workers=%d" % (site["key"], len(site["kw_pool"]), len(used), len(docs), quota, args.workers), flush=True)

    if args.dry_run:
        print(to_markdown(docs[0]))
        return 0

    published = state.setdefault("published", [])
    done_keys = {(x.get("platform"), x.get("kw")) for x in published}

    for pname, q in quota.items():
        fn = PLATFORMS.get(pname)
        if not fn or q <= 0:
            continue
        todo = [d for d in docs if (pname, d["kw"]) not in done_keys][:q]
        if not todo:
            continue
        workers = args.workers if pname in ("telegraph", "graphorg") else 1
        stop = threading.Event()

        def job(d):
            if stop.is_set() or time.time() - t_start > args.max_seconds:
                stop.set()
                return
            try:
                url = fn(state, site, d, pname)
                with LOCK:
                    published.append({"platform": pname, "url": url, "kw": d["kw"], "title": d["title"], "at": now(), "site": site["key"]})
                    state.setdefault("used_titles", []).append(d["kw"])
                    state.setdefault("platform_status", {})[pname] = {"ok": True, "at": now()}
                    n_pub = len(published)
                print("[api] OK  %s %s -> %s" % (pname, d["title"][:24], url), flush=True)
                if n_pub and n_pub % args.commit_every == 0:
                    git_commit_state("seo(api-backlinks): progress %d pages (%s)" % (n_pub, pname))
            except Exception as e:
                msg = str(e)[:200]
                print("[api] ERR %s: %s" % (pname, msg), flush=True)
                with LOCK:
                    state.setdefault("platform_status", {})[pname] = {"ok": False, "at": now(), "err": msg}
                if "RATE_LIMIT" in msg or "429" in msg:
                    stop.set()
            finally:
                save_state(state)

        with cf.ThreadPoolExecutor(max_workers=workers) as ex:
            list(ex.map(job, todo))
        print("[api] platform=%s done, total_published=%d quota=%s" % (pname, len(published), quota), flush=True)
        git_commit_state("seo(api-backlinks): %s platform done, total %d" % (pname, len(published)))
        if stop.is_set():
            print("[api] platform=%s stopped (rate-limited or time budget), stop" % pname, flush=True)

    save_state(state)
    print("[api] run finished, total published=%d" % len(published))
    return 0


if __name__ == "__main__":
    sys.exit(main())
