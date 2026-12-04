# -*- coding: utf-8 -*-
import json
D=json.load(open("_ana3.json",encoding="utf-8"))
for c in ("601138","300308","605117"):
    s=D[c]
    print("="*70); print(c,s["name"]); print("SURVEY:",s["survey"])
    print("BIZ keys:",list(s["biz"].keys()) if isinstance(s["biz"],dict) else type(s["biz"]))
    bz=s["biz"]
    if isinstance(bz,dict):
        for k,v in bz.items():
            print(" [",k,"]")
            if isinstance(v,list):
                for it in v[:40]: print("   ",it)
            else: print("   ",v)
