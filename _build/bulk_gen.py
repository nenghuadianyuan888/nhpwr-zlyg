# -*- coding: utf-8 -*-
"""把标题库展开为可重复构建的批量文章计划 bulk_plan_<key>.json。

用法： python3 _build/bulk_gen.py --titles ../title_work/titles.json
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))

SCENES = {
    "zhiliu": ["平安城市", "油气管道", "高速公路服务区", "边防卡口", "水利泵站", "矿区照明", "机场围界", "海岛基站", "市政综合管廊", "远郊养殖场"],
    "suidao": ["地铁区间", "公路长隧道", "铁路隧道", "隧道群连接段", "城市地下通道", "山岭隧道斜井", "跨江隧道", "隧道机电洞室", "隧道应急照明", "隧道风机段"],
    "gaosu": ["长下坡路段", "高速公路服务区", "收费站广场", "路侧监控杆", "隧道口过渡段", "桥梁段", "省界卡口", "养护工区", "ETC 门架", "互通立交"],
    "cctv": ["背街小巷监控立杆", "校园安防", "园区周界", "河道监控", "森林防火瞭望", "雪亮工程", "工地临监", "景区步道", "港口堆场", "乡镇道路卡口"],
    "tongxin": ["5G 基站", "铁塔站址", "卫星地面站", "微波中继站", "边缘机房", "室分远端", "应急通信车", "海岛站点", "山区拉远站", "管道沿线阀室通信"],
}
CAT_KEYS = ["选型指南", "线缆与距离", "方案对比", "设计规范", "故障排查", "施工安装", "运维保养", "成本与报价", "案例复盘", "标准与认证", "能效与损耗", "趋势观察"]


def h(s):
    return int(hashlib.md5(s.encode()).hexdigest()[:10], 16)


def pick_num(title, pat, lo, hi, seed):
    m = re.search(pat, title)
    if m:
        try:
            v = float(m.group(1))
            if lo <= v <= hi:
                return v
        except Exception:
            pass
    span = hi - lo
    return round(lo + (seed % 1000) / 1000 * span, 1)


def build(key, rows):
    vols = [400, 660, 750, 800, 1500]
    start = dt.date(2026, 1, 1)
    end = dt.date(2026, 12, 27)
    total_days = (end - start).days + 1
    out = []
    n = len(rows)
    for i, (title, kw, cat) in enumerate(rows):
        seed = h(key + title)
        # 日期：均匀铺满全年，同日多篇按序号区分
        day = start + dt.timedelta(days=int(i * total_days / n))
        r1 = (seed % 1000) / 1000.0
        r2 = ((seed // 7) % 1000) / 1000.0
        dist = pick_num(title, r"(\d+(?:\.\d+)?)\s*km", 0.3, 30, seed)
        if not re.search(r"\d+(?:\.\d+)?\s*km", title):
            dist = round(0.4 + 11.6 * r1 * r1, 1)
        load = pick_num(title, r"(\d+(?:\.\d+)?)\s*kW", 0.5, 120, seed // 7)
        if not re.search(r"\d+(?:\.\d+)?\s*kW", title):
            load = round(0.6 + 45 * r2 * r2, 1)
        # 电压档位按距离分档抽取，长距离优先高压，短距离优先低压，更贴近工程习惯
        if dist < 1:
            cands = [400, 660]
        elif dist < 3:
            cands = [660, 750, 800]
        elif dist < 6:
            cands = [750, 800, 1500]
        else:
            cands = [800, 1500]
        volt = cands[(seed // 13) % len(cands)]
        # 可行性约束：按 10% 压降、240 mm² 上限反推，保证给出的工况有解（否则提压，再不行降载）
        def feasible(u, p_, d_):
            need = 2 * (p_ * 1000 / u) * d_ * 1000 * 0.0175 / (0.1 * u)
            return need <= 240
        order = [v for v in vols if v >= volt] + [v for v in vols if v < volt]
        for u in order:
            if feasible(u, load, dist):
                volt = u
                break
        else:
            volt = max(vols)
            while load > 0.5 and not feasible(volt, load, dist):
                load = round(load * 0.85, 1)
        out.append({
            "key": "bulk-%04d" % (i + 1), "title": title, "kw": kw, "cat": cat,
            "date": day.isoformat(), "scene": SCENES[key][(seed // 31) % len(SCENES[key])],
            "load": load, "volt": volt, "dist": dist,
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--titles", required=True)
    args = ap.parse_args()
    data = json.load(open(args.titles, encoding="utf-8"))
    for key, rows in data.items():
        plan = build(key, rows)
        path = os.path.join(HERE, f"bulk_plan_{key}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(plan, f, ensure_ascii=False, indent=0)
        print(key, len(plan), os.path.getsize(path) // 1024, "KB", plan[0]["title"], plan[-1]["date"])


if __name__ == "__main__":
    main()
