# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana11.json", encoding="utf-8"))
YI = 1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
def row(t,d): return t.get(d) or {}
def vv(t,d,k): return n(row(t,d).get(k))/YI
def ttm(t,k): return vv(t,"2026-09-30",k)+vv(t,"2025-12-31",k)-vv(t,"2025-09-30",k)

CFG = {
 "603268": dict(name="松发股份", sh=10.1872, nd=127.48, path=[45,72,95,110,120], g=.030, w=.095,
                d0=None, eps26=9.816, payout_pot=.40),
 "301358": dict(name="湖南裕能", sh=8.4773, nd=73.24, path=[10,18,25,30,33], g=.025, w=.095,
                d0=0.356, eps26=6.724, payout_pot=.50),
 "000737": dict(name="北方铜业", sh=19.0472, nd=81.08, path=[16,17,18,19,19], g=.020, w=.095,
                d0=0.140, eps26=1.050, payout_pot=.50),
}
WS = [.085,.090,.095,.100,.105]; GS=[.015,.020,.025,.030,.035]
for code,c in CFG.items():
    print("="*100); print(code, c["name"])
    print("  DCF 敏感性（W行 g列）")
    print("        " + "".join(f"{g:>10.1%}" for g in GS))
    for w in WS:
        cells=""
        for g in GS:
            pv=sum(f/(1+w)**(i+1) for i,f in enumerate(c["path"]))
            tv=c["path"][-1]*(1+g)/(w-g)/(1+w)**5
            cells+=f"{(pv+tv-c['nd'])/c['sh']:>10.2f}"
        print(f"  W{w:>5.1%}" + cells)
    # DDM
    if c["d0"]:
        for r,gS,gL,H,lab in [(.095,.08,.025,5,"实际分红口径"),(.09,.10,.03,5,"支付率提升口径")]:
            d0 = c["d0"] if lab=="实际分红口径" else c["eps26"]*c["payout_pot"]
            hv = d0*(1+gL)/(r-gL) + d0*H*(gS-gL)/(r-gL)
            print(f"  DDM {lab}: D0={d0:.3f} gS={gS:.0%} gL={gL:.1%} r={r:.1%} → {hv:.2f} 元")
    else:
        print("  DDM 不适用：2019 年后无分红")
    # EBITDA 近似
    op = ttm(D[code]["inc"],"OPERATE_PROFIT"); ie = ttm(D[code]["inc"],"FE_INTEREST_EXPENSE")
    BS = D[code]["bs"]
    fa = vv(BS,"2026-09-30","FIXED_ASSET"); ia = vv(BS,"2026-09-30","INTANGIBLE_ASSET"); lua=vv(BS,"2026-09-30","USERIGHT_ASSET")
    da = fa/15 + ia/10 + lua/5
    ebitda = op + ie + da
    mcap = float(D[code]["quote"]["f20"])/YI
    ev = mcap + c["nd"]
    print(f"  TTM 营业利润 {op:.2f} 利息费用 {ie:.2f} 折旧摊销估算 {da:.2f} → EBITDA≈{ebitda:.2f}  EV {ev:.2f} → EV/EBITDA {ev/ebitda:.2f}x")
    print(f"  TTM 营业利润/营收 = {op/ttm(D[code]['main'],'TOTALOPERATEREVE')*100:.2f}%  净债务/EBITDA {c['nd']/ebitda:.2f}x")
