# -*- coding: utf-8 -*-
import urllib.request, urllib.parse, json, time
UA = {"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}
B1 = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

def get(url, retry=4):
    for i in range(retry):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45).read().decode("utf-8", "ignore"))
        except Exception:
            time.sleep(1.2)
    return {}

def dd(r):
    return ((r or {}).get("result") or {}).get("data") or []

for c, s, nm in (("600118", "600118.SH", "中国卫星"), ("000901", "000901.SZ", "航天科技")):
    print("=" * 100)
    print(f"### {c} {nm}")
    inc = dd(get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_F10_FINANCE_GINCOME", "columns": "ALL",
        "filter": f'(SECUCODE="{s}")', "pageNumber": "1", "pageSize": "10", "sortTypes": "-1",
        "sortColumns": "REPORT_DATE", "source": "HSF10", "client": "PC"})))
    bal = dd(get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_F10_FINANCE_GBALANCE", "columns": "ALL",
        "filter": f'(SECUCODE="{s}")', "pageNumber": "1", "pageSize": "8", "sortTypes": "-1",
        "sortColumns": "REPORT_DATE", "source": "HSF10", "client": "PC"})))
    cf = dd(get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_F10_FINANCE_GCASHFLOW", "columns": "ALL",
        "filter": f'(SECUCODE="{s}")', "pageNumber": "1", "pageSize": "8", "sortTypes": "-1",
        "sortColumns": "REPORT_DATE", "source": "HSF10", "client": "PC"})))
    op = dd(get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_F10_FN_MAINOP", "columns": "ALL",
        "filter": f'(SECUCODE="{s}")', "pageNumber": "1", "pageSize": "40", "sortTypes": "-1",
        "sortColumns": "REPORT_DATE", "source": "HSF10", "client": "PC"})))

    print("\n[利润表]")
    for r in inc:
        print(f"  {r['REPORT_DATE'][:10]} 营收{(r.get('TOTAL_OPERATE_INCOME') or 0)/1e8:8.2f} 成本{(r.get('OPERATE_COST') or 0)/1e8:8.2f} "
              f"毛利{(r.get('TOTAL_OPERATE_INCOME') or 0)/1e8-(r.get('OPERATE_COST') or 0)/1e8:6.2f} 营利润{(r.get('OPERATE_PROFIT') or 0)/1e8:7.2f} "
              f"归母{(r.get('PARENT_NETPROFIT') or 0)/1e8:6.2f} 研发{(r.get('RESEARCH_EXPENSE') or 0)/1e8:5.2f} "
              f"资产减值{(r.get('ASSET_IMPAIRMENT_INCOME') or 0)/1e8:6.2f} 信用减值{(r.get('CREDIT_IMPAIRMENT_INCOME') or 0)/1e8:6.2f}")

    print("\n[资产负债表]")
    for r in bal:
        print(f"  {r['REPORT_DATE'][:10]} 总资产{(r.get('TOTAL_ASSETS') or 0)/1e8:8.2f} 货币{(r.get('MONETARYFUNDS') or 0)/1e8:7.2f} "
              f"应收{(r.get('ACCOUNTS_RECE') or 0)/1e8:7.2f} 票据{(r.get('NOTE_RECE') or 0)/1e8:5.2f} 存货{(r.get('INVENTORY') or 0)/1e8:7.2f} "
              f"合同资产{(r.get('CONTRACT_ASSET') or 0)/1e8:6.2f} 固定{(r.get('FIXED_ASSET') or 0)/1e8:6.2f} "
              f"短借{(r.get('SHORT_LOAN') or 0)/1e8:5.2f} 长借{(r.get('LONG_LOAN') or 0)/1e8:5.2f} "
              f"负债{(r.get('TOTAL_LIABILITIES') or 0)/1e8:7.2f} 归母{(r.get('TOTAL_PARENT_EQUITY') or 0)/1e8:7.2f} "
              f"少数{(r.get('MINORITY_EQUITY') or 0)/1e8:5.2f}")

    print("\n[现金流]")
    for r in cf:
        print(f"  {r['REPORT_DATE'][:10]} 经营{(r.get('NETCASH_OPERATE') or 0)/1e8:8.2f} 投资{(r.get('NETCASH_INVEST') or 0)/1e8:7.2f} "
              f"筹资{(r.get('NETCASH_FINANCE') or 0)/1e8:6.2f} capex{(r.get('CONSTRUCT_LONG_ASSET') or 0)/1e8:5.2f} "
              f"销售收现{(r.get('SALES_SERVICES') or 0)/1e8:8.2f}")

    print("\n[主营构成 2026H1]")
    for r in op:
        if r.get("REPORT_DATE", "")[:10] == "2026-06-30":
            print(f"  [{r.get('MAINOP_TYPE')}] {r.get('ITEM_NAME')}: 收入{(r.get('MAIN_BUSINESS_INCOME') or 0)/1e8:7.2f}亿 "
                  f"占比{r.get('MBI_RATIO')} 毛利率{r.get('GROSS_RPOFIT_RATIO')}")
