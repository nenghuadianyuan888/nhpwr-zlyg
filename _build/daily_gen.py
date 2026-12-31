# -*- coding: utf-8 -*-
"""每日内容生成：为指定站点生成 N 篇（默认 10 篇）中文技术文章并写入 _build/posts_extra_<key>.json。
用法：python3 _build/daily_gen.py --site zhiliu [--date YYYY-MM-DD] [--count 10]
可重复执行（同一天同一编号自动跳过，不会重复追加）。"""
import argparse
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import site_defs as D
import common
import articles
import keyword_expand

BJ = datetime.timezone(datetime.timedelta(hours=8))


def today_bj():
    return datetime.datetime.now(BJ).date().isoformat()


def extra_path(key):
    return os.path.join(HERE, f"posts_extra_{key}.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True, choices=D.SITE_ORDER)
    ap.add_argument("--date", default="")
    ap.add_argument("--count", type=int, default=10)
    args = ap.parse_args()
    date_str = args.date or today_bj()
    key = args.site
    p = extra_path(key)
    existing = []
    if os.path.exists(p):
        try:
            existing = json.load(open(p, encoding="utf-8"))
        except Exception:
            existing = []
    existing = [x for x in existing if x.get("body")]
    keys = {x.get("key") for x in existing}
    titles = {x.get("title", "") for x in existing}

    site = common.build_ctx(key)
    # 初始文章标题也算已占用
    for x in site["posts"]:
        titles.add(x.get("title", ""))
    raw = site["plan"]["topics"]
    # 自动扩词：取当天扩词池（不足自动补齐），按扩词生成文章；当天文章已存在则直接跳过（幂等）；
    # 扩词池耗尽（异常/无种子词）时回退到规划表选题的老逻辑。
    kw_items = []
    today_existing = [x for x in existing if x.get("date") == date_str]
    if today_existing:
        candidates = []
    else:
        try:
            kw_items = keyword_expand.ensure(key, date_str, args.count)
        except Exception as e:
            print("KW_EXPAND_FALLBACK:", e)
        if kw_items:
            candidates = articles.make_kw_posts(site, kw_items, date_str, args.count)
        else:
            candidates = articles.make_daily_posts(site, raw, date_str, args.count)
    added = []
    for i, post in enumerate(candidates):
        k = post["key"]
        if k in keys:
            continue
        # 标题若撞车，追加日期后缀保证唯一（关键词仍保留在标题前部）
        if post["title"] in titles:
            post["title"] = post["title"].rstrip("？?") + f"（{date_str} 第{i+1}篇）"
        titles.add(post["title"]); keys.add(k)
        existing.append(post); added.append(post)

    # 按日期、key 排序，最新在前
    existing.sort(key=lambda x: (x.get("date", ""), x.get("key", "")), reverse=True)
    json.dump(existing, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # 扩词池回写：把当天已出文章的扩词标记为已使用（幂等，重复运行只更新状态）
    try:
        n_used = keyword_expand.mark_used(key, date_str, existing)
        if n_used:
            print(f"KW_USED site={key} date={date_str} marked={n_used}")
    except Exception as e:
        print("KW_MARK_SKIPPED:", e)

    # 记录本次新增，供发布步骤读取
    daily_log = {"site": key, "date": date_str, "added": [{"key": x["key"], "title": x["title"], "rel": x["rel"]} for x in added],
                 "kw_expand": len(kw_items), "total_extra": len(existing), "run_at": datetime.datetime.now(BJ).strftime("%Y-%m-%d %H:%M:%S +0800")}
    json.dump(daily_log, open(os.path.join(HERE, f"last_daily_{key}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"DAILY_GEN site={key} date={date_str} added={len(added)} skipped={args.count - len(added)} total_extra={len(existing)}")
    for x in added:
        print("  +", x["key"], x["title"])


if __name__ == "__main__":
    main()