# -*- coding: utf-8 -*-
import json
D=json.load(open("_ana3.json",encoding="utf-8"))
YI=1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
KEYS=["TOTAL_OPERATE_INCOME","OPERATE_COST","OPERATE_TAX_ADD","SALE_EXPENSE","MANAGE_EXPENSE","RESEARCH_EXPENSE",
"FINANCE_EXPENSE","OTHER_INCOME","INVEST_INCOME","FAIRVALUE_CHANGE_INCOME","CREDIT_IMPAIRMENT_LOSS",
"ASSET_IMPAIRMENT_LOSS","OPERATE_PROFIT","NON_OPERATE_INCOME","NON_OPERATE_EXPENSE","TOTAL_PROFIT",
"INCOME_TAX","PARENT_NETPROFIT","MINORITY_INTEREST"]
for c in ("601138","300308","605117"):
    s=D[c]; inc=s["inc"]; d="2026-09-30"
    print("="*56); print(c,s["name"],d)
    rev=n(inc[d].get("TOTAL_OPERATE_INCOME"))
    for k in KEYS:
        v=n(inc[d].get(k))
        print("  %-26s %12.2f  %6.2f%%"%(k,v/YI,v/rev*100))
