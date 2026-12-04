# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana11.json", encoding="utf-8"))
YI=1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
def vv(t,d,k): return n((t.get(d) or {}).get(k))/YI

CFG = {
 "000672": dict(name="上峰材料", path=[2.8,3.0,3.2,3.3,3.4], g=.025, w=.10, d0s=[0.155,0.48]),
 "601872": dict(name="招商轮船", path=[62,72,80,85,88], g=.020, w=.09, d0s=[0.32,0.85]),
 "603726": dict(name="朗迪集团", path=[1.3,1.55,1.7,1.8,1.85], g=.025, w=.095, d0s=[0.55,0.68]),
}
for code,c in CFG.items():
    s=D[code]; BS=s["bs"]; q=s["quote"]
    price=n(q.get("f2")); mcap=n(q.get("f20"))/YI; sh=mcap/price
    cash=vv(BS,"2026-09-30","MONETARYFUNDS"); tfa=vv(BS,"2026-09-30","TRADE_FINASSET_NOTFVTPL")
    debt=sum(vv(BS,"2026-09-30",k) for k in ("SHORT_LOAN","LONG_LOAN","NONCURRENT_LIAB_1YEAR","BOND_PAYABLE","LEASE_LIAB"))
    nc=cash+tfa-debt
    print("="*90); print(code,c["name"],"价",price,"股本",round(sh,4),"净现金",round(nc,2))
    path=c["path"]
    print("  敏感性(每股元) 行WACC 列g:")
    gts=[.015,.020,.025,.030,.035]
    print("        "+"".join(f"{g:>9.1%}" for g in gts))
    for w in (.085,.095,.100,.105,.115):
        o=[]
        for gt in gts:
            pv=sum(f/(1+w)**(i+1) for i,f in enumerate(path)); tv=path[-1]*(1+gt)/(w-gt)/(1+w)**5
            o.append((pv+tv+nc)/sh)
        print(f"      {w:.1%}"+"".join(f"{x:>9.2f}" for x in o))
    for d0 in c["d0s"]:
        for gs,gl,H,r in ((.05,.025,5,.095),(.08,.030,7,.10)):
            hv=d0*(1+gl)/(r-gl)+d0*H*(gs-gl)/(r-gl)
            print(f"  DDM H模型 D0={d0:.3f} gS={gs:.0%} gL={gl:.1%} H={H} r={r:.0%} → {hv:.2f} 元")
    print(f"  反推: 现价隐含净经营资产 {price*sh-nc:.1f} 亿; 中性DCF净经营价值 {sum(f/(1+c['w'])**(i+1) for i,f in enumerate(path))+path[-1]*(1+c['g'])/(c['w']-c['g'])/(1+c['w'])**5:.1f} 亿")
