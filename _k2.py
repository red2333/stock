# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana11.json", encoding="utf-8"))
for code in ("603268","301358","000737"):
    cf = D[code]["cf"].get("2026-09-30") or {}
    ks = [k for k in cf if any(t in k for t in ("DEPR","AMORT","DEPREC","IR_DEPR","FA_IR","IA_AMORT","LPE_AMORT"))]
    print(code, ks)
    for k in ks: print("   ", k, cf[k])
