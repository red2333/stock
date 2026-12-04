# -*- coding: utf-8 -*-
"""中远海控 601919 估值测算 v2（单位统一为亿元）"""
import json

D = json.load(open("_hc.json", encoding="utf-8"))
M, BS, CF, INC = D["main"], D["bs"], D["cf"], D["inc"]

def n(x):
    try:
        if x in (None, "", "-", "--", "—"):
            return 0.0
        return float(x)
    except Exception:
        return 0.0

Y = 1e8
PRICE = 18.12
SH = 152.1832          # 亿股
MC = PRICE * SH        # 亿元

def g(dd, d, k):
    return n((dd.get(d) or {}).get(k)) / Y      # 亿元

def ttm(dd, k):
    return g(dd, "2026-09-30", k) + g(dd, "2025-12-31", k) - g(dd, "2025-09-30", k)

rev, npat, dnp = ttm(M, "TOTALOPERATEREVE"), ttm(M, "PARENTNETPROFIT"), ttm(M, "KCFJCXSYJLR")
ocf, capex = ttm(CF, "NETCASH_OPERATE"), ttm(CF, "CONSTRUCT_LONG_ASSET")
print("【TTM】营收 %.1f 归母 %.1f 扣非 %.1f OCF %.1f capex %.1f FCF %.1f"
      % (rev, npat, dnp, ocf, capex, ocf - capex))
print("PE(归母TTM) %.2fx  PE(扣非TTM) %.2fx  PS %.2fx  PCF %.2fx  FCF收益率 %.2f%%"
      % (MC / npat, MC / dnp, MC / rev, MC / ocf, (ocf - capex) / MC * 100))

cur = "2026-09-30"
ta, cash, tfa = g(BS, cur, "TOTAL_ASSETS"), g(BS, cur, "MONETARYFUNDS"), g(BS, cur, "TRADE_FINASSET_NOTFVTPL")
debt = sum(g(BS, cur, k) for k in ("SHORT_LOAN", "LONG_LOAN", "NONCURRENT_LIAB_1YEAR", "BOND_PAYABLE"))
lease, tl, cl, ca = g(BS, cur, "LEASE_LIAB"), g(BS, cur, "TOTAL_LIABILITIES"), \
    g(BS, cur, "TOTAL_CURRENT_LIAB"), g(BS, cur, "TOTAL_CURRENT_ASSETS")
peq, mi, fa, ru = g(BS, cur, "TOTAL_PARENT_EQUITY"), g(BS, cur, "MINORITY_EQUITY"), \
    g(BS, cur, "FIXED_ASSET"), g(BS, cur, "USERIGHT_ASSET")
lti, ar, inv = g(BS, cur, "LONG_EQUITY_INVEST"), g(BS, cur, "ACCOUNTS_RECE"), g(BS, cur, "INVENTORY")
cip, ia = g(BS, cur, "CIP"), g(BS, cur, "INTANGIBLE_ASSET")
netcash = cash + tfa - debt - lease
EV = MC + debt + lease - cash - tfa
print("【结构】货币 %.1f 有息负债(含租赁) %.1f 净现金 %.1f(%.2f元/股) EV %.1f 流动比 %.2f 现金/流负 %.2f"
      % (cash, debt + lease, netcash, netcash / SH, EV, ca / cl, cash / cl))
print("有息负债率 %.2f%%(不含租赁 %.2f%%)  资产负债率 %.2f%%  固资占归母净资产 %.1f%%"
      % ((debt + lease) / ta * 100, debt / ta * 100, tl / ta * 100, fa / peq * 100))
print("应收占营收 %.2f%%  存货占营收 %.2f%%  少数权益 %.1f(占归母 %.1f%%)"
      % (ar / rev * 100, inv / rev * 100, mi, mi / peq * 100))

da = fa / 22 + ru / 10
op_ttm = ttm(INC, "OPERATE_PROFIT")
ebitda = op_ttm + da
print("D&A估算 %.1f 营业利润TTM %.1f EBITDA %.1f EV/EBITDA %.2fx  EV/营收 %.2fx"
      % (da, op_ttm, ebitda, EV / ebitda, EV / rev))
print("投资收益 %.1f 占利润总额 %.1f%%"
      % (g(INC, cur, "INVEST_INCOME"), g(INC, cur, "INVEST_INCOME") / g(INC, cur, "TOTAL_PROFIT") * 100))

def seg_gm(a, b):
    r1, c1, r0, c0 = g(INC, a, "TOTAL_OPERATE_INCOME"), g(INC, a, "OPERATE_COST"), \
        g(INC, b, "TOTAL_OPERATE_INCOME"), g(INC, b, "OPERATE_COST")
    return (r1 - r0 - c1 + c0) / (r1 - r0) * 100

print("单季毛利率 Q3 %.2f%% Q2 %.2f%% Q1 %.2f%%" % (seg_gm("2026-09-30", "2026-06-30"),
                                                   seg_gm("2026-06-30", "2026-03-31"),
                                                   seg_gm("2026-03-31", "2025-12-31")))

# ---------- DCF：显性 5 年 FCF 路径 + 终值 ----------
PATHS = {
    "悲观": ([170, 150, 150, 160, 170], 0.020, 0.105),
    "中性": ([200, 190, 200, 215, 225], 0.025, 0.095),
    "乐观": ([220, 235, 250, 265, 280], 0.025, 0.090),
}
print("\n【DCF】显性期 2027-2031 FCF 路径（亿元），终值按永续增长")
dcf_res = {}
for lab, (path, gt, w) in PATHS.items():
    pv = sum(f / (1 + w) ** (i + 1) for i, f in enumerate(path))
    tv = path[-1] * (1 + gt) / (w - gt)
    pvtv = tv / (1 + w) ** 5
    ev = pv + pvtv
    eq = ev + netcash
    dcf_res[lab] = eq / SH
    print("  %s: 显性PV %.0f + 终值PV %.0f = EV %.0f → 权益 %.0f → 每股 %.2f 元 (WACC %.1f%% g %.1f%%)"
          % (lab, pv, pvtv, ev, eq, eq / SH, w * 100, gt * 100))
print("  敏感性：每股（行 WACC / 列 永续 g，中性 FCF 路径）")
gts = [0.015, 0.02, 0.025, 0.03, 0.035]
print("        " + "".join("%9.2f%%" % (x * 100) for x in gts))
for w in (0.085, 0.095, 0.105, 0.115):
    row = []
    for gt in gts:
        path = PATHS["中性"][0]
        pv = sum(f / (1 + w) ** (i + 1) for i, f in enumerate(path))
        tv = path[-1] * (1 + gt) / (w - gt) / (1 + w) ** 5
        row.append((pv + tv + netcash) / SH)
    print("  %.1f%% " % (w * 100) + "".join("%10.2f" % x for x in row))

# ---------- DDM ----------
print("\n【DDM】年度每股股利（元/股）")
dy = {}
for r in D["div"]:
    dy[r["date"][:4]] = dy.get(r["date"][:4], 0) + r["bonus"] / 10
for k in ("2026", "2025", "2024", "2023", "2022", "2021"):
    print("  %s: %.2f" % (k, dy.get(k, 0)))
ddm = {}
for lab, (d1, d2, d3, gt, r) in {
    "悲观": (1.10, 0.90, 0.90, 0.020, 0.100),
    "中性": (1.30, 1.20, 1.20, 0.020, 0.095),
    "乐观": (1.45, 1.40, 1.40, 0.025, 0.090),
}.items():
    v = d1 / (1 + r) + d2 / (1 + r) ** 2 + d3 / (1 + r) ** 3
    v += d3 * (1 + gt) / (r - gt) / (1 + r) ** 3
    ddm[lab] = v
    print("  %s: 每股 %.2f 元 (D1 %.2f/D2 %.2f/D3 %.2f g %.1f%% r %.1f%%)"
          % (lab, v, d1, d2, d3, gt * 100, r * 100))
v_h = 1.40 * 1.02 / 0.075 + 1.40 * 5 * 0.03 / 0.075
print(f"  H 模型(gS 5%→gL 2%, H=5, r=9.5%): 每股 {v_h:.2f} 元")

# ---------- 相对估值 ----------
print("\n【相对估值】")
eps_ttm = npat / SH
for lab, e in [("TTM", eps_ttm), ("2026E 425亿", 425 / SH), ("2027E 285亿", 285 / SH),
               ("中周期 320亿", 320 / SH)]:
    print("  %-12s EPS %.3f → PE 6x %.2f | 8x %.2f | 10x %.2f | 12x %.2f"
          % (lab, e, e * 6, e * 8, e * 10, e * 12))
bps = 15.876
print("  BPS %.3f → PB 1.0x %.2f | 1.2x %.2f | 1.4x %.2f | 1.55x(10年中位) %.2f"
      % (bps, bps, bps * 1.2, bps * 1.4, bps * 1.55))
print("  每股收入 %.2f → PS 0.8x %.2f | 1.0x %.2f" % (rev / SH, rev / SH * 0.8, rev / SH * 1.0))

# ---------- SOTP ----------
print("\n【SOTP】")
rows = [
    ("集运业务（中周期净利 280亿）", 6.0, 7.0, "PE"),
    ("码头业务（2026E 净利 30亿）", 12, 14, "PE"),
]
tot_lo = tot_mid = tot_hi = 0
for lab, pe_lo, pe_hi, _ in rows:
    np_seg = 280 if "集运" in lab else 30
    lo, hi = np_seg * pe_lo, np_seg * pe_hi
    mid = (lo + hi) / 2
    tot_lo += lo; tot_mid += mid; tot_hi += hi
    print("  %-28s PE %.1f-%.1fx → %.0f ~ %.0f 亿（中枢 %.0f）" % (lab, pe_lo, pe_hi, lo, hi, mid))
print("  长期股权投资 %.0f 亿 → 0.85x/0.95x/1.05x = %.0f/%.0f/%.0f 亿（战略持股给流动性折价）"
      % (lti, lti * .85, lti * .95, lti * 1.05))
print("  净现金加回 %.0f 亿" % netcash)
tot_lo += lti * .85 + netcash; tot_mid += lti * .95 + netcash; tot_hi += lti * 1.05 + netcash
print("  合计 %.0f ~ %.0f 亿（中枢 %.0f）→ 每股 %.2f ~ %.2f 元（中枢 %.2f）"
      % (tot_lo, tot_hi, tot_mid, tot_lo / SH, tot_hi / SH, tot_mid / SH))

# ---------- 特色 ----------
print("\n【特色指标】")
pay = 1.00 / eps_ttm
print("  支付率(2025) %.1f%% → N=%.2f  PR=%.2f" % (pay * 100, 0.5 / pay, (0.5 / pay) * (MC / npat) / 12.74))
print("  PCF %.2fx   预估股息率(2026E 1.40) %.2f%%" % (MC / ocf, 1.40 / PRICE * 100))
usable = cash + tfa + ar + inv + lti + fa + cip + ia + ru
print("  营运资产价 = (%.0f - %.0f)/%.2f = %.2f 元" % (usable, tl, SH, (usable - tl) / SH))
print("  扣非/归母 %.1f%%  OCF/归母 %.1f%%" % (dnp / npat * 100, ocf / npat * 100))
