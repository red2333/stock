# -*- coding: utf-8 -*-
import json
D=json.load(open("_ana11.json",encoding="utf-8")); YI=1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
def row(t,d): return t.get(d) or {}
def vv(t,d,k): return n(row(t,d).get(k))/YI
def pc(t,d,k): return n(row(t,d).get(k))
def ttm(t,k): return vv(t,"2026-09-30",k)+vv(t,"2025-12-31",k)-vv(t,"2025-09-30",k)
def single(t,d,k):
    y,md=d[:4],d[5:]
    prev={"03-31":None,"06-30":y+"-03-31","09-30":y+"-06-30","12-31":y+"-09-30"}[md]
    return vv(t,d,k)-(vv(t,prev,k) if prev else 0.0)
for code in ("688525","300765","920186","300394","688072"):
    s=D[code]; M,BS,CF,INC=s["main"],s["bs"],s["cf"],s["inc"]; q=s["quote"]; ks=s["klines"]
    price=n(q.get("f2")); mcap=n(q.get("f20"))/YI; sh=mcap/price if price else 0
    print("="*100); print(f"{code} {s['name']} 价{price} 市值{mcap:.2f} 股本{sh:.4f} 流通{n(q.get('f21'))/YI:.2f} 换手{q.get('f8')}")
    rev=ttm(M,"TOTALOPERATEREVE"); npf=ttm(M,"PARENTNETPROFIT"); dnp=ttm(M,"KCFJCXSYJLR")
    ocf=ttm(CF,"NETCASH_OPERATE"); cap=ttm(CF,"CONSTRUCT_LONG_ASSET")
    print(f"  TTM 营收{rev:.2f} 归母{npf:.2f} 扣非{dnp:.2f} OCF{ocf:.2f} capex{cap:.2f} FCF{ocf-cap:.2f}")
    print(f"  PE{mcap/npf if npf else 0:.2f} 扣非PE{mcap/dnp if dnp else 0:.2f} PS{mcap/rev:.2f} PCF{mcap/ocf if ocf else 0:.2f} OCF/归母{(ocf/npf*100) if npf else 0:.1f}%")
    print("  年度:")
    for y in ("2021-12-31","2022-12-31","2023-12-31","2024-12-31","2025-12-31"):
        if y in M: print(f"    {y[:4]} 营收{vv(M,y,'TOTALOPERATEREVE'):.2f} 归母{vv(M,y,'PARENTNETPROFIT'):.2f} 扣非{vv(M,y,'KCFJCXSYJLR'):.2f} 毛利{pc(M,y,'XSMLL'):.2f}% ROE{pc(M,y,'ROEJQ'):.2f}% OCF{vv(CF,y,'NETCASH_OPERATE'):.2f}")
    print(f"  9M 营收{vv(M,'2026-09-30','TOTALOPERATEREVE'):.2f} 归母{vv(M,'2026-09-30','PARENTNETPROFIT'):.2f} 扣非{vv(M,'2026-09-30','KCFJCXSYJLR'):.2f} 毛利{pc(M,'2026-09-30','XSMLL'):.2f}% 净利率{pc(M,'2026-09-30','XSJLL'):.2f}% ROE{pc(M,'2026-09-30','ROEJQ'):.2f}% EPS{n(row(M,'2026-09-30').get('EPSJB')):.4f} BPS{n(row(M,'2026-09-30').get('BPS')):.3f}")
    print("  单季:")
    for d in ("2025-06-30","2025-09-30","2025-12-31","2026-03-31","2026-06-30","2026-09-30"):
        if d in M:
            sr=single(M,d,"TOTALOPERATEREVE"); sc=single(M,d,"OPERATE_COST")
            gm=(sr-sc)/sr*100 if sr else 0
            print(f"    {d} 营收{sr:.2f} 归母{single(M,d,'PARENTNETPROFIT'):.2f} 扣非{single(M,d,'KCFJCXSYJLR'):.2f} 单季毛利{gm:.2f}%")
    for d in ("2025-12-31","2026-09-30"):
        ta=vv(BS,d,"TOTAL_ASSETS"); tl=vv(BS,d,"TOTAL_LIABILITIES"); eq=vv(BS,d,"TOTAL_PARENT_EQUITY")
        debt=sum(vv(BS,d,k) for k in ("SHORT_LOAN","LONG_LOAN","NONCURRENT_LIAB_1YEAR","BOND_PAYABLE","LEASE_LIAB"))
        cash=vv(BS,d,"MONETARYFUNDS"); tfa=vv(BS,d,"TRADE_FINASSET_NOTFVTPL")
        ca=vv(BS,d,"TOTAL_CURRENT_ASSETS"); cl=vv(BS,d,"TOTAL_CURRENT_LIAB")
        print(f"  BS[{d}] 总{ta:.2f} 负债{tl:.2f}({tl/ta*100:.2f}%) 归母{eq:.2f} 货币{cash:.2f} 交易性{tfa:.2f} 有息{debt:.2f} 净现金{cash+tfa-debt:.2f} 流动比{ca/cl if cl else 0:.2f} 存货{vv(BS,d,'INVENTORY'):.2f} 应收{vv(BS,d,'ACCOUNTS_RECE'):.2f} 应付{vv(BS,d,'NOTE_ACCOUNTS_PAYABLE'):.2f} 固定{vv(BS,d,'FIXED_ASSET'):.2f} 在建{vv(BS,d,'CIP'):.2f} 其他非流金融{vv(BS,d,'OTHER_NONCURRENT_FINASSET'):.2f} 长投{vv(BS,d,'LONG_EQUITY_INVEST'):.2f} 合同负债{vv(BS,d,'CONTRACT_LIAB'):.2f}")
    i=row(INC,"2026-09-30")
    op9=vv(INC,"2026-09-30","OPERATE_PROFIT"); iv=vv(INC,"2026-09-30","INVEST_INCOME")
    fv=vv(INC,"2026-09-30","FAIRVALUE_CHANGE_INCOME"); ad=vv(INC,"2026-09-30","ASSET_DISPOSAL_INCOME")
    print(f"  9M 营业利润{op9:.2f} 投资收益{iv:.2f} 公允{fv:.2f} 处置{ad:.2f} 主业{op9-iv-fv-ad:.2f}({(op9-iv-fv-ad)/op9*100 if op9 else 0:.1f}%) 其他收益{vv(INC,'2026-09-30','OTHER_INCOME'):.2f} 研发{vv(INC,'2026-09-30','RESEARCH_EXPENSE'):.2f}")
    if ks:
        hs=[k.get("h") for k in ks if k.get("h")]; ls=[k.get("l") for k in ks if k.get("l")]
        print(f"  K线{len(ks)}根 高{max(hs):.2f} 低{min(ls):.2f} 距高{(price/max(hs)-1)*100:+.1f}% 距低{(price/min(ls)-1)*100:+.1f}%")
