#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""API 外链发布器：通过公开「内容发布 API」匿名发布含本站链接的文章页，为三站持续增加可收录的外链页面。

平台（无需注册账号/无 API Key）：
  - telegra.ph      Telegraph API（createAccount + createPage），独立 token，按站保存
  - graph.org       Telegraph 同构 API（独立域名，链接 follow），账号 token 单独保存
  - glanote.com     POST /api/articles  {title, content(markdown)} → 公开 url（每 IP 每小时 10 篇）
  - write.as        POST /api/posts     {title, body(markdown)}（匿名发布）
  - rentry.co       GET 取 csrf cookie → POST /api/new（markdown 粘贴页）

发布记录与账号 token 存在 _backlinks/logs/api_publish_state.json，已用关键词不再重复；单次每个平台默认发 --per-platform 篇。
用法：python3 _backlinks/api_publish.py [--per-platform 2] [--dry-run] [--platforms telegraph,graphorg,glanote,writeas,rentry]
"""
import argparse
import datetime
import json
import os
import random
import re
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
STATE = os.path.join(HERE, "logs", "api_publish_state.json")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}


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
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)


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
                intro = " ".join(p.get("intro") or []) if isinstance(p.get("intro"), list) else (p.get("intro") or "")
                products.append({"name": p.get("name"), "url": url, "tagline": p.get("tagline") or "", "series": p.get("series") or "", "intro": intro})
    except Exception:
        pass
    articles = []
    try:
        aj = json.load(open(os.path.join(REPO, "ai", "articles.json"), encoding="utf-8"))
        articles = [a for a in aj.get("articles", []) if a.get("url") and a.get("title")]
    except Exception:
        pass
    kws = []
    for cand in ("_build/kw_pool_%s.json" % key,):
        try:
            kws = json.load(open(os.path.join(REPO, cand), encoding="utf-8"))
        except Exception:
            pass
    # 关键词池不够时用文章标题补位
    pool = []
    for k in kws:
        if k.get("kw"):
            pool.append({"kw": k["kw"], "title": k.get("title") or k["kw"], "scene": k.get("scene") or ""})
    for a in articles[:2000]:
        t = re.split(r"[？?｜|]", a.get("title") or "")[0].strip()
        if t and len(t) >= 6:
            pool.append({"kw": t, "title": a.get("title"), "scene": a.get("category") or ""})
    info["products"] = products
    info["articles"] = articles
    info["kw_pool"] = pool
    return info


def pick_bits(site, rnd):
    prod = rnd.choice(site["products"]) if site["products"] else None
    art = rnd.choice(site["articles"]) if site["articles"] else None
    return prod, art


def build_doc(site, kwitem, rnd):
    """返回 {"title": str, "blocks": [[segment, ...], ...]}，segment 为 str 或 ("a", anchor, href)。"""
    kw = kwitem["kw"]
    scene = kwitem.get("scene") or "工业与交通"
    prod, art = pick_bits(site, rnd)
    pname = prod["name"] if prod else "直流远供电源"
    purl = prod["url"] if prod else site["base"] + "/products/"
    tagline = (prod.get("tagline") if prod else "") or "局端升压、线路传输、末端降压的成套直流远供方案"
    home = site["base"] + "/"
    title = kwitem.get("title") or kw
    if len(title) > 60:
        title = kw[:60]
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
    b4 = ["参考做法：", ]
    if art:
        b4 += ["可延伸阅读 ", ("a", re.split(r"[？?｜|]", art["title"])[0][:40], art["url"]), "；"]
    b4 += ["更多产品与方案见 ", ("a", site["name"], home), "。"]
    blocks = [b1, b2, b3, b4]
    return {"title": title, "blocks": blocks, "kw": kw, "product": pname, "article": (art or {}).get("url", "")}


def to_markdown(doc):
    out = ["# " + doc["title"], ""]
    for b in doc["blocks"]:
        buf = []
        for s in b:
            if isinstance(s, tuple):
                buf.append("[%s](%s)" % (s[1], s[2]))
            else:
                buf.append(s)
        out.append("".join(buf))
        out.append("")
    return "\n".join(out).strip() + "\n"


def to_plain(doc):
    out = []
    for b in doc["blocks"]:
        out.append("".join((s[1] if isinstance(s, tuple) else s) for s in b))
    return "\n\n".join(out)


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
def get_account(state, platform, site):
    acc = state.setdefault("accounts", {}).get(platform)
    if acc and acc.get("token"):
        return acc["token"]
    api = "https://api.telegra.ph" if platform == "telegraph" else "https://api.graph.org"
    r = requests.get(api + "/createAccount", params={
        "short_name": ("nhpwr" + site["key"])[:32],
        "author_name": site["name"][:64]}, headers=UA, timeout=25)
    j = r.json()
    if not j.get("ok"):
        raise RuntimeError("createAccount failed: %s" % str(j)[:200])
    tok = j["result"]["access_token"]
    state["accounts"][platform] = {"token": tok, "at": now()}
    return tok


def publish_telegraph(state, site, doc, platform):
    api = "https://api.telegra.ph" if platform == "telegraph" else "https://api.graph.org"
    tok = get_account(state, platform, site)
    r = requests.post(api + "/createPage", data={
        "access_token": tok,
        "title": doc["title"][:128],
        "author_name": site["name"][:64],
        "content": json.dumps(to_telegraph(doc), ensure_ascii=False),
        "return_content": "true",
    }, headers=UA, timeout=30)
    j = r.json()
    if not j.get("ok"):
        raise RuntimeError("createPage failed: %s" % str(j)[:200])
    return j["result"]["url"]


def publish_glanote(state, site, doc, platform):
    r = requests.post("https://glanote.com/api/articles", json={"title": doc["title"], "content": to_markdown(doc)},
                      headers={**UA, "Content-Type": "application/json"}, timeout=40)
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
        raise RuntimeError("glanote no url in response: %s" % str(j)[:200])
    return u


def publish_writeas(state, site, doc, platform):
    r = requests.post("https://write.as/api/posts", json={"title": doc["title"], "body": to_markdown(doc)},
                      headers={**UA, "Content-Type": "application/json"}, timeout=40)
    if r.status_code not in (200, 201):
        raise RuntimeError("write.as HTTP %s: %s" % (r.status_code, r.text[:200]))
    j = r.json()
    d = j.get("data") or {}
    if not d.get("slug"):
        raise RuntimeError("write.as no slug: %s" % str(j)[:200])
    return "https://write.as/%s" % d["slug"]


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
    # 先 JSON，失败改表单编码
    r = s.post(host + "/api/new", json={"csrfmiddlewaretoken": csrf, "url": slug, "edit_code": code, "text": md},
               headers=hdr, timeout=30)
    try:
        j = r.json()
    except Exception:
        j = None
    if not (j and (str(j.get("status")) in ("200", "201") or j.get("url"))):
        r2 = s.post(host + "/api/new", data={"csrfmiddlewaretoken": csrf, "url": slug, "edit_code": code, "text": md},
                    headers=hdr, timeout=30)
        try:
            j2 = r2.json()
        except Exception:
            j2 = None
        if j2 and (str(j2.get("status")) in ("200", "201") or j2.get("url")):
            return j2.get("url") or ("https://rentry.co/%s" % slug)
        raise RuntimeError("rentry json=%s / form=%s" % (str(j)[:150], (r2.text or "")[:150]))
    return j.get("url") or ("https://rentry.co/%s" % slug)


PLATFORMS = {
    "telegraph": publish_telegraph,
    "graphorg": lambda st, si, d, p="graphorg": publish_telegraph(st, si, d, "graphorg"),
    "glanote": publish_glanote,
    "writeas": publish_writeas,
    "rentry": publish_rentry,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-platform", type=int, default=2, help="每个平台本次最多新发几篇")
    ap.add_argument("--platforms", default="telegraph,graphorg,glanote,rentry")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    site = load_site()
    state = load_state()
    used = set(state.get("used_titles") or [])
    rnd = random.Random(int(time.time() // 3600))
    pool = [k for k in site["kw_pool"] if k["kw"] not in used]
    if not pool:
        pool = site["kw_pool"]
    rnd.shuffle(pool)

    picked = []
    for k in pool:
        if len(picked) >= max(1, args.per_platform) * 2:
            break
        picked.append(k)
    print("[api] site=%s pool=%d used=%d picked=%d" % (site["key"], len(site["kw_pool"]), len(used), len(picked)))

    docs = [build_doc(site, k, rnd) for k in picked]
    if args.dry_run:
        print(to_markdown(docs[0]))
        return 0

    published = state.setdefault("published", [])
    for pname in [p.strip() for p in args.platforms.split(",") if p.strip()]:
        fn = PLATFORMS.get(pname)
        if not fn:
            continue
        ok_count = 0
        remaining = [d for d in docs if not any(x.get("platform") == pname and x.get("kw") == d["kw"] for x in published)]
        for doc in remaining:
            if ok_count >= args.per_platform:
                break
            try:
                url = fn(state, site, doc, pname)
                published.append({"platform": pname, "url": url, "kw": doc["kw"], "title": doc["title"], "at": now(), "site": site["key"]})
                state.setdefault("used_titles", []).append(doc["kw"])
                state.setdefault("platform_status", {})[pname] = {"ok": True, "at": now()}
                ok_count += 1
                print("[api] OK  %s %s -> %s" % (pname, doc["title"][:30], url), flush=True)
                save_state(state)
                time.sleep(2)
            except Exception as e:
                state.setdefault("platform_status", {})[pname] = {"ok": False, "at": now(), "err": str(e)[:200]}
                print("[api] ERR %s: %s" % (pname, str(e)[:200]), flush=True)
                break
    save_state(state)
    print("[api] done, total published=%d" % len(published))
    return 0


if __name__ == "__main__":
    sys.exit(main())
