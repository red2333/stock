# -*- coding: utf-8 -*-
import json
import sys
import io
import urllib.request

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0"}

for c in ["SH688072", "SZ300394", "BJ920186"]:
    u = f"https://emweb.securities.eastmoney.com/PC_HSF10/CompanySurvey/PageAjax?code={c}"
    try:
        req = urllib.request.Request(u, headers=UA)
        with urllib.request.urlopen(req, timeout=25) as r:
            j = json.loads(r.read().decode("utf-8"))
        b = (j.get("jbzl") or [{}])[0]
        print(f"== {c} ==")
        print(f"  全称: {b.get('ORG_NAME')}")
        print(f"  行业: {b.get('EM2016') or b.get('INDUSTRY')} | 上市日: {str(b.get('LISTING_DATE'))[:10]}")
        mb = (b.get("MAIN_BUSINESS") or "").replace("\r", " ").replace("\n", " ")
        pt = (b.get("PRODUCT_TYPE") or "").replace("\r", " ").replace("\n", " ")
        print(f"  主营: {mb[:400]}")
        print(f"  产品: {pt[:300]}")
        print()
    except Exception as e:
        print(f"== {c} == 失败 {e}\n")
