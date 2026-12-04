# -*- coding: utf-8 -*-
import json
D=json.load(open("_ana11.json",encoding="utf-8")); YI=1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
for code in ("603268","301358","000737"):
    BS=D[code]["bs"]; print("="*90); print(code,D[code]["name"])
    for d in ("2024-12-31","2025-12-31","2026-09-30"):
        r=BS.get(d) or {}
        items=[(k,n(v)/YI) for k,v in r.items() if isinstance(v,(int,float,str)) and 1e7 < abs(n(v)) < 1e11]
        items.sort(key=lambda x:-abs(x[1]))
        print(f"  {d}:")
        for k,v in items[:18]: print(f"     {k:<32}{v:9.2f}")
