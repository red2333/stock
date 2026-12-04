# -*- coding: utf-8 -*-
import json
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
D = json.load(open(r"c:\Users\admin\OneDrive\Desktop\stock\1\_data3.json", encoding="utf-8"))
F = ["CONTRACT_LIAB", "INVENTORY", "ACCOUNTS_RECE", "MONETARYFUNDS", "TOTAL_ASSETS",
     "TOTAL_LIABILITIES", "TOTAL_PARENT_EQUITY", "FIXED_ASSET", "CIP",
     "NOTE_ACCOUNTS_PAYABLE", "SHORT_LOAN", "NONCURRENT_LIAB_1YEAR", "TRADE_FINASSET_NOTFVTPL",
     "OTHER_NONCURRENT_FINASSET", "LONG_EQUITY_INVEST", "OTHER_CURRENT_ASSET", "PREPAYMENT"]
for code, rec in D.items():
    print(f"\n== {code} {rec['meta']['name']} ==")
    a = rec["bs_annual"][0] if rec["bs_annual"] else {}
    q = rec["bs_q3"][0] if rec["bs_q3"] else {}
    print(f"  {'科目':22s} {'2025-12-31':>12s} {'2026-09-30':>12s} {'变动%':>10s}")
    for k in F:
        va, vq = a.get(k), q.get(k)
        if va or vq:
            va2 = float(va or 0) / 1e8
            vq2 = float(vq or 0) / 1e8
            chg = f"{(vq2/va2-1)*100:+.1f}%" if va2 else "新增"
            print(f"  {k:22s} {va2:12.2f} {vq2:12.2f} {chg:>10s}")
