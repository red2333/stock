# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana11.json", encoding="utf-8"))
YI = 1e8
def n(x):
    if x in (None, "", "-", "--", "—"): return 0.0
    try: return float(x)
    except: return 0.0
def row(t, d): return t.get(d) or {}
def vv(t, d, k): return n(row(t, d).get(k)) / YI
def pc(t, d, k): return n(row(t, d).get(k))
def ttm(t, k): return vv(t, "2026-09-30", k) + vv(t, "2025-12-31", k) - vv(t, "2025-09-30", k)
def single(t, d, k):
    y, md = d[:4], d[5:]
    prev = {"03-31": None, "06-30": y+"-03-31", "09-30": y+"-06-30", "12-31": y+"-09-30"}[md]
    return vv(t, d, k) - (vv(t, prev, k) if prev else 0.0)

for code, s in D.items():
    M, BS, CF, INC = s["main"], s["bs"], s["cf"], s["inc"]
    q = s["quote"]; ks = s["klines"]
    price = float(q.get("f2") or 0); mcap = float(q.get("f20") or 0)/YI
    sh = mcap/price if price else 0
    print("="*84)
    print(f"{code} {s['name']}  价 {price}  市值 {mcap:.2f}亿  股本 {sh:.4f}亿股  换手 {q.get('f8')}%  动态PE {q.get('f9')}  PB {q.get('f23')}")
    miss = [d for d in ("2026-09-30","2025-12-31","2025-09-30") if d not in M]
    if miss: print("  [!] main 缺期间:", miss, "| 可用:", s["mseq"][:3], "...")
    rev = ttm(M, "TOTALOPERATEREVE"); npf = ttm(M, "PARENTNETPROFIT")
    dnp = ttm(M, "KCFJCXSYJLR"); ocf = ttm(CF, "NETCASH_OPERATE"); cap = ttm(CF, "CONSTRUCT_LONG_ASSET")
    op = ttm(INC, "OPERATE_PROFIT")
    print(f"  TTM: 营收 {rev:.2f} 归母 {npf:.2f} 扣非 {dnp:.2f} OCF {ocf:.2f} capex {cap:.2f} FCF {ocf-cap:.2f}")
    if npf: print(f"  PE {mcap/npf:.2f}x 扣非PE {mcap/dnp if dnp else 0:.2f}x PS {mcap/rev if rev else 0:.2f}x "
                  f"OCF/归母 {ocf/npf*100:.1f}% 扣非/归母 {dnp/npf*100:.1f}%")
    print("  9M2026: 营收 %.2f 归母 %.2f 扣非 %.2f 毛利 %.2f%% 净利率 %.2f%% ROE %.2f%% EPS %.3f BPS %.3f" % (
        vv(M,"2026-09-30","TOTALOPERATEREVE"), vv(M,"2026-09-30","PARENTNETPROFIT"),
        vv(M,"2026-09-30","KCFJCXSYJLR"), pc(M,"2026-09-30","XSMLL"), pc(M,"2026-09-30","XSJLL"),
        pc(M,"2026-09-30","ROEJQ"), n(row(M,"2026-09-30").get("EPSJB")),
        n(row(M,"2026-09-30").get("BPS"))))
    yoy = row(M,"2026-09-30")
    print(f"  9M同比: 营收 {n(yoy.get('TOTALOPERATEREVE_YOY')) if 'TOTALOPERATEREVE_YOY' in yoy else '-'} / 归母 {n(yoy.get('PARENTNETPROFIT_YOY')) if 'PARENTNETPROFIT_YOY' in yoy else '-'}")
    print("  年度: ", end="")
    out=[]
    for y in ("2021-12-31","2022-12-31","2023-12-31","2024-12-31","2025-12-31"):
        if y in M: out.append(f"{y[:4]}:{vv(M,y,'TOTALOPERATEREVE'):.1f}/{vv(M,y,'PARENTNETPROFIT'):.2f}")
    print(" | ".join(out))
    print("  单季: ", end="")
    out=[]
    for d in ("2025-03-31","2025-06-30","2025-09-30","2025-12-31","2026-03-31","2026-06-30","2026-09-30"):
        if d in M: out.append(f"{d[2:7]}:{single(M,d,'TOTALOPERATEREVE'):.1f}/{single(M,d,'PARENTNETPROFIT'):.2f}")
    print(" | ".join(out))
    bs = "2026-09-30"
    ta = vv(BS,bs,"TOTAL_ASSETS"); tl = vv(BS,bs,"TOTAL_LIABILITIES")
    eq = vv(BS,bs,"TOTAL_PARENT_EQUITY"); mi = vv(BS,bs,"MINORITY_EQUITY")
    cash = vv(BS,bs,"MONETARYFUNDS"); tfa = vv(BS,bs,"TRADE_FINASSET_NOTFVTPL")
    debt = sum(vv(BS,bs,k) for k in ("SHORT_LOAN","LONG_LOAN","NONCURRENT_LIAB_1YEAR","BOND_PAYABLE","LEASE_LIAB"))
    fixed = vv(BS,bs,"FIXED_ASSET"); cip = vv(BS,bs,"CIP")
    ar = vv(BS,bs,"ACCOUNTS_RECE"); inv = vv(BS,bs,"INVENTORY"); ap = vv(BS,bs,"NOTE_ACCOUNTS_PAYABLE")
    ca = vv(BS,bs,"TOTAL_CURRENT_ASSETS"); cl = vv(BS,bs,"TOTAL_CURRENT_LIAB")
    print(f"  资产: 总 {ta:.2f} 负债 {tl:.2f}({tl/ta*100 if ta else 0:.2f}%) 归母 {eq:.2f} 少数 {mi:.2f} | 货币 {cash:.2f} 交易性 {tfa:.2f} 有息 {debt:.2f} 净现金 {cash+tfa-debt:.2f}")
    print(f"  经营: 固定 {fixed:.2f}({fixed/eq*100 if eq else 0:.1f}%净资产) 在建 {cip:.2f} 应收 {ar:.2f} 存货 {inv:.2f} 应付 {ap:.2f} 流动比 {ca/cl if cl else 0:.2f}")
    da = fixed/(8 if fixed else 1); ebitda = op+da; ev = mcap+debt-cash-tfa
    print(f"  D&A估 {da:.2f} 营业利润TTM {op:.2f} EBITDA {ebitda:.2f} EV {ev:.2f} EV/EBITDA {ev/ebitda if ebitda else 0:.2f}x")
    bps = eq/sh if sh else 0
    print(f"  BPS {bps:.3f} PB {price/bps if bps else 0:.2f}x ROE(TTM) {npf/eq*100 if eq else 0:.2f}%")
    div = s.get("div") or []; byy={}
    for x in div: byy[str(x.get("date"))[:4]] = byy.get(str(x.get("date"))[:4],0)+n(x.get("bonus"))/10
    print("  分红元/股: " + " | ".join(f"{y}:{v:.3f}" for y,v in sorted(byy.items())))
    if ks:
        hs=[k.get("h") for k in ks if k.get("h")]; ls=[k.get("l") for k in ks if k.get("l")]
        h=max(hs); l=min(ls)
        print(f"  K线 {len(ks)}根 {ks[0]['d']}→{ks[-1]['d']} | 高 {h:.2f} 低 {l:.2f} 距高 {(price/h-1)*100:+.1f}% 距低 {(price/l-1)*100:+.1f}%")
    inc_ = row(INC,"2026-09-30")
    print(f"  费用: 销售 {vv(INC,'2026-09-30','SALE_EXPENSE'):.2f} 管理 {vv(INC,'2026-09-30','MANAGE_EXPENSE'):.2f} "
          f"研发 {vv(INC,'2026-09-30','RESEARCH_EXPENSE'):.2f} 财务 {vv(INC,'2026-09-30','FINANCE_EXPENSE'):.2f} "
          f"| 营业利润 {vv(INC,'2026-09-30','OPERATE_PROFIT'):.2f} 资产减值 {vv(INC,'2026-09-30','ASSET_IMPAIRMENT_LOSS'):.2f}")
