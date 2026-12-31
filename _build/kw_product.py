# -*- coding: utf-8 -*-
"""产品词扩词 → 批量文章计划（_build/bulk_plan_<key>.json），供全站批量发布使用。

种子词（用户指定 5 个）：
    远程供电系统 / 远距离供电设备 / 直流远供电源 / 高速公路远程供电 / 隧道升压降压器

做法：每站一组「产品词头」，按 6 个层级组合出产品类长尾关键词（只要产品词，不含问句）：
    A 词头本身                        例：直流远供电源
    B 场景 + 词头                     例：高速公路直流远供电源
    C 规格 + 词头（电压 / 功率）      例：750V直流远供电源 / 30kW远距离供电设备
    D 词头 + 交易/参数后缀            例：直流远供电源厂家 / 隧道升压降压器价格 / 参数
    E 场景 + 电压 + 词头              例：隧道750V直流远供电源
    F 场景 + 词头 + 后缀              例：收费站远供电源柜厂家

每条关键词生成 1 条文章计划：关键字段（kw/title/cat/date/scene/load/volt/dist）写入 JSON，
正文由 articles.build_bulk_posts() 在构建时调用 bulk_lib.make_post() 按哈希确定性生成
（同一计划永远得到同一篇，不把正文落库，仓库只存计划）。

用法：
    python3 _build/kw_product.py --all                 # 三站合计 10000 篇（3334 / 3333 / 3333）
    python3 _build/kw_product.py --site zlyg --count 3334
    python3 _build/kw_product.py --site zlyg --dry --limit 20
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# 三站篇数（合计 10000）
DEFAULT_COUNTS = {"zlyg": 3334, "ygdy": 3333, "ygdyg": 3333}
DATE_START = "2026-01-01"
DATE_END = "2026-12-30"

# 应用场景（30）
SCENES = [
    "高速公路", "公路隧道", "铁路隧道", "地铁隧道", "城市隧道", "收费站", "服务区", "ETC门架",
    "路侧监控杆", "桥梁", "治安卡口", "通信基站", "5G基站", "山区", "海岛", "矿区",
    "港口码头", "机场", "综合管廊", "市政道路", "工业园区", "铁路沿线", "水利泵站", "森林防火",
    "景区", "光伏电站", "风电场", "边防哨所", "养殖场", "雪亮工程",
]

VOLTS = ["400V", "660V", "750V", "800V", "1000V", "1500V"]
POWERS_LARGE = ["10kW", "20kW", "30kW", "50kW", "80kW", "100kW", "150kW"]
POWERS_SMALL = ["1kW", "2kW", "3kW", "5kW", "8kW", "10kW"]

# 电压 ↔ 功率 的合理搭配（保证 ≤240 mm² 铜芯、10% 压降下有线可解）
POWER_BY_VOLT = {
    "400V": ["5kW", "10kW", "20kW", "30kW"],
    "660V": ["10kW", "20kW", "30kW", "50kW"],
    "750V": ["10kW", "20kW", "30kW", "50kW", "80kW"],
    "800V": ["20kW", "30kW", "50kW", "80kW", "100kW"],
    "1000V": ["30kW", "50kW", "80kW", "100kW", "150kW"],
    "1500V": ["50kW", "80kW", "100kW", "150kW"],
}
SMALL_VOLTS = ["400V", "660V", "750V", "800V"]
SMALL_POWER_BY_VOLT = {
    "400V": ["1kW", "2kW", "3kW", "5kW"],
    "660V": ["1kW", "2kW", "3kW", "5kW", "8kW"],
    "750V": ["2kW", "3kW", "5kW", "8kW", "10kW"],
    "800V": ["2kW", "3kW", "5kW", "8kW", "10kW"],
}

# 交易 / 参数后缀（产品词常见商业后缀），以及对应文章分类
SUFFIXES = [
    ("厂家", "成本与报价"), ("价格", "成本与报价"), ("报价", "成本与报价"), ("多少钱", "成本与报价"),
    ("型号", "选型指南"), ("参数", "选型指南"), ("选型", "选型指南"), ("规格", "选型指南"),
    ("定制", "方案对比"), ("批发", "成本与报价"), ("供应商", "成本与报价"), ("生产厂家", "成本与报价"),
    ("接线图", "施工安装"), ("原理", "选型指南"), ("安装", "施工安装"), ("维修", "故障排查"),
    ("说明书", "标准与认证"), ("尺寸", "标准与认证"), ("重量", "标准与认证"), ("价格表", "成本与报价"),
]

GENERIC_CATS = ["选型指南", "设计规范", "方案对比", "案例复盘", "能效与损耗", "趋势观察", "标准与认证", "线缆与距离", "运维保养"]

# 产品词头：(词头, 规格档)  sys=系统/大功率  dev=设备  small=末端小功率  cab=柜体
PRODUCT_HEADS = {
    "zlyg": [
        ("直流远供电源", "sys"), ("直流远供电源系统", "sys"), ("直流远供系统", "sys"), ("直流远供设备", "sys"),
        ("高压直流远供电源", "sys"), ("高压直流远供系统", "sys"), ("远程供电系统", "sys"), ("远程供电设备", "sys"),
        ("远程供电电源", "sys"), ("远距离供电系统", "sys"), ("远距离供电设备", "sys"), ("远距离供电电源", "sys"),
        ("远距离直流供电系统", "sys"), ("远距离直流远供系统", "sys"), ("高速公路远程供电", "sys"),
        ("高速公路远程供电系统", "sys"), ("高速公路远程供电电源", "sys"), ("高速公路远供电源", "sys"),
        ("高速公路直流远供系统", "sys"), ("高速公路直流远供设备", "sys"), ("隧道远程供电系统", "sys"),
        ("隧道直流远供电源", "sys"), ("隧道远距离供电系统", "sys"), ("直流远供升压电源", "sys"),
        ("直流远供降压电源", "sys"), ("直流远供电源装置", "sys"), ("隧道升压降压电源", "sys"),
        ("远距离供电模块", "small"), ("远程供电模块", "small"),
    ],
    "ygdy": [
        ("远供电源设备", "dev"), ("远供电源发生器", "dev"), ("局端电源发生器", "dev"), ("直流远供电源发生器", "dev"),
        ("远供隔离电源", "dev"), ("隔离电源转换器", "dev"), ("远供隔离转换器", "dev"), ("远供远端机", "small"),
        ("直流远供远端机", "small"), ("远端机", "small"), ("远供电源模块", "small"), ("模块化远供电源", "dev"),
        ("远供电源机架", "dev"), ("模块化远供电源机架", "dev"), ("远距离供电设备", "dev"), ("远距离供电装置", "dev"),
        ("远程供电装置", "dev"), ("远供电源装置", "dev"), ("直流远供电源设备", "dev"), ("高速公路远供设备", "dev"),
        ("高速公路远程供电设备", "dev"), ("隧道远供设备", "dev"), ("隧道升压降压装置", "dev"), ("隧道升压器", "dev"),
        ("隧道降压器", "dev"), ("直流升压器", "dev"), ("直流降压器", "dev"), ("远供升压模块", "small"),
    ],
    "ygdyg": [
        ("远供电源柜", "cab"), ("户外远供电源柜", "cab"), ("户外一体化远供电源柜", "cab"), ("智能室外远供电源柜", "cab"),
        ("远供配电柜", "cab"), ("综合智能配电远供柜", "cab"), ("终端智能电源转换柜", "cab"), ("远供转换柜", "cab"),
        ("远供电源机柜", "cab"), ("远供成套柜", "cab"), ("户外远供机柜", "cab"), ("直流远供电源柜", "cab"),
        ("一体化远供电源柜", "cab"), ("隧道升压降压器", "dev"), ("隧道升压降压柜", "cab"), ("隧道升压降压电源柜", "cab"),
        ("隧道升压柜", "cab"), ("隧道降压柜", "cab"), ("高速公路远供电源柜", "cab"), ("高速公路远程供电柜", "cab"),
        ("户外直流远供电源柜", "cab"), ("防水远供电源柜", "cab"), ("远供电源配电柜", "cab"), ("远供电源户外柜", "cab"),
        ("远距离供电柜", "cab"), ("远程供电电源柜", "cab"), ("直流远供成套柜", "cab"), ("户外远供配电柜", "cab"),
    ],
}

# 标题模板（关键词在前，后接中性说明；标题即 H1，SEO 标题另取 kw）
TITLE_FULL = [
    "{kw}｜型号、参数与报价说明",
    "{kw}｜厂家报价与选型参数",
    "{kw}｜规格型号_技术参数_价格",
    "{kw}｜选型_安装_接线图",
    "{kw}｜工作原理与配置清单",
    "{kw}｜厂家_价格_型号大全",
]
TITLE_PLAIN = [
    "{kw}｜技术参数与供货说明",
    "{kw}｜选型要点与配置清单",
    "{kw}｜规格书与应用场景",
    "{kw}｜报价构成与交货周期",
]
SUFFIX_WORDS = ("厂家", "供应商", "批发", "价格", "报价", "多少钱", "型号", "参数", "规格",
                "选型", "定制", "接线图", "原理", "安装", "维修", "说明书", "尺寸", "重量")

STD_SECTIONS = [16, 25, 35, 50, 70, 95, 120, 150, 185, 240]
DIST_CANDIDATES = [0.5, 0.8, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 15, 18, 20]


def _h(s):
    return int(hashlib.md5(str(s).encode("utf-8")).hexdigest()[:12], 16)


def plan_path(key):
    return os.path.join(HERE, f"bulk_plan_{key}.json")


def _has_scene(head):
    """词头本身已经带场景限定（如“高速公路远供电源”“隧道升压降压器”）时不再叠加场景前缀，避免出现“养殖场高速公路…”这类生硬组合。"""
    return any(sc in head for sc in SCENES) or "隧道" in head or "高速" in head


def _scenes_for(head):
    if _has_scene(head):
        return []
    out = []
    for sc in SCENES:
        if head.startswith(sc) or sc.endswith(head[:2]) or head.startswith(sc[-2:]):
            continue
        out.append(sc)
    return out


def _volts_for(scale):
    return SMALL_VOLTS if scale == "small" else VOLTS


def _powers_for(scale):
    if scale == "small":
        return POWERS_SMALL
    return POWERS_LARGE


def _parse_spec(kw, scale):
    """从关键词里解析电压/功率；没有写规格的按哈希从合理搭配里取。"""
    vm = re.search(r"(\d+)V", kw)
    pm = re.search(r"(\d+)kW", kw)
    v = int(vm.group(1)) if vm else None
    p = int(pm.group(1)) if pm else None
    h = _h(kw)
    table = SMALL_POWER_BY_VOLT if scale == "small" else POWER_BY_VOLT
    if v and not p:
        cands = table.get(f"{v}V") or table["750V"]
        p = int(cands[h % len(cands)].rstrip("kW"))
    elif p and not v:
        cands = [vv for vv, pl in table.items() if f"{p}kW" in pl] or ["750V"]
        v = int(cands[(h >> 3) % len(cands)].rstrip("V"))
    elif not v and not p:
        vv = _volts_for(scale)[h % len(_volts_for(scale))]
        v = int(vv.rstrip("V"))
        cands = table.get(vv) or ["10kW"]
        p = int(cands[(h >> 5) % len(cands)].rstrip("kW"))
    return v, p


def _pick_dist(kw, v, p):
    """按 ≤240 mm² 铜芯、10% 压降反推最长可送距离，再在候选里按哈希取一个可行值。"""
    dmax = 24.0 * v * v / (35000.0 * p)          # km，对应 240 mm² 上限
    limit = min(dmax * 0.9, 20.0)
    ok = [d for d in DIST_CANDIDATES if d <= limit]
    if not ok:
        return round(max(0.3, limit), 1)
    far = [d for d in ok if d >= 2.0]
    pool = far if (far and ("远" in kw or "远程" in kw or "远供" in kw or "高速" in kw)) else ok
    return pool[_h(kw + "dist") % len(pool)]


def _make_title(kw):
    h = _h(kw + "title")
    if any(w in kw for w in SUFFIX_WORDS):
        return TITLE_PLAIN[h % len(TITLE_PLAIN)].format(kw=kw)
    return TITLE_FULL[h % len(TITLE_FULL)].format(kw=kw)


def build_items(key, count, exclude=None):
    heads = PRODUCT_HEADS[key]
    items, seen = [], set(exclude or ())

    def push(kw, tier, cat="", scene="", scale="sys"):
        kw = (kw or "").strip()
        if not kw or kw in seen or len(kw) > 22:
            return False
        seen.add(kw)
        h = _h(kw)
        if not cat:
            cat = GENERIC_CATS[h % len(GENERIC_CATS)]
        if not scene:
            # 场景：关键词里带场景词就用它（“隧道”“高速”归并到对应场景），否则按哈希取
            hit = next((s for s in SCENES if s in kw), "")
            if not hit:
                hit = "公路隧道" if "隧道" in kw else ("高速公路" if "高速" in kw else "")
            scene = hit or SCENES[(h >> 7) % len(SCENES)]
        items.append({"kw": kw, "tier": tier, "cat": cat, "scene": scene, "scale": scale})
        return True

    # A 词头本身
    for head, scale in heads:
        push(head, "A", scale=scale)
    # B 场景 + 词头
    for head, scale in heads:
        for sc in _scenes_for(head):
            push(sc + head, "B", scene=sc, scale=scale)
    # C 规格 + 词头
    for head, scale in heads:
        for v in _volts_for(scale):
            push(v + head, "C", scale=scale)
        for p in _powers_for(scale):
            push(p + head, "C", scale=scale)
    # D 词头 + 后缀
    for head, scale in heads:
        for suf, cat in SUFFIXES:
            push(head + suf, "D", cat=cat, scale=scale)

    base_n = len(items)
    if base_n >= count:
        return items[:count]

    # E 场景 + 电压 + 词头 ；F 场景 + 词头 + 后缀（按哈希打散后交替取用）
    pool_e, pool_f = [], []
    for head, scale in heads:
        for sc in _scenes_for(head):
            for v in _volts_for(scale):
                pool_e.append((sc + v + head, sc, "", scale))
            for suf, cat in SUFFIXES:
                pool_f.append((sc + head + suf, sc, cat, scale))
    pool_e.sort(key=lambda x: _h(x[0]))
    pool_f.sort(key=lambda x: _h(x[0]))
    ie = if_ = 0
    while len(items) < count and (ie < len(pool_e) or if_ < len(pool_f)):
        while ie < len(pool_e):
            kw, sc, cat, scale = pool_e[ie]
            ie += 1
            if push(kw, "E", cat=cat, scene=sc, scale=scale):
                break
        while if_ < len(pool_f):
            kw, sc, cat, scale = pool_f[if_]
            if_ += 1
            if push(kw, "F", cat=cat, scene=sc, scale=scale):
                break
    return items[:count]


def assign_dates(items):
    """发布日期：在 DATE_START..DATE_END 之间按哈希顺序均匀铺开（每天约 9 篇/站）。"""
    d0 = datetime.date.fromisoformat(DATE_START)
    d1 = datetime.date.fromisoformat(DATE_END)
    span = (d1 - d0).days
    n = len(items)
    order = sorted(range(n), key=lambda i: _h(items[i]["kw"] + "date"))
    for rank, idx in enumerate(order):
        items[idx]["date"] = (d0 + datetime.timedelta(days=(rank * span) // max(1, n - 1))).isoformat()
    return items


def make_plan(key, count, exclude=None):
    raw = build_items(key, count, exclude=exclude)
    assign_dates(raw)
    plan = []
    for i, it in enumerate(raw):
        kw = it["kw"]
        scale = it.get("scale") or "sys"
        v, p = _parse_spec(kw, scale)
        dist = _pick_dist(kw, v, p)
        # 校核：按 10% 压降所需截面不超过 240 mm²
        need = 2 * (p * 1000.0 / v) * dist * 1000 * 0.0175 / (0.1 * v)
        while need > 240 and dist > 0.4:
            dist = round(dist * 0.9, 1)
            need = 2 * (p * 1000.0 / v) * dist * 1000 * 0.0175 / (0.1 * v)
        plan.append({
            "key": "bulk-%04d" % (i + 1), "title": _make_title(kw), "kw": kw, "cat": it["cat"],
            "date": it["date"], "scene": it["scene"], "load": p, "volt": v, "dist": dist, "tier": it["tier"],
        })
    return plan


def write_plan(key, count, exclude=None):
    plan = make_plan(key, count, exclude=exclude)
    with open(plan_path(key), "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=0)
    return plan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default="", choices=["zlyg", "ygdy", "ygdyg"])
    ap.add_argument("--count", type=int, default=0)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--limit", type=int, default=12)
    args = ap.parse_args()
    keys = ["zlyg", "ygdy", "ygdyg"] if (args.all or not args.site) else [args.site]
    used = set()
    for k in keys:
        n = args.count or DEFAULT_COUNTS[k]
        plan = make_plan(k, n, exclude=used)
        used.update(x["kw"] for x in plan)
        if args.dry:
            from collections import Counter
            tiers = Counter(x["tier"] for x in plan)
            cats = Counter(x["cat"] for x in plan)
            print(f"[{k}] {len(plan)} 篇  层级={dict(sorted(tiers.items()))}")
            print("   分类:", dict(cats))
            for x in plan[:args.limit]:
                print("   -", x["key"], x["date"], x["volt"], x["load"], x["dist"], "|", x["title"])
        else:
            with open(plan_path(k), "w", encoding="utf-8") as f:
                json.dump(plan, f, ensure_ascii=False, indent=0)
            print(f"[{k}] wrote {len(plan)} -> {plan_path(k)} ({os.path.getsize(plan_path(k)) // 1024} KB)")


if __name__ == "__main__":
    main()
