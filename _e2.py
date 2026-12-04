import urllib.request, urllib.parse, json
base = "https://datacenter-web.eastmoney.com/api/data/v1/get"
codes = ["688825","600345","688192","601869","688498","002384","603629"]
for c in codes:
    flt = f"(REPORTDATE='\''2026-09-30'\'')(SECURITY_CODE=\"{c}\")"
    q = {"reportName":"RPT_LICO_FN_CPD","columns":"ALL","pageSize":"50","pageNumber":"1","source":"WEB","client":"WEB","filter":flt}
    url = base + "?" + urllib.parse.urlencode(q)
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0","Referer":"https://data.eastmoney.com/"})
    r = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8","ignore"))
    data = (r.get("result") or {}).get("data") or []
    if not data:
        print(c, "无数据"); continue
    d = data[0]
    def yi(v):
        try: return round(float(v)/1e8,2)
        except: return None
    print(f"{c} {d.get('SECURITY_NAME_ABBR')} | 行业={d.get('BOARD_NAME')} | 市场={d.get('TRADE_MARKET')}")
    print(f"    营收={yi(d.get('TOTAL_OPERATE_INCOME'))}亿 同比={d.get('YSTZ')}% | 归母={yi(d.get('PARENT_NETPROFIT'))}亿 同比={d.get('SJLTZ')}%")
    print(f"    EPS={d.get('BASIC_EPS')} 扣非EPS={d.get('DEDUCT_BASIC_EPS')} | ROE={d.get('WEIGHTAVG_ROE')}% 毛利率={d.get('XSMLL')}%")
    print(f"    BPS={d.get('BPS')} 每股OCF={d.get('MGJYXJJE')}")
