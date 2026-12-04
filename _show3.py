# -*- coding: utf-8 -*-
import json
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open(r"c:\Users\admin\OneDrive\Desktop\stock\1\_data3.json", encoding="utf-8") as f:
    D = json.load(f)


def n(x):
    try:
        return float(x) if x is not None else None
    except (TypeError, ValueError):
        return None


def yi(x):
    v = n(x)
    return f"{v/1e8:,.2f}" if v is not None else "-"


for code, rec in D.items():
    print("=" * 70)
    print(f"{code} {rec['meta']['name']}")
    q = rec["quote"]
    print(f"行情: 最新价 {n(q.get('f43'))/100 if n(q.get('f43')) else '-'} | "
          f"总股本 {n(q.get('f84'))/1e8:.4f}亿 | 流通股本 {n(q.get('f85'))/1e8:.4f}亿 | "
          f"总市值 {n(q.get('f116'))/1e8:,.1f}亿 | 流通市值 {n(q.get('f117'))/1e8:,.1f}亿 | "
          f"PE {n(q.get('f162'))/100 if n(q.get('f162')) else '-'} | PB {n(q.get('f167'))/100 if n(q.get('f167')) else '-'}")

    print("\n[主指标] 报告期 | 营收(亿) | 营收同比 | 归母净利(亿) | 净利同比 | 扣非净利(亿) | ROE | 毛利率 | 净利率 | EPS | BPS")
    for m in rec["main"]:
        print(f"  {m.get('REPORT_DATE','')[:7]} {m.get('REPORT_DATE_NAME') or ''} | "
              f"{yi(m.get('TOTALOPERATEREVE'))} | {n(m.get('TOTALOPERATEREVETZ')) or 0:.2f}% | "
              f"{yi(m.get('PARENTNETPROFIT'))} | {n(m.get('PARENTNETPROFITTZ')) or 0:.2f}% | "
              f"{yi(m.get('KCFJCXSYJLR'))} | {n(m.get('ROEJQ')) or 0:.2f} | "
              f"{n(m.get('XSMLL')) or 0:.2f} | {n(m.get('XSJLL')) or 0:.2f} | "
              f"{n(m.get('EPSJB'))} | {n(m.get('BPS'))}")

    print("\n[资产负债表 2026-09-30]")
    if rec["bs_q3"]:
        b = rec["bs_q3"][0]
        keys = ["MONETARYFUNDS", "TRADE_FINASSET", "NOTE_ACCOUNTS_RECE", "ACCOUNTS_RECE", "NOTE_RECE",
                "INVENTORY", "PREPAYMENT", "TOTAL_CURRENT_ASSETS", "FIXED_ASSET", "CIP",
                "INTANGIBLE_ASSET", "GOODWILL", "LONG_EQUITY_INVEST", "TOTAL_NONCURRENT_ASSETS",
                "TOTAL_ASSETS", "SHORT_LOAN", "NOTE_ACCOUNTS_PAYABLE", "CONTRACT_LIAB",
                "TOTAL_CURRENT_LIAB", "LONG_LOAN", "BOND_PAYABLE", "LEASE_LIAB",
                "TOTAL_NONCURRENT_LIAB", "TOTAL_LIABILITIES", "TOTAL_PARENT_EQUITY",
                "MINORITY_EQUITY", "TOTAL_EQUITY"]
        for k in keys:
            if k in b and b[k]:
                print(f"  {k}: {yi(b[k])} 亿 ({n(b[k])/n(b['TOTAL_ASSETS'])*100:.1f}% of 总资产)")
    print("\n[资产负债 2025-12-31 对比]")
    if rec["bs_annual"]:
        b = rec["bs_annual"][0]
        print(f"  总资产 {yi(b.get('TOTAL_ASSETS'))} | 货币 {yi(b.get('MONETARYFUNDS'))} | "
              f"存货 {yi(b.get('INVENTORY'))} | 应收 {yi(b.get('ACCOUNTS_RECE'))} | "
              f"固定 {yi(b.get('FIXED_ASSET'))} | 在建 {yi(b.get('CIP'))} | "
              f"总负债 {yi(b.get('TOTAL_LIABILITIES'))} | 归母权益 {yi(b.get('TOTAL_PARENT_EQUITY'))}")

    print("\n[现金流] 报告期 | 经营净额(亿) | 投资净额(亿) | 筹资净额(亿) | 资本开支(亿)")
    for c in rec["cash"][:8]:
        print(f"  {c.get('REPORT_DATE','')[:7]} | {yi(c.get('NETCASH_OPERATE'))} | "
              f"{yi(c.get('NETCASH_INVEST'))} | {yi(c.get('NETCASH_FINANCE'))} | "
              f"{yi(c.get('CONSTRUCT_LONG_ASSET'))}")
    print("\n[利润表] 报告期 | 营收(亿) | 营业成本 | 销售费用 | 管理费用 | 研发费用 | 财务费用 | 营业利润 | 净利润")
    for c in rec["income"][:6]:
        print(f"  {c.get('REPORT_DATE','')[:7]} | {yi(c.get('TOTAL_OPERATE_INCOME'))} | "
              f"{yi(c.get('OPERATE_COST'))} | {yi(c.get('SALE_EXPENSE'))} | "
              f"{yi(c.get('MANAGE_EXPENSE'))} | {yi(c.get('RESEARCH_EXPENSE'))} | "
              f"{yi(c.get('FINANCE_EXPENSE'))} | {yi(c.get('OPERATE_PROFIT'))} | {yi(c.get('NETPROFIT'))}")
