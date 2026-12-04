# -*- coding: utf-8 -*-
import json

d = json.load(open("_coal_data.json", encoding="utf-8"))
rows = json.load(open("_coal_rows.json", encoding="utf-8"))
codes = ["601088", "601225", "601898", "002128", "600188", "600546", "601001", "601699", "600985", "601918", "600508", "601101", "000983", "600348"]

def find(fin, date):
    for r in fin:
        if r["REPORT_DATE"][:10] == date:
            return r
    return {}

for c in codes:
    v = d[c]
    print(f"\n===== {c} {v['name']} =====")
    for dt in ["2026-03-31", "2026-06-30", "2026-09-30", "2025-12-31"]:
        r = find(v["fin"], dt)
        if not r:
            continue
        print(f"  {dt} 营收{(r.get('TOTALOPERATEREVE') or 0)/1e8:>7.1f}亿 归母{(r.get('PARENTNETPROFIT') or 0)/1e8:>6.1f}亿 "
              f"累计同比 营收{r.get('TOTALOPERATEREVETZ')} 净利{r.get('PARENTNETPROFITTZ')} | 单季同比 净利{r.get('DJD_DPNP_YOY')} 单季环比{r.get('DJD_DPNP_QOQ')} "
              f"| 毛利率{r.get('XSMLL')} 净利率{r.get('XSJLL')} ROE{r.get('ROEJQ')} 有息负债率{r.get('INTEREST_DEBT_RATIO')} 资产负债率{r.get('ZCFZL')} "
              f"经营现金流{(r.get('NETCASH_OPERATE_PK') or 0)/1e8:.1f}亿")
    print("  分红:")
    for x in v["div"]:
        rd = x["REPORT_DATE"][:10]
        if rd[:4] in ("2023", "2024", "2025", "2026"):
            print(f"    报告期{rd} 每股派息{(x.get('PRETAX_BONUS_RMB') or 0)/10:.3f}元 {x.get('ASSIGN_PROGRESS')} {x.get('IMPL_PLAN_PROFILE')} 预案日{x.get('PLAN_NOTICE_DATE','')[:10]}")
