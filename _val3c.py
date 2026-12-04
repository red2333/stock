# -*- coding: utf-8 -*-
"""补充测算：精修DDM、反推DCF、周转天数、SOTP、目标价"""
def ddm(D1,D2,D3,r,g):
    pv=D1/(1+r)+D2/(1+r)**2+D3/(1+r)**3
    tv=D3*(1+g)/(r-g)/(1+r)**3
    return pv+tv

cfg={
 "601138":dict(name="工业富联",price=45.0,sh=198.4409,eps=[2.998,4.031,4.813],po=0.55,r=.095,g=.025,
   fcf=[330,400,470,530,580],wacc=.10,gt=.025,netdebt=302.46),
 "300308":dict(name="中际旭创",price=553.0,sh=11.7791,eps=[26.657,42.448,54.30],po=0.20,r=.095,g=.030,
   fcf=[240,320,390,440,480],wacc=.10,gt=.030,netdebt=-539.56),
 "605117":dict(name="德业股份",price=67.59,sh=12.7328,eps=[4.477,5.812,7.23],po=0.75,r=.095,g=.025,
   fcf=[38,50,60,68,74],wacc=.10,gt=.025,netdebt=-96.39),
}
print("== 精修 DDM（按 2026-2028E EPS × 支付率）")
for c,v in cfg.items():
    D=[round(e*v["po"],2) for e in v["eps"]]
    val=ddm(D[0],D[1],D[2],v["r"],v["g"])
    print(f"  {c} {v['name']}: D {D}  r {v['r']:.1%} g {v['g']:.1%} → {val:.2f} 元 (现价 {v['price']})  空间 {val/v['price']-1:+.1%}")

print("\n== 反推 DCF：现价隐含的 2027 起 FCF 水平（中性 WACC 10%, g 2.5%, 5 年显性+终值）")
def implied_fcf(price,sh,netdebt,wacc=.10,gt=.025,mul=None):
    tgt=price*sh+netdebt
    # 中性路径乘数
    m=mul
    pv=sum(x/(1+wacc)**(i+1) for i,x in enumerate(m))
    tv=m[-1]*(1+gt)/(wacc-gt)/(1+wacc)**len(m)
    return tgt/(pv+tv)
paths={"601138":[330,400,470,530,580],"300308":[240,320,390,440,480],"605117":[38,50,60,68,74]}
for c,v in cfg.items():
    f0=implied_fcf(v["price"],v["sh"],v["netdebt"],mul=paths[c])
    print(f"  {c} {v['name']}: 现价隐含 FCF 起点 {f0:.1f} 亿（中性路径所需起点 {paths[c][0]} 亿）")
