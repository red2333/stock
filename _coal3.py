import urllib.request, urllib.parse, json

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
      "Referer": "https://data.eastmoney.com/"}

def q(base, params):
    url = base + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=UA)
    try:
        r = json.loads(urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "ignore"))
        return r
    except Exception as e:
        return {"err": str(e)}

base1 = "https://datacenter.eastmoney.com/securities/api/data/v1/get"
base2 = "https://datacenter-web.eastmoney.com/api/data/v1/get"

tests = [
    ("MAINFINADATA", base1, {"reportName": "RPT_F10_FINANCE_MAINFINADATA", "columns": "ALL",
      "filter": '(SECUCODE="601088.SH")', "pageNumber": "1", "pageSize": "6",
      "sortTypes": "-1", "sortColumns": "REPORT_DATE", "source": "HSF10", "client": "PC"}),
    ("GBALANCE", base1, {"reportName": "RPT_F10_FINANCE_GBALANCE", "columns": "ALL",
      "filter": '(SECUCODE="601088.SH")', "pageNumber": "1", "pageSize": "3",
      "sortTypes": "-1", "sortColumns": "REPORT_DATE", "source": "HSF10", "client": "PC"}),
    ("ORGINFO", base1, {"reportName": "RPT_F10_ORG_BASICINFO", "columns": "ALL",
      "filter": '(SECUCODE="601088.SH")', "pageNumber": "1", "pageSize": "2",
      "source": "HSF10", "client": "PC"}),
    ("SHAREBONUS", base2, {"reportName": "RPT_SHAREBONUS_DET", "columns": "ALL",
      "filter": '(SECURITY_CODE="601088")', "pageNumber": "1", "pageSize": "10",
      "sortTypes": "-1", "sortColumns": "REPORT_DATE", "source": "WEB", "client": "WEB"}),
]

for name, base, p in tests:
    r = q(base, p)
    if "err" in r:
        print(name, "ERR", r["err"][:120]); continue
    res = r.get("result")
    if not res:
        print(name, "no result", str(r)[:200]); continue
    d = res["data"][0] if res.get("data") else {}
    print("\n==", name, "count", res.get("count"), "keys", len(d))
    for k, v in list(d.items()):
        if v not in (None, "", 0):
            print("  ", k, "=", str(v)[:120])
