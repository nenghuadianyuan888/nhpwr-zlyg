# -*- coding: utf-8 -*-
"""自动扩词：以站点核心词为种子，按「场景 × 问题模板」自动扩展长尾关键词，
写入 _build/kw_pool_<site>.json，供 daily_gen.py 据此生成当日文章（标题即长尾问句）。

用法：
  python3 _build/keyword_expand.py --site zlyg [--date YYYY-MM-DD] [--count 10] [--dry-run]
幂等：同一 --date 的扩词数量达到 count 后不再重复扩词；重复执行不会重复追加。
"""
import argparse
import datetime
import json
import os
import re
import sys
from datetime import date as _date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import site_defs as D
import articles

BJ = datetime.timezone(datetime.timedelta(hours=8))

# 各站核心种子词（用于扩词组合）
SEEDS = {
    "zlyg": ["直流远供电源", "直流远供系统", "远距离供电系统", "直流远供", "高压直流远供",
             "远供电源", "远距离供电", "直流远供设备", "直流远供电源系统", "远供系统"],
    "ygdy": ["远供电源设备", "局端电源发生器", "隔离电源转换器", "远端机", "远供电源模块",
             "模块化远供电源", "远供电源发生器", "远供隔离电源", "远供电源机架", "直流远供设备"],
    "ygdyg": ["远供电源柜", "户外远供电源柜", "终端智能电源转换柜", "户外一体化远供电源柜", "远供配电柜",
              "远供转换柜", "智能室外远供电源柜", "远供电源机柜", "远供成套柜", "户外远供机柜"],
}

# 场景词（应用领域）
SCENES = ["高速公路", "隧道", "视频监控", "通信基站", "工业园区", "机场",
          "港口码头", "矿区", "城市管廊", "市政道路", "景区", "收费站"]

# 问题模板：(kw 模板, 标题后缀, 对应文章角度 code, 分类)
#   {s} = 场景词, {k} = 核心词；kw 不含标点，title = kw + 后缀
TEMPLATES = [
    ("{s}{k}怎么选型", "？关键参数与配置要点", "headend", "选型计算"),
    ("{s}{k}压降怎么算", "？附计算步骤与算例", "voltage", "选型计算"),
    ("{s}{k}负载怎么统计", "？同时率与 20% 余量的取法", "load", "选型计算"),
    ("{s}{k}电缆截面怎么选", "？按距离与电流核算", "cable", "选型计算"),
    ("{s}{k}末端电压怎么匹配", "？48V/220V 最低输入核对", "terminal", "选型计算"),
    ("{s}{k}防雷接地怎么做", "？SPD 分级与等电位做法", "surge", "方案设计"),
    ("{s}{k}拓扑怎么设计", "？点对点、集中供电与分段对比", "topology", "方案设计"),
    ("{s}{k}后期怎么扩容", "？主干线与回路预留要点", "expand", "方案设计"),
    ("{s}{k}怎么远程监控", "？RS485、告警与远程重启", "om", "运维排查"),
    ("{s}{k}询价要提供哪些参数", "？6 项资料清单", "quote", "选型计算"),
    ("{s}{k}多少钱一套", "？报价构成与配置清单", "quote", "选型计算"),
    ("{s}{k}厂家怎么选", "？资质、案例与交付核验清单", "headend", "原理认知"),
    ("{s}{k}安装要注意什么", "？施工与验收要点", "topology", "施工安装"),
    ("{s}{k}怎么调试", "？送电前检查与调试步骤", "om", "施工安装"),
    ("{s}{k}常见故障有哪些", "？原因与排查顺序", "om", "运维排查"),
    ("{s}{k}日常怎么维护", "？月度与季度巡检清单", "om", "运维排查"),
    ("{s}{k}工作原理是什么", "？局端到末端全链路讲清", "topology", "原理认知"),
    ("{s}{k}和就近取电有什么区别", "？初装、电费与运维对比", "topology", "原理认知"),
    ("{s}{k}招标参数怎么写", "？关键技术指标清单", "quote", "选型计算"),
    ("{s}{k}有哪些型号", "？按功率与距离选型", "headend", "原理认知"),
]


def pool_path(key):
    return os.path.join(HERE, f"kw_pool_{key}.json")


def _norm(s):
    return re.sub(r"[\s？?，,。.、：:；;（）()\-—/·|]+", "", str(s or "")).lower()


def load_pool(key):
    p = pool_path(key)
    if os.path.exists(p):
        try:
            data = json.load(open(p, encoding="utf-8"))
            if isinstance(data, list):
                return [x for x in data if isinstance(x, dict) and x.get("kw")]
        except Exception:
            pass
    return []


def save_pool(key, pool):
    json.dump(pool, open(pool_path(key), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def _used_strings(key, pool):
    """已占用集合：历史扩词 + 规划表选题 + 已发布文章标题/关键词，避免重复。"""
    used = set()
    for x in pool:
        used.add(_norm(x.get("kw")))
        used.add(_norm(x.get("title")))
    try:
        plan = json.load(open(os.path.join(HERE, "plans.json"), encoding="utf-8")).get(key, {})
        for t in articles.norm_topics(plan.get("topics", []), key):
            used.add(_norm(t.get("title")))
            used.add(_norm(t.get("kw")))
    except Exception:
        pass
    try:
        extra = json.load(open(os.path.join(HERE, f"posts_extra_{key}.json"), encoding="utf-8"))
        for p in extra:
            used.add(_norm(p.get("title")))
            used.add(_norm(p.get("kw")))
    except Exception:
        pass
    return used


def ensure(key, date_str, count=10):
    """确保 date_str 当天有 count 个扩词（不足则自动补齐），返回当天的扩词条目列表。
    若当天文章已经生成过（posts_extra 里已有该日期），返回 []，避免产生用不上的词。"""
    try:
        extra = json.load(open(os.path.join(HERE, f"posts_extra_{key}.json"), encoding="utf-8"))
        if any(p.get("date") == date_str for p in extra):
            return []
    except Exception:
        pass
    pool = load_pool(key)
    today = [x for x in pool if x.get("date") == date_str]
    need = count - len(today)
    if need <= 0:
        return today[:count]
    used = _used_strings(key, pool)
    seeds = SEEDS.get(key) or [D.SITES[key].get("short", key)]
    y, m, d = [int(x) for x in date_str.split("-")]
    dnum = _date(y, m, d).timetuple().tm_yday
    combos = len(SCENES) * len(seeds)
    # 一天内优先用互不重复的问题模板（10 篇=10 个不同角度），场景与种子词按日期轮转
    tpl_order = [(dnum * 7 + i) % len(TEMPLATES) for i in range(len(TEMPLATES))]
    added, used_tpl = [], set()
    for i in range(len(TEMPLATES)):
        if len(added) >= need:
            break
        t_i = tpl_order[i]
        if t_i in used_tpl:
            continue
        tpl, suffix, code, cat = TEMPLATES[t_i]
        for a in range(combos):
            k = (dnum * 37 + i * 13 + a) % combos
            si, ki = divmod(k, len(seeds))
            scene, seed = SCENES[si], seeds[ki]
            kw = tpl.format(s=scene, k=seed)
            title = kw + suffix
            if _norm(kw) in used or _norm(title) in used:
                continue
            if len(kw) > 26 or len(title) > 46:
                continue
            item = {"kw": kw, "title": title, "code": code, "cat_zh": cat,
                    "scene": scene, "seed": seed, "date": date_str, "used": False}
            pool.append(item)
            today.append(item)
            added.append(item)
            used.add(_norm(kw))
            used.add(_norm(title))
            used_tpl.add(t_i)
            break
    if added:
        pool.sort(key=lambda x: (x.get("date", ""), x.get("kw", "")), reverse=True)
        save_pool(key, pool)
    return today[:count]


def mark_used(key, date_str, posts):
    """daily_gen 生成文章后，把当天扩词条目标记为已使用并记录文章 key。"""
    pool = load_pool(key)
    by_title = {_norm(p.get("title")): p.get("key") for p in posts}
    changed = 0
    for x in pool:
        if x.get("date") != date_str:
            continue
        k = by_title.get(_norm(x.get("title")))
        if k:
            x["used"] = True
            x["key"] = k
            changed += 1
    if changed:
        save_pool(key, pool)
    return changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True, choices=D.SITE_ORDER)
    ap.add_argument("--date", default="")
    ap.add_argument("--count", type=int, default=10)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    date_str = args.date or datetime.datetime.now(BJ).date().isoformat()
    if args.dry_run:
        pool = load_pool(args.site)
        have = [x for x in pool if x.get("date") == date_str]
        print(f"KW_EXPAND site={args.site} date={date_str} pool={len(pool)} today={len(have)}")
        for x in have:
            print("  ·", x.get("title"))
        return
    before = len([x for x in load_pool(args.site) if x.get("date") == date_str])
    items = ensure(args.site, date_str, args.count)
    print(f"KW_EXPAND site={args.site} date={date_str} new={len(items) - before} today_total={len(items)} pool_total={len(load_pool(args.site))}")
    for x in items[before:]:
        print("  +", x.get("title"))


if __name__ == "__main__":
    main()
