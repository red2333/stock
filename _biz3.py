# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana11.json", encoding="utf-8"))
for code in ("000672","601872","603726"):
    s = D[code]
    print("="*88)
    print(code, s["name"])
    sv = s.get("survey") or {}
    for k in ("ORG_NAME","EM2016","INDUSTRYCSRC1","CHAIRMAN","PRESIDENT","EMP_NUM","REG_ADDRESS","ACCOUNTFIRM_NAME","SECURITY_TYPE","REG_CAPITAL","FOUND_DATE","LISTING_DATE"):
        if sv.get(k): print(f"   {k}: {sv[k]}")
    print("   -- 主营构成 --")
    biz = s.get("biz") or []
    for b in biz[:24]:
        print("   ", b)
    print("   -- 分红 --")
    for x in (s.get("div") or [])[-8:]:
        print("   ", x)
