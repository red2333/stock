import urllib.request, urllib.parse, json

def probe(day, nxt):
    base = "https://datacenter-web.eastmoney.com/api/data/v1/get"
    flt = f"(REPORTDATE='\''2026-09-30'\'')(NOTICE_DATE>='\''{day}'\'')(NOTICE_DATE<'\''{nxt}'\'')"
    q = {"reportName":"RPT_LICO_FN_CPD","columns":"ALL","pageSize":"500","pageNumber":"1",
         "source":"WEB","client":"WEB","filter":flt,"sortColumns":"PARENT_NETPROFIT",
         "sortTypes":"-1"}
    url = base + "?" + urllib.parse.urlencode(q)
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0","Referer":"https://data.eastmoney.com/"})
    r = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8","ignore"))
    res = r.get("result") or {}
    data = res.get("data") or []
    print(f"东财 2026-09-30 报告期, NOTICE_DATE={day}: 页记录 {len(data)} 条, 总 count={res.get('count')}")
    for d in data[:5]:
        print("   ", d.get("SECURITY_CODE"), d.get("SECURITY_NAME_ABBR"), d.get("NOTICE_DATE"), d.get("PARENT_NETPROFIT"))

for day, nxt in [("2026-11-02","2026-11-03"),("2026-11-01","2026-11-02"),("2026-10-31","2026-11-01"),("2026-10-30","2026-10-31")]:
    probe(day, nxt)
