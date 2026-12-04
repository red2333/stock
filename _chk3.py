# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana3.json", encoding="utf-8"))
s = D["605117"]
def n(x):
    if x in (None,"","-","--","—"): return 0.0
    try: return float(x)
    except: return 0.0
YI = 1e8
BS = s["bs"]
b = BS["2026-09-30"]; b0 = BS["2025-12-31"]
ta = n(b["TOTAL_ASSETS"])/YI
print("总资产", ta)
CA = n(b["TOTAL_CURRENT_ASSETS"])/YI; CL = n(b["TOTAL_CURRENT_LIAB"])/YI
INV = n(b["INVENTORY"])/YI; CASH = n(b["MONETARYFUNDS"])/YI; TFA = n(b["TRADE_FINASSET_NOTFVTPL"])/YI
AR = n(b["ACCOUNTS_RECE"])/YI
print(f"流动比 {CA/CL:.2f}  速动 {(CA-INV)/CL:.2f}  现金比 {(CASH+TFA)/CL*100:.1f}%")
print(f"货币+交易性 {CASH+TFA:.2f}  流动负债 {CL:.2f}")
print(f"应付票据账款 {n(b['NOTE_ACCOUNTS_PAYABLE'])/YI:.2f}  占比 {n(b['NOTE_ACCOUNTS_PAYABLE'])/n(b['TOTAL_ASSETS'])*100:.2f}%")
print(f"净现金 {(CASH+TFA-14.34):.2f}  每股 {(CASH+TFA-14.34)/12.7328:.2f}")
print(f"存货/营收(TTM) {INV/205.57*100:.2f}%  应收/营收 {AR/205.57*100:.2f}%")
print(f"固定/归母 {n(b['FIXED_ASSET'])/n(b['TOTAL_PARENT_EQUITY'])*100:.2f}%")
print(f"年初存货 {n(b0['INVENTORY'])/YI:.2f}  年初应收 {n(b0['ACCOUNTS_RECE'])/YI:.2f}  年初总资产 {n(b0['TOTAL_ASSETS'])/YI:.2f}")
print(f"年初负债 {n(b0['TOTAL_LIABILITIES'])/YI:.2f}  年初归母 {n(b0['TOTAL_PARENT_EQUITY'])/YI:.2f}")
print(f"年初股本 {n(b0['SHARE_CAPITAL'])/YI:.4f}  年初资本公积 {n(b0['CAPITAL_RESERVE'])/YI:.2f}  年初未分配 {n(b0['UNASSIGN_RPOFIT'])/YI:.2f}")
# 周转
cost_ttm = 109.1721 + 122.24*(1-0.3813) - 54.3641
print(f"TTM营业成本 {cost_ttm:.2f}")
print(f"存货周转 {((n(b0['INVENTORY'])/YI+INV)/2)/cost_ttm*365:.1f} 天")
print(f"应收周转 {((n(b0['ACCOUNTS_RECE'])/YI+AR)/2)/205.57*365:.1f} 天")
ap = n(b["NOTE_ACCOUNTS_PAYABLE"])/YI; ap0 = n(b0["NOTE_ACCOUNTS_PAYABLE"])/YI
print(f"应付周转 {((ap0+ap)/2)/cost_ttm*365:.1f} 天   CCC {( ((n(b0['INVENTORY'])/YI+INV)/2)/cost_ttm*365 + ((n(b0['ACCOUNTS_RECE'])/YI+AR)/2)/205.57*365 - ((ap0+ap)/2)/cost_ttm*365 ):.1f}")
# 分红
div2025 = 1.108*9.086 + 1.8*9.086
print(f"2025现金分红 {div2025:.2f} 亿  支付率 {div2025/31.71*100:.1f}%  股息率(市值) {div2025/860.61*100:.2f}%  折合每股 {div2025/12.7328:.3f} 元")
print(f"2026中报分红 {1.6*12.7328:.2f} 亿")
