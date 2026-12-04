# -*- coding: utf-8 -*-
import json
D=json.load(open("_ana11.json",encoding="utf-8")); YI=1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
KEYS=["MONETARYFUNDS","TRADE_FINASSET_NOTFVTPL","ACCOUNTS_RECE","INVENTORY","FIXED_ASSET","CIP","INTANGIBLE_ASSET","ACCOUNTS_PAYABLE","SHORT_LOAN","LONG_LOAN","NONCURRENT_LIAB_1YEAR","BOND_PAYABLE","LEASE_LIAB","TOTAL_LIABILITIES","TOTAL_ASSETS","TOTAL_PARENT_EQUITY","MINORITY_EQUITY"]
LIAB=["SHORT_LOAN","LONG_LOAN","NONCURRENT_LIAB_1YEAR","BOND_PAYABLE","LEASE_LIAB"]
for code in ("603268","301358","000737"):
    BS=D[code]["bs"]; print("="*100); print(code, D[code]["name"])
    for d in ("2024-12-31","2025-12-31","2026-09-30"):
        if d not in BS: continue
        r=BS[d]; g=lambda k: n(r.get(k))/YI
        debt=sum(g(k) for k in LIAB); nd=debt-g("MONETARYFUNDS")-g("TRADE_FINASSET_NOTFVTPL")
        lr=g("TOTAL_LIABILITIES")/g("TOTAL_ASSETS")*100 if g("TOTAL_ASSETS") else 0
        print(f"  {d}: 资产{g('TOTAL_ASSETS'):8.2f} 负债{g('TOTAL_LIABILITIES'):8.2f}({lr:5.2f}%) 归母{g('TOTAL_PARENT_EQUITY'):7.2f} 少数{g('MINORITY_EQUITY'):5.2f} 货币{g('MONETARYFUNDS'):7.2f} 交易{g('TRADE_FINASSET_NOTFVTPL'):5.2f} 应收{g('ACCOUNTS_RECE'):7.2f} 存货{g('INVENTORY'):7.2f} 固定{g('FIXED_ASSET'):7.2f} 在建{g('CIP'):7.2f} 无形{g('INTANGIBLE_ASSET'):6.2f} 应付{g('ACCOUNTS_PAYABLE'):7.2f} 有息{debt:7.2f} 净债务{nd:7.2f}")
