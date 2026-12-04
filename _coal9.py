# -*- coding: utf-8 -*-
import json

rows = json.load(open("_coal_rows2.json", encoding="utf-8"))
cand = json.load(open("_coal_scored.json", encoding="utf-8"))
score = {x["code"]: x["score"] for x in cand}

def n(v, p=1):
    return "—" if v is None else f"{v:.{p}f}"

print("### 全样本（33只，按综合评分/市值排序）")
print("| 代码 | 简称 | 属性 | 总市值(亿) | PE(2026E) | PB | ROE(2026年化) | 2026Q3净利同比 | 有息负债率 | 资产负债率 | 现金流/净利 | 2025分红率 | 2025股息率 |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
srt = sorted(rows, key=lambda x: (-(score.get(x["code"], -1)), -x["mcap"]))
for x in srt:
    print(f"| {x['code']} | {x['name']} | {x['org_form']} | {x['mcap']:.0f} | {n(x['pe26'])} | {n(x['pb'],2)} | {n(x['roe26a'])} | "
          f"{n(x['np_yoy'])}% | {n(x['intdebt'],2)}% | {n(x['lev'])}% | {n(x['nco_np'],2)} | {n(x['payout25'])}% | {n(x['dy25'],2)}% |")

print("\n### 重点标的三年利润与分红")
print("| 代码 | 简称 | 2023归母 | 2024归母 | 2025归母 | 2026E | 2025每股分红 | 2025分红率 | 2025股息率 | 2026中期每股分红 |")
print("|---|---|---|---|---|---|---|---|---|---|")
for c in ["601225", "002128", "601088", "601898", "601001", "600546", "600188", "601101"]:
    x = next(r for r in rows if r["code"] == c)
    print(f"| {c} | {x['name']} | {x['np24']*0+0:.0f} | {x['np24']:.1f} | {x['np25']:.1f} | {x['np26e']:.1f} | {x['dps25']:.3f} | {n(x['payout25'])}% | {n(x['dy25'],2)}% | {x['dps26i']:.3f} |")
