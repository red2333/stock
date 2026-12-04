# -*- coding: utf-8 -*-
import urllib.request, urllib.parse, json, time

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
      "Referer": "https://data.eastmoney.com/"}
B1 = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

def get(url, retry=3):
    for i in range(retry):
        try:
            req = urllib.request.Request(url, headers=UA)
            return json.loads(urllib.request.urlopen(req, timeout=45).read().decode("utf-8", "ignore"))
        except Exception as e:
            if i == retry - 1:
                return {"err": str(e)}
            time.sleep(1)

def dd(r):
    return ((r or {}).get("result") or {}).get("data") or []

TARGETS = {"688636": "智明达", "002025": "航天电器", "001270": "铖昌科技",
           "688270": "臻镭科技", "300627": "华测导航"}

def sc(c):
    return c + (".SH" if c.startswith("6") else ".SZ")

out = {}
for c, nm in TARGETS.items():
    s = sc(c)
    bal = dd(get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_F10_FINANCE_GBALANCE",
        "columns": "ALL", "filter": f'(SECUCODE="{s}")', "pageNumber": "1", "pageSize": "8",
        "sortTypes": "-1", "sortColumns": "REPORT_DATE", "source": "HSF10", "client": "PC"})))
    inc = dd(get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_F10_FINANCE_GINCOME",
        "columns": "ALL", "filter": f'(SECUCODE="{s}")', "pageNumber": "1", "pageSize": "10",
        "sortTypes": "-1", "sortColumns": "REPORT_DATE", "source": "HSF10", "client": "PC"})))
    cf = dd(get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_F10_FINANCE_GCASHFLOW",
        "columns": "ALL", "filter": f'(SECUCODE="{s}")', "pageNumber": "1", "pageSize": "8",
        "sortTypes": "-1", "sortColumns": "REPORT_DATE", "source": "HSF10", "client": "PC"})))
    op = dd(get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_F10_FN_MAINOP",
        "columns": "ALL", "filter": f'(SECUCODE="{s}")', "pageNumber": "1", "pageSize": "30",
        "sortTypes": "-1", "sortColumns": "REPORT_DATE", "source": "HSF10", "client": "PC"})))
    out[c] = {"name": nm, "bal": bal, "inc": inc, "cf": cf, "op": op}
    print(c, nm, len(bal), len(inc), len(cf), len(op))

json.dump(out, open("_sat_deep.json", "w", encoding="utf-8"), ensure_ascii=False)
print("saved")
