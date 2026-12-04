# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana11.json", encoding="utf-8"))
YI=1e8
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
def row(t,d): return t.get(d) or {}
def vv(t,d,k): return n(row(t,d).get(k))/YI
def sg(t,d,k):
    y=d[:4]; md=d[5:]
    prev={"03-31":None,"06-30":y+"-03-31","09-30":y+"-06-30","12-31":y+"-09-30"}[md]
    return vv(t,d,k)-(vv(t,prev,k) if prev else 0.0)
INC=D["000737"]["inc"]; M=D["000737"]["main"]
for d in ("2025-03-31","2025-06-30","2025-09-30","2025-12-31","2026-03-31","2026-06-30","2026-09-30"):
    op=sg(INC,d,"OPERATE_PROFIT"); imp=sg(INC,d,"ASSET_IMPAIRMENT_INCOME"); fv=sg(INC,d,"FAIRVALUE_CHANGE_INCOME")
    tax=sg(INC,d,"INCOME_TAX"); mi=sg(INC,d,"MINORITY_INTEREST"); np=sg(INC,d,"PARENTNETPROFIT")
    rev=vv(M,d,"TOTALOPERATEREVE"); cost=sg(INC,d,"OPERATE_COST")
    adj=op-imp-fv
    print(f"{d} 营收{rev:7.2f} 成本{cost:7.2f} 毛利率{(rev-cost)/rev*100:6.2f}% 营业利润{op:6.2f} 减值{imp:6.2f} 公允{fv:6.2f} 剔后{adj:6.2f} 所得税{tax:5.2f} 归母{np:6.2f}")
print()
print("9M 合计: 营业利润", vv(INC,"2026-09-30","OPERATE_PROFIT"), "减值", vv(INC,"2026-09-30","ASSET_IMPAIRMENT_INCOME"), "公允", vv(INC,"2026-09-30","FAIRVALUE_CHANGE_INCOME"))
print("2025 合计: 营业利润", vv(INC,"2025-12-31","OPERATE_PROFIT"), "减值", vv(INC,"2025-12-31","ASSET_IMPAIRMENT_INCOME"), "公允", vv(INC,"2025-12-31","FAIRVALUE_CHANGE_INCOME"))
print("费用: 税金", vv(INC,"2026-09-30","OPERATE_TAX_ADD"), "销售", vv(INC,"2026-09-30","SALE_EXPENSE"), "管理", vv(INC,"2026-09-30","MANAGE_EXPENSE"), "研发", vv(INC,"2026-09-30","RESEARCH_EXPENSE"), "财务", vv(INC,"2026-09-30","FINANCE_EXPENSE"), "利息费用", vv(INC,"2026-09-30","FE_INTEREST_EXPENSE"))
print("其他收益", vv(INC,"2026-09-30","OTHER_INCOME"), "营业外收入", vv(INC,"2026-09-30","NONBUSINESS_INCOME"), "营业外支出", vv(INC,"2026-09-30","NONBUSINESS_EXPENSE"), "少数", vv(INC,"2026-09-30","MINORITY_INTEREST"), "所得税", vv(INC,"2026-09-30","INCOME_TAX"))
print("总股本/流通股本校验: 市值", n(D["000737"]["quote"].get("f20"))/YI, "流通市值", n(D["000737"]["quote"].get("f21"))/YI)
