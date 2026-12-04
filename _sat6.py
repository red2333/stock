# -*- coding: utf-8 -*-
import json, urllib.request, time
UA = {"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}
d = json.load(open("_sat_data.json", encoding="utf-8"))
print(f"{'代码':<8}{'本地名':<10}{'接口名':<12}{'价':>8}{'PE_TTM':>9}{'PB':>7}")
for c, v in d.items():
    q = v["quote"]
    print(f"{c:<8}{v['name']:<10}{str(q.get('f58')):<12}{str(q.get('f43')):>8}{str(q.get('f164')):>9}{str(q.get('f167')):>7}")
