# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana11.json", encoding="utf-8"))
YI = 1e8
def f(x):
    try: return (float(x) or 0.0)/YI
    except: return 0.0
def p(x):
    try: return float(x)
    except: return 0.0

print("2026 三季报非经常性损益拆解（单位：亿元）")
print("="*118)
for code, s in D.items():
    r = (s["inc"].get("2026-09-30") or {})
    if not r:
        print(f"{code} {s['name']}: 无 2026-09-30 利润表数据"); continue
    rev=f(r.get("OPERATE_INCOME")); np_=f(r.get("PARENT_NETPROFIT")); dnp=f(r.get("DEDUCT_PARENT_NETPROFIT"))
    op=f(r.get("OPERATE_PROFIT")); iv=f(r.get("INVEST_INCOME")); fv=f(r.get("FAIRVALUE_CHANGE_INCOME"))
    ad=f(r.get("ASSET_DISPOSAL_INCOME")); oi=f(r.get("OTHER_INCOME"))
    nb=f(r.get("NONBUSINESS_INCOME"))-f(r.get("NONBUSINESS_EXPENSE"))
    core = op-iv-fv-ad
    print(f"\n{code} {s['name']}")
    print(f"   营收 {rev:>9.2f}({p(r.get('OPERATE_INCOME_YOY')):+.2f}%)  归母 {np_:>8.2f}({p(r.get('PARENT_NETPROFIT_YOY')):+.2f}%)  "
          f"扣非 {dnp:>8.2f}({p(r.get('DEDUCT_PARENT_NETPROFIT_YOY')):+.2f}%)")
    print(f"   营业利润 {op:>8.2f}({p(r.get('OPERATE_PROFIT_YOY')):+.1f}%)  投资收益 {iv:>8.2f}({p(r.get('INVEST_INCOME_YOY')):+.0f}%)  "
          f"公允价值 {fv:>7.2f}  资产处置 {ad:>6.2f}  其他收益 {oi:>5.2f}  营业外净额 {nb:>5.2f}")
    print(f"   → 剥离投资收益/公允价值/处置后的【主业营业利润】 {core:>8.2f}  (占报表营业利润 {core/op*100 if op else 0:>5.1f}%)")
