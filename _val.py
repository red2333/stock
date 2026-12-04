# -*- coding: utf-8 -*-
import json

Y = 1e8
TARGET = {
 "600019": {"name":"宝钢股份","mcap":1340.0,"price":6.15,"shares":217.89,"netdebt":-11.5,
             "fcf0":90.0,"g1":[0.02,0.02,0.02],"g2":[0.02,0.02],"gt":0.02,"wacc":0.09,
             "dps0":0.30,"r":0.09,"gd":0.02,"roe":4.3,"pe":14.68,"pb":0.65,"rev":3307.2,"np":91.25,"eps26":0.404,"bps":9.43,"rps":15.18},
 "600111": {"name":"北方稀土","mcap":1318.0,"price":36.45,"shares":36.16,"netdebt":1.7,
             "fcf0":35.0,"g1":[0.08,0.08,0.08],"g2":[0.05,0.05],"gt":0.025,"wacc":0.10,
             "dps0":0.13,"r":0.10,"gd":0.025,"roe":18.5,"pe":30.25,"pb":4.74,"rev":536.0,"np":43.56,"eps26":1.383,"bps":7.69,"rps":14.82},
 "688190": {"name":"云路股份","mcap":82.0,"price":67.93,"shares":1.207,"netdebt":-1.2,
             "fcf0":1.5,"g1":[0.12,0.12,0.12,0.12,0.12],"g2":[],"gt":0.025,"wacc":0.10,
             "dps0":1.40,"r":0.10,"gd":0.025,"roe":9.5,"pe":34.48,"pb":2.97,"rev":19.3,"np":2.36,"eps26":2.121,"bps":22.77,"rps":15.99},
}

def dcf(x, wacc=None, gt=None, fcf0=None):
    w = wacc or x["wacc"]; g = gt if gt is not None else x["gt"]; f = fcf0 or x["fcf0"]
    pv = 0; t = 0; c = f
    for gs in x["g1"]:
        t += 1; c = c*(1+gs); pv += c/(1+w)**t
    for gs in x["g2"]:
        t += 1; c = c*(1+gs); pv += c/(1+w)**t
    tv = c*(1+g)/(w-g); pvt = tv/(1+w)**t
    ev = pv+pvt; eq = ev - x["netdebt"]
    return ev, eq, eq/x["shares"]

def ddm_two(x):
    d = x["dps0"]; pv = 0; t = 0
    for gs in x["g1"]:
        t += 1; d = d*(1+gs); pv += d/(1+x["r"])**t
    tv = d*(1+x["gt"])/((x["r"]-x["gt"])*(1+x["r"])**t)
    return pv+tv

def hmodel(x, gs, gl, n=5):
    H = n/2
    return x["dps0"]*(1+gl)/(x["r"]-gl) + x["dps0"]*H*(gs-gl)/(x["r"]-gl)

def ev_ebitda(x, ebitda, mults):
    ev = x["mcap"] + x["netdebt"]; eq_mult = [m*ebitda - x["netdebt"] for m in mults]
    return ev/ebitda, [v/x["shares"] for v in eq_mult]

# EBITDA TTM
def ebitda_ttm(c):
    d = json.load(open(f"_deep_{c}.json", encoding="utf-8"))
    def f(lst, dt):
        for r in lst:
            if r["REPORT_DATE"][:10] == dt: return r
        return {}
    i26,i25,i25q3 = f(d["inc"],"2026-09-30"), f(d["inc"],"2025-12-31"), f(d["inc"],"2025-09-30")
    c26,c25,c25q3 = f(d["cf"],"2026-09-30"), f(d["cf"],"2025-12-31"), f(d["cf"],"2025-09-30")
    def tt(k): return (i26.get(k) or 0)+(i25.get(k) or 0)-(i25q3.get(k) or 0)
    def ttcf(k): return (c26.get(k) or 0)+(c25.get(k) or 0)-(c25q3.get(k) or 0)
    dep = sum(ttcf(k) for k in ["FA_IR_DEPR","IA_AMORTIZE","LPE_AMORTIZE","USERIGHT_ASSET_AMORTIZE"])
    eb = tt("TOTAL_PROFIT") + tt("FE_INTEREST_EXPENSE") + dep
    return eb/Y, dep/Y, tt("PARENT_NETPROFIT")/Y

for c, x in TARGET.items():
    ev, eq, ps = dcf(x)
    lo = dcf(x, wacc=x["wacc"]+0.01, gt=max(x["gt"]-0.005,0))[2]
    hi = dcf(x, wacc=x["wacc"]-0.01, gt=x["gt"]+0.005)[2]
    print("\n" + "="*70)
    print(c, x["name"], "DCF:", round(ev,1), "EV", round(eq,1), "equity", round(ps,2), "元/股; 敏感性", round(lo,2), "-", round(hi,2))
    if c != "600111":
        print("  DDM:", round(ddm_two(x),2), "元")
    else:
        print("  DDM: 不适用（支付率仅20.9%，不稳定）")
    if c == "688190":
        print("  H模型DDM(gs=8%,gl=2.5%):", round(hmodel(x,0.08,0.025),2), "元")
    pe_lo, pe_hi = x["eps26"]*({"600019":(12,15),"600111":(25,30),"688190":(28,32)}[c])[0], x["eps26"]*({"600019":(12,15),"600111":(25,30),"688190":(28,32)}[c])[1]
    pb_lo, pb_hi = x["bps"]*({"600019":(0.65,0.8),"600111":(3.5,4.5),"688190":(2.5,3.0)}[c])[0], x["bps"]*({"600019":(0.65,0.8),"600111":(3.5,4.5),"688190":(2.5,3.0)}[c])[1]
    ps_lo, ps_hi = x["rps"]*({"600019":(0.35,0.45),"600111":(2.2,2.6),"688190":(3.5,4.2)}[c])[0], x["rps"]*({"600019":(0.35,0.45),"600111":(2.2,2.6),"688190":(3.5,4.2)}[c])[1]
    print("  PE区间:", round(pe_lo,2), "-", round(pe_hi,2), "| PB:", round(pb_lo,2), "-", round(pb_hi,2), "| PS:", round(ps_lo,2), "-", round(ps_hi,2))
    eb, dep, np_ = ebitda_ttm(c)
    mult = {"600019":(5,6),"600111":(15,20),"688190":(20,25)}[c]
    cur, vals = ev_ebitda(x, eb, mult)
    print(f"  EBITDA_TTM {eb:.1f} (折旧摊销 {dep:.1f}) | 当前EV/EBITDA {cur:.1f}x | 倍数{mult}对应 {vals[0]:.2f}-{vals[1]:.2f}元")
    n = 50/({"600019":62.5,"600111":20.9,"688190":57.1}[c])
    pr = n*x["pe"]/x["roe"]
    pcf_ocf = {"600019":235.8,"600111":28.4,"688190":0.9}[c]
    pcf_fcf = {"600019":51.2,"600111":16.5,"688190":0.7}[c]
    print(f"  PR: N={n:.2f}, PE={x['pe']}, ROE={x['roe']}% -> {pr:.2f} | PCF(OCF) {x['mcap']/pcf_ocf:.1f}x | PCF(FCF) {x['mcap']/pcf_fcf:.1f}x")
    avail = {"600019":(186.76+153.29+422.17+1519.41+86.59+113.12), "600111":(63.19+49.56+168.74+88.66+11.43+11.10), "688190":(2.00+7.71+2.50+5.55+0.67+0.71)}[c]
    tl = {"600019":1404.47,"600111":170.35,"688190":8.77}[c]
    print(f"  营运资产价: ({avail:.1f}-{tl:.1f})/{x['shares']:.2f} = {(avail-tl)/x['shares']:.2f}元")
