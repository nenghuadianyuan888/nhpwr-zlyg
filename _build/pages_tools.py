# -*- coding: utf-8 -*-
"""选型工具、服务支持、新闻列表与文章详情。"""
import json

import site_defs as D
import templates as T
from templates import icon, esc
import common
from pages_core import make_page, bn, en_prefix, nav_of, inquiry_form


def _res(lang, site, key):
    return en_prefix(lang, site["selection"][key]["rel"])


# ---------------------------------------------------------------------------
# 选型指南
# ---------------------------------------------------------------------------
def guide_page(site, zh, lang):
    en = lang == "en"
    ex = site["example"]
    other_calc = "voltage-drop-calculation.html" if site["key"] == "zhiliu" else "voltage-drop.html"
    pdf = f"assets/files/{site['key']}-selection-manual.pdf"
    steps5 = ([
        ("01", "Find the farthest distance", "Measure the real cable route, not straight-line distance. Add risers, loops, spare length and future branches."),
        ("02", "Count the coincident load", "List every load with its rated power and diversity factor. Keep 20%–30% headroom for expansion and peak loads."),
        ("03", "Choose the transmission voltage", f"The DC bus supports 400–1500 V (typical 400 / 660 / 750 / 800 / 1500 V); this example uses {ex['volt']} V. Higher voltage reduces current and drop; stay inside equipment and cable ratings."),
        ("04", "Size the cable and check voltage drop", "Use ΔU = 2 × I × L × ρ / S for a two-wire DC feeder; verify the farthest terminal stays above its minimum input."),
        ("05", "Select head-end and terminal equipment", "Size the head-end from total load and redundancy; choose terminal or outdoor equipment by load voltage, IP rating and cooling."),
    ] if en else [
        ("01", "确定最远距离", "按实际电缆路径统计，不是直线距离；把引上引下、预留长度与后期分支都计入。"),
        ("02", "统计同时运行负载", "逐项列出负载额定功率与同时率，预留 20%–30% 扩展余量，补光灯、加热器等峰值负载单独标注。"),
        ("03", "确定送出电压", f"母线支持 DC 400–1500 V（典型 400 / 660 / 750 / 800 / 1500 V），本项目示例取 DC {ex['volt']} V；距离更远或压降吃紧时可提高送出电压，但不得超过设备与电缆允许范围。"),
        ("04", "选电缆截面并校核压降", "按 ΔU = 2 × I × L × ρ / S 核算最远点，末端电压必须高于远端设备最低输入并留调节余量。"),
        ("05", "配置局端与末端设备", "局端按总负载与冗余选容量，末端按负载电压、IP 等级与散热方式选柜体或模块。"),
    ])
    step_html = T.steps(steps5, lang)
    rows = []
    for dist, load, sec in [(1, 10, 35), (3, 5, 50), (5, 5, 95), (10, 3, 95)]:
        i = round(load * 1000 / ex["volt"])
        drop = round(2 * i * dist * 1000 * 0.0175 / sec, 1)
        end = round(ex["volt"] - drop, 1)
        rows.append([f"{dist} km", f"{load} kW", f"{i} A", f"{sec} mm²", f"{drop} V ({round(drop/ex['volt']*100,1)}%)", f"{end} V"])
    table = T.data_table(["Distance", "Load", "Current", "Cable (Cu)", "Voltage drop", "End voltage"] if en else ["距离", "负载", "电流", "铜芯截面", "压降估算", "末端电压"], rows)
    formula = f'''
<div class="formula-box">
  <div><b>ΔU</b> = 2 × I × L × ρ ÷ S</div>
  <div><b>I</b> = P × 1000 ÷ U</div>
  <p>{'Where I is line current (A), L is one-way distance (m), ρ = 0.0175 Ω·mm²/m for copper at 20 °C and S is conductor cross-section (mm²). The factor 2 accounts for the outgoing and return conductors.' if en else 'I 为线路电流（A），L 为单程距离（m），ρ 取铜电阻率 0.0175 Ω·mm²/m（20 ℃），S 为导体截面（mm²）；系数 2 为去程与回程两根导线。'}</p>
</div>'''
    content = (
        T.section("", T.lead(f"This guide uses the same five steps as our quotation sheet. Example values below use the {site['short_en'].lower()} reference case: {ex['dist']} km, {ex['load']} kW and a {ex['volt']} V DC bus." if en else f"本指南与能华报价单使用同一套五步算法。以下示例采用{site['short']}参考工况：最远 {ex['dist']} km、负载 {ex['load']} kW、DC {ex['volt']} V 母线。") +
                  f'<div class="guide-actions"><a class="btn btn-primary btn-sm" href="{{{{{pdf}}}}}" download>{icon("download", "ico ico-sm")}{"Download selection manual (PDF)" if en else "下载选型手册 PDF"}</a><a class="btn btn-ghost btn-sm" href="{{{{{_res(lang, site, "calc")}}}}}">{icon("calc", "ico ico-sm")}{"Open voltage-drop calculator" if en else "打开压降计算器"}</a></div>', kicker="SIZING GUIDE") +
        T.section("Five steps" if en else "五步选型法", step_html, alt=True) +
        T.section("Core formulas" if en else "核心公式", formula, kicker="FORMULAS") +
        T.section("Typical configurations" if en else "典型配置参考表", table + f'<p style="margin-top:14px;color:var(--muted)">{"Values are estimates for a copper two-wire feeder at 20 °C with ρ = 0.0175; verify with actual cable data, temperature, installation method and terminal minimum input." if en else "以上按 20 ℃ 铜芯、往返两线、ρ=0.0175 估算；实际设计需按电缆参数、环境温度、敷设方式与末端最低输入电压复核。"}</p>', sub="Reference combinations for 1 / 5 / 10 / 20 km; use the calculator to adjust distance, load and cable size." if en else "1 / 5 / 10 / 20 km 参考组合；可用计算器替换距离、负载与截面重新核算。", kicker="REFERENCE TABLE", alt=True) +
        T.section("Common mistakes" if en else "常见误区", T.cards_grid([
            T.icon_card("target", "Using straight-line distance" if en else "用直线距离代替路径", "Cable routes include risers, bends and spares; underestimating length leaves the farthest point under-voltage." if en else "实际路径包含引上引下、弯折与预留，少算长度会直接导致最远点欠压。", None, lang=lang),
            T.icon_card("bolt", "Selecting by rated load only" if en else "只看铭牌功率", "Peak loads and low mains voltage are often the worst case; check both normal and peak conditions." if en else "补光灯、加热器等峰值负载与市电低谷同时出现，才是最不利工况。", None, lang=lang),
            T.icon_card("shield", "Forgetting protection co-ordination" if en else "忽略保护配合", "Head-end, feeder and site SPD must be co-ordinated; a single device cannot protect the whole chain." if en else "局端、线路与点位 SPD 要分级配合，单靠一级保护无法覆盖整条链路。", None, lang=lang),
        ], 3), kicker="PITFALLS") +
        T.cta("Want an engineer to check your calculation?" if en else "想请工程师复核计算结果？",
              "Send the point list, cable route and load table; we will return a checked configuration and quotation." if en else "发来点位表、线路路径与负载表，我们复核压降、保护与扩容后给出配置清单与报价。",
              [("Request a quote", "en/support/inquiry-checklist.html", "primary"), ("Call 0531-68684888", "tel:0531-68684888", "ghost-light")] if en else
              [("提交选型需求", "support/inquiry-checklist.html", "primary"), ("拨打 0531-68684888", "tel:0531-68684888", "ghost-light")], lang)
    )
    banner = bn("Remote Power Sizing Guide" if en else "远距离供电系统选型指南", "Five steps: distance → load → voltage → cable & drop → equipment." if en else "五步选定远供系统：距离 → 负载 → 送出电压 → 线径与压降 → 局端与末端设备。",
                [D.CUT["co-generator"], D.CUT["remote-terminal"]], "SIZING GUIDE", img_alt="NH POWER remote power selection")
    crumbs = [("Sizing & Tools" if en else "选型与计算", None), ("Sizing Guide" if en else "选型指南", None)]
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=crumbs, priority="0.92", changefreq="monthly")


# ---------------------------------------------------------------------------
# 压降计算器
# ---------------------------------------------------------------------------
def calc_page(site, zh, lang):
    en = lang == "en"
    ex = site["example"]
    current = round(ex["load"] * 1000 / ex["volt"])
    drop = round(2 * current * ex["dist"] * 1000 * 0.0175 / ex["section"], 1)
    end = round(ex["volt"] - drop, 1)
    pct = round(drop / ex["volt"] * 100, 1)
    content = (
        T.section("", T.lead("Enter the actual route distance, load power, bus voltage and cable cross-section. The calculator returns line current, voltage drop, end voltage, line loss and the minimum copper cross-section for a 10% drop limit." if en else "输入实际线路距离、负载功率、母线电压与电缆截面，立即得到线路电流、压降、末端电压、线损，以及按 10% 压降控制所需的铜芯截面参考。"), kicker="VOLTAGE DROP CALCULATOR") +
        f'''
<section class="section calc-section">
  <div class="container">
    <div class="calc-wrap" id="dcCalc">
      <div class="calc-inputs">
        <h2>{"Input values" if en else "输入参数"}</h2>
        <div class="calc-grid">
          <label class="calc-field"><span>{"Farthest distance (km)" if en else "最远距离（km）"}</span><input id="dcDist" type="number" min="0.1" step="0.1" value="{ex['dist']}"></label>
          <label class="calc-field"><span>{"Total load (kW)" if en else "总负载（kW）"}</span><input id="dcLoad" type="number" min="0.1" step="0.1" value="{ex['load']}"></label>
          <label class="calc-field"><span>{"DC bus voltage (V)" if en else "直流母线电压（V）"}</span><input id="dcVolt" type="number" min="100" step="1" value="{ex['volt']}"></label>
          <label class="calc-field"><span>{"Copper cable (mm²)" if en else "铜芯电缆截面（mm²）"}</span><input id="dcSection" type="number" min="1" step="1" value="{ex['section']}"></label>
        </div>
        <div class="calc-actions"><button class="btn btn-primary" id="dcCalcBtn" type="button">{"Calculate" if en else "立即计算"}</button><button class="btn btn-ghost" id="dcCalcReset" type="button">{"Reset" if en else "恢复示例"}</button></div>
        <p class="calc-assume">{"Assumptions: copper two-wire DC feeder, resistivity 0.0175 Ω·mm²/m at 20 °C, unity power factor, no terminal efficiency. Use as a pre-design check only." if en else "假设：铜芯直流往返两线，20 ℃ 电阻率 0.0175 Ω·mm²/m，不计末端变换效率；结果用于方案初算，最终以设计校核为准。"}</p>
      </div>
      <div class="calc-results" aria-live="polite">
        <h2>{"Results" if en else "计算结果"}</h2>
        <div class="calc-result-grid">
          <div class="calc-result"><span>{"Line current" if en else "线路电流"}</span><b id="dcOutI">—</b></div>
          <div class="calc-result"><span>{"Voltage drop" if en else "线路压降"}</span><b id="dcOutDrop">—</b></div>
          <div class="calc-result"><span>{"Drop percentage" if en else "压降百分比"}</span><b id="dcOutPct">—</b></div>
          <div class="calc-result"><span>{"End voltage" if en else "末端电压"}</span><b id="dcOutEnd">—</b></div>
          <div class="calc-result"><span>{"Line loss" if en else "线损功率"}</span><b id="dcOutLoss">—</b></div>
          <div class="calc-result"><span>{"Min. Cu section (≤10% drop)" if en else "≤10% 压降所需铜芯"}</span><b id="dcOutRec">—</b></div>
        </div>
        <div class="calc-verdict" id="dcOutVerdict"></div>
      </div>
    </div>
  </div>
</section>
<script>
(function() {{
  var root = document.getElementById('dcCalc'); if (!root) return;
  var EN = document.documentElement.lang.indexOf('en') === 0;
  var dist = document.getElementById('dcDist'), load = document.getElementById('dcLoad'), volt = document.getElementById('dcVolt'), sec = document.getElementById('dcSection');
  var outI = document.getElementById('dcOutI'), outDrop = document.getElementById('dcOutDrop'), outPct = document.getElementById('dcOutPct'), outEnd = document.getElementById('dcOutEnd'), outLoss = document.getElementById('dcOutLoss'), outRec = document.getElementById('dcOutRec'), verdict = document.getElementById('dcOutVerdict');
  var std = [2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240];
  function fmt(n, d) {{ return Number(n).toLocaleString(EN ? 'en-US' : 'zh-CN', {{maximumFractionDigits: d === undefined ? 1 : d, minimumFractionDigits: d || 0}}); }}
  function update() {{
    var L = parseFloat(dist.value), P = parseFloat(load.value), U = parseFloat(volt.value), S = parseFloat(sec.value);
    if (!(L > 0) || !(P > 0) || !(U > 0) || !(S > 0)) {{ [outI, outDrop, outPct, outEnd, outLoss, outRec].forEach(function(e) {{ e.textContent = '—'; }}); verdict.textContent = EN ? 'Please enter positive values.' : '请输入大于 0 的数值。'; verdict.className = 'calc-verdict warn'; return; }}
    var I = P * 1000 / U, R = 0.0175 * (2 * L * 1000) / S, dU = I * R, p = dU / U * 100, Ve = U - dU, loss = I * I * R / 1000;
    var Sreq = 0.0175 * 2 * L * 1000 * I / (0.1 * U), rec = std.filter(function(x) {{ return x >= Sreq; }})[0] || std[std.length - 1];
    outI.textContent = fmt(I, 1) + ' A'; outDrop.textContent = fmt(dU, 1) + ' V'; outPct.textContent = fmt(p, 1) + ' %';
    outEnd.textContent = fmt(Ve, 1) + ' V'; outLoss.textContent = fmt(loss, 2) + ' kW'; outRec.textContent = '≥ ' + rec + ' mm²';
    if (Ve <= 0) {{ verdict.textContent = EN ? 'End voltage is below zero — the feeder is far too long or the cable is too small.' : '末端电压已低于 0 V，距离过长或截面过小，需要提高送出电压或分回路。'; verdict.className = 'calc-verdict bad'; }}
    else if (p <= 10) {{ verdict.textContent = EN ? 'Voltage drop is within 10%. Check the terminal minimum input and leave adjustment margin.' : '压降在 10% 以内。仍需核对末端设备最低输入电压并留出调节余量。'; verdict.className = 'calc-verdict good'; }}
    else if (p <= 15) {{ verdict.textContent = EN ? 'Voltage drop is 10%–15% — marginal. Increase cable size or raise bus voltage before ordering.' : '压降在 10%–15% 之间，偏紧；建议增大截面或提高送出电压后再下单。'; verdict.className = 'calc-verdict warn'; }}
    else {{ verdict.textContent = EN ? 'Voltage drop exceeds 15% — increase cable size, raise bus voltage or split the circuit.' : '压降超过 15%，需要增大电缆截面、提高送出电压或按点位分回路。'; verdict.className = 'calc-verdict bad'; }}
  }}
  [dist, load, volt, sec].forEach(function(e) {{ e.addEventListener('input', update); }});
  document.getElementById('dcCalcBtn').addEventListener('click', update);
  document.getElementById('dcCalcReset').addEventListener('click', function() {{ dist.value = {ex['dist']}; load.value = {ex['load']}; volt.value = {ex['volt']}; sec.value = {ex['section']}; update(); }});
  update();
}})();
</script>''' +
        T.section("Worked example" if en else "算例复核", f'<p>{"At " + str(ex["dist"]) + " km, " + str(ex["load"]) + " kW and DC " + str(ex["volt"]) + " V, line current ≈ " + str(current) + " A. With " + str(ex["section"]) + " mm² copper, estimated drop ≈ " + str(drop) + " V (" + str(pct) + "%), end voltage ≈ " + str(end) + " V." if en else f"按最远 {ex['dist']} km、负载 {ex['load']} kW、DC {ex['volt']} V 计算：电流约 {current} A；采用 {ex['section']} mm² 铜芯时压降约 {drop} V（{pct}%），末端电压约 {end} V。"}</p>' +
                  f'<div class="link-chips"><a href="{{{{{_res(lang, site, "guide")}}}}}">{"Sizing guide" if en else "五步选型指南"}</a><a href="{{{{{_res(lang, site, "compare")}}}}}">{"DC vs AC remote power" if en else "直流 vs 交流远供"}</a><a href="{{{{{en_prefix(lang, "products/")}}}}}">{"Products" if en else "产品中心"}</a></div>', kicker="EXAMPLE", alt=True) +
        T.cta("Want us to verify the calculation?" if en else "需要复核压降与设备配置？",
              "Send the point list and cable data; we will return a checked calculation and bill of materials." if en else "把点位表与电缆资料发给我们，工程师复核压降并给出设备清单与报价。",
              [("Request a quote", "en/support/inquiry-checklist.html", "primary"), ("Sizing guide", "en/" + site["selection"]["guide"]["rel"], "ghost-light")] if en else
              [("提交选型需求", "support/inquiry-checklist.html", "primary"), ("查看选型指南", site["selection"]["guide"]["rel"], "ghost-light")], lang)
    )
    banner = bn("Voltage Drop Calculator" if en else "压降在线计算器", "Two-wire DC feeder: current, voltage drop, end voltage and line loss in one click." if en else "直流两线制线路：输入距离、负载、母线电压与截面，立即算出电流、压降、末端电压与线损。",
                [D.CUT["remote-terminal"]], "CALCULATOR", img_alt="Voltage drop calculator")
    crumbs = [("Sizing & Tools" if en else "选型与计算", None), ("Voltage-drop calculator" if en else "压降计算器", None)]
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=crumbs, priority="0.9", changefreq="monthly")


# ---------------------------------------------------------------------------
# DC vs AC 对比
# ---------------------------------------------------------------------------
def compare_page(site, zh, lang):
    en = lang == "en"
    ex = site["example"]
    headers = ["Criterion", "DC remote power (400–1500 V)", "AC remote power (220/380 V)", "Individual local connections"] if en else ["对比项", "直流远供（400–1500 V）", "交流远供（220 / 380 V）", "逐点就近取电 / 报装"]
    rows_en = [
        ["Typical reach", "3–20 km with sized copper", "1–5 km before severe drop", "Limited by local grid availability"],
        ["Conductor size", "Lower current, smaller copper at same power", "Higher current for same power; larger cable", "Short local cable but many connections"],
        ["Voltage drop & loss", "Predictable; calculated with ΔU=2ILρ/S", "Reactive and skin effects; drop rises with load", "Loss localised; transformers may be needed"],
        ["Power points", "One head-end, many remote points", "One head-end, but AC transformers at points", "Meters and connections at every point"],
        ["Protection", "Insulation monitoring, reverse polarity, SPD", "Residual current and surge protection", "Depends on each local supply"],
        ["O&M", "Central monitoring; fewer sites to inspect", "More terminal transformers to maintain", "Many bills, meters and site visits"],
        ["Best fit", "Scattered loads, long route, fast deployment", "Shorter runs, AC loads only, low total power", "Dense sites with reliable nearby supply"],
    ]
    rows_zh = [
        ["典型距离", "3–20 km，按截面核算", "1–5 km，压降与无功更明显", "取决于现场市电是否可就近接入"],
        ["导线截面", "同功率电流小，铜芯更省", "同功率电流大，线径与压降更吃紧", "本地线短，但接点多、报装多"],
        ["压降与损耗", "按 ΔU=2ILρ/S 可预先计算", "受功率因数与负载波动影响", "损耗分散，可能需要多级变压"],
        ["取电点", "一个集中电源点，多点位末端", "一个局端，点位居中需加变压器", "每个点位单独电表与报装"],
        ["保护与安全", "绝缘监测、防反接、分级 SPD", "需考虑漏电保护与隔离", "依赖各点位原有配电条件"],
        ["运维", "集中监控，巡检点少", "末端变压器与配电点多", "电费、电表、报修管理分散"],
        ["适用场景", "点位分散、距离远、要求快速部署", "距离较短、仅交流负载、总功率不大", "点位密集且有可靠近距离市电"],
    ]
    content = (
        T.section("", T.lead("There is no universal winner: the right choice depends on distance, load type, existing supply and how many points need power. Use the table as a first screen, then calculate the farthest-point voltage drop for the shortlisted option." if en else "没有绝对优劣：距离、负载类型、现有供电条件与点位数量共同决定方案。先用下表做初筛，再对入围方案核算最远点压降。"), kicker="COMPARISON") +
        T.section("Side-by-side comparison" if en else "三种方案对比", T.data_table(headers, rows_en if en else rows_zh), kicker="COMPARE", alt=True) +
        T.section("When to choose" if en else "怎么选", T.cards_grid([
            T.icon_card("bolt", "Choose DC remote power" if en else "优先选直流远供", "Scattered points, 3–20 km route, mixed 48 V/220 V loads, and no reliable local supply at each point." if en else "点位分散、距离 3–20 km、负载含 48 V 与 220 V 混合，且逐点报装困难或周期长。", None, lang=lang, accent=True),
            T.icon_card("refresh", "Choose AC remote power" if en else "可考虑交流远供", "Short run (typically under 1–5 km), mainly AC loads, low total power, and no need for 48 V DC." if en else "距离较短（通常 1–5 km）、以交流负载为主、总功率不大且不需要 48 V 直流。", None, lang=lang),
            T.icon_card("home", "Keep local connections" if en else "保留就近取电", "Points are dense, nearby reliable mains is available, and each site can accept a meter and regular inspection." if en else "点位密集、附近有可靠市电，且可以接受逐点电表、报装与日常巡检。", None, lang=lang),
        ], 3), kicker="DECISION") +
        T.section("A quick numeric check" if en else "用一组数感受差别", f'<p>{"For " + str(ex["load"]) + " kW at " + str(ex["volt"]) + " V DC, current is about " + str(round(ex["load"]*1000/ex["volt"])) + " A. The same load on a single-phase 220 V AC feeder would draw about " + str(round(ex["load"]*1000/220)) + " A — more than five times the current — so the cable and voltage drop become much harder to manage over a long route." if en else f"以 {ex['load']} kW 负载为例：DC {ex['volt']} V 时线路电流约 {round(ex['load']*1000/ex['volt'])} A；若用单相 AC 220 V 输送，电流约 {round(ex['load']*1000/220)} A，是直流的 {round(ex['volt']/220,1)} 倍，导线与压降都更难控制。"}</p>' +
                  f'<div class="link-chips"><a href="{{{{{_res(lang, site, "calc")}}}}}">{"Open voltage-drop calculator" if en else "打开压降计算器"}</a><a href="{{{{{_res(lang, site, "guide")}}}}}">{"Five-step sizing guide" if en else "五步选型指南"}</a></div>', kicker="BY THE NUMBERS", alt=True) +
        T.cta("Still unsure which topology fits?" if en else "还不确定哪种方案适合现场？",
              "Send the point map and existing supply conditions; we will compare options with numbers." if en else "发来点位分布图与现有供电条件，我们用具体参数帮您把两种方案算一遍。",
              [("Ask an engineer", "en/contact/", "primary"), ("Request a quote", "en/support/inquiry-checklist.html", "ghost-light")] if en else
              [("咨询工程师", "contact/", "primary"), ("提交选型需求", "support/inquiry-checklist.html", "ghost-light")], lang)
    )
    banner = bn("DC vs AC Remote Power" if en else "直流远供 vs 交流远供", "Compare reach, conductor size, voltage drop, protection and maintenance before choosing a topology." if en else "从距离、线径、压降、保护与运维五个维度比较，判断直流远供、交流远供或就近取电哪种更合适。",
                [D.CUT["isolate-cabinet"], D.CUT["remote-terminal"]], "TECHNICAL COMPARISON", img_alt="DC vs AC remote power")
    crumbs = [("Sizing & Tools" if en else "选型与计算", None), ("DC vs AC remote power" if en else "直流 vs 交流远供", None)]
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=crumbs, priority="0.85", changefreq="monthly")


# ---------------------------------------------------------------------------
# 工作原理
# ---------------------------------------------------------------------------
def principle_page(site, zh, lang):
    en = lang == "en"
    ex = site["example"]
    flow_parts = ([("Head-end", "Step up mains to DC 400–1500 V"), ("Protection", "Breakers, SPD, insulation monitoring"), ("DC feeder", "Long route, low current"), ("Isolation / section", "Optional 1:1 or step-down"), ("Terminal", "DC 48 V / AC 220 V at load")] if en else
                  [("局端发生", "市电升为 DC 400–1500 V"), ("保护与监测", "断路器、SPD、绝缘监测"), ("直流母线", "长距离、低电流"), ("隔离 / 分段", "可选 1:1 隔离或分段降压"), ("末端转换", "就地输出 DC 48 V / AC 220 V")])
    content = (
        T.section("", T.lead("A remote power system moves the power conversion to both ends of a long cable: step up at the head-end, transmit at a higher DC voltage, then step down close to the load. The higher voltage keeps current and line loss low, while the terminal restores the voltage and form required by the equipment." if en else "远距离供电的本质，是把“变换”放到线路两端：局端把市电升为较高的直流母线电压，沿电缆送到末端，再就地降压成设备需要的 48 V 或 220 V。电压升高后电流下降，线路压降与线损随之降低。"), kicker="WORKING PRINCIPLE") +
        T.section("System chain" if en else "完整系统链路", T.flow(flow_parts, lang), kicker="SYSTEM ARCHITECTURE", alt=True) +
        T.section("Each stage explained" if en else "各环节做什么", T.cards_grid([
            T.icon_card("bolt", "Head-end generation" if en else "局端发生", "AC 380 V or 220 V is rectified and boosted to an adjustable DC bus of 400–1500 V (typical 400 / 660 / 750 / 800 / 1500 V), with soft start, current limiting and parallel capability." if en else "将 AC 380 V / 220 V 整流并升压为可调直流母线（400–1500 V，典型 400 / 660 / 750 / 800 / 1500 V），具备软启动、限流与并机扩容能力。", None, lang=lang),
            T.icon_card("shield", "Feeder protection" if en else "线路保护", "Input/output breakers, insulation monitoring, SPD and earthing protect the long cable and locate earth faults early." if en else "输入输出断路器、绝缘监测、SPD 与等电位接地，保护长电缆并尽早发现接地故障。", None, lang=lang),
            T.icon_card("layers", "Isolation & sectioning" if en else "隔离与分段", "A 1:1 isolation converter breaks earth loops and common-mode interference; on long routes, sectioning keeps each segment's drop in range." if en else "1:1 隔离转换器切断地环路与共模干扰；长线路按段降压，把每一段的压降控制在允许范围内。", None, lang=lang),
            T.icon_card("gear", "Terminal conversion" if en else "末端转换", "Remote terminals or intelligent cabinets output DC 48 V (43–58 V adjustable) and/or AC 220 V, with metering, distribution and remote alarms." if en else "远端机或智能转换柜输出 DC 48 V（43–58 V 可调）与 AC 220 V，带计量、配电与远程告警。", None, lang=lang),
        ], 4), kicker="COMPONENTS") +
        T.section("Common topologies" if en else "三种常见拓扑", T.cards_grid([
            T.icon_card("target", "Point-to-point" if en else "点对点", "One head-end feeds one remote site. Simple protection and easy commissioning; best for a single distant load." if en else "一台局端对一台末端，保护与控制最简单，适合单个远距离点位或独立站点。", None, lang=lang),
            T.icon_card("layers", "Centralized multi-point" if en else "集中供多点", "One head-end feeds a main bus with several branches. Cost-effective for scattered points along the same route." if en else "一台局端供一条主干母线，沿线分出多个末端，适合沿路、沿隧道分散的多个点位。", None, lang=lang, accent=True),
            T.icon_card("refresh", "Segmented step-down" if en else "分段降压", "The route is split into sections, each with local step-down or isolation. Best for extra-long tunnels and long highway sections." if en else "长线路分成若干段，每段设隔离或降压点，适合特长隧道与长距离高速路段，降低单段压降。", None, lang=lang),
        ], 3), kicker="TOPOLOGIES", alt=True) +
        T.section("Key formulas" if en else "关键公式", f'<div class="formula-box"><div><b>I</b> = P ÷ U</div><div><b>ΔU</b> = 2 × I × L × ρ ÷ S</div><div><b>P<sub>loss</sub></b> = I² × R</div><p>{"Doubling the bus voltage halves the current for the same power, cutting resistive loss to roughly one quarter. That is why 400–1500 V DC is used instead of 48 V on long feeders." if en else f"在功率不变时，把母线电压提高一倍，电流减半，线路损耗约为原来的四分之一。这也是长距离线路采用 400–1500 V 直流而不是 48 V 的原因。"}</p></div>' +
                  f'<p style="margin-top:16px">{"Example: " + str(ex["load"]) + " kW at DC " + str(ex["volt"]) + " V draws about " + str(round(ex["load"]*1000/ex["volt"])) + " A; the same power at 48 V would draw over " + str(round(ex["load"]*1000/48)) + " A, requiring far larger copper and making 10 km impractical." if en else f"示例：{ex['load']} kW 负载在 DC {ex['volt']} V 下电流约 {round(ex['load']*1000/ex['volt'])} A；若用 48 V 输送，电流将超过 {round(ex['load']*1000/48)} A，线径与压降都难以支撑 {ex['dist']} km。"}</p>', kicker="FORMULAS") +
        T.section("Protection, earthing & monitoring" if en else "保护、接地与监控", '<ul class="check-list">' + "".join(f"<li>{icon('check-simple', 'ico ico-sm')}<span>{x}</span></li>" for x in ([
            "Class-1 SPD at the head-end incoming supply and class-2 SPD at site cabinets; keep the earth connection short and direct.",
            "Equipotential bonding at cabinets, poles and gantries; separate power and signal cable routing.",
            "Insulation monitoring on the DC feeder to detect the first earth fault before it becomes a trip.",
            "RS485/Modbus or optional 4G for voltage, current, insulation, door and SPD status; dry contacts for local alarms.",
            "Clear DC 400–1500 V warning labels, lockable isolators and a documented switching sequence for maintenance.",
        ] if en else [
            "机房进线做一级 SPD，点位机柜做二级 SPD，接地线短而直，避免绕线。",
            "柜体、立杆与门架做等电位连接，电源线与信号线分槽敷设。",
            "直流母线配置绝缘监测，在第一次接地故障变成跳闸前发出告警。",
            "通过 RS485/Modbus 或可选 4G 上传电压、电流、绝缘、门开与 SPD 状态，并保留干接点告警。",
            "线路与设备明确标注 DC 400–1500 V 警示，设置可上锁隔离开关并制定停电检修顺序。",
        ])) + "</ul>", kicker="PROTECTION", alt=True) +
        T.cta("Want a topology recommendation?" if en else "想让工程师推荐拓扑？",
              "Send the point layout and distances; we will compare point-to-point, centralized and segmented options." if en else "发来点位分布与距离，工程师会对比点对点、集中供多点与分段降压，给出拓扑建议。",
              [("Ask an engineer", "en/contact/", "primary"), ("Sizing guide", "en/" + site["selection"]["guide"]["rel"], "ghost-light")] if en else
              [("咨询工程师", "contact/", "primary"), ("五步选型指南", site["selection"]["guide"]["rel"], "ghost-light")], lang)
    )
    banner = bn("How DC Remote Power Works" if en else "直流远供系统工作原理", "Head-end step-up, DC transmission, isolation and local step-down — explained stage by stage." if en else "局端升压、直流传输、隔离与末端降压：用一张链路图看懂远距离供电系统。",
                [D.CUT["co-generator"], D.CUT["remote-terminal"]], "WORKING PRINCIPLE", img_alt="Remote power working principle")
    crumbs = [("Sizing & Tools" if en else "选型与计算", None), ("Working principle" if en else "工作原理", None)]
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=crumbs, priority="0.82", changefreq="monthly")


# ---------------------------------------------------------------------------
# FAQ 聚合
# ---------------------------------------------------------------------------
def faq_page(site, zh, lang):
    en = lang == "en"
    ex = site["example"]
    base = site["quick_faq_zh"] if not en else site["quick_faq_en"]
    more = ([
        (f"How do I calculate voltage drop for a {ex['dist']} km feeder?", f"Use ΔU = 2 × I × L × ρ / S. At {ex['load']} kW and {ex['volt']} V, current is about {round(ex['load']*1000/ex['volt'])} A. Use the online calculator to test cable sizes and compare end voltage with the terminal minimum input."),
        ("Can one head-end feed multiple branches?", "Yes. Split the main bus into branches by route section or load group, protect each branch, and calculate the farthest point on each branch separately."),
        ("What is the difference between a remote terminal and a terminal cabinet?", "A remote terminal is designed for one point or a small group of loads; an intelligent terminal cabinet provides multi-circuit distribution, metering and monitoring for several loads in one place."),
        ("Which IP rating do outdoor devices need?", "IP54 for sheltered cabinets, IP55 for general outdoor cabinets, IP65 for exposed outdoor sites and IP66/IP67 for cast-aluminium or pole-mounted modules in humid, dusty or coastal areas."),
        ("How do I protect against lightning?", "Use class-1 SPD at the head-end incoming supply, class-2 SPD at site cabinets and modules, equipotential bonding, separate power/signal routing and a short, direct earth connection."),
        ("What information is needed for a quotation?", "Farthest cable route, total coincident load, load voltage, number of points, installation environment and existing supply conditions. A point list or drawing is welcome."),
    ] if en else [
        (f"{ex['dist']} km 的线路压降怎么快速估算？", f"用 ΔU=2×I×L×ρ/S。以 {ex['load']} kW、{ex['volt']} V 为例，电流约 {round(ex['load']*1000/ex['volt'])} A；可在压降计算器中替换截面，核对末端电压是否高于末端设备最低输入。"),
        ("一条主干线可以分多个分支吗？", "可以。按路段或负载分组从主干母线分出支路，每路单独保护，并按各自最远点分别核算压降；分支处建议设置可隔离保护。"),
        ("远端机和终端智能转换柜有什么区别？", "远端机面向单点或少量负载，就近降压输出 48 V / 220 V；终端转换柜面向多路负载，集成配电、计量、监控与保护。"),
        ("户外设备选 IP54、IP55 还是 IP67？", "有罩棚或室内选 IP54；一般户外柜选 IP55；暴露户外点位选 IP65；潮湿、多尘、海边或抱杆安装优先 IP66/IP67 铸铝或铝壳模块。"),
        ("防雷接地需要做到什么程度？", "机房进线一级 SPD、点位二级 SPD，柜体与立杆等电位连接，电源线与信号线分开敷设，接地引线短而直；沿海或高雷区建议做接地电阻测试记录。"),
        ("询价需要提供哪些资料？", "最远电缆路径、总同时运行负载、负载电压、点位数量、安装环境与现有供电条件；有点位表或系统图会更快，工程师 1 个工作日内回复配置与报价。"),
    ])
    all_q = base + more
    content = (
        T.section("", T.lead("Answers to the questions engineers ask most often during selection, installation and commissioning. Click a question to expand; if your case is not covered, call or send the point list." if en else "整理选型、安装与调试阶段最常被问到的问题；点击问题展开。若没有覆盖您的工况，可直接电话或发点位表给工程师。"), kicker="FREQUENTLY ASKED QUESTIONS") +
        T.section("Selection & design" if en else "选型与设计常见问题", T.faq_list(all_q, lang, True), kicker="FAQ", alt=True) +
        T.section("Still have a question?" if en else "还有其他问题？", T.cards_grid([
            T.icon_card("phone", "Call an engineer" if en else "电话直接问", f'{D.COMPANY["tel"]}<br>{D.COMPANY["mobile_disp_en"] if en else D.COMPANY["mobile_disp"]}', None, lang=lang, accent=True),
            T.icon_card("calc", "Run the calculator" if en else "先算一遍", "Check voltage drop and end voltage with your own distance, load and cable size." if en else "用您的距离、负载与电缆截面，先算清压降与末端电压。", _res(lang, site, "calc"), "Open calculator" if en else "打开计算器", lang),
            T.icon_card("headset", "Send a request" if en else "发需求拿配置", "Send the point list and receive a configuration proposal within one business day." if en else "发点位表与负载，1 个工作日内收到配置清单与报价。", en_prefix(lang, "support/inquiry-checklist.html"), "Request a quote" if en else "提交询价", lang),
        ], 3), kicker="NEXT STEP") +
        T.cta("Your question is not listed?" if en else "没找到您要的答案？",
              "Tell us the site conditions and we will answer with numbers, not generalities." if en else "把现场条件告诉我们，工程师用具体参数回答，而不是泛泛而谈。",
              [("Contact us", "en/contact/", "primary"), ("Call 0531-68684888", "tel:0531-68684888", "ghost-light")] if en else
              [("联系工程师", "contact/", "primary"), ("拨打 0531-68684888", "tel:0531-68684888", "ghost-light")], lang)
    )
    schema = [T.faq_schema(all_q, lang)]
    banner = bn("FAQ" if en else "常见问题 FAQ", "Distance limits, voltage drop, protection, IP ratings, redundancy, installation and quotation inputs." if en else "距离限制、压降、保护、IP 等级、冗余、安装与询价资料，集中解答。",
                [D.CUT["remote-terminal"]], "FAQ", cls="compact", img_alt="FAQ")
    crumbs = [("Sizing & Tools" if en else "选型与计算", None), ("FAQ" if en else "常见问题", None)]
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=crumbs, schema=schema, priority="0.8", changefreq="monthly")


# ---------------------------------------------------------------------------
# 资料下载 / 安装指南 / 询价清单
# ---------------------------------------------------------------------------
def downloads_page(site, zh, lang):
    en = lang == "en"
    pdf = f"assets/files/{site['key']}-selection-manual.pdf"
    csv = f"assets/files/{site['key']}-product-specs.csv"
    checklist = f"assets/files/{site['key']}-site-survey-checklist.pdf"
    cards = T.cards_grid([
        T.icon_card("book", "Selection manual (PDF)" if en else "选型手册（PDF）", "Five-step sizing method, formulas, typical configurations and model tables for this site." if en else "五步选型法、核心公式、典型配置表与产品型号汇总，适合打印后做方案初稿。", pdf, "Download PDF" if en else "下载 PDF", lang, accent=True),
        T.icon_card("doc", "Site survey checklist (PDF)" if en else "现场勘查清单（PDF）", "A one-page checklist for route length, point list, load, environment and existing supply." if en else "一页纸核对线路长度、点位表、负载、环境与现有供电条件，去现场前打印使用。", checklist, "Download PDF" if en else "下载 PDF", lang),
        T.icon_card("calc", "Product specifications (CSV)" if en else "产品参数总表（CSV）", "Open in Excel: series, model, power, input, output, distance, IP rating and typical use." if en else "可用 Excel 打开：系列、型号、功率、输入、输出、距离、防护与典型场景。", csv, "Download CSV" if en else "下载 CSV", lang),
        T.icon_card("download", "Online sizing guide" if en else "在线选型指南", "Read the same method on the website and open the voltage-drop calculator alongside." if en else "在网页上阅读同一套方法，并可随时打开压降计算器试算。", _res(lang, site, "guide"), "Read online" if en else "在线阅读", lang),
    ], 2)
    content = (
        T.section("", T.lead("Download the documents you need for a first proposal or a site visit. All files are generated from the same data used on this website; for controlled datasheets, request the stamped PDF with a quotation." if en else "下载做方案初稿或现场勘查需要的资料，文件与本网站使用同一套数据；用于投标或合同的受控版本，请在询价时索取盖章版技术资料。"), kicker="DOWNLOADS") +
        T.section("Available downloads" if en else "可下载资料", cards, alt=True) +
        T.notice("Forms require Acrobat Reader or a browser PDF viewer; CSV opens in Excel/WPS. Contact us if a file does not open." if en else "PDF 可使用浏览器或 Acrobat 打开，CSV 可用 Excel/WPS 打开；如遇打不开请直接联系工程师。", "info") +
        T.cta("Need a project-specific datasheet?" if en else "需要项目专用技术资料？",
              "Send the point list and we will provide a stamped selection table, drawing and formal quotation." if en else "发点位表，我们提供盖章选型表、系统图与正式报价单。",
              [("Request documents", "en/support/inquiry-checklist.html", "primary"), ("Contact us", "en/contact/", "ghost-light")] if en else
              [("索取项目资料", "support/inquiry-checklist.html", "primary"), ("联系我们", "contact/", "ghost-light")], lang)
    )
    banner = bn("Downloads" if en else "资料下载", "Selection manual, product specification table and site survey checklist." if en else "选型手册、产品参数总表与现场勘查清单，全部离线可下载。",
                [D.CUT["co-generator"], D.CUT["remote-terminal"]], "DOWNLOADS", cls="compact", img_alt="Remote power downloads")
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=[("Support" if en else "服务支持", None), ("Downloads" if en else "资料下载", None)], priority="0.7")


def installation_page(site, zh, lang):
    en = lang == "en"
    ex = site["example"]
    steps6 = ([
        ("01", "Survey & route", "Confirm the head-end room, cable route, pole/gantry positions, existing supply and earthing point. Record real route length and photos."),
        ("02", "Fix enclosures", "Install cabinets on flat, ventilated walls, floors or poles. Keep service clearance and do not block air inlets/outlets."),
        ("03", "Pull & terminate cable", "Use DC-rated cable; separate from signal cables. Terminate with correct lugs, torque and clear positive/negative labels."),
        ("04", "Earth & SPD", "Connect protective earth and equipotential bonding first, then install class-1/class-2 SPD and check status indicators."),
        ("05", "Pre-energise checks", "Measure insulation resistance and polarity, confirm no short circuit, set breakers to OFF and verify all connections against the drawing."),
        ("06", "Commission & handover", "Energise no-load, then load step by step. Record voltage, current, alarms, communication and protection tests; train the site team."),
    ] if en else [
        ("01", "现场勘查与路由", "确认局端机房、电缆路径、立杆/门架位置、现有供电与接地点，记录实际路径长度并拍照留档。"),
        ("02", "固定柜体与模块", "按安装说明固定在地面、墙面或抱杆上，正面留检修空间，不遮挡进出风口；户外柜注意防雨檐与进出线防水。"),
        ("03", "敷设与端接电缆", "选用直流电缆，与信号线分槽敷设；按端子规格压接铜鼻子，复核力矩，并清晰标识正极、负极与回路编号。"),
        ("04", "接地与 SPD", "先做保护接地与等电位连接，再安装机房一级 SPD 与点位二级 SPD，检查指示窗口并记录。"),
        ("05", "送电前检查", "测量绝缘电阻与极性，确认无短路；断路器全部置于分闸，按图纸逐项核对端子与标识。"),
        ("06", "通电调试与交付", "先空载送电，再逐路带载；记录电压、电流、告警、通讯与保护动作，培训现场人员并移交测试记录。"),
    ])
    checks = ([
        ["Insulation", "DC+ / DC− to earth and between poles", "Record value; investigate low readings before energising"],
        ["Polarity", "DC+ → +, DC− → − at every point", "Reversed polarity can damage terminal and load"],
        ["Earth", "Cabinet, pole, gantry bonding", "Check continuity and resistance; document"],
        ["SPD", "Status indicator, breaker, earthing lead", "Replace if indicator shows fault; keep lead short"],
        ["Voltage", "No-load, load, farthest point", "Compare with design and terminal minimum input"],
        ["Alarms", "Door, insulation, SPD, over-temperature", "Test communication to the monitoring platform"],
    ] if en else [
        ["绝缘电阻", "DC+ / DC− 对地及极间", "记录数值；偏低时先排查电缆与接头"],
        ["极性", "每个点位 DC+、DC− 对应", "反接可能损坏末端与负载"],
        ["接地", "柜体、立杆、门架等电位", "检查连续性并记录测试值"],
        ["SPD", "指示窗口、后备保护、接地线", "故障指示及时更换；接地线尽量短"],
        ["电压", "空载、带载、最远点", "与设计值和末端最低输入对比"],
        ["告警", "门开、绝缘、SPD、过温", "测试到监控平台的通讯与告警"],
    ])
    content = (
        T.section("", T.lead("A remote power system is only as reliable as its installation. Follow the sequence below and keep a commissioning record for each point; it becomes the reference for later maintenance." if en else "远供系统的可靠性，很大程度上决定在安装细节。按下面顺序施工，并为每个点位留下调试记录，后续运维才有依据。"), kicker="INSTALLATION GUIDE") +
        T.section("Installation sequence" if en else "安装与调试六步", T.steps(steps6, lang), alt=True) +
        T.section("Commissioning checklist" if en else "通电前与带载检查表", T.data_table(["Item", "Check", "Acceptance"] if en else ["项目", "检查内容", "合格标准 / 记录方式"], checks), kicker="CHECKLIST") +
        T.section("Safety notes" if en else "安全注意事项", T.notice("DC 400–1500 V is a hazardous voltage. Only qualified electrical personnel may install, energise or service this equipment. Isolate and lock the head-end, wait for capacitors to discharge, and verify zero voltage before touching conductors." if en else "DC 400–1500 V 属于危险电压。安装、送电与检修必须由具备资质的电气人员执行；操作前将局端隔离开关上锁，等待电容放电并验电确认无电压。", "info"), kicker="SAFETY", alt=True) +
        T.cta("Need installation support or commissioning supervision?" if en else "需要安装指导或现场调试支持？",
              "We provide drawings, remote support and optional on-site commissioning training." if en else "提供系统图、接线图、远程指导与可选现场调试培训，项目交付更稳妥。",
              [("Contact engineering", "en/contact/", "primary"), ("Download checklist", "assets/files/" + site["key"] + "-site-survey-checklist.pdf", "ghost-light")] if en else
              [("联系工程师", "contact/", "primary"), ("下载勘查清单", "assets/files/" + site["key"] + "-site-survey-checklist.pdf", "ghost-light")], lang)
    )
    banner = bn("Installation & Commissioning" if en else "安装与调试指南", "From site survey and cable termination to earthing, SPD and load testing." if en else "从现场勘查、线缆端接、接地与 SPD，到空载/带载调试与验收，按步骤执行。",
                [D.CUT["distribution-open"], D.CUT["remote-terminal"]], "INSTALLATION", cls="compact", img_alt="Remote power installation")
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=[("Support" if en else "服务支持", None), ("Installation guide" if en else "安装指南", None)], priority="0.75")


def inquiry_page(site, zh, lang):
    en = lang == "en"
    items = ([
        ("ruler", "Farthest distance", "Real cable route from head-end to the farthest point, in km."),
        ("bolt", "Total load", "Coincident load in kW; list peak loads such as fill lights or heaters separately."),
        ("chip", "Load voltage", "DC 48 V, AC 220 V, or mixed; note the minimum input voltage of critical equipment."),
        ("pin", "Number of points", "How many poles, gantries, cabinets or sites; a point list or drawing is best."),
        ("drop", "Installation environment", "Indoor / outdoor, pole / wall / floor, coastal, tunnel or high-temperature site."),
        ("home", "Existing supply", "Head-end room location, available AC capacity, earthing conditions and delivery date."),
    ] if en else [
        ("ruler", "最远供电距离", "从局端到最远点位的实际电缆路径长度（km），含引上引下与预留。"),
        ("bolt", "负载总功率", "同时运行总功率（kW）；补光灯、加热器等峰值负载请单独注明。"),
        ("chip", "负载电压", "DC 48 V、AC 220 V 或混合供电，并注明关键设备的最低输入电压。"),
        ("pin", "点位数量", "立杆、门架、机柜或站点数量；有点位表、CAD 图或照片最好。"),
        ("drop", "安装环境", "室内/户外、落地/壁挂/抱杆，以及是否沿海、隧道、高低温环境。"),
        ("home", "现有供电条件", "机房位置、可用市电容量、接地条件与期望交期。"),
    ])
    card_html = "".join(T.icon_card(i, f"{n+1:02d} · {t}", d, None, lang=lang) for n, (i, t, d) in enumerate(items))
    content = (
        T.section("", T.lead("Fill in the six inputs below and send them with the form, or call/WeChat us directly. An engineer will return a configuration proposal and quotation within one business day." if en else "准备下面 6 项参数，直接填表或电话/微信发给我们；工程师 1 个工作日内回复配置清单与报价。"), kicker="REQUEST A QUOTE") +
        T.section("Six inputs for a fast quotation" if en else "快速报价的 6 项参数", T.cards_grid([card_html.split("</article>")[i] + "</article>" for i in range(len(items))], 3), alt=True) +
        T.section("Send your requirement" if en else "提交选型询价", f'<div class="form-card wide">{inquiry_form(en, site)}</div>' +
                  f'<div class="link-chips" style="margin-top:22px"><a href="tel:{D.COMPANY["tel"]}">{"Call " if en else "拨打 "}{D.COMPANY["tel"]}</a><a href="tel:{D.COMPANY["mobile"]}">WhatsApp / WeChat {D.COMPANY["mobile_disp_en"] if en else D.COMPANY["mobile_disp"]}</a><a href="{T.tpl(('en/' if en else '') + 'support/downloads.html')}">{"Site survey checklist" if en else "下载现场勘查清单"}</a></div>', kicker="INQUIRY FORM") +
        T.section("What happens next" if en else "提交后流程", T.steps([
            ("01", "Engineer review" if en else "工程师收单", "We check distance, load, point count and environment, and contact you if anything is missing." if en else "核对距离、负载、点位数量与环境条件，资料不全时电话沟通补充。"),
            ("02", "Configuration & quote" if en else "配置与报价", "Return a proposed topology, equipment list and quotation within one business day." if en else "1 个工作日内给出拓扑建议、设备清单与分项报价。"),
            ("03", "Drawing & agreement" if en else "图纸确认", "Confirm cable route, cabinet layout, protection and interface, then sign the technical agreement." if en else "确认线路、柜体布置、保护配置与接口，形成技术协议。"),
            ("04", "Production & delivery" if en else "生产与交付", "Standard units typically ship in 2–4 weeks; testing records and packing list travel with the goods." if en else "标准配置通常 2–4 周发货，随货提供测试记录、装箱单与安装资料。"),
        ], lang), kicker="PROCESS", alt=True)
    )
    banner = bn("Request a Quote" if en else "选型询价清单", "Six inputs — distance, load, voltage, points, environment and existing supply — for a configuration proposal within one business day." if en else "6 项参数：最远距离、负载总功率、负载电压、点位数量、安装环境与现有供电条件；1 个工作日内回复配置与报价。",
                [D.CUT["remote-terminal"]], "REQUEST A QUOTE", cls="compact", img_alt="Request a quote")
    schema = [{"@context": "https://schema.org", "@type": "ContactPage", "name": site["name_en"] if en else "选型询价清单"}]
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=[("Support" if en else "服务支持", None), ("Request a quote" if en else "选型询价", None)], schema=schema, priority="0.85")


# ---------------------------------------------------------------------------
# 新闻列表与文章详情
# ---------------------------------------------------------------------------
NEWS_PER_PAGE = 60


def news_list_page(site, zh, lang, page=1, per=NEWS_PER_PAGE):
    en = lang == "en"
    all_posts = site["en_posts"] if en else site["posts"]
    if page > 1:
        zh = dict(zh)
        zh["rel"] = "news/page/%d/" % page
        zh["title"] = f"新闻资讯 第 {page} 页_能华机电"
        zh["desc"] = f"{site['short']}新闻资讯与技术文章第 {page} 页，选型方法、安装要点、标准规范与项目清单。"
        zh["kw"] = f"{site['short']},新闻资讯,技术文章"
    start = (page - 1) * per
    posts = all_posts[start:start + per]
    total_all = len(all_posts)
    pages_total = max(1, (total_all + per - 1) // per)
    cats = ([("all", "All"), ("technical", "Technical guides")] if en else
            [("all", "全部"), ("principle", "原理认知"), ("selection", "选型计算"), ("solution", "方案设计"), ("application", "应用知识"), ("ops", "运维排查")])
    filters = "".join(f'<button class="pill filter-btn{" active" if k == "all" else ""}" type="button" data-filter="{k}">{label}</button>' for k, label in cats)
    cards = ""
    for p in posts:
        md, y = p["date"][5:], p["date"][:4]
        cat_label = (p.get("cat_zh") if not en else "Technical guide") or "技术文章"
        cards += (f'<article class="blog-card" data-cat="{p.get("cat","")}">'
                  f'<a class="bc-cover" href="{{{{{p["rel"]}}}}}" aria-label="{esc(p["title"])}"><img src="{{{{{p["cover"]}}}}}" alt="{esc(p["title"])}" loading="lazy" width="480" height="270"></a>'
                  f'<div class="bc-body"><div class="bc-meta"><span class="bc-cat">{esc(cat_label)}</span><time datetime="{p["date"]}">{p["date"]}</time></div>'
                  f'<h3><a href="{{{{{p["rel"]}}}}}">{esc(p["title"])}</a></h3><p>{esc(p["excerpt"])}</p>'
                  f'<a class="text-link" href="{{{{{p["rel"]}}}}}">{"Read article" if en else "阅读全文"} {icon("arrow", "ico ico-sm")}</a></div></article>')
    total = total_all
    def _page_href(n):
        return "news/" if n == 1 else "news/page/%d/" % n
    pag = ""
    if pages_total > 1:
        window = [n for n in range(max(1, page - 2), min(pages_total, page + 2) + 1)]
        parts = []
        if page > 1:
            parts.append(f'<a class="page-btn" href="{{{{{_page_href(page-1)}}}}}">上一页</a>')
        if window[0] > 1:
            parts.append(f'<a class="page-btn" href="{{{{{_page_href(1)}}}}}">1</a>')
            if window[0] > 2:
                parts.append('<span class="page-gap">…</span>')
        for n in window:
            cls = "page-btn active" if n == page else "page-btn"
            parts.append(f'<a class="{cls}" href="{{{{{_page_href(n)}}}}}">{n}</a>')
        if window[-1] < pages_total:
            if window[-1] < pages_total - 1:
                parts.append('<span class="page-gap">…</span>')
            parts.append(f'<a class="page-btn" href="{{{{{_page_href(pages_total)}}}}}">{pages_total}</a>')
        if page < pages_total:
            parts.append(f'<a class="page-btn" href="{{{{{_page_href(page+1)}}}}}">下一页</a>')
        pag = '<nav class="pagination" aria-label="分页">' + "".join(parts) + '</nav>'
    content = f'''
<section class="section">
  <div class="container">
    <div class="blog-toolbar">
      <div class="pill-tabs" role="group" aria-label="{"Article categories" if en else "文章分类"}">{filters}</div>
      <span class="table-note" style="margin:0">{"Total " if en else "共 "}{total}{" articles · updated regularly" if en else " 篇技术文章 · 每日持续更新"}</span>
    </div>
    <div class="blog-grid">{cards}</div>
    {pag}
    <p id="blogEmpty" class="notice" style="display:none">{"No articles in this category yet. Please check another category or contact an engineer." if en else "该分类文章正在整理中，欢迎查看其他分类或直接咨询工程师。"}</p>
    {T.cta("Did not find the answer you need?" if en else "没找到您需要的技术答案？",
           "Send the site conditions and an engineer will answer with a configuration proposal, not a generic reply." if en else "把现场条件发给我们，工程师用具体参数和配置清单回答，而不是泛泛而谈。",
           [("Ask an engineer", "en/contact/", "primary"), ("Request a quote", "en/support/inquiry-checklist.html", "ghost-light")] if en else
           [("咨询工程师", "contact/", "primary"), ("提交选型需求", "support/inquiry-checklist.html", "ghost-light")], lang)}
  </div>
</section>'''
    itemlist = {"@context": "https://schema.org", "@type": "ItemList", "name": site["short_en"] + " News" if en else site["short"] + "新闻资讯",
                "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": T.url_for(site["base_url"], p["rel"]), "name": p["title"]} for i, p in enumerate(posts[:30])]}
    banner = bn("News & Technical Insights" if en else "新闻资讯与技术文章", "Selection methods, installation notes, standards and project checklists for remote power systems." if en else "选型方法、安装要点、标准规范与项目清单，由能华技术团队持续更新。",
                [D.CUT["co-generator"]], "NEWS & ARTICLES", img_alt="News and technical articles")
    pair = "en/news/" if not en else "news/"
    return make_page(site, zh, lang, content=content, banner=banner, crumbs=[("News" if en else "新闻资讯", None)], schema=[itemlist], priority="0.85", changefreq="daily", pair=pair)


def _article_aside(site, post, lang, recent):
    en = lang == "en"
    if en:
        links = "".join(f'<li><a class="text-link" href="{{{{{p["rel"]}}}}}">{esc(p["title"])}</a></li>' for p in recent[:5])
        return f'''
<aside class="article-aside">
  <div class="side-card"><h3>Related tools</h3><ul class="aside-links">
    <li><a class="text-link" href="{T.tpl('en/products/')}">Remote power products</a></li>
    <li><a class="text-link" href="{T.tpl('en/' + site['selection']['guide']['rel'])}">Five-step sizing guide</a></li>
    <li><a class="text-link" href="{T.tpl('en/' + site['selection']['calc']['rel'])}">Voltage-drop calculator</a></li>
    <li><a class="text-link" href="{T.tpl('en/' + site['selection']['faq']['rel'])}">FAQ</a></li></ul></div>
  <div class="side-card blue"><h3>Talk to an engineer</h3><p>Phone: <a href="tel:{D.COMPANY['tel']}">{D.COMPANY['tel']}</a><br>Mobile / WeChat: <a href="tel:{D.COMPANY['mobile']}">{D.COMPANY['mobile_disp_en']}</a></p>
    <div class="aside-contact"><img src="{T.tpl('assets/img/wechat-qr.jpg')}" alt="WeChat QR" width="88" height="91" loading="lazy"><span>Scan WeChat and send your point list for a quick check.</span></div></div>
  <div class="side-card"><h3>More insights</h3><ul class="aside-links">{links}</ul></div>
</aside>'''
    links = "".join(f'<li><a class="text-link" href="{{{{{p["rel"]}}}}}">{esc(p["title"][:34])}</a></li>' for p in recent[:5])
    return f'''
<aside class="article-aside">
  <div class="side-card"><h3>相关产品与工具</h3><ul class="aside-links">
    <li><a class="text-link" href="{T.tpl('products/')}">{"产品中心"}</a></li>
    <li><a class="text-link" href="{T.tpl(site['selection']['guide']['rel'])}">五步选型指南</a></li>
    <li><a class="text-link" href="{T.tpl(site['selection']['calc']['rel'])}">压降在线计算器</a></li>
    <li><a class="text-link" href="{T.tpl(site['selection']['faq']['rel'])}">常见问题 FAQ</a></li></ul></div>
  <div class="side-card blue"><h3>选型工程师 1 对 1</h3><p>电话：<a href="tel:{D.COMPANY['tel']}">{D.COMPANY['tel']}</a><br>手机/微信：<a href="tel:{D.COMPANY['mobile']}">{D.COMPANY['mobile_disp']}</a></p>
    <div class="aside-contact"><img src="{T.tpl('assets/img/wechat-qr.jpg')}" alt="能华机电客服微信二维码" width="88" height="91" loading="lazy"><span>扫码加微信，发点位表快速评估<b>{D.COMPANY['mobile_disp']}</b></span></div></div>
  <div class="side-card"><h3>延伸阅读</h3><ul class="aside-links">{links}</ul></div>
</aside>'''


def _with_lastmod(page, post):
    """文章页 sitemap lastmod 取文章发布日期（核心页面仍用构建日期）。"""
    page["lastmod"] = post.get("date") or ""
    return page


def article_page(site, post, lang):
    en = lang == "en"
    posts = site["en_posts"] if en else site["posts"]
    recent = [p for p in posts if p["key"] != post["key"]][:5]
    related = [p for p in posts if p["key"] != post["key"]][:3]
    if not en and post.get("related"):
        by_key = site.get("posts_by_key") or {}
        custom = [by_key[k] for k in post["related"] if k in by_key and k != post["key"]]
        if custom:
            related = custom[:3]
            ck = {c["key"] for c in custom}
            recent = (custom + [p for p in recent if p["key"] not in ck])[:5]
    rel_cards = "".join(news_card_mini(p, lang) for p in related)
    body = post["body"]
    faqs = post.get("faqs") or []
    faq_html = T.faq_list(faqs, lang) if faqs else ""
    if en:
        intro_cta = f'''
<div class="article-cta">
  <h3>Need a checked configuration for your project?</h3>
  <p>Send the point list and cable route. An engineer will return a voltage-drop check, equipment list and quotation within one business day.</p>
  <a class="btn btn-white" href="{{{{en/support/inquiry-checklist.html}}}}">Request a quote</a>
  <a class="btn btn-ghost-light" href="{{{{en/contact/}}}}">Contact us</a>
</div>'''
        prose_head = f'<div class="article-meta"><span>{post["date"]}</span><span>·</span><span>NH POWER engineering team</span><span>·</span><span>{post.get("read","5 min read")}</span></div>'
        content = f'''
<section class="section article-section">
  <div class="container article-layout">
    <article class="article-main">
      {prose_head}
      <div class="prose">{body}</div>
      {faq_html}
      {intro_cta}
    </article>
    {_article_aside(site, post, lang, recent)}
  </div>
  <div class="container related-posts"><h2>Related articles</h2><div class="related-grid">{rel_cards}</div></div>
</section>'''
        crumbs = [("News", "news/"), (post["title"], None)]
        schema = [{"@context": "https://schema.org", "@type": "Article", "headline": post["title"], "description": post["desc"],
                   "datePublished": post["date"], "dateModified": post["date"], "inLanguage": "en",
                   "author": {"@type": "Organization", "name": D.COMPANY["name_en"]},
                   "publisher": {"@id": site["base_url"] + "/#organization"},
                   "mainEntityOfPage": {"@type": "WebPage", "@id": T.url_for(site["base_url"], post["rel"])},
                   "image": site["base_url"] + "/" + post["cover"], "keywords": post["keywords"]}]
        banner = bn(post["title"], post["excerpt"], [post["cover"]] if post["cover"].startswith("assets/img/cut") else [], "TECHNICAL GUIDE", cls="compact article-banner", img_alt=post["title"])
        # English posts have no zh mirror; pair None
        zh_stub_rel = post["rel"][3:] if post["rel"].startswith("en/") else post["rel"]
        return _with_lastmod(make_page(site, {"rel": zh_stub_rel, "url": "/" + zh_stub_rel, "ptype": "Article", "name": post["title"], "kw": post["keywords"]}, lang,
                         title=post["seo_title"], desc=post["desc"], keywords=post["keywords"], content=content, banner=banner, crumbs=crumbs,
                         schema=schema, priority="0.55", changefreq="monthly", pair=None, og_type="article", og_image=post["cover"]), post)
    # zh article
    intro_cta = f'''
<div class="article-cta">
  <h3>需要把文章里的方法用到您的项目上？</h3>
  <p>把点位表、最远距离与负载总功率发给我们，工程师会复核压降并给出设备配置与报价；也可以先看选型指南或自己算一遍。</p>
  <a class="btn btn-white" href="{{{{support/inquiry-checklist.html}}}}">在线询价</a>
  <a class="btn btn-ghost-light" href="{{{{{site["selection"]["calc"]["rel"]}}}}}">打开压降计算器</a>
</div>'''
    content = f'''
<section class="section article-section">
  <div class="container article-layout">
    <article class="article-main">
      <div class="article-meta"><span>{post["date"]}</span><span>·</span><span>{esc(post.get("cat_zh","技术文章"))}</span><span>·</span><span>济南能华机电 · {site["short"]}技术团队</span><span>·</span><span>{post.get("read","约 6 分钟")}</span></div>
      <div class="prose">{body}</div>
      {faq_html}
      {intro_cta}
    </article>
    {_article_aside(site, post, lang, recent)}
  </div>
  <div class="container related-posts"><h2>相关文章</h2><div class="related-grid">{rel_cards}</div></div>
</section>'''
    crumbs = [("新闻资讯", "news/"), (post["title"][:26], None)]
    schema = [{"@context": "https://schema.org", "@type": "Article", "headline": post["title"], "description": post["desc"],
               "datePublished": post["date"], "dateModified": post["date"], "inLanguage": "zh-CN",
               "author": {"@type": "Organization", "name": D.COMPANY["name"], "url": site["base_url"] + "/"},
               "publisher": {"@id": site["base_url"] + "/#organization"},
               "mainEntityOfPage": {"@type": "WebPage", "@id": T.url_for(site["base_url"], post["rel"])},
               "image": site["base_url"] + "/" + post["cover"], "keywords": post["keywords"], "articleSection": post.get("cat_zh", "技术文章")}]
    if faqs:
        schema.append(T.faq_schema(faqs, "zh"))
    banner = bn(post["title"], post["excerpt"], [post["cover"]] if post["cover"].startswith("assets/img/cut") else [], post.get("cat_zh", "技术文章"), cls="compact article-banner", img_alt=post["title"])
    zh_stub = {"rel": post["rel"], "url": "/" + post["rel"], "name": post["title"], "kw": post["kw"]}
    return _with_lastmod(make_page(site, zh_stub, "zh", title=post["seo_title"], desc=post["desc"], keywords=post["keywords"],
                     content=content, banner=banner, crumbs=crumbs, schema=schema, priority="0.6", changefreq="monthly",
                     pair=None, og_type="article", og_image=post["cover"]), post)


def news_card_mini(p, lang="zh"):
    md, y = p["date"][5:], p["date"][:4]
    return (f'<article class="news-card"><div class="nc-date"><b>{md}</b><span>{y}</span></div>'
            f'<h3 class="nc-title"><a href="{{{{{p["rel"]}}}}}">{esc(p["title"])}</a></h3>'
            f'<p class="nc-excerpt">{esc(p["excerpt"])}</p>'
            f'<div class="nc-foot"><a class="news-more" href="{{{{{p["rel"]}}}}}">{"Read more" if lang == "en" else "查看详情"} {icon("arrow", "ico ico-xs")}</a></div></article>')