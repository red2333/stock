import urllib.request, urllib.parse, json, datetime
print("本机时间:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S %A"))
base = "https://datacenter-web.eastmoney.com/api/data/v1/get"
def q(day, nxt):
    flt = f"(REPORTDATE='\''2026-09-30'\'')(NOTICE_DATE>='\''{day}'\'')(NOTICE_DATE<'\''{nxt}'\'')"
    p = {"reportName":"RPT_LICO_FN_CPD","columns":"SECURITY_CODE,SECURITY_NAME_ABBR,NOTICE_DATE,TOTAL_OPERATE_INCOME,PARENT_NETPROFIT,BOARD_NAME,YSTZ,SJLTZ,WEIGHTAVG_ROE,XSMLL,BPS",
         "pageSize":"500","pageNumber":"1","source":"WEB","client":"WEB","filter":flt}
    url = base + "?" + urllib.parse.urlencode(p)
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0","Referer":"https://data.eastmoney.com/"})
    r = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8","ignore"))
    res = r.get("result") or {}
    print(f"\n--- REPORTDATE=2026-09-30 NOTICE_DATE {day} : count={res.get('count')} ---")
    for d in (res.get("data") or [])[:20]:
        rev = d.get("TOTAL_OPERATE_INCOME") or 0
        np_ = d.get("PARENT_NETPROFIT") or 0
        print(f"   {d.get('SECURITY_CODE')} {d.get('SECURITY_NAME_ABBR'):<8} {str(d.get('BOARD_NAME')):<20} 营收{rev/1e8:>8.2f}亿 归母{np_/1e8:>8.2f}亿 营收同比{d.get('YSTZ')} 净利同比{d.get('SJLTZ')} ROE{d.get('WEIGHTAVG_ROE')} 毛利{d.get('XSMLL')}")
for day, nxt in [("2026-11-03","2026-11-04"),("2026-11-04","2026-11-05"),("2026-11-02","2026-11-03")]:
    q(day, nxt)
