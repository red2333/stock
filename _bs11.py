# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana11.json", encoding="utf-8"))
YI = 1e8
def f(x):
    try: return (float(x) or 0.0)/YI
    except: return 0.0
KEYS = ["TRADE_FINASSET_NOTFVTPL","TRADE_FINASSET","OTHER_NONCURRENT_FINASSET","LONG_EQUITY_INVEST",
        "OTHER_EQUITY_INVEST","MONETARYFUNDS","NOTE_RECE","ACCOUNTS_RECE","INVENTORY",
        "FIXED_ASSET","CIP","INTANGIBLE_ASSET","GOODWILL","TOTAL_ASSETS","TOTAL_LIABILITIES",
        "TOTAL_PARENT_EQUITY","MINORITY_EQUITY","TOTAL_CURRENT_ASSETS","TOTAL_CURRENT_LIAB"]
for code in ("603726","920186","000672","300765","688072","603268"):
    s = D[code]
    print("="*80)
    print(f"{code} {s['name']}  资产负债（亿元）")
    for d in ("2025-12-31","2026-09-30"):
        r = s["bs"].get(d) or {}
        print(f"  {d}:")
        line=[]
        for k in KEYS:
            if k in r and r[k] not in (None,""):
                line.append(f"{k}={f(r[k]):.2f}")
        print("    " + "  ".join(line))
    # 权益科目
    eq = s["bs"].get("2026-09-30") or {}
    print("  权益明细: ", end="")
    for k in ("SHARE_CAPITAL","CAPITAL_RESERVE","SURPLUS_RESERVE","UNASSIGN_RPOFIT","TOTAL_PARENT_EQUITY"):
        if k in eq: print(f"{k}={f(eq[k]):.2f}", end="  ")
    print()
