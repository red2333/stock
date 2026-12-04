# -*- coding: utf-8 -*-
import json
D=json.load(open("_ana3.json",encoding="utf-8"))
YI=1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
for c in ("601138","300308","605117"):
    s=D[c]; cf=s["cf"]
    print("="*46, c, s["name"])
    for d in ("2025-09-30","2025-12-31","2026-03-31","2026-06-30","2026-09-30"):
        print("  %s OCF %8.2f  投资净额 %8.2f  capex %8.2f  筹资净额 %8.2f"%(
            d, n(cf.get(d,{}).get("NETCASH_OPERATE"))/YI, n(cf.get(d,{}).get("NETCASH_INVEST"))/YI,
            n(cf.get(d,{}).get("CONSTRUCT_LONG_ASSET"))/YI, n(cf.get(d,{}).get("NETCASH_FINANCE"))/YI))
    a=n(cf.get("2026-09-30",{}).get("NETCASH_OPERATE")); b=n(cf.get("2026-06-30",{}).get("NETCASH_OPERATE"))
    ac=n(cf.get("2026-09-30",{}).get("CONSTRUCT_LONG_ASSET")); bc=n(cf.get("2026-06-30",{}).get("CONSTRUCT_LONG_ASSET"))
    print("  → 2026Q3 单季 OCF %.2f 亿  capex %.2f 亿  FCF %.2f 亿"%((a-b)/YI,(ac-bc)/YI,(a-ac-b+bc)/YI))
    e=n(cf.get("2025-12-31",{}).get("NETCASH_OPERATE")); f=n(cf.get("2025-09-30",{}).get("NETCASH_OPERATE"))
    print("  → 2025Q4 单季 OCF %.2f 亿"%((e-f)/YI))
