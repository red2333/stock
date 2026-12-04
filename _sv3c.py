# -*- coding: utf-8 -*-
import urllib.request, urllib.parse, json, time
H = {"User-Agent":"Mozilla/5.0","Referer":"https://data.eastmoney.com/"}
def get(params):
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=H)
    return json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8","ignore"))

for code in ("603268","301358","000737"):
    print("="*80, code)
    for rn, cols in [("RPT_F10_BASIC_ORGINFO","ALL")]:
        try:
            r = get({"reportName":rn,"columns":cols,"client":"PC","source":"SECURITIES","filter":f"(SECUCODE=\"{code}.SZ\")" if code.startswith("0") else f"(SECUCODE=\"{code}.SH\")","pageSize":"10"})
            data = (r.get("result") or {}).get("data") or []
            if data:
                d=data[0]
                for k in ("ORG_NAME","EM2016","INDUSTRYCSRC1","CHAIRMAN","PRESIDENT","EMP_NUM","REG_ADDRESS","ACCOUNTFIRM_NAME","FOUND_DATE","LISTING_DATE","MAIN_BUSINESS","BUSINESS_SCOPE"):
                    if d.get(k): print(f"  {k}: {str(d[k])[:200]}")
        except Exception as e: print("  ORGINFO ERR", repr(e)[:100])
    for rn in ("RPT_F10_FN_MAINOP",):
        try:
            r = get({"reportName":rn,"columns":"ALL","client":"PC","source":"SECURITIES","filter":f"(SECUCODE=\"{code}.SZ\")" if code.startswith("0") else f"(SECUCODE=\"{code}.SH\")","pageSize":"30","sortColumns":"REPORT_DATE","sortTypes":"-1"})
            data = (r.get("result") or {}).get("data") or []
            print(f"  MAINOP 返回 {len(data)} 条")
            for d in data[:8]:
                print("   ", {k:v for k,v in d.items() if k in ("REPORT_DATE","MAINOP_TYPE","ITEM_NAME","MAIN_BUSINESS_INCOME","MBI_RATIO","GROSS_RPOFIT_RATIO","MAIN_BUSINESS_COST")})
        except Exception as e: print("  MAINOP ERR", repr(e)[:100])
    time.sleep(0.3)

