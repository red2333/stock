# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana11.json", encoding="utf-8"))
YI=1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
def row(t,d): return t.get(d) or {}
def vv(t,d,k): return n(row(t,d).get(k))/YI
def sg(t,d,k):
    y=d[:4]; md=d[5:]
    prev={"03-31":None,"06-30":y+"-03-31","09-30":y+"-06-30","12-31":y+"-09-30"}[md]
    return vv(t,d,k)-(vv(t,prev,k) if prev else 0.0)

KEYS=["OPERATE_PROFIT","ASSET_IMPAIRMENT_INCOME","CREDIT_IMPAIRMENT_INCOME","INVEST_INCOME",
      "FAIRVALUE_CHANGE_INCOME","OTHER_INCOME","PARENTNETPROFIT","KCFJCXSYJLR","INCOME_TAX",
      "FE_INTEREST_EXPENSE","TOTALOPERATEREVE","OPERATE_COST"]
for code in ("603268","301358","000737"):
    INC=D[code]["inc"]
    print("="*100); print(code, D[code]["name"])
    for d in ("2026-03-31","2026-06-30","2026-09-30","2025-09-30"):
        parts=" ".join(f"{k[:12]}={sg(INC,d,k):7.2f}" for k in KEYS)
        print(f"  {d}  {parts}")
