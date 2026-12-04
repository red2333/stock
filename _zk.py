# -*- coding: utf-8 -*-
"""中科仪 明细校验"""
import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open(r"c:\Users\admin\OneDrive\Desktop\stock\1\_data3.json", encoding="utf-8") as f:
    D = json.load(f)
R = D["920186"]

def n(x):
    try:
        return float(x) if x is not None else 0.0
    except (TypeError, ValueError):
        return 0.0

def y(x):
    return n(x) / 1e8

q = R["quote"]
print("【行情】价 %s 股本 %.4f亿 总市值 %.2f亿 PE %s PB %s 流通市值 %.2f亿" % (
    n(q.get("f43")) / 100, n(q.get("f84")) / 1e8, n(q.get("f116")) / 1e8,
    n(q.get("f162")) / 100, n(q.get("f167")) / 100, n(q.get("f117")) / 1e8))

print("\n【主指标】")
for m in R["main"][:10]:
    print("  %s %-8s 营收%8.2f亿(%7.2f%%) 归母%8.2f亿(%9.2f%%) 扣非%7.2f亿 ROE%6.2f 毛利%6.2f 净利%6.2f EPS %s BPS %s" % (
        m.get("REPORT_DATE", "")[:10], m.get("REPORT_DATE_NAME") or "",
        y(m.get("TOTALOPERATEREVE")), n(m.get("TOTALOPERATEREVETZ")),
        y(m.get("PARENTNETPROFIT")), n(m.get("PARENTNETPROFITTZ")),
        y(m.get("KCFJCXSYJLR")), n(m.get("ROEJQ")), n(m.get("XSMLL")), n(m.get("XSJLL")),
        m.get("EPSJB"), m.get("BPS")))

b = R["bs_q3"][0]
ta = n(b["TOTAL_ASSETS"])
print("\n【资产端 2026-09-30】总资产 %.2f亿" % y(ta))
for k, v in b.items():
    if isinstance(v, (int, float)) and abs(v) > 1e7 and k not in ("TOTAL_ASSETS",):
        pass
keys = [k for k in b if isinstance(b[k], (int, float)) and abs(b[k]) > 1e7]
for k in keys:
    print("  %-32s %10.2f亿  %5.2f%%" % (k, y(b[k]), n(b[k]) / ta * 100))

b0 = R["bs_annual"][0]
print("\n【年初 2025-12-31】总资产 %.2f亿" % y(b0["TOTAL_ASSETS"]))
for k in keys:
    if k in b0 and isinstance(b0[k], (int, float)):
        chg = (n(b[k]) - n(b0[k])) / abs(n(b0[k])) * 100 if n(b0[k]) else None
        print("  %-32s %10.2f亿  (年初 %8.2f亿, %s)" % (k, y(b[k]), y(b0[k]),
              ("%.1f%%" % chg) if chg is not None else "-"))

print("\n【利润表 累计】")
for r in R["income"][:8]:
    print("  %s 营收%8.2f 成本%8.2f 税金%6.2f 销售%6.2f 管理%6.2f 研发%6.2f 财务%6.2f 投资收益%7.2f 公允价值%8.2f 减值%6.2f 其他收益%6.2f 营业利润%8.2f 利润总额%8.2f 所得税%7.2f 净利%8.2f 归母%8.2f" % (
        r.get("REPORT_DATE", "")[:10], y(r.get("TOTAL_OPERATE_INCOME")), y(r.get("OPERATE_COST")),
        y(r.get("OPERATE_TAX_ADD")), y(r.get("SALE_EXPENSE")), y(r.get("MANAGE_EXPENSE")),
        y(r.get("RESEARCH_EXPENSE")), y(r.get("FINANCE_EXPENSE")),
        y(r.get("INVEST_INCOME")), y(r.get("FAIRVALUE_CHANGE_INCOME")), y(r.get("ASSET_IMPAIRMENT_INCOME")),
        y(r.get("OTHER_INCOME")), y(r.get("OPERATE_PROFIT")), y(r.get("TOTAL_PROFIT")),
        y(r.get("INCOME_TAX")), y(r.get("NETPROFIT")), y(r.get("PARENT_NETPROFIT"))))

print("\n【现金流】")
for r in R["cash"][:8]:
    print("  %s 经营%8.2f 投资%8.2f 筹资%8.2f 资本开支%8.2f 折旧摊销%8.2f" % (
        r.get("REPORT_DATE", "")[:10], y(r.get("NETCASH_OPERATE")), y(r.get("NETCASH_INVEST")),
        y(r.get("NETCASH_FINANCE")), y(r.get("CONSTRUCT_LONG_ASSET")), y(r.get("DEPR_FA_COGA_DPBA"))))
