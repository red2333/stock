# -*- coding: utf-8 -*-
import json
D=json.load(open("_ana11.json",encoding="utf-8")); YI=1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
for code in ("000737","301358","603268"):
    M=D[code]["main"]; print("===",code,D[code]["name"])
    for y in ("2022-12-31","2023-12-31","2024-12-31","2025-12-31"):
        if y in M:
            r=M[y]
            print(f"  {y[:4]} 营收{n(r.get('TOTALOPERATEREVE'))/YI:8.2f} 归母{n(r.get('PARENTNETPROFIT'))/YI:7.2f} 扣非{n(r.get('KCFJCXSYJLR'))/YI:7.2f} 毛利{n(r.get('XSMLL')):6.2f}% ROE{n(r.get('ROEJQ')):6.2f}% EPS{n(r.get('EPSJB')):6.3f} BPS{n(r.get('BPS')):6.3f}")
