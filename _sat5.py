# -*- coding: utf-8 -*-
import json, urllib.request, urllib.parse, time
UA = {"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}
B1 = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

def get(url, retry=3):
    for i in range(retry):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45).read().decode("utf-8", "ignore"))
        except Exception as e:
            if i == retry - 1:
                return {"err": str(e)}
            time.sleep(1)

def dd(r):
    return ((r or {}).get("result") or {}).get("data") or []

d = json.load(open("_sat_deep.json", encoding="utf-8"))
v = d["688270"]

print("=== 臻镭 历年利润(单季推导) ===")
for r in v["inc"]:
    rd = r["REPORT_DATE"][:10]
    rev = (r.get("TOTAL_OPERATE_INCOME") or 0)/1e8
    np_ = (r.get("PARENT_NETPROFIT") or 0)/1e8
    op = (r.get("OPERATE_PROFIT") or 0)/1e8
    print(f"  {rd} 营收{rev:7.2f} 营业利润{op:7.2f} 归母{np_:7.2f}")

print("\n=== 臻镭 历年中报/年报 ===")
for r in v["bal"]:
    rd = r["REPORT_DATE"][:10]
    print(f"  {rd} 总资产{(r.get('TOTAL_ASSETS') or 0)/1e8:7.2f} 货币{(r.get('MONETARYFUNDS') or 0)/1e8:7.2f} "
          f"交易金融{(r.get('TRADE_FINASSET_NOTFVTPL') or 0)/1e8:6.2f} 应收{(r.get('ACCOUNTS_RECE') or 0)/1e8:6.2f} "
          f"存货{(r.get('INVENTORY') or 0)/1e8:5.2f} 归母权益{(r.get('TOTAL_PARENT_EQUITY') or 0)/1e8:7.2f}")

print("\n=== 臻镭 现金流 ===")
for r in v["cf"]:
    rd = r["REPORT_DATE"][:10]
    print(f"  {rd} 经营{(r.get('NETCASH_OPERATE') or 0)/1e8:7.2f} 投资{(r.get('NETCASH_INVEST') or 0)/1e8:7.2f} "
          f"筹资{(r.get('NETCASH_FINANCE') or 0)/1e8:7.2f} 资本开支{(r.get('CONSTRUCT_LONG_ASSET') or 0)/1e8:6.2f} "
          f"销售收现{(r.get('SALES_SERVICES') or 0)/1e8:7.2f}")

print("\n=== 臻镭 分红 ===")
div = dd(get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_SHAREBONUS_DET", "columns": "ALL",
      "filter": '(SECURITY_CODE="688270")', "pageNumber": "1", "pageSize": "20",
      "sortTypes": "-1", "sortColumns": "REPORT_DATE", "source": "WEB", "client": "WEB"})))
for x in div:
    print(f"  {x.get('REPORT_DATE','')[:10]} 每股(税前) {x.get('PRETAX_BONUS_RMB')} 每10股? 方案 {x.get('IMPL_PLAN_PROFILE')}")

print("\n=== 臻镭 概况 ===")
org = dd(get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_F10_ORG_BASICINFO", "columns": "ALL",
      "filter": '(SECUCODE="688270.SH")', "pageNumber": "1", "pageSize": "2", "source": "HSF10", "client": "PC"})))
for x in org:
    for k in ("ORG_NAME", "ORG_EN_ABBR", "REG_CAPITAL", "EMP_NUM", "ORG_FORM", "REAL_CONTROLER",
              "MAIN_BUSINESS", "BUSINESS_SCOPE", "LISTING_DATE", "PROVINCE", "ORG_WEB"):
        print(f"  {k}: {str(x.get(k))[:300]}")

print("\n=== 臻镭 行情 ===")
q = get("https://push2.eastmoney.com/api/qt/stock/get?fltt=2&invt=2&secid=1.688270&fields=f43,f57,f58,f60,f116,f164,f167,f168,f169,f170,f171")
print(q.get("data"))
