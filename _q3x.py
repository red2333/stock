# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana11.json", encoding="utf-8"))
YI = 1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
def vv(t,d,k): return n((t.get(d) or {}).get(k))/YI
def pc(t,d,k): return n((t.get(d) or {}).get(k))

for code in ("000672","603726","601872"):
    s = D[code]; INC = s["inc"]; M = s["main"]; CF = s["cf"]
    print("="*100)
    print(code, s["name"])
    print("  期间      营收    营业利润  投资收益  公允价值  资产处置  其他收益  归母   扣非   所得税")
    for d in ("2025-09-30","2025-12-31","2026-03-31","2026-06-30","2026-09-30"):
        print(f"  {d}  {vv(M,d,'TOTALOPERATEREVE'):>7.2f} {vv(INC,d,'OPERATE_PROFIT'):>8.2f} {vv(INC,d,'INVEST_INCOME'):>8.2f} "
              f"{vv(INC,d,'FAIRVALUE_CHANGE_INCOME'):>8.2f} {vv(INC,d,'ASSET_DISPOSAL_INCOME'):>8.2f} {vv(INC,d,'OTHER_INCOME'):>7.2f} "
              f"{vv(M,d,'PARENTNETPROFIT'):>7.2f} {vv(M,d,'KCFJCXSYJLR'):>7.2f} {vv(INC,d,'INCOME_TAX'):>7.2f}")
    # 单季拆解
    print("  单季: 营收/营业利润/投资收益/公允价值/归母/扣非")
    def sg(d,k,tab):
        y, md = d[:4], d[5:]
        prev = {"03-31":None,"06-30":y+"-03-31","09-30":y+"-06-30","12-31":y+"-09-30"}[md]
        return vv(tab,d,k) - (vv(tab,prev,k) if prev else 0.0)
    for d in ("2025-06-30","2025-09-30","2025-12-31","2026-03-31","2026-06-30","2026-09-30"):
        print(f"    {d}  {sg(d,'TOTALOPERATEREVE',M):>7.2f} {sg(d,'OPERATE_PROFIT',INC):>7.2f} {sg(d,'INVEST_INCOME',INC):>7.2f} "
              f"{sg(d,'FAIRVALUE_CHANGE_INCOME',INC):>7.2f} {sg(d,'PARENT_NETPROFIT',INC):>7.2f} {sg(d,'DEDUCT_PARENT_NETPROFIT',INC):>6.2f}")
    print("  现金流累计: OCF / 投资 / 筹资 / capex")
    for d in ("2025-09-30","2025-12-31","2026-03-31","2026-06-30","2026-09-30"):
        print(f"    {d}  {vv(CF,d,'NETCASH_OPERATE'):>7.2f} {vv(CF,d,'NETCASH_INVEST'):>7.2f} {vv(CF,d,'NETCASH_FINANCE'):>7.2f} {vv(CF,d,'CONSTRUCT_LONG_ASSET'):>6.2f}")
