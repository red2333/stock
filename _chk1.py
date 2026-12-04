# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana3.json", encoding="utf-8"))
s = D["605117"]
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
YI = 1e8
M, INC, CF, BS = s["main"], s["inc"], s["cf"], s["bs"]
print("== main 关键期")
for d in sorted(M.keys()):
    if d < "2025-03-31": continue
    r = M[d]
    print(f"{d}  营收 {n(r.get('TOTALOPERATEREVE'))/YI:9.2f}  归母 {n(r.get('PARENTNETPROFIT'))/YI:8.2f}  扣非 {n(r.get('KCFJCXSYJLR'))/YI:8.2f}  毛利 {n(r.get('XSMLL')):6.2f}%  净利 {n(r.get('XSJLL')):6.2f}%  ROE {n(r.get('ROEJQ')):6.2f}%  EPS {n(r.get('EPSJB')):.3f}  BPS {n(r.get('BPS')):.3f}  OCFps {n(r.get('MGJYXJJE')):.3f}  ZCFZL {n(r.get('ZCFZL')):.2f}%")

PM = {"03-31":None,"06-30":"03-31","09-30":"06-30","12-31":"09-30"}
def cum(d,k): return n((M.get(d) or {}).get(k))
def rev_cum(d): return cum(d,"TOTALOPERATEREVE")
def gp_cum(d): return rev_cum(d)*cum(d,"XSMLL")/100
def qsell(d,k):
    y,md = d[:4], d[5:]
    p = PM[md]
    return cum(d,k) - (cum(f"{y}-{p}",k) if p else 0)
def qgp(d):
    y,md = d[:4], d[5:]
    p = PM[md]
    return gp_cum(d) - (gp_cum(f"{y}-{p}") if p else 0)
print()
print("== 单季（营收/毛利/毛利率/归母净利率/扣非）")
for d in ["2025-03-31","2025-06-30","2025-09-30","2025-12-31","2026-03-31","2026-06-30","2026-09-30"]:
    rv = qsell(d,"TOTALOPERATEREVE")/YI
    gp = qgp(d)/YI
    print(f"{d}  单季营收 {rv:8.2f}  毛利 {gp:8.2f}  毛利率 {gp/rv*100:6.2f}%  归母 {qsell(d,'PARENTNETPROFIT')/YI:7.2f}  净利率 {qsell(d,'PARENTNETPROFIT')/qsell(d,'TOTALOPERATEREVE')*100:6.2f}%  扣非 {qsell(d,'KCFJCXSYJLR')/YI:7.2f}")

print()
print("== 9M 利润表")
c = INC["2026-09-30"]; p9 = INC["2025-09-30"]
for k in ["TOTAL_OPERATE_INCOME","OPERATE_COST","OPERATE_COST_OTHER","SALE_EXPENSE","MANAGE_EXPENSE","RESEARCH_EXPENSE","FINANCE_EXPENSE","FE_EXPENSE","OPERATE_PROFIT","TOTAL_PROFIT","INCOME_TAX","PARENT_NETPROFIT","MINORITY_INTEREST","OTHER_INCOME","INVEST_INCOME","FAIRVALUE_CHANGE_INCOME","CREDIT_IMPAIRMENT_LOSS","ASSET_IMPAIRMENT_LOSS","TOTAL_OPERATE_COST"]:
    v = n(c.get(k)); pv = n(p9.get(k))
    print(f"  {k:28s} {(v if abs(v)<100 else v/YI):>14.4f}  上年同期 {(pv if abs(pv)<100 else pv/YI):>14.4f}")

print()
print("== 现金流 9M 与单季")
for k in ["NETCASH_OPERATE","CONSTRUCT_LONG_ASSET","NETCASH_INVEST","NETCASH_FINANCE","ASSIGN_DIVIDEND_PORFIT","ACCEPT_INVEST_CASH","RECEIVE_LOAN_CASH","PAY_DEBT_CASH","END_CCE","BEGIN_CCE"]:
    print(f"  {k:28s} 9M {n(cf.get('2026-09-30',{}).get(k))/YI:10.2f}   H1 {n(cf.get('2026-06-30',{}).get(k))/YI:10.2f}   Q1 {n(cf.get('2026-03-31',{}).get(k))/YI:10.2f}   2025FY {n(cf.get('2025-12-31',{}).get(k))/YI:10.2f}   2025-9M {n(cf.get('2025-09-30',{}).get(k))/YI:10.2f}   2025Q4 {n(cf.get('2025-12-31',{}).get(k))/YI - n(cf.get('2025-09-30',{}).get(k))/YI:10.2f}")

print()
print("== 资产负债表补充")
b = BS["2026-09-30"]; b0 = BS["2025-12-31"]
for k in ["NOTE_RECE","FINANCE_RECE","TOTAL_OTHER_RECE","ACCOUNTS_PAYABLE","NOTE_PAYABLE","STAFF_SALARY_PAYABLE","TAX_PAYABLE","OTHER_PAYABLE","DIVIDEND_PAYABLE","CONTRACT_ASSET","OTHER_NONCURRENT_FINASSET","LONG_PAYROLL","OTHER_COMPRE_INCOME","TREASURY_SHARES","PREDICT_LIAB"]:
    print(f"  {k:28s} {n(b.get(k))/YI:10.2f}  {n(b0.get(k))/YI:10.2f}")
