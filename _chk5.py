# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana3.json", encoding="utf-8"))
M = D["605117"]["main"]
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
YI=1e8
PM={"03-31":None,"06-30":"03-31","09-30":"06-30","12-31":"09-30"}
def q(d,k):
    y,md=d[:4],d[5:]; p=PM[md]
    return (n((M.get(d) or {}).get(k)) - (n((M.get(f"{y}-{p}") or {}).get(k)) if p else 0))/YI
print("季度 营收 归母 扣非")
for d in ["2024-03-31","2024-06-30","2024-09-30","2024-12-31","2025-03-31","2025-06-30","2025-09-30","2025-12-31","2026-03-31","2026-06-30","2026-09-30"]:
    print(f"{d}  {q(d,'TOTALOPERATEREVE'):8.2f} {q(d,'PARENTNETPROFIT'):7.2f} {q(d,'KCFJCXSYJLR'):7.2f}")
print()
print("同比：")
pairs=[("2025-03-31","2024-03-31"),("2025-06-30","2024-06-30"),("2025-09-30","2024-09-30"),("2025-12-31","2024-12-31"),("2026-03-31","2025-03-31"),("2026-06-30","2025-06-30"),("2026-09-30","2025-09-30")]
for a,b in pairs:
    print(f"{a} vs {b}: 营收 {(q(a,'TOTALOPERATEREVE')/q(b,'TOTALOPERATEREVE')-1)*100:+7.1f}%  归母 {(q(a,'PARENTNETPROFIT')/q(b,'PARENTNETPROFIT')-1)*100:+7.1f}%  扣非 {(q(a,'KCFJCXSYJLR')/q(b,'KCFJCXSYJLR')-1)*100:+7.1f}%")
