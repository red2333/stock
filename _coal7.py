# -*- coding: utf-8 -*-
import json

d = json.load(open("_coal_data.json", encoding="utf-8"))
rows = json.load(open("_coal_rows.json", encoding="utf-8"))
lst = {x["f12"]: x for x in json.load(open("_coal_list.json", encoding="utf-8"))}

def find(fin, date):
    for r in fin:
        if r["REPORT_DATE"][:10] == date:
            return r
    return {}

print(f"{'代码':<7}{'名称':<10}{'PE26E':>7}{'PE_TTM':>7}{'NP24':>7}{'NP25':>7}{'NP26E':>7}{'2yrCAGR':>9}{'ROE23':>7}{'ROE24':>7}{'ROE25':>7}{'ROE26a':>8}")
data = []
for x in rows:
    c = x["code"]
    fin = d[c]["fin"]
    r24 = find(fin, "2024-12-31"); r23 = find(fin, "2023-12-31")
    np24 = (r24.get("PARENTNETPROFIT") or 0) / 1e8
    np25 = x["np25"]
    np26e = x["np26q3"] * 4 / 3
    pe26 = x["mcap"] / np26e if np26e > 0 else None
    cagr = ((np26e / np24) ** 0.5 - 1) * 100 if np24 > 0 and np26e > 0 else None
    roe23, roe24, roe25 = r23.get("ROEJQ"), r24.get("ROEJQ"), x["roe25"]
    data.append(dict(x, pe26=pe26, np24=np24, np26e=np26e, cagr2=cagr, roe23=roe23, roe24=roe24))
    f = lambda v, p=1: "-" if v is None else f"{v:.{p}f}"
    print(f"{c:<7}{x['name']:<10}{f(pe26):>7}{f(x['pe_ttm']):>7}{np24:>7.1f}{np25:>7.1f}{np26e:>7.1f}{f(cagr):>9}{f(roe23):>7}{f(roe24):>7}{f(roe25):>7}{f(x['roe26a']):>8}")

json.dump(data, open("_coal_rows2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 评分（仅国资、非亏损）
print("\n--- 国资个股综合评分 ---")
cand = [x for x in data if x["org_form"] in ("央企子公司", "地方国有企业") and x["np26q3"] > 0]
def clip(v, lo, hi):
    return max(lo, min(hi, v))
for x in cand:
    s_roe = clip((x["roe26a"] - 5) / 15 * 25, 0, 25)
    s_growth = clip((min(x["np_yoy"], 100) + 20) / 120 * 20, 0, 20)
    s_debt = clip((45 - x["intdebt"]) / 45 * 15, 0, 15) if x["intdebt"] is not None else 0
    s_lev = clip((65 - x["lev"]) / 45 * 10, 0, 10) if x["lev"] is not None else 0
    s_cf = clip((min(x["nco_np"] or 0, 2) - 0.5) / 1.5 * 10, 0, 10)
    s_div = clip((x["payout25"] or 0) / 70 * 10, 0, 10)
    s_val = clip((14 - x["pe26"]) / 8 * 10, 0, 10) if x["pe26"] else 0
    total = s_roe + s_growth + s_debt + s_lev + s_cf + s_div + s_val
    x["score"] = round(total, 1)
    x["parts"] = [round(v, 1) for v in (s_roe, s_growth, s_debt, s_lev, s_cf, s_div, s_val)]

cand.sort(key=lambda z: -z["score"])
for x in cand:
    print(f"{x['code']} {x['name']:<6} 评分{x['score']:>5}  ROE{x['roe26a']:>5.1f} 增速{x['np_yoy']:>7.1f} 有息{x['intdebt']:>5.1f} 负债{x['lev']:>5.1f} "
          f"现净比{x['nco_np'] if x['nco_np'] is None else round(x['nco_np'],2)} 分红率{x['payout25'] if x['payout25'] is None else round(x['payout25'],1)} PE26E{x['pe26'] if x['pe26'] is None else round(x['pe26'],1)} | 分项{x['parts']}")
json.dump(cand, open("_coal_scored.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
