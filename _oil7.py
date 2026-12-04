# -*- coding: utf-8 -*-
def dcf(f0,w,g1,n1,g2,n2,gt,sh,nd):
    pv=0;f=f0
    for t in range(1,n1+1):
        f*=1+g1;pv+=f/(1+w)**t
    for t in range(n1+1,n1+n2+1):
        f*=1+g2;pv+=f/(1+w)**t
    tv=f*(1+gt)/(w-gt);pv+=tv/(1+w)**(n1+n2)
    return (pv-nd)/sh,pv,tv/(1+w)**(n1+n2)
for name,f0,sh,nd in [("中国石化",700,1207.14,3070),("中国石油",1450,1830.21,982)]:
    print("==",name)
    print(" 基准:", [round(x,2) for x in dcf(f0,0.08,0.02,3,0.015,3,0.015,sh,nd)])
    print(" WACC\\g   1.0%   1.5%   2.0%")
    for w in (0.075,0.08,0.085):
        print(f"  {w*100:.1f}%  ", end="")
        for gt in (0.01,0.015,0.02):
            print(f"{dcf(f0,w,0.02,3,0.015,3,gt,sh,nd)[0]:6.2f}", end=" ")
        print()
# SOTP
print("\n== SOTP 中国石化")
seg=[("勘探及开发",531.8*2,2.2,3.0),("炼油",1544.8*2,1.8,2.2),("化工",81.0*2,1.0,1.5),("营销及分销",370.6*2,1.6,2.0)]
for lab,gp,lo,hi in seg:
    print(f" {lab:<8} GP{gp:7.0f} EV {gp*lo:7.0f}-{gp*hi:7.0f}")
el=sum(gp*lo for _,gp,lo,hi in seg); eh=sum(gp*hi for _,gp,lo,hi in seg)
print(f" EV {el:.0f}-{eh:.0f} 权益 {el-3070:.0f}-{eh-3070:.0f} 每股 {(el-3070)/1207.14:.2f}-{(eh-3070)/1207.14:.2f}")
print("\n== SOTP 中国石油")
seg=[("油气和新能源",1581.1*2,2.4,3.2),("炼油化工新材料",1378.8*2,1.7,2.1),("销售",349.6*2,1.8,2.4),("天然气销售",289.3*2,2.5,3.2)]
for lab,gp,lo,hi in seg:
    print(f" {lab:<12} GP{gp:7.0f} EV {gp*lo:7.0f}-{gp*hi:7.0f}")
el=sum(gp*lo for _,gp,lo,hi in seg); eh=sum(gp*hi for _,gp,lo,hi in seg)
el+=3158*0.6; eh+=3158*0.8
print(f" 加长投(60-80%): EV {el:.0f}-{eh:.0f} 权益 {el-982:.0f}-{eh-982:.0f} 每股 {(el-982)/1830.21:.2f}-{(eh-982)/1830.21:.2f}")
