# -*- coding: utf-8 -*-
import json
D=json.load(open("_ana11.json",encoding="utf-8")); YI=1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
def row(t,d): return t.get(d) or {}
def vv(t,d,k): return n(row(t,d).get(k))/YI
def ttm(t,k): return vv(t,"2026-09-30",k)+vv(t,"2025-12-31",k)-vv(t,"2025-09-30",k)
def sg(t,d,k):
    y=d[:4]; md=d[5:]; prev={"03-31":None,"06-30":y+"-03-31","09-30":y+"-06-30","12-31":y+"-09-30"}[md]
    return vv(t,d,k)-(vv(t,prev,k) if prev else 0.0)
for code in ("603268","301358","000737"):
    s=D[code]; INC=s["inc"]; BS=s["bs"]
    op=ttm(INC,"OPERATE_PROFIT"); ie=ttm(INC,"FE_INTEREST_EXPENSE")
    fa=vv(BS,"2026-09-30","FIXED_ASSET"); ia=vv(BS,"2026-09-30","INTANGIBLE_ASSET"); lu=vv(BS,"2026-09-30","USERIGHT_ASSET")
    da=fa/15+ia/10+lu/5; eb=op+ie+da
    mc=float(s["quote"]["f20"])/YI
    debt=sum(vv(BS,"2026-09-30",k) for k in ("SHORT_LOAN","LONG_LOAN","NONCURRENT_LIAB_1YEAR","BOND_PAYABLE","LEASE_LIAB"))
    cash=vv(BS,"2026-09-30","MONETARYFUNDS"); tfa=vv(BS,"2026-09-30","TRADE_FINASSET_NOTFVTPL")
    nd=debt-cash-tfa; ev=mc+nd
    print(f"{code} TTM营业利润{op:6.2f} 利息费用{ie:5.2f} 固{fa:7.2f}/15={fa/15:5.2f} 无{ia:6.2f}/10={ia/10:4.2f} D&A{da:5.2f} EBITDA{eb:6.2f} 市值{mc:7.2f} 净债务{nd:6.2f} EV{ev:7.2f} EV/EBITDA{ev/eb:5.2f}x")
print()
print("000737 单季扣非与归母:")
for d in ("2025-03-31","2025-06-30","2025-09-30","2025-12-31","2026-03-31","2026-06-30","2026-09-30"):
    print(f"  {d} 归母{sg(INC,d,'PARENTNETPROFIT'):6.2f} 扣非{sg(INC,d,'KCFJCXSYJLR'):6.2f}")
