# -*- coding: utf-8 -*-
"""中科仪 8年 归母/扣非/营收 校验"""
import json, sys, io, urllib.request, urllib.parse
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0"}
API = "https://datacenter.eastmoney.com/securities/api/data/v1/get"
q = urllib.parse.urlencode({"reportName": "RPT_F10_FINANCE_MAINFINADATA", "columns": "ALL",
                            "pageSize": 40, "pageNumber": 1, "filter": '(SECUCODE="920186.BJ")',
                            "sortColumns": "REPORT_DATE", "sortTypes": 1, "source": "HSF10", "client": "PC"})
req = urllib.request.Request(f"{API}?{q}", headers=UA)
with urllib.request.urlopen(req, timeout=30) as r:
    rows = (json.loads(r.read().decode("utf-8")).get("result") or {}).get("data") or []
print("年报口径历史（营收/归母/扣非/毛利率/ROE/公允价值变动）")
for m in rows:
    if "12-31" in m.get("REPORT_DATE", ""):
        print("  %s  营收 %6.2f亿 归母 %6.2f亿 扣非 %6.2f亿 毛利 %5.2f%% ROE %6.2f 每股净资产 %s" % (
            m["REPORT_DATE"][:4],
            (m.get("TOTALOPERATEREVE") or 0) / 1e8, (m.get("PARENTNETPROFIT") or 0) / 1e8,
            (m.get("KCFJCXSYJLR") or 0) / 1e8, m.get("XSMLL") or 0, m.get("ROEJQ") or 0, m.get("BPS")))

