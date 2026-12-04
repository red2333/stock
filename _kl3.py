# -*- coding: utf-8 -*-
import json
D=json.load(open("_ana3.json",encoding="utf-8"))
for c in ("601138","300308","605117"):
    s=D[c]; kl=s["klines"]; q=s["quote"]
    closes=[k["c"] for k in kl]; highs=[k["h"] for k in kl]; lows=[k["l"] for k in kl]
    dates=[k["d"] for k in kl]; n=len(closes); p=closes[-1]
    print("="*60); print(c,s["name"],"K线",n,dates[0],"→",dates[-1])
    w=min(250,n); hi=max(highs[-w:]); lo=min(lows[-w:])
    ma20=sum(closes[-20:])/20; ma60=sum(closes[-60:])/min(60,n)
    print("  现价 %.2f  250日高 %.2f  低 %.2f  距高 %+.1f%%  距低 %+.1f%%  MA20 %.2f MA60 %.2f"%(p,hi,lo,(p/hi-1)*100,(p/lo-1)*100,ma20,ma60))
    ys=[h for d,h in zip(dates,highs) if d>="2026-01-01"]; yl=[l for d,l in zip(dates,lows) if d>="2026-01-01"]
    print("  2026年内高 %.2f 低 %.2f"%(max(ys),min(yl)))
    print("  近6日:",[(d,round(cl,2),round(pc,2)) for d,cl,pc in zip(dates[-6:],closes[-6:],[k["pct"] for k in kl[-6:]])])
    print("  quote:",{k:q.get(k) for k in ("f2","f3","f5","f6","f8","f9","f10","f20","f23","f168","f169","f170")})
