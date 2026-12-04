# -*- coding: utf-8 -*-
import json
d = json.load(open("_sat_deep.json", encoding="utf-8"))

def f(r, k):
    v = r.get(k)
    return v if isinstance(v, (int, float)) else 0.0

def Y(v):
    return v / 1e8

for c, v in d.items():
    print("=" * 110)
    print(f"### {c} {v['name']}")
    print("\n[主营构成]")
    seen = set()
    for r in v["op"]:
        rd = r.get("REPORT_DATE", "")[:10]
        item = f"{r.get('MAINOP_TYPE')}-{r.get('ITEM_NAME')}"
        key = (rd, item)
        if key in seen:
            continue
        seen.add(key)
        if rd in ("2026-06-30", "2025-12-31", "2025-06-30"):
            print(f"  {rd} [{r.get('MAINOP_TYPE')}] {r.get('ITEM_NAME')}: 收入 {Y(f(r,'MAIN_BUSINESS_INCOME')):.2f}亿 "
                  f"占比 {r.get('MBI_RATIO')} 毛利率 {r.get('GROSS_RPOFIT_RATIO')}")

    print("\n[资产负债表]")
    for r in v["bal"][:5]:
        rd = r.get("REPORT_DATE", "")[:10]
        print(f"  {rd} 总资产{Y(f(r,'TOTAL_ASSETS')):8.2f} 货币{Y(f(r,'MONETARYFUNDS')):7.2f} 交易金融{Y(f(r,'TRADE_FINASSET_NOTFVTPL')):6.2f} "
              f"应收{Y(f(r,'ACCOUNTS_RECE')):7.2f} 存货{Y(f(r,'INVENTORY')):7.2f} 固定{Y(f(r,'FIXED_ASSET')):7.2f} "
              f"在建{Y(f(r,'CIP')):6.2f} 无形{Y(f(r,'INTANGIBLE_ASSET')):6.2f} 商誉{Y(f(r,'GOODWILL')):5.2f}")
        print(f"          负债{Y(f(r,'TOTAL_LIABILITIES')):8.2f} 短借{Y(f(r,'SHORT_LOAN')):6.2f} 长借{Y(f(r,'LONG_LOAN')):6.2f} "
              f"应付债{Y(f(r,'BOND_PAYABLE')):5.2f} 应付账{Y(f(r,'ACCOUNTS_PAYABLE')):7.2f} 合同负{Y(f(r,'CONTRACT_LIAB')):6.2f} "
              f"归母权益{Y(f(r,'TOTAL_PARENT_EQUITY')):7.2f} 少数{Y(f(r,'MINORITY_EQUITY')):5.2f}")

    print("\n[利润表]")
    for r in v["inc"][:5]:
        rd = r.get("REPORT_DATE", "")[:10]
        print(f"  {rd} 营收{Y(f(r,'TOTAL_OPERATE_INCOME')):8.2f} 营业成本{Y(f(r,'OPERATE_COST')):8.2f} "
              f"毛利{Y(f(r,'TOTAL_OPERATE_INCOME')-f(r,'OPERATE_COST')):7.2f} 销售费{Y(f(r,'SALE_EXPENSE')):5.2f} "
              f"管理费{Y(f(r,'MANAGE_EXPENSE')):5.2f} 研发{Y(f(r,'RESEARCH_EXPENSE')):6.2f} 财务{Y(f(r,'FINANCE_EXPENSE')):5.2f} "
              f"营业利润{Y(f(r,'OPERATE_PROFIT')):7.2f} 归母{Y(f(r,'PARENT_NETPROFIT')):7.2f}")

    print("\n[现金流量表]")
    for r in v["cf"][:5]:
        rd = r.get("REPORT_DATE", "")[:10]
        print(f"  {rd} 经营{Y(f(r,'NETCASH_OPERATE')):8.2f} 投资{Y(f(r,'NETCASH_INVEST')):8.2f} "
              f"筹资{Y(f(r,'NETCASH_FINANCE')):8.2f} 资本开支{Y(f(r,'CONSTRUCT_LONG_ASSET')):7.2f} "
              f"折旧摊销? 销售收现{Y(f(r,'SALES_SERVICES')):8.2f}")
