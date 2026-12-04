# -*- coding: utf-8 -*-
def ddm(D1,D2,D3,r,g):
    return D1/(1+r)+D2/(1+r)**2+D3/(1+r)**3+D3*(1+g)/(r-g)/(1+r)**3
cfg={
 "601138":dict(name="工业富联",price=45.0,sh=198.4409,eps=[2.998,4.031,4.813],po=0.55,path=[330,400,470,530,580],netdebt=302.46,gt=.025),
 "300308":dict(name="中际旭创",price=553.0,sh=11.7791,eps=[26.657,42.448,54.30],po=0.20,path=[240,320,390,440,480],netdebt=-539.56,gt=.030),
 "605117":dict(name="德业股份",price=67.59,sh=12.7328,eps=[4.477,5.812,7.23],po=0.75,path=[38,50,60,68,74],netdebt=-96.39,gt=.025),
}
print("== DDM 敏感性（行 r，列 g）")
for c,v in cfg.items():
    D=[round(e*v["po"],2) for e in v["eps"]]
    print(f"  {c} {v['name']}  D={D}")
    for r in (0.085,0.095,0.105):
        row=[ddm(D[0],D[1],D[2],r,g) for g in (0.015,0.025,0.035)]
        print("    r %.1f%% "%(r*100)+"  ".join("%8.2f"%x for x in row))
print("\n== 反推：现价隐含的 FCF 起点（中性路径缩放）")
for c,v in cfg.items():
    w=.10; m=v["path"]; gt=v["gt"]
    pv=sum(x/(1+w)**(i+1) for i,x in enumerate(m))+m[-1]*(1+gt)/(w-gt)/(1+w)**5
    tgt=v["price"]*v["sh"]+v["netdebt"]
    print(f"  {c} {v['name']}: 中性EV {pv:.0f}亿  现价隐含EV {tgt:.0f}亿  隐含FCF起点 {m[0]*tgt/pv:.1f}亿（中性 {m[0]}亿）  隐含/中性 {tgt/pv:.2f}x")
