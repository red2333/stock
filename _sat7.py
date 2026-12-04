# -*- coding: utf-8 -*-
import json, urllib.request, urllib.parse, time
UA = {"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}
B1 = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

def get(url, retry=3):
    for i in range(retry):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45).read().decode("utf-8", "ignore"))
        except Exception:
            if i == retry - 1:
                return {"err": "fail"}
            time.sleep(1)

def dd(r):
    return ((r or {}).get("result") or {}).get("data") or []

d = json.load(open("_sat_deep.json", encoding="utf-8"))
v = d["002025"]

print("=== 航天电器 利润表全序列 ===")
for r in v["inc"]:
    print(f"  {r['REPORT_DATE'][:10]} 营收{(r.get('TOTAL_OPERATE_INCOME') or 0)/1e8:7.2f} 成本{(r.get('OPERATE_COST') or 0)/1e8:7.2f} "
          f"营利润{(r.get('OPERATE_PROFIT') or 0)/1e8:6.2f} 归母{(r.get('PARENT_NETPROFIT') or 0)/1e8:6.2f} "
          f"研发{(r.get('RESEARCH_EXPENSE') or 0)/1e8:5.2f} 管理{(r.get('MANAGE_EXPENSE') or 0)/1e8:5.2f} "
          f"投资收益{(r.get('INVEST_INCOME') or 0)/1e8:5.2f} 减值{(r.get('ASSET_IMPAIRMENT_INCOME') or 0)/1e8:5.2f}")

print("\n=== 航天电器 资产负债表全序列 ===")
for r in v["bal"]:
    print(f"  {r['REPORT_DATE'][:10]} 总资产{(r.get('TOTAL_ASSETS') or 0)/1e8:7.2f} 货币{(r.get('MONETARYFUNDS') or 0)/1e8:6.2f} "
          f"应收{(r.get('ACCOUNTS_RECE') or 0)/1e8:6.2f} 票据{(r.get('NOTE_RECE') or 0)/1e8:5.2f} 存货{(r.get('INVENTORY') or 0)/1e8:6.2f} "
          f"合同资产{(r.get('CONTRACT_ASSET') or 0)/1e8:5.2f} 固定{(r.get('FIXED_ASSET') or 0)/1e8:5.2f} 在建{(r.get('CIP') or 0)/1e8:4.2f} "
          f"负债{(r.get('TOTAL_LIABILITIES') or 0)/1e8:6.2f} 应付{(r.get('ACCOUNTS_PAYABLE') or 0)/1e8:6.2f} "
          f"归母{(r.get('TOTAL_PARENT_EQUITY') or 0)/1e8:6.2f}")

print("\n=== 航天电器 现金流全序列 ===")
for r in v["cf"]:
    print(f"  {r['REPORT_DATE'][:10]} 经营{(r.get('NETCASH_OPERATE') or 0)/1e8:7.2f} 投资{(r.get('NETCASH_INVEST') or 0)/1e8:7.2f} "
          f"筹资{(r.get('NETCASH_FINANCE') or 0)/1e8:6.2f} capex{(r.get('CONSTRUCT_LONG_ASSET') or 0)/1e8:5.2f} "
          f"销售收现{(r.get('SALES_SERVICES') or 0)/1e8:7.2f} 税费返还{(r.get('RECEIVE_TAX_REFUND') or 0)/1e8:4.2f}")

print("\n=== 航天电器 分红 ===")
div = dd(get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_SHAREBONUS_DET", "columns": "ALL",
      "filter": '(SECURITY_CODE="002025")', "pageNumber": "1", "pageSize": "20",
      "sortTypes": "-1", "sortColumns": "REPORT_DATE", "source": "WEB", "client": "WEB"})))
for x in div:
    print(f"  {x.get('REPORT_DATE','')[:10]} 税前每10股 {x.get('PRETAX_BONUS_RMB')} 方案 {x.get('IMPL_PLAN_PROFILE')}")

print("\n=== 同行估值对比 ===")
peers = {"002025": "航天电器", "002179": "中航光电", "688629": "华丰科技", "300679": "电连技术",
         "001270": "铖昌科技", "688375": "国博电子", "600118": "中国卫星", "601698": "中国卫通"}
for c, nm in peers.items():
    secid = ("1." if c.startswith("6") else "0.") + c
    q = get(f"https://push2.eastmoney.com/api/qt/stock/get?fltt=2&invt=2&secid={secid}&fields=f43,f58,f116,f164,f167")
    qd = q.get("data") or {}
    print(f"  {c} {nm:<8} {str(qd.get('f58')):<10} 价{str(qd.get('f43')):>8} 市值{(qd.get('f116') or 0)/1e8:>8.0f}亿 "
          f"PE_TTM {str(qd.get('f164')):>8} PB {str(qd.get('f167')):>6}")

print("\n=== 航天电器 公司概况 ===")
org = dd(get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_F10_ORG_BASICINFO", "columns": "ALL",
      "filter": '(SECUCODE="002025.SZ")', "pageNumber": "1", "pageSize": "2", "source": "HSF10", "client": "PC"})))
for x in org:
    for k in ("ORG_NAME", "REG_CAPITAL", "ORG_FORM", "REAL_CONTROLER", "MAIN_BUSINESS", "LISTING_DATE", "PROVINCE"):
        print(f"  {k}: {str(x.get(k))[:400]}")
