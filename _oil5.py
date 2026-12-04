# -*- coding: utf-8 -*-
import json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
D = json.load(open("_oil_data.json", encoding="utf-8"))
Y = 1e8
def find(l,dt):
    for r in l:
        if (r.get("REPORT_DATE") or "")[:10]==dt: return r
    return {}
def g(r,k):
    v=r.get(k); return float(v) if isinstance(v,(int,float)) else 0.0

for c in ["600028","601857"]:
    d=D[c]; print("="*90); print(c,d["name"])
    inc,cf,bal=d["inc"],d["cf"],d["bal"]
    print("年度 营收/归母/扣非/OCF/Capex/FCF/毛利率/净利率")
    for dt in ["2023-12-31","2024-12-31","2025-12-31"]:
        i=find(inc,dt); f=find(cf,dt)
        rev=g(i,"TOTAL_OPERATE_INCOME"); oc=g(f,"NETCASH_OPERATE"); cap=g(f,"CONSTRUCT_LONG_ASSET")
        print(f" {dt[:4]}: {rev/Y:8.0f} {g(i,'PARENT_NETPROFIT')/Y:8.1f} {g(i,'DEDUCT_PARENT_NETPROFIT')/Y:8.1f} "
              f"{oc/Y:8.1f} {cap/Y:8.1f} {(oc-cap)/Y:8.1f} GM{(rev-g(i,'OPERATE_COST'))/rev*100:6.2f}% NM{g(i,'NETPROFIT')/rev*100:5.2f}%")
    b=find(bal,"2026-09-30")
    ast=["MONETARYFUNDS","TRADE_FINASSET","DERIVE_FINASSET","NOTE_RECE","ACCOUNTS_RECE","FINANCE_RECE","PREPAYMENT",
         "TOTAL_OTHER_RECE","INVENTORY","NONCURRENT_ASSET_1YEAR","OTHER_CURRENT_ASSET","TOTAL_CURRENT_ASSETS",
         "LONG_EQUITY_INVEST","OTHER_EQUITY_INVEST","FIXED_ASSET","OIL_GAS_ASSET","CIP","USERIGHT_ASSET","INTANGIBLE_ASSET",
         "GOODWILL","LONG_PREPAID_EXPENSE","DEFER_TAX_ASSET","OTHER_NONCURRENT_ASSET","TOTAL_NONCURRENT_ASSETS","TOTAL_ASSETS"]
    print(" 资产分项和(不含合计列):", round(sum(g(b,k) for k in ast[:11])/Y,1), "流动合计", round(g(b,"TOTAL_CURRENT_ASSETS")/Y,1),
          "差", round((g(b,"TOTAL_CURRENT_ASSETS")-sum(g(b,k) for k in ast[:11]))/Y,1))
    print(" 非流动分项和:", round(sum(g(b,k) for k in ["LONG_EQUITY_INVEST","OTHER_EQUITY_INVEST","FIXED_ASSET","OIL_GAS_ASSET","CIP","USERIGHT_ASSET","INTANGIBLE_ASSET","GOODWILL","LONG_PREPAID_EXPENSE","DEFER_TAX_ASSET","OTHER_NONCURRENT_ASSET"])/Y,1),
          "非流动合计", round(g(b,"TOTAL_NONCURRENT_ASSETS")/Y,1),
          "差", round((g(b,"TOTAL_NONCURRENT_ASSETS")-sum(g(b,k) for k in ["LONG_EQUITY_INVEST","OTHER_EQUITY_INVEST","FIXED_ASSET","OIL_GAS_ASSET","CIP","USERIGHT_ASSET","INTANGIBLE_ASSET","GOODWILL","LONG_PREPAID_EXPENSE","DEFER_TAX_ASSET","OTHER_NONCURRENT_ASSET"]))/Y,1))
    cur=["SHORT_LOAN","TRADE_FINLIAB_NOTFVTPL","DERIVE_FINLIAB","NOTE_PAYABLE","ACCOUNTS_PAYABLE","CONTRACT_LIAB","STAFF_SALARY_PAYABLE","TAX_PAYABLE","TOTAL_OTHER_PAYABLE","NONCURRENT_LIAB_1YEAR","OTHER_CURRENT_LIAB"]
    non=["LONG_LOAN","BOND_PAYABLE","LEASE_LIAB","PREDICT_LIAB","DEFER_TAX_LIAB","OTHER_NONCURRENT_LIAB"]
    print(" 流动负债分项和:", round(sum(g(b,k) for k in cur)/Y,1), "合计", round(g(b,"TOTAL_CURRENT_LIAB")/Y,1), "差", round((g(b,"TOTAL_CURRENT_LIAB")-sum(g(b,k) for k in cur))/Y,1))
    print(" 非流动负债分项和:", round(sum(g(b,k) for k in non)/Y,1), "合计", round(g(b,"TOTAL_NONCURRENT_LIAB")/Y,1), "差", round((g(b,"TOTAL_NONCURRENT_LIAB")-sum(g(b,k) for k in non))/Y,1))
    eqk=["SHARE_CAPITAL","CAPITAL_RESERVE","SURPLUS_RESERVE","UNASSIGN_RPOFIT","OTHER_COMPRE_INCOME","SPECIAL_RESERVE","TREASURY_SHARES"]
    print(" 权益分项:", {k:round(g(b,k)/Y,1) for k in eqk}, "和", round(sum(g(b,k) for k in eqk)/Y,1), "归母", round(g(b,"TOTAL_PARENT_EQUITY")/Y,1), "差", round((g(b,"TOTAL_PARENT_EQUITY")-sum(g(b,k) for k in eqk))/Y,1))
    # 单季毛利率
    for y in (2025,2026):
        pr=pc=0
        for dt in [f"{y}-03-31",f"{y}-06-30",f"{y}-09-30",f"{y}-12-31"]:
            i=find(inc,dt)
            if not i: continue
            rv=g(i,"TOTAL_OPERATE_INCOME"); cs=g(i,"OPERATE_COST")
            print(f"  {dt} 单季毛利率 {(rv-pr-(cs-pc))/(rv-pr)*100:.2f}% 单季营收 {(rv-pr)/Y:.0f}")
            pr,pc=rv,cs

# DCF
def dcf(fcf0, wacc, g1, n1, g2, n2, gT, shares, netdebt):
    pv=0; f=fcf0
    for t in range(1,n1+1):
        f=f*(1+g1); pv+=f/(1+wacc)**t
    for t in range(n1+1,n1+n2+1):
        f=f*(1+g2); pv+=f/(1+wacc)**t
    tv=f*(1+gT)/(wacc-gT)
    pv+=tv/(1+wacc)**(n1+n2)
    return (pv-netdebt)/shares, pv

print("\n"+"="*90); print("DCF 敏感性")
for c,name,sh,nd in [("600028","中国石化",1207.14,3070),("601857","中国石油",1830.21,982)]:
    print(f"\n{name} 股本{sh} 净债务{nd}")
    for fcf0 in (550,700,850) if c=="600028" else (1300,1700,2000):
        print(f" FCF0={fcf0}: ", end="")
        for w in (0.075,0.08,0.085,0.09):
            v,_=dcf(fcf0,w,0.03,3,0.02,3,0.02,sh,nd)
            print(f"WACC{w*100:.1f}%->{v:.2f}  ", end="")
        print()
    print(" 永续g敏感性(FCF0中值,WACC8%): ", end="")
    base=700 if c=="600028" else 1700
    for gt in (0.01,0.015,0.02,0.025):
        v,_=dcf(base,0.08,0.03,3,0.02,3,gt,sh,nd); print(f"g{gt*100:.1f}%->{v:.2f}  ", end="")
    print()
