# -*- coding: utf-8 -*-
import json, io, sys, statistics as st
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
D = json.load(open("_oil_data.json", encoding="utf-8"))
Y=1e8
def find(l,dt):
    for r in l:
        if (r.get("REPORT_DATE") or "")[:10]==dt: return r
    return {}
def g(r,k):
    v=r.get(k); return float(v) if isinstance(v,(int,float)) else 0.0
rows=[]
for c,d in D.items():
    b=find(d["bal"],"2026-09-30"); i=find(d["inc"],"2026-09-30"); i25a=find(d["inc"],"2025-12-31"); i25=find(d["inc"],"2025-09-30")
    cf=find(d["cf"],"2026-09-30"); cf25a=find(d["cf"],"2025-12-31"); cf25=find(d["cf"],"2025-09-30")
    rev=g(i,"TOTAL_OPERATE_INCOME"); rev25=g(i25,"TOTAL_OPERATE_INCOME")
    rev_ttm=rev+g(i25a,"TOTAL_OPERATE_INCOME")-rev25
    np_ttm=g(i,"PARENT_NETPROFIT")+g(i25a,"PARENT_NETPROFIT")-g(i25,"PARENT_NETPROFIT")
    ocf_ttm=g(cf,"NETCASH_OPERATE")+g(cf25a,"NETCASH_OPERATE")-g(cf25,"NETCASH_OPERATE")
    capex=g(cf,"CONSTRUCT_LONG_ASSET")+g(cf25a,"CONSTRUCT_LONG_ASSET")-g(cf25,"CONSTRUCT_LONG_ASSET")
    ib=sum(g(b,k) for k in ["SHORT_LOAN","LONG_LOAN","BOND_PAYABLE","SHORT_BOND_PAYABLE","LEASE_LIAB","NONCURRENT_LIAB_1YEAR"])
    fa=g(b,"FIXED_ASSET")+g(b,"OIL_GAS_ASSET")
    eq=g(b,"TOTAL_PARENT_EQUITY")
    gm=(rev-g(i,"OPERATE_COST"))/rev*100
    nm=g(i,"NETPROFIT")/rev*100
    roe=np_ttm/eq*100
    ar=g(b,"ACCOUNTS_RECE")/rev_ttm*100
    # 分红
    by={}
    for x in d["div"]:
        yy=(x.get("REPORT_DATE") or "")[:4]; v=(x.get("PRETAX_BONUS_RMB") or 0)
        if v: by[yy]=by.get(yy,0)+v/10
    dps25=by.get("2025",0); payout=dps25*1e8*g(b,"SHARE_CAPITAL")/Y/np_ttm*100 if np_ttm>0 else 0
    dps_ttm=(by.get("2026",0) or 0)+(dps25/2 if dps25 else 0)
    # 更准确TTM：2026中期+2025末期
    rows.append((c,d["name"],ib/g(b,"TOTAL_ASSETS")*100,fa/eq*100,ar,gm,nm,roe,ocf_ttm/np_ttm if np_ttm>0 else 0,(ocf_ttm-capex)/np_ttm if np_ttm>0 else 0,dps25,payout,g(b,"SHARE_CAPITAL")/Y))
    print(f"{c} {d['name']:<5} 有息率{ib/g(b,'TOTAL_ASSETS')*100:6.2f}% 固定+油气/归母{fa/eq*100:7.1f}% 应收/营收{ar:5.2f}% 毛利率{gm:5.1f}% 净利率{nm:5.2f}% ROE{roe:5.1f}% OCF/NP{ocf_ttm/np_ttm:5.2f} FCF/NP{(ocf_ttm-capex)/np_ttm:5.2f} DPS2025 {dps25:.3f} 股本{g(b,'SHARE_CAPITAL')/Y:.1f}亿")
for idx,lab in [(2,"有息负债率"),(3,"固定+油气/归母"),(4,"应收/营收"),(5,"毛利率"),(6,"净利率"),(7,"ROE"),(8,"OCF/NP"),(9,"FCF/NP")]:
    vals=[r[idx] for r in rows]
    print(f"{lab} 中位 {st.median(vals):.2f} 均值 {st.mean(vals):.2f}")
