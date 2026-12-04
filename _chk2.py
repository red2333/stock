# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana3.json", encoding="utf-8"))
s = D["605117"]
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
YI = 1e8
CF, BS = s["cf"], s["bs"]
print("== 现金流（累计，亿元）")
for k in ["NETCASH_OPERATE","CONSTRUCT_LONG_ASSET","NETCASH_INVEST","NETCASH_FINANCE","ASSIGN_DIVIDEND_PORFIT","ACCEPT_INVEST_CASH","RECEIVE_LOAN_CASH","PAY_DEBT_CASH","END_CCE","BEGIN_CCE","NETCASH_OPERATE_ALL"]:
    def g(d): return n((CF.get(d) or {}).get(k))/YI
    print(f"  {k:26s} 2026Q1 {g('2026-03-31'):9.2f}  H1 {g('2026-06-30'):9.2f}  9M {g('2026-09-30'):9.2f}  2025FY {g('2025-12-31'):9.2f}  2025-9M {g('2025-09-30'):9.2f}")
print()
print("== 单季 OCF 与 capex")
def q(d,k):
    y,md = d[:4], d[5:]
    pm = {"03-31":None,"06-30":f"{y}-03-31","09-30":f"{y}-06-30","12-31":f"{y}-09-30"}[md]
    v = n((CF.get(d) or {}).get(k)); p = n((CF.get(pm) or {}).get(k)) if pm else 0
    return (v-p)/YI
for d in ["2025-03-31","2025-06-30","2025-09-30","2025-12-31","2026-03-31","2026-06-30","2026-09-30"]:
    print(f"  {d}  OCF {q(d,'NETCASH_OPERATE'):8.2f}  capex {q(d,'CONSTRUCT_LONG_ASSET'):8.2f}  FCF {q(d,'NETCASH_OPERATE')-q(d,'CONSTRUCT_LONG_ASSET'):8.2f}")
print()
print("== 资产负债表补充（亿元）")
b = BS["2026-09-30"]; b0 = BS["2025-12-31"]
for k in ["NOTE_RECE","FINANCE_RECE","TOTAL_OTHER_RECE","ACCOUNTS_PAYABLE","NOTE_PAYABLE","STAFF_SALARY_PAYABLE","TAX_PAYABLE","OTHER_PAYABLE","DIVIDEND_PAYABLE","CONTRACT_ASSET","OTHER_NONCURRENT_FINASSET","LONG_PAYROLL","OTHER_COMPRE_INCOME","TREASURY_SHARES","PREDICT_LIAB","SETTLE_EX_RESERVE","OTHER_PAYABLE"]:
    print(f"  {k:26s} 期末 {n(b.get(k))/YI:9.2f}  年初 {n(b0.get(k))/YI:9.2f}")
