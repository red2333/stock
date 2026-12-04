# -*- coding: utf-8 -*-
import json, urllib.request, urllib.parse, time
UA = {"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}
B1 = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

def get(url, retry=4):
    for i in range(retry):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45).read().decode("utf-8", "ignore"))
        except Exception:
            time.sleep(1.5)
    return {}

def dd(r):
    return ((r or {}).get("result") or {}).get("data") or []

d = json.load(open("_sat_deep.json", encoding="utf-8"))

for code in ("001270", "688636"):
    v = d[code]
    print(f"=== {code} {v['name']} 利润表全序列 ===")
    for r in v["inc"]:
        print(f"  {r['REPORT_DATE'][:10]} 营收{(r.get('TOTAL_OPERATE_INCOME') or 0)/1e8:7.2f} 成本{(r.get('OPERATE_COST') or 0)/1e8:7.2f} "
              f"营利润{(r.get('OPERATE_PROFIT') or 0)/1e8:6.2f} 归母{(r.get('PARENT_NETPROFIT') or 0)/1e8:6.2f} "
              f"研发{(r.get('RESEARCH_EXPENSE') or 0)/1e8:5.2f} 其他收益{(r.get('OTHER_INCOME') or 0)/1e8:5.2f} "
              f"信用减值{(r.get('CREDIT_IMPAIRMENT_INCOME') or 0)/1e8:5.2f} 资产减值{(r.get('ASSET_IMPAIRMENT_INCOME') or 0)/1e8:5.2f}")
    print()

print("=== 铖昌分红 ===")
div = dd(get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_SHAREBONUS_DET", "columns": "ALL",
      "filter": '(SECURITY_CODE="001270")', "pageNumber": "1", "pageSize": "12",
      "sortTypes": "-1", "sortColumns": "REPORT_DATE", "source": "WEB", "client": "WEB"})))
for x in div:
    print(f"  {x.get('REPORT_DATE','')[:10]} 税前每10股 {x.get('PRETAX_BONUS_RMB')} 方案 {x.get('IMPL_PLAN_PROFILE')}")

print("\n=== 铖昌概况 ===")
org = dd(get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_F10_ORG_BASICINFO", "columns": "ALL",
      "filter": '(SECUCODE="001270.SZ")', "pageNumber": "1", "pageSize": "2", "source": "HSF10", "client": "PC"})))
for x in org:
    for k in ("ORG_NAME", "REG_CAPITAL", "ORG_FORM", "REAL_CONTROLER", "MAIN_BUSINESS", "LISTING_DATE", "PROVINCE"):
        print(f"  {k}: {str(x.get(k))[:400]}")

print("\n=== 同行估值(逐个) ===")
peers = {"002025": "航天电器", "002179": "中航光电", "688629": "华丰科技", "300679": "电连技术",
         "001270": "铖昌科技", "688375": "国博电子", "600118": "中国卫星", "601698": "中国卫通",
         "002465": "海格通信", "300627": "华测导航"}
for c, nm in peers.items():
    secid = ("1." if c.startswith("6") else "0.") + c
    q = get(f"https://push2.eastmoney.com/api/qt/stock/get?fltt=2&invt=2&secid={secid}&fields=f43,f58,f116,f164,f167")
    qd = q.get("data") or {}
    print(f"  {c} {nm:<8} {str(qd.get('f58')):<10} 价{str(qd.get('f43')):>8} 市值{(qd.get('f116') or 0)/1e8:>8.0f}亿 "
          f"PE_TTM {str(qd.get('f164')):>8} PB {str(qd.get('f167')):>6}")
    time.sleep(0.6)
