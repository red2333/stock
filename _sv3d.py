# -*- coding: utf-8 -*-
import urllib.request, urllib.parse, json, time
H = {"User-Agent":"Mozilla/5.0","Referer":"https://data.eastmoney.com/"}
def get(params):
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=H)
    return json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8","ignore"))

for code, mkt in (("603268","SH"),("301358","SZ"),("000737","SZ")):
    print("="*80, code)
    for rn in ("RPT_F10_BASIC_ORGINFO","RPT_F10_FN_MAINOP"):
        try:
            r = get({"reportName":rn,"columns":"ALL","client":"PC","source":"SECURITIES","filter":f'(SECUCODE="{code}.{mkt}")',"pageSize":"50","sortColumns":"REPORT_DATE","sortTypes":"-1"})
            data = (r.get("result") or {}).get("data") or []
            if rn.endswith("ORGINFO"):
                if data:
                    d=data[0]
                    for k in ("ORG_NAME","EM2016","INDUSTRYCSRC1","CHAIRMAN","PRESIDENT","EMP_NUM","REG_ADDRESS","ACCOUNTFIRM_NAME","FOUND_DATE","LISTING_DATE","MAIN_BUSINESS"):
                        if d.get(k): print(f"  {k}: {str(d[k])[:180]}")
            else:
                print(f"  MAINOP 返回 {len(data)} 条")
                for d in data:
                    rd=str(d.get('REPORT_DATE'))[:10]
                    if rd in ("2026-06-30","2025-06-30","2025-12-31"):
                        print(f"    {rd} t{d['MAINOP_TYPE']} {d['ITEM_NAME']} 收入{float(d['MAIN_BUSINESS_INCOME'] or 0)/1e8:>8.2f}亿 占比{float(d['MBI_RATIO'] or 0)*100:>5.2f}% 毛利{float(d['GROSS_RPOFIT_RATIO'] or 0)*100:>6.2f}%")
        except Exception as e: print("  ERR", rn, repr(e)[:90])
    time.sleep(0.3)
