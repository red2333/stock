import urllib.request, urllib.parse, json, os

base = "https://datacenter-web.eastmoney.com/api/data/v1/get"
flt = "(REPORTDATE='\''2026-09-30'\'')(NOTICE_DATE>='\''2026-11-02'\'')(NOTICE_DATE<'\''2026-11-03'\'')"
q = {"reportName":"RPT_LICO_FN_CPD","columns":"ALL","pageSize":"500","pageNumber":"1",
     "source":"WEB","client":"WEB","filter":flt,"sortColumns":"PARENT_NETPROFIT","sortTypes":"-1"}
url = base + "?" + urllib.parse.urlencode(q)
req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0","Referer":"https://data.eastmoney.com/"})
r = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8","ignore"))
data = (r.get("result") or {}).get("data") or []

def yi(v):
    try: return f"{float(v)/1e8:,.2f}"
    except: return "—"
def pct(v):
    try: return f"{float(v):+.2f}%"
    except: return "—"
def num(v, d=2):
    try: return f"{float(v):.{d}f}"
    except: return "—"

print(f"共 {len(data)} 家\n")
print("代码    简称        行业                      营收(亿) 营收同比  归母(亿) 净利同比  扣非EPS 基本EPS  加权ROE  毛利率  每股OCF  BPS")
for d in data:
    print(f"{d.get('SECURITY_CODE'):<8}{str(d.get('SECURITY_NAME_ABBR')):<10}{str(d.get('BOARD_NAME')):<26}"
          f"{yi(d.get('TOTAL_OPERATE_INCOME')):>9}{pct(d.get('YSTZ')):>10}{yi(d.get('PARENT_NETPROFIT')):>10}"
          f"{pct(d.get('SJLTZ')):>10}{num(d.get('DEDUCT_BASIC_EPS'),3):>9}{num(d.get('BASIC_EPS'),3):>9}"
          f"{pct(d.get('WEIGHTAVG_ROE')):>9}{pct(d.get('XSMLL')):>9}{num(d.get('MGJYXJJE'),3):>8}{num(d.get('BPS'),2):>8}")

print("\n--- 原始主要字段 ---")
for d in data:
    print(d.get("SECURITY_CODE"), d.get("SECURITY_NAME_ABBR"))
    for k in ["REPORTDATE","NOTICE_DATE","TOTAL_OPERATE_INCOME","YSTZ","PARENT_NETPROFIT","SJLTZ",
              "BASIC_EPS","DEDUCT_BASIC_EPS","WEIGHTAVG_ROE","XSMLL","MGJYXJJE","BPS","BOARD_NAME",
              "TRADE_MARKET","PUBLISHNAME","DATATYPE","DATAYEAR"]:
        if k in d: print("   ", k, "=", d[k])
