# -*- coding: utf-8 -*-
"""11 家估值：DCF(三情景)+敏感性+PE表+PEG+PB公式+PS+EV+PR+PCF+反推"""
import json
D = json.load(open("_ana11.json", encoding="utf-8"))
YI = 1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
def row(t,d): return t.get(d) or {}
def vv(t,d,k): return n(row(t,d).get(k))/YI
def pc(t,d,k): return n(row(t,d).get(k))
def ttm(t,k): return vv(t,"2026-09-30",k)+vv(t,"2025-12-31",k)-vv(t,"2025-09-30",k)

CFG = {
 "688525": dict(np26=110, np27=60,  fcf={"悲观":([30,42,50,55,58],.020,.110),"中性":([42,55,62,66,68],.025,.100),"乐观":([55,70,80,86,90],.030,.095)}),
 "603726": dict(np26=None, np27=None,fcf={"悲观":([1.0,1.2,1.3,1.35,1.4],.020,.105),"中性":([1.3,1.55,1.7,1.8,1.85],.025,.095),"乐观":([1.6,1.9,2.1,2.2,2.3],.030,.090)}),
 "603268": dict(np26=100,np27=125, fcf={"悲观":([35,55,70,80,86],.025,.105),"中性":([45,72,95,110,120],.030,.095),"乐观":([60,95,125,145,155],.030,.090)}),
 "300765": dict(np26=12.5,np27=6, fcf={"悲观":([1.5,2.5,3.5,4.5,5.0],.020,.105),"中性":([2.5,4.0,6.0,7.5,9.0],.025,.095),"乐观":([3.5,6.0,9.0,12.0,14.0],.030,.090)}),
 "920186": dict(np26=None,np27=None,fcf={"悲观":([1.0,1.2,1.3,1.4,1.45],.020,.110),"中性":([1.25,1.5,1.7,1.85,1.95],.025,.100),"乐观":([1.6,2.0,2.3,2.5,2.6],.030,.095)}),
 "300394": dict(np26=30, np27=40,  fcf={"悲观":([10,14,17,19,21],.025,.110),"中性":([14,19,24,28,31],.030,.100),"乐观":([19,26,33,38,42],.035,.095)}),
 "000672": dict(np26=None,np27=None,fcf={"悲观":([2.2,2.3,2.4,2.4,2.5],.020,.110),"中性":([2.8,3.0,3.2,3.3,3.4],.025,.100),"乐观":([3.5,3.9,4.2,4.4,4.5],.030,.095)}),
 "601872": dict(np26=160,np27=165, fcf={"悲观":([45,52,56,58,59],.015,.100),"中性":([62,72,80,85,88],.020,.090),"乐观":([80,95,105,112,116],.025,.085)}),
 "688072": dict(np26=32, np27=45,  fcf={"悲观":([2,4,7,9,11],.025,.110),"中性":([4,9,14,19,23],.030,.100),"乐观":([7,15,24,31,37],.035,.095)}),
 "301358": dict(np26=57, np27=60,  fcf={"悲观":([6,12,17,21,24],.020,.105),"中性":([10,18,25,30,33],.025,.095),"乐观":([15,26,35,42,47],.030,.090)}),
 "000737": dict(np26=20, np27=21,  fcf={"悲观":([12,13,14,14,15],.015,.105),"中性":([16,17,18,19,19],.020,.095),"乐观":([21,22,23,24,24],.025,.090)}),
}

print("="*100)
for code, c in CFG.items():
    s = D[code]; M,BS,CF = s["main"], s["bs"], s["cf"]
    q = s["quote"]; price=float(q.get("f2") or 0); mcap=float(q.get("f20") or 0)/YI; sh=mcap/price
    rev=ttm(M,"TOTALOPERATEREVE"); npf=ttm(M,"PARENTNETPROFIT"); dnp=ttm(M,"KCFJCXSYJLR")
    ocf=ttm(CF,"NETCASH_OPERATE"); cap=ttm(CF,"CONSTRUCT_LONG_ASSET")
    eq=vv(BS,"2026-09-30","TOTAL_PARENT_EQUITY")
    cash=vv(BS,"2026-09-30","MONETARYFUNDS"); tfa=vv(BS,"2026-09-30","TRADE_FINASSET_NOTFVTPL")
    debt=sum(vv(BS,"2026-09-30",k) for k in ("SHORT_LOAN","LONG_LOAN","NONCURRENT_LIAB_1YEAR","BOND_PAYABLE","LEASE_LIAB"))
    nc=cash+tfa-debt; bps=eq/sh
    print(f"\n{'='*96}\n{code} {s['name']}  价 {price}  市值 {mcap:.2f}亿  股本 {sh:.4f}亿股  BPS {bps:.3f}")
    print(f"  TTM 营收 {rev:.2f} 归母 {npf:.2f} 扣非 {dnp:.2f} OCF {ocf:.2f} capex {cap:.2f} FCF {ocf-cap:.2f} | 净现金 {nc:.2f}")
    print(f"  PE {mcap/npf if npf else 0:.2f}x  扣非PE {mcap/dnp if dnp else 0:.2f}x  PB {price/bps if bps else 0:.2f}x  PS {mcap/rev if rev else 0:.2f}x")
    for lab,(path,gt,w) in c["fcf"].items():
        pv=sum(f/(1+w)**(i+1) for i,f in enumerate(path)); tv=path[-1]*(1+gt)/(w-gt)/(1+w)**5
        print(f"    DCF {lab}: 显性 {pv:.1f} 终值 {tv:.1f} 权益 {pv+tv+nc:.1f} → {(pv+tv+nc)/sh:.2f} 元 (g{gt:.1%} W{w:.0%})")
    path=c["fcf"]["中性"][0]; gt0=c["fcf"]["中性"][1]
    pv=sum(f/(1+.095)**(i+1) for i,f in enumerate(path)); tv=path[-1]*(1+gt0)/(.095-gt0)/(1+.095)**5
    tot_v=pv+tv+nc
    implied=(price*sh-nc)
    print(f"    反推: 现价隐含 EV {price*sh-nc:.1f} 亿，中性 DCF EV {pv+tv:.1f} 亿 → 溢价 {(price*sh-nc)/(pv+tv):.2f}x")
    if c["np26"]:
        eps26=c["np26"]/sh; eps27=c["np27"]/sh
        print(f"  预测 2026E {c['np26']} EPS {eps26:.3f} PE {mcap/c['np26']:.2f}x | 2027E {c['np27']} EPS {eps27:.3f} PE {mcap/c['np27']:.2f}x")
        print("    PE表: " + "  ".join(f"{pe}x→{eps26*pe:.2f}/{eps27*pe:.2f}" for pe in (8,10,12,15,20,25,30,40)))
    if dnp and npf and npf>0:
        pr_n = 0.5/0.35
        print(f"    PR(50%/35%假设) = {pr_n:.2f}×{(mcap/npf):.2f}/{(npf/eq*100):.2f} = {pr_n*(mcap/npf)/(npf/eq*100):.2f}")
    if ocf>0: print(f"    PCF 市值/OCF {mcap/ocf:.2f}x  PCF 市值/FCF {mcap/(ocf-cap):.2f}x" if ocf-cap>0 else f"    PCF 市值/OCF {mcap/ocf:.2f}x")
    usable=cash+tfa+vv(BS,"2026-09-30","ACCOUNTS_RECE")+vv(BS,"2026-09-30","INVENTORY")+vv(BS,"2026-09-30","FIXED_ASSET")+vv(BS,"2026-09-30","CIP")
    print(f"    营运资产价 = ({usable:.2f} - {vv(BS,'2026-09-30','TOTAL_LIABILITIES'):.2f}) / {sh:.2f} = {(usable-vv(BS,'2026-09-30','TOTAL_LIABILITIES'))/sh:.2f} 元")
