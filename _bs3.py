# -*- coding: utf-8 -*-
"""导出三家 2026-09-30 资产负债表全部科目（亿元 / 占总资产 / 较年初）"""
import json
D = json.load(open("_ana3.json", encoding="utf-8"))
YI = 1e8

def n(x):
    if x in (None, "", "-", "--", "—"):
        return 0.0
    try:
        return float(x)
    except Exception:
        return 0.0

ASSET = ["MONETARYFUNDS","SETTLE_EX_RESERVE","PRECIOUS_METAL","DEPOSIT","LOAN","FINANCE_ACCSELL",
 "TRADE_FINASSET_NOTFVTPL","TRADE_FINASSET","DERIVE_FINASSET","NOTE_ACCOUNTS_RECE","ACCOUNTS_RECE",
 "CONTRACT_ASSET","OTHER_RECE","PREPAYMENT","INVENTORY","NONCURRENT_ASSET_1YEAR","OTHER_CURRENT_ASSET",
 "TOTAL_CURRENT_ASSETS","CREDITOR_INVEST","OTHER_EQUITY_INVEST","LONG_EQUITY_INVEST","OTHER_NONCURRENT_FINASSET",
 "INVEST_REALESTATE","FIXED_ASSET","CIP","USERIGHT_ASSET","INTANGIBLE_ASSET","DEVELOP_EXPENSE","GOODWILL",
 "LONG_PREPAID_EXPENSE","DEFER_TAX_ASSET","OTHER_NONCURRENT_ASSET","TOTAL_NONCURRENT_ASSETS","TOTAL_ASSETS"]
LIAB = ["SHORT_LOAN","TRADE_FINLIAB_NOTFVTPL","TRADE_FINLIAB","DERIVE_FINLIAB","NOTE_ACCOUNTS_PAYABLE",
 "CONTRACT_LIAB","PREDICT_LIAB","OTHER_PAYABLE","TOTAL_OTHER_PAYABLE","TOTAL_PAYABLE","NONCURRENT_LIAB_1YEAR",
 "OTHER_CURRENT_LIAB","TOTAL_CURRENT_LIAB","LONG_LOAN","BOND_PAYABLE","LEASE_LIAB","LONG_PAYABLE",
 "LONG_PAYROLL","DEFER_INCOME","DEFER_TAX_LIAB","OTHER_NONCURRENT_LIAB","TOTAL_NONCURRENT_LIAB","TOTAL_LIABILITIES"]
EQ = ["SHARE_CAPITAL","PREFERRED_SHARES","CAPITAL_RESERVE","SURPLUS_RESERVE","UNASSIGN_RPOFIT","TREASURY_SHARES",
 "MINORITY_EQUITY","TOTAL_PARENT_EQUITY","TOTAL_EQUITY","TOTAL_LIAB_EQUITY"]

for code in ("601138","300308","605117"):
    s = D[code]; BS = s["bs"]
    cur = s["bsseq"][0]; b0 = s["bs"].get("2025-12-31", {})
    a = BS[cur]
    ta = n(a.get("TOTAL_ASSETS"))
    print("="*80)
    print(code, s["name"], cur, f"总资产 {ta/YI:.2f} 亿")
    for tag, keys in (("资产", ASSET), ("负债", LIAB), ("权益", EQ)):
        print("--", tag)
        for k in keys:
            v = n(a.get(k)); v0 = n(b0.get(k))
            if abs(v) < 1e7:
                continue
            chg = (v - v0) / abs(v0) * 100 if v0 else 0
            print(f"   {k:26s} {v/YI:>10.2f}  {v/ta*100:>6.2f}%  较年初 {chg:>8.1f}%")
    print()
