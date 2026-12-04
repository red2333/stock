# -*- coding: utf-8 -*-
import json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
D=json.load(open("_oil_data.json",encoding="utf-8"));Y=1e8
def find(l,dt):
    for r in l:
        if (r.get("REPORT_DATE") or "")[:10]==dt: return r
    return {}
def g(r,k):
    v=r.get(k);return float(v) if isinstance(v,(int,float)) else 0.0
for c,d in D.items():
    b=find(d["bal"],"2026-09-30");q=d["quote"]
    op_ttm=g(find(d["inc"],"2026-09-30"),"OPERATE_PROFIT")+g(find(d["inc"],"2025-12-31"),"OPERATE_PROFIT")-g(find(d["inc"],"2025-09-30"),"OPERATE_PROFIT")
    da=g(find(d["cf"],"2025-12-31"),"FA_IR_DEPR")
    ebitda=op_ttm+da
    ib=sum(g(b,k) for k in ["SHORT_LOAN","LONG_LOAN","BOND_PAYABLE","LEASE_LIAB","NONCURRENT_LIAB_1YEAR"])
    ev=q.get("f116",0)+ib-g(b,"MONETARYFUNDS")
    print(f"{c} {d['name']:<5} 营业利润TTM{op_ttm/Y:8.0f} D&A{da/Y:6.0f} EBITDA{ebitda/Y:8.0f} EV{ev/Y:9.0f} EV/EBITDA{ev/ebitda if ebitda>0 else 0:5.2f} PS{q.get('f116',0)/ (g(find(d['inc'],'2026-09-30'),'TOTAL_OPERATE_INCOME')+g(find(d['inc'],'2025-12-31'),'TOTAL_OPERATE_INCOME')-g(find(d['inc'],'2025-09-30'),'TOTAL_OPERATE_INCOME')):5.2f}")
