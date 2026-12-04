# -*- coding: utf-8 -*-
import json, sys, io, urllib.request
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0",
      "Referer": "https://emweb.securities.eastmoney.com/"}

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")

for tag, code in [("中科仪", "BJ920186"), ("拓荆", "SH688072"), ("天孚", "SZ300394")]:
    try:
        t = get(f"https://emweb.securities.eastmoney.com/PC_HSF10/CompanySurvey/PageAjax?code={code}")
        d = json.loads(t)
        jb = (d.get("jbzl") or [{}])[0]
        print("=" * 40, tag)
        for k, v in jb.items():
            if v not in (None, "", "-"):
                print(f"  {k}: {v}")
        fxxg = (d.get("fxxg") or [{}])[0]
        print("  [发行相关]")
        for k, v in fxxg.items():
            if v not in (None, "", "-"):
                print(f"    {k}: {v}")
    except Exception as e:
        print(tag, "ERR", e)
