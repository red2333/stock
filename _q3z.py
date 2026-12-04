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
for code in ("301358","000737","603268"):
    INC=D[code]["inc"]
    print("="*90); print(code, D[code]["name"])
    print("  年度: 资产减值 / 信用减值 / 公允价值 / 投资收益 / 营业利润")
    for y in ("2022-12-31","2023-12-31","2024-12-31","2025-12-31"):
        if y in INC:
            print(f"    {y[:4]}  减值 {vv(INC,y,'ASSET_IMPAIRMENT_INCOME'):7.2f}  信用 {vv(INC,y,'CREDIT_IMPAIRMENT_INCOME'):6.2f}  公允 {vv(INC,y,'FAIRVALUE_CHANGE_INCOME'):7.2f}  投资收益 {vv(INC,y,'INVEST_INCOME'):6.2f}  营业利润 {vv(INC,y,'OPERATE_PROFIT'):8.2f}")
    print("  单季 2025-2026: 营收/营业成本/毛利%/营业利润/减值/信用/公允")
    for d in ("2025-03-31","2025-06-30","2025-09-30","2025-12-31","2026-03-31","2026-06-30","2026-09-30"):
        if d in INC:
            rev=sg(INC,d,"TOTALOPERATEREVE"); cost=sg(INC,d,"OPERATE_COST")
            gp=(rev-cost)/rev*100 if rev else 0
            print(f"    {d[:7]}  营收{rev:8.2f} 成本{cost:8.2f} 毛利{gp:6.2f}% 营业利润{sg(INC,d,'OPERATE_PROFIT'):7.2f} 减值{sg(INC,d,'ASSET_IMPAIRMENT_INCOME'):6.2f} 信用{sg(INC,d,'CREDIT_IMPAIRMENT_INCOME'):5.2f} 公允{sg(INC,d,'FAIRVALUE_CHANGE_INCOME'):6.2f}")
