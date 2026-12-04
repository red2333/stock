# -*- coding: utf-8 -*-
import json
D=json.load(open("_ana3.json",encoding="utf-8"))
YI=1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
for c in ("300308","601138","605117"):
    s=D[c]; cf=s["cf"]; cur=s["cfseq"][0]
    print("="*70); print(c,s["name"],cur)
    for k,v in sorted(cf[cur].items()):
        if k.endswith("_YOY") or k in ("REPORT_DATE","REPORT_TYPE","ORG_CODE","SECUCODE","SECURITY_CODE","SECURITY_NAME_ABBR","SECURITY_TYPE_CODE","NOTICE_DATE","UPDATE_DATE","REPORT_DATE_NAME","CURRENCY","OPINION_TYPE","OSOPINION_TYPE","LISTING_STATE"):
            continue
        if abs(n(v))<1e7: continue
        print("  %-32s %12.2f"%(k,n(v)/YI))
