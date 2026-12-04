# -*- coding: utf-8 -*-
import json
D=json.load(open("_ana11.json",encoding="utf-8")); YI=1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
KEYS=["NOTE_ACCOUNTS_PAYABLE","ACCOUNTS_PAYABLE","NOTE_PAYABLE","CONTRACT_LIAB","CONTRACT_ASSET","CAPITAL_RESERVE","SHARE_CAPITAL","NOTE_ACCOUNTS_RECE","ADV_PAYMENT","TOTAL_CURRENT_ASSETS","TOTAL_CURRENT_LIAB","OTHER_NONCURRENT_FINASSET","TRADE_FINASSET","LONG_EQUITY_INVEST","MINORITY_EQUITY","TOTAL_EQUITY"]
for code in ("603268","301358","000737"):
    BS=D[code]["bs"]; print("="*90); print(code, D[code]["name"])
    for d in ("2024-12-31","2025-12-31","2026-09-30"):
        if d not in BS: continue
        r=BS[d]
        print(" ", d)
        for k in KEYS:
            if k in r: print(f"    {k:28s} {n(r.get(k))/YI:12.2f}")
