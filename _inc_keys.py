# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana11.json", encoding="utf-8"))
s = D["000672"]
k = s["inc"].get("2026-09-30") or {}
print("000672 上峰材料 2026-09-30 利润表全部字段:")
for kk, v in k.items():
    if v not in (None, "", 0, 0.0):
        print(f"   {kk} = {v}")
