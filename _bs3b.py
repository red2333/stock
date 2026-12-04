# -*- coding: utf-8 -*-
import json
D=json.load(open("_ana3.json",encoding="utf-8"))
YI=1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
KEYS=["ACCOUNTS_PAYABLE","NOTE_PAYABLE","STAFF_SALARY_PAYABLE","TAX_PAYABLE","ADVANCE_RECEIVABLES",
"OTHER_RECE","NOTE_RECE","TOTAL_OTHER_RECE","FINANCE_RECE","INTEREST_RECE","DIVIDEND_PAYABLE","INTEREST_PAYABLE",
"ACCRUED_EXPENSE","PROJECT_MATERIAL","CONTRACT_ASSET","HOLDSALE_ASSET","FIXED_ASSET_DISPOSAL",
"SHORT_FIN_PAYABLE","SHORT_BOND_PAYABLE","PERPETUAL_BOND","LONG_RECE","SUBSIDY_RECE",
"OTHER_COMPRE_INCOME","SHARE_CAPITAL","CAPITAL_RESERVE","UNASSIGN_RPOFIT","TREASURY_SHARES"]
for c in ("601138","300308","605117"):
    s=D[c]; cur=s["bsseq"][0]; b=s["bs"]; b0=b.get("2025-12-31",{})
    ta=n(b[cur].get("TOTAL_ASSETS"))
    print("="*60); print(c,s["name"],cur,"总资产 %.2f"% (ta/YI))
    for k in KEYS:
        v=n(b[cur].get(k)); v0=n(b0.get(k))
        if abs(v)<1e6: continue
        chg=(v-v0)/abs(v0)*100 if v0 else 0
        print("  %-24s %10.2f  %6.2f%%  年初 %10.2f  变动 %8.1f%%"%(k,v/YI,v/ta*100,v0/YI,chg))
