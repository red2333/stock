# -*- coding: utf-8 -*-
import json
D=json.load(open("_ana11.json",encoding="utf-8")); YI=1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
M=D["000737"]["main"]
def v(d,k): return n((M.get(d) or {}).get(k))/YI
for y in ("2025","2026"):
    print(y)
    for d in (f"{y}-03-31",f"{y}-06-30",f"{y}-09-30",f"{y}-12-31"):
        if d in M: print(f"  {d} 归母累计{v(d,'PARENTNETPROFIT'):7.2f} 扣非累计{v(d,'KCFJCXSYJLR'):7.2f} 营收累计{v(d,'TOTALOPERATEREVE'):8.2f}")
