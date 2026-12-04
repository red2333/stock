# -*- coding: utf-8 -*-
import json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
D = json.load(open("_oil_data.json", encoding="utf-8"))
Y = 1e8

def find(lst, dt):
    for r in lst:
        if (r.get("REPORT_DATE") or "")[:10] == dt:
            return r
    return {}

def g(r, k):
    v = r.get(k)
    return float(v) if isinstance(v, (int, float)) else 0.0

for c in ["600028", "601857"]:
    d = D[c]; print("="*100); print(c, d["name"])
    inc, cf, bal = d["inc"], d["cf"], d["bal"]
    i26, i25, i24 = find(inc,"2026-09-30"), find(inc,"2025-09-30"), find(inc,"2024-09-30")
    i25a = find(inc,"2025-12-31"); i24a = find(inc,"2024-12-31")
    print("\n--- 利润表（累计，亿元）2026Q3 / 2025Q3 / 2025A / 2024A ---")
    for lab,k in [("营业总收入","TOTAL_OPERATE_INCOME"),("营业总成本","TOTAL_OPERATE_COST"),
                  ("营业成本","OPERATE_COST"),("税金及附加","OPERATE_TAX_ADD"),("销售费用","SALE_EXPENSE"),
                  ("管理费用","MANAGE_EXPENSE"),("研发费用","RESEARCH_EXPENSE"),("财务费用","FINANCE_EXPENSE"),
                  ("投资收益","INVEST_INCOME"),("公允价值变动","FAIRVALUE_CHANGE_INCOME"),("资产减值损失","ASSET_IMPAIRMENT_INCOME"),
                  ("营业利润","OPERATE_PROFIT"),("利润总额","TOTAL_PROFIT"),("所得税","INCOME_TAX"),
                  ("净利润","NETPROFIT"),("归母净利润","PARENT_NETPROFIT"),("扣非归母","DEDUCT_PARENT_NETPROFIT"),
                  ("毛利率","XSMLL"),("净利率","XSJLL")]:
        print(f"  {lab:<12}{g(i26,k)/Y:>12.2f}{g(i25,k)/Y:>12.2f}{g(i25a,k)/Y:>12.2f}{g(i24a,k)/Y:>12.2f}")
    print("\n--- 单季拆解（亿元）---")
    for y in (2025, 2026):
        prev_rev=prev_np=prev_dp=0
        for dt in [f"{y}-03-31",f"{y}-06-30",f"{y}-09-30",f"{y}-12-31"]:
            r = find(inc, dt)
            if not r: continue
            rev, npv, dp = g(r,"TOTAL_OPERATE_INCOME")/Y, g(r,"PARENT_NETPROFIT")/Y, g(r,"DEDUCT_PARENT_NETPROFIT")/Y
            gm = (g(r,"TOTAL_OPERATE_INCOME")-g(r,"OPERATE_COST"))/g(r,"TOTAL_OPERATE_INCOME")*100 if g(r,"TOTAL_OPERATE_INCOME") else 0
            nm = g(r,"NETPROFIT")/g(r,"TOTAL_OPERATE_INCOME")*100 if g(r,"TOTAL_OPERATE_INCOME") else 0
            print(f"  {dt}: 单季营收 {rev-prev_rev:9.1f} | 单季归母 {npv-prev_np:8.2f} | 单季扣非 {dp-prev_dp:8.2f} | 累计毛利率 {gm:5.2f}% | 累计净利率 {nm:5.2f}%")
            prev_rev, prev_np, prev_dp = rev, npv, dp
    print("\n--- 现金流（累计，亿元）---")
    c26, c25, c24 = find(cf,"2026-09-30"), find(cf,"2025-09-30"), find(cf,"2025-12-31")
    for lab,k in [("经营现金流净额","NETCASH_OPERATE"),("投资现金流净额","NETCASH_INVEST"),
                  ("筹资现金流净额","NETCASH_FINANCE"),("购建长期资产","CONSTRUCT_LONG_ASSET"),
                  ("折旧摊销","FA_IR_DEPR"),("支付股息","ASSIGN_DIVIDEND_PORFIT")]:
        print(f"  {lab:<14}{g(c26,k)/Y:>12.2f}{g(c25,k)/Y:>12.2f}{g(c24,k)/Y:>12.2f}")
    print("\n--- 单季经营现金流 ---")
    for y in (2025,2026):
        p=0
        for dt in [f"{y}-03-31",f"{y}-06-30",f"{y}-09-30",f"{y}-12-31"]:
            r=find(cf,dt)
            if not r: continue
            v=g(r,"NETCASH_OPERATE")/Y
            print(f"  {dt}: {v-p:9.1f}")
            p=v
    print("\n--- 主要指标（东财） ---")
    for r in d["main"][:6]:
        print(f"  {r.get('REPORT_DATE','')[:10]} ROE={r.get('ROE_JQ')} 摊薄ROE={r.get('ROE')} 毛利率={r.get('XSMLL')} 净利率={r.get('XSJLL')} 资产负债率={r.get('ZCFZL')} 营收={g(r,'TOTAL_OPERATE_INCOME')/Y:.1f} 归母={g(r,'PARENT_NETPROFIT')/Y:.2f} 扣非={g(r,'DEDUCT_PARENT_NETPROFIT')/Y:.2f} 每股净资产={r.get('BPS')} 每股现金流={r.get('MGJYXJJE')}")
    print("\n--- 主营构成 ---")
    if d["mainop"]:
        latest = d["mainop"][0]["REPORT_DATE"][:10]
        print("  latest:", latest)
        for x in d["mainop"]:
            if x["REPORT_DATE"][:10]==latest:
                print(f"   type{x.get('MAINOP_TYPE')} {x.get('ITEM_NAME')}: 收入{g(x,'MAIN_BUSINESS_INCOME')/Y:8.1f}亿 占比{g(x,'MBI_RATIO')*100:5.1f}% 毛利率{g(x,'GROSS_RPOFIT_RATIO')*100:5.1f}%")
    print("\n--- 分红 ---")
    by={}
    for x in d["div"]:
        y=(x.get("REPORT_DATE") or "")[:4]
        dps=(x.get("PRETAX_BONUS_RMB") or 0)
        if dps: by[y]=by.get(y,0)+dps/10
    for y in sorted(by): print(f"  {y}: DPS {by[y]:.4f} 元")
    print("  latest rows:")
    for x in d["div"][:4]:
        print("   ", {k:x.get(k) for k in ["REPORT_DATE","PLAN_NOTICE_DATE","EQUITY_RECORD_DATE","EX_DIVIDEND_DATE","PRETAX_BONUS_RMB","ASSIGN_PROGRESS"]})
