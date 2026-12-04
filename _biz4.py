# -*- coding: utf-8 -*-
import sys, json, urllib.request, urllib.parse
sys.path.insert(0, r".trae/skills/a-stock-move-diagnosis/scripts")
import fetch_move_context as fm

def pull_org(code):
    url = ("https://datacenter.eastmoney.com/securities/api/data/v1/get?reportName=RPT_F10_BASIC_ORGINFO"
           "&columns=ALL&quoteColumns=&filter=" + urllib.parse.quote(f'(SECUCODE="{code}.SZ")(SECUCODE="{code}.SH")(SECUCODE="{code}.BJ")')
           + "&pageNumber=1&pageSize=200&sortTypes=&sortColumns=&source=HSF10&client=PC")
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0","Referer":"https://emweb.securities.eastmoney.com/"})
    j = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
    return (j.get("result") or {}).get("data") or []

def pull_biz(code, mkt):
    q = urllib.parse.quote(f'(SECUCODE="{code}.{mkt}")')
    url = ("https://datacenter.eastmoney.com/securities/api/data/v1/get?reportName=RPT_F10_FN_MAINOP"
           "&columns=SECUCODE,REPORT_DATE,MAINOP_TYPE,ITEM_NAME,MAIN_BUSINESS_INCOME,MBI_RATIO,GROSS_RPOFIT_RATIO"
           "&filter=" + q + "&pageNumber=1&pageSize=200&sortTypes=1&sortColumns=REPORT_DATE,MAINOP_TYPE&source=HSF10&client=PC")
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0","Referer":"https://emweb.securities.eastmoney.com/"})
    j = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
    return (j.get("result") or {}).get("data") or []

for code, mkt in (("000672","SZ"),("601872","SH"),("603726","SH")):
    print("="*90); print(code)
    o = pull_org(code)
    if o:
        r = o[0]
        for k in ("ORG_NAME","EM2016","CHAIRMAN","PRESIDENT","SECRETARY","EMP_NUM","REG_CAPITAL","FOUND_DATE","LISTING_DATE","ORG_PROFILE","MAIN_BUSINESS","BUSINESS_SCOPE"):
            v = r.get(k)
            if k in ("ORG_PROFILE","BUSINESS_SCOPE") and v: v = str(v)[:220]
            print(f"  {k}: {v}")
    b = pull_biz(code, mkt)
    print("  主营构成:")
    for x in b:
        if str(x.get("REPORT_DATE"))[:10] in ("2026-06-30","2025-06-30","2025-12-31"):
            print(f"    {str(x['REPORT_DATE'])[:10]} type{x['MAINOP_TYPE']} {x['ITEM_NAME']} 收入{float(x['MAIN_BUSINESS_INCOME'] or 0)/1e8:>8.2f}亿 占比{float(x['MBI_RATIO'] or 0):>5.2f}% 毛利{float(x['GROSS_RPOFIT_RATIO'] or 0):>6.2f}%")
