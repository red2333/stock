# -*- coding: utf-8 -*-
import json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
D = json.load(open("_oil_data.json", encoding="utf-8"))
Y = 1e8

def find(lst, dt):
    for r in lst:
        if (r.get("REPORT_DATE") or "")[:10] == dt: return r
    return {}
def g(r,k):
    v=r.get(k); return float(v) if isinstance(v,(int,float)) else 0.0

for c in ["600028","601857"]:
    d=D[c]; print("="*110); print(c,d["name"])
    bal,inc,cf=d["bal"],d["inc"],d["cf"]
    dates=["2024-12-31","2025-12-31","2026-09-30"]
    items=[("货币资金","MONETARYFUNDS"),("交易性金融资产","TRADE_FINASSET"),("衍生金融资产","DERIVE_FINASSET"),
     ("应收票据","NOTE_RECE"),("应收账款","ACCOUNTS_RECE"),("应收款项融资","FINANCE_RECE"),
     ("预付款项","PREPAYMENT"),("其他应收款","TOTAL_OTHER_RECE"),("存货","INVENTORY"),
     ("一年内到期非流动资产","NONCURRENT_ASSET_1YEAR"),("其他流动资产","OTHER_CURRENT_ASSET"),
     ("流动资产合计","TOTAL_CURRENT_ASSETS"),("长期股权投资","LONG_EQUITY_INVEST"),("其他权益工具投资","OTHER_EQUITY_INVEST"),
     ("固定资产","FIXED_ASSET"),("油气资产","OIL_GAS_ASSET"),("在建工程","CIP"),("使用权资产","USERIGHT_ASSET"),
     ("无形资产","INTANGIBLE_ASSET"),("商誉","GOODWILL"),("长期待摊费用","LONG_PREPAID_EXPENSE"),
     ("递延所得税资产","DEFER_TAX_ASSET"),("其他非流动资产","OTHER_NONCURRENT_ASSET"),
     ("非流动资产合计","TOTAL_NONCURRENT_ASSETS"),("资产总计","TOTAL_ASSETS"),
     ("短期借款","SHORT_LOAN"),("应付票据","NOTE_PAYABLE"),("应付账款","ACCOUNTS_PAYABLE"),
     ("合同负债","CONTRACT_LIAB"),("应付职工薪酬","STAFF_SALARY_PAYABLE"),("应交税费","TAX_PAYABLE"),
     ("其他应付款","TOTAL_OTHER_PAYABLE"),("一年内到期非流动负债","NONCURRENT_LIAB_1YEAR"),
     ("其他流动负债","OTHER_CURRENT_LIAB"),("流动负债合计","TOTAL_CURRENT_LIAB"),
     ("长期借款","LONG_LOAN"),("应付债券","BOND_PAYABLE"),("租赁负债","LEASE_LIAB"),
     ("预计负债","PREDICT_LIAB"),("递延所得税负债","DEFER_TAX_LIAB"),("其他非流动负债","OTHER_NONCURRENT_LIAB"),
     ("非流动负债合计","TOTAL_NONCURRENT_LIAB"),("负债合计","TOTAL_LIABILITIES"),
     ("股本","SHARE_CAPITAL"),("资本公积","CAPITAL_RESERVE"),("盈余公积","SURPLUS_RESERVE"),
     ("未分配利润","UNASSIGN_RPOFIT"),("归母权益合计","TOTAL_PARENT_EQUITY"),("少数股东权益","MINORITY_EQUITY"),
     ("负债和权益总计","TOTAL_LIAB_EQUITY")]
    print(f"{'科目':<22}{'2024A':>11}{'2025A':>11}{'2026Q3':>11}")
    for lab,k in items:
        print(f"{lab:<22}{g(find(bal,dates[0]),k)/Y:>11.1f}{g(find(bal,dates[1]),k)/Y:>11.1f}{g(find(bal,dates[2]),k)/Y:>11.1f}")
    # ROE
    eq={dt:g(find(bal,dt),"TOTAL_PARENT_EQUITY") for dt in ["2024-12-31","2025-09-30","2025-12-31","2026-09-30"]}
    np26=g(find(inc,"2026-09-30"),"PARENT_NETPROFIT"); np25=g(find(inc,"2025-09-30"),"PARENT_NETPROFIT")
    print("  归母权益:", {k:round(v/Y,1) for k,v in eq.items()})
    print(f"  ROE(Q3累计,平均权益) 2026: {np26/((eq['2025-12-31']+eq['2026-09-30'])/2)*100:.2f}%  2025: {np25/((eq['2024-12-31']+eq['2025-09-30'])/2)*100:.2f}%")
    # TTM
    i25a=find(inc,"2025-12-31"); c26=find(cf,"2026-09-30"); c25=find(cf,"2025-09-30"); c25a=find(cf,"2025-12-31")
    rev_ttm=g(find(inc,"2026-09-30"),"TOTAL_OPERATE_INCOME")+g(i25a,"TOTAL_OPERATE_INCOME")-np25
    np_ttm=np26+g(i25a,"PARENT_NETPROFIT")-np25
    dp_ttm=g(find(inc,"2026-09-30"),"DEDUCT_PARENT_NETPROFIT")+g(i25a,"DEDUCT_PARENT_NETPROFIT")-g(find(inc,"2025-09-30"),"DEDUCT_PARENT_NETPROFIT")
    ocf_ttm=g(c26,"NETCASH_OPERATE")+g(c25a,"NETCASH_OPERATE")-g(c25,"NETCASH_OPERATE")
    capex_ttm=g(c26,"CONSTRUCT_LONG_ASSET")+g(c25a,"CONSTRUCT_LONG_ASSET")-g(c25,"CONSTRUCT_LONG_ASSET")
    print(f"  TTM: 营收{rev_ttm/Y:.1f} 归母{np_ttm/Y:.1f} 扣非{dp_ttm/Y:.1f} OCF{ocf_ttm/Y:.1f} Capex{capex_ttm/Y:.1f} FCF{(ocf_ttm-capex_ttm)/Y:.1f} OCF/NP{ocf_ttm/np_ttm:.2f}")
    print(f"  ROE(TTM/期末): {np_ttm/eq['2026-09-30']*100:.2f}%  ROE(TTM/平均): {np_ttm/((eq['2025-12-31']+eq['2026-09-30'])/2)*100:.2f}%")
    # 有息负债
    b=find(bal,"2026-09-30")
    ib=sum(g(b,k) for k in ["SHORT_LOAN","LONG_LOAN","BOND_PAYABLE","SHORT_BOND_PAYABLE","LEASE_LIAB","NONCURRENT_LIAB_1YEAR","TRADE_FINLIAB_NOTFVTPL"])
    cash=g(b,"MONETARYFUNDS")+g(b,"TRADE_FINASSET")+g(b,"TRADE_FINASSET_NOTFVTPL")
    print(f"  有息负债{ib/Y:.0f}亿 有息负债率{ib/g(b,'TOTAL_ASSETS')*100:.2f}% 净有息负债{(ib-cash)/Y:.0f}亿 现金类{cash/Y:.0f}亿")
    print(f"  固定资产/归母权益 {g(b,'FIXED_ASSET')/g(b,'TOTAL_PARENT_EQUITY')*100:.1f}% | (固定+油气+在建+使用权)/归母 {(g(b,'FIXED_ASSET')+g(b,'OIL_GAS_ASSET')+g(b,'CIP')+g(b,'USERIGHT_ASSET'))/g(b,'TOTAL_PARENT_EQUITY')*100:.1f}%")
    print(f"  应收/营收TTM {g(b,'ACCOUNTS_RECE')/rev_ttm*100:.2f}% | 存货/营收 {g(b,'INVENTORY')/rev_ttm*100:.2f}% | 合同负债/营收 {g(b,'CONTRACT_LIAB')/rev_ttm*100:.2f}%")
    print(f"  流动比率 {g(b,'TOTAL_CURRENT_ASSETS')/g(b,'TOTAL_CURRENT_LIAB'):.2f} 速动比率 {(g(b,'TOTAL_CURRENT_ASSETS')-g(b,'INVENTORY'))/g(b,'TOTAL_CURRENT_LIAB'):.2f}")
    print("\n--- mainop 近三期 ---")
    seen=set()
    for x in d["mainop"]:
        dt=x["REPORT_DATE"][:10]
        if dt in seen: continue
        seen.add(dt)
        if len(seen)>3: break
        print(" date",dt)
        for y in d["mainop"]:
            if y["REPORT_DATE"][:10]==dt:
                print(f"   t{y.get('MAINOP_TYPE')} {y.get('ITEM_NAME')}: {g(y,'MAIN_BUSINESS_INCOME')/Y:.1f}亿 {g(y,'MBI_RATIO')*100:.1f}% 毛利率{g(y,'GROSS_RPOFIT_RATIO')*100:.1f}%")

print("\n" + "="*110)
print("同业对比")
for c,d in D.items():
    q=d["quote"]; main=d["main"]; inc=d["inc"]; bal=d["bal"]; cf=d["cf"]
    m=find(main,"2026-09-30") or (main[0] if main else {})
    i26=find(inc,"2026-09-30"); i25=find(inc,"2025-09-30"); i25a=find(inc,"2025-12-31")
    b=find(bal,"2026-09-30")
    rev= g(i26,"TOTAL_OPERATE_INCOME"); revp=g(i25,"TOTAL_OPERATE_INCOME")
    npv=g(i26,"PARENT_NETPROFIT"); npp=g(i25,"PARENT_NETPROFIT")
    gm=(rev-g(i26,"OPERATE_COST"))/rev*100 if rev else 0
    nm=g(i26,"NETPROFIT")/rev*100 if rev else 0
    np_ttm=npv+g(i25a,"PARENT_NETPROFIT")-npp
    eq=g(b,"TOTAL_PARENT_EQUITY")
    print(f"{c} {d['name']:<6} px={q.get('f43')} mcap={q.get('f116',0)/Y:>8.0f}亿 PE(TTM)={q.get('f162')} PB={q.get('f167')} "
          f"营收{rev/Y:>8.0f}亿 同比{(rev/revp-1)*100:>6.1f}% 归母{npv/Y:>7.1f}亿 同比{(npv/npp-1)*100 if npp else 0:>7.1f}% "
          f"毛利率{gm:5.1f}% 净利率{nm:5.1f}% ROE(期末){np_ttm/eq*100:5.1f}% 每股净资产{m.get('BPS')}")
