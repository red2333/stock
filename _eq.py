# -*- coding: utf-8 -*-
import json
D=json.load(open("_ana11.json",encoding="utf-8")); YI=1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
for code in ("603268","301358","000737"):
    BS=D[code]["bs"]; print("===",code,D[code]["name"])
    for d in ("2024-12-31","2025-12-31","2026-03-31","2026-06-30","2026-09-30"):
        if d in BS:
            r=BS[d]
            print(f"  {d} 归母权益{n(r.get('TOTAL_PARENT_EQUITY'))/YI:8.2f} 少数{n(r.get('MINORITY_EQUITY'))/YI:6.2f} 总资产{n(r.get('TOTAL_ASSETS'))/YI:8.2f} 总负债{n(r.get('TOTAL_LIABILITIES'))/YI:8.2f} 资本公积{n(r.get('CAPITAL_RESERVE'))/YI:7.2f} 未分配{n(r.get('UNASSIGN_RPOFIT'))/YI:7.2f} 其他综合{n(r.get('OTHER_COMPRE_INCOME'))/YI:6.2f}")
