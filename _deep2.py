# -*- coding: utf-8 -*-
import json

TARGET = {"600019": "宝钢股份", "600111": "北方稀土", "688190": "云路股份"}
Y = 1e8

def find(lst, date):
    for r in lst:
        if r["REPORT_DATE"][:10] == date:
            return r
    return {}

def g(r, k):
    v = r.get(k)
    return v if isinstance(v, (int, float)) else 0

for c, name in TARGET.items():
    d = json.load(open(f"_deep_{c}.json", encoding="utf-8"))
    bal, inc, cf = d["bal"], d["inc"], d["cf"]
    b26, b25, b24 = find(bal, "2026-09-30"), find(bal, "2025-12-31"), find(bal, "2024-12-31")
    i26, i25 = find(inc, "2026-09-30"), find(inc, "2025-12-31")
    i25q3 = find(inc, "2025-09-30")
    c26, c25, c25q3 = find(cf, "2026-09-30"), find(cf, "2025-12-31"), find(cf, "2025-09-30")

    print("\n" + "="*90)
    print(c, name)
    print("--- 资产负债（亿元）2024A / 2025A / 2026Q3 ---")
    items = [("货币资金","MONETARYFUNDS"),("应收票据","NOTE_RECE"),("应收账款","ACCOUNTS_RECE"),
             ("存货","INVENTORY"),("固定资产","FIXED_ASSET"),("在建工程","CIP"),("无形资产","INTANGIBLE_ASSET"),
             ("短期借款","SHORT_LOAN"),("长期借款","LONG_LOAN"),("应付债券","BOND_PAYABLE"),
             ("租赁负债","LEASE_LIAB"),("应付账款","ACCOUNTS_PAYABLE"),("合同负债","CONTRACT_LIAB"),
             ("归母净资产","TOTAL_PARENT_EQUITY"),("少数股东权益","MINORITY_EQUITY"),
             ("总资产","TOTAL_ASSETS"),("总负债","TOTAL_LIABILITIES"),("流动负债","TOTAL_CURRENT_LIAB")]
    for lab, k in items:
        print(f"  {lab:<12}{g(b24,k)/Y:>10.2f}{g(b25,k)/Y:>10.2f}{g(b26,k)/Y:>10.2f}")

    ta, eq, tl = g(b26,"TOTAL_ASSETS"), g(b26,"TOTAL_PARENT_EQUITY"), g(b26,"TOTAL_LIABILITIES")
    ib = sum(g(b26,k) for k in ["SHORT_LOAN","LONG_LOAN","BOND_PAYABLE","SHORT_BOND_PAYABLE","LEASE_LIAB"])
    cash = g(b26,"MONETARYFUNDS")
    rev_ttm = g(i26,"TOTAL_OPERATE_INCOME") + g(i25,"TOTAL_OPERATE_INCOME") - g(i25q3,"TOTAL_OPERATE_INCOME")
    np_ttm = g(i26,"PARENT_NETPROFIT") + g(i25,"PARENT_NETPROFIT") - g(i25q3,"PARENT_NETPROFIT")
    ocf_ttm = g(c26,"NETCASH_OPERATE") + g(c25,"NETCASH_OPERATE") - g(c25q3,"NETCASH_OPERATE")
    capex_ttm = g(c26,"CONSTRUCT_LONG_ASSET") + g(c25,"CONSTRUCT_LONG_ASSET") - g(c25q3,"CONSTRUCT_LONG_ASSET")
    print(f"--- 关键比率 ---")
    print(f"  总资产 {ta/Y:.1f} | 总负债 {tl/Y:.1f} | 归母净资产 {eq/Y:.1f} | 少数股东 {g(b26,'MINORITY_EQUITY')/Y:.2f}")
    print(f"  有息负债 {ib/Y:.1f} | 有息负债率 {ib/ta*100:.2f}% | 有息/归母净资产 {ib/eq*100:.1f}% | 净负债 {(ib-cash)/Y:.1f}")
    print(f"  固定资产/归母净资产 {g(b26,'FIXED_ASSET')/eq*100:.1f}% | 在建工程/归母净资产 {g(b26,'CIP')/eq*100:.1f}%")
    print(f"  应收账款/营收TTM {g(b26,'ACCOUNTS_RECE')/rev_ttm*100:.2f}% | (应收+票据)/营收 {(g(b26,'ACCOUNTS_RECE')+g(b26,'NOTE_RECE'))/rev_ttm*100:.2f}%")
    print(f"  存货/营收TTM {g(b26,'INVENTORY')/rev_ttm*100:.2f}% | 合同负债/营收 {g(b26,'CONTRACT_LIAB')/rev_ttm*100:.2f}% | 应付/营收 {g(b26,'ACCOUNTS_PAYABLE')/rev_ttm*100:.2f}%")
    print(f"  营收TTM {rev_ttm/Y:.1f} | 归母TTM {np_ttm/Y:.2f} | OCF_TTM {ocf_ttm/Y:.1f} | Capex_TTM {capex_ttm/Y:.1f} | FCF_TTM {(ocf_ttm-capex_ttm)/Y:.1f} | OCF/净利 {ocf_ttm/np_ttm if np_ttm else 0:.2f}")

    print("--- 季度轨迹（单季，亿元）---")
    for y in (2025, 2026):
        q = {}
        for dt in [f"{y}-03-31", f"{y}-06-30", f"{y}-09-30", f"{y}-12-31"]:
            r = find(inc, dt)
            if r: q[dt] = r
        prev_rev = prev_np = 0
        for dt, r in q.items():
            rev, np = g(r,"TOTAL_OPERATE_INCOME")/Y, g(r,"PARENT_NETPROFIT")/Y
            print(f"  {dt}: 累计营收 {rev:.1f} | 累计归母 {np:.2f} | 单季营收 {rev-prev_rev:.1f} | 单季归母 {np-prev_np:.2f} | 毛利率 {g(r,'XSMLL'):.1f}% | 净利率 {g(r,'XSJLL'):.1f}%")
            prev_rev, prev_np = rev, np

    print("--- 主营构成 ---")
    if d["mainop"]:
        latest = d["mainop"][0]["REPORT_DATE"][:10]
        for x in d["mainop"]:
            if x["REPORT_DATE"][:10] == latest:
                print(f"  type{x.get('MAINOP_TYPE')} {x.get('ITEM_NAME')}: 收入 {g(x,'MAIN_BUSINESS_INCOME')/Y:.1f}亿, 占比 {g(x,'MBI_RATIO')*100:.1f}%, 毛利率 {g(x,'GROSS_RPOFIT_RATIO')*100:.1f}%")

    print("--- 分红（按年度汇总）---")
    if c in [x["code"] for x in json.load(open("_mag_rows2.json", encoding="utf-8"))]:
        pass
    md = json.load(open("_mag_data.json", encoding="utf-8"))[c]["div"]
    by = {}
    for x in md:
        y = x["REPORT_DATE"][:4]
        by.setdefault(y, 0)
        by[y] += (x.get("PRETAX_BONUS_RMB") or 0)/10
    for y in sorted(by)[-6:]:
        print(f"  {y}: DPS {by[y]:.3f} 元")
