# -*- coding: utf-8 -*-
"""工业富联 / 中际旭创 / 德业股份 —— 估值测算（原始数据单位：元，统一换算为亿元）"""
import json

D = json.load(open("_ana3.json", encoding="utf-8"))
YI = 1e8

def n(x):
    if x in (None, "", "-", "--", "—"):
        return 0.0
    try:
        return float(x)
    except Exception:
        return 0.0

def row(t, d):
    return t.get(d) or {}

def vv(t, d, k):          # 亿元
    return n(row(t, d).get(k)) / YI

def pc(t, d, k):          # 百分比原值
    return n(row(t, d).get(k))

def ttm(t, k):
    return vv(t, "2026-09-30", k) + vv(t, "2025-12-31", k) - vv(t, "2025-09-30", k)

def single(t, d, k):
    y, md = d[:4], d[5:]
    prev = {"03-31": None, "06-30": y + "-03-31", "09-30": y + "-06-30", "12-31": y + "-09-30"}[md]
    return vv(t, d, k) - (vv(t, prev, k) if prev else 0.0)

CFG = {
 "601138": dict(name="工业富联", price=45.00, mcap=8929.84, da_years=8,
                fcf={"悲观": ([240, 290, 330, 360, 380], .020, .110),
                     "中性": ([330, 400, 470, 530, 580], .025, .100),
                     "乐观": ([420, 520, 610, 690, 760], .030, .090)},
                ddm={"悲观": (1.10, 1.10, 1.10, .020, .105),
                     "中性": (1.50, 1.90, 2.10, .025, .095),
                     "乐观": (1.70, 2.30, 2.70, .030, .090)},
                np26=595, np27=800, np29=1150, rev26=13400),
 "300308": dict(name="中际旭创", price=553.00, mcap=6513.84, da_years=7,
                fcf={"悲观": ([150, 200, 240, 270, 290], .025, .105),
                     "中性": ([240, 320, 390, 440, 480], .030, .095),
                     "乐观": ([320, 430, 520, 590, 640], .030, .090)},
                ddm={"悲观": (3.00, 4.00, 4.50, .025, .105),
                     "中性": (4.00, 6.30, 7.50, .030, .095),
                     "乐观": (5.00, 8.00, 9.50, .030, .090)},
                np26=314, np27=500, np29=800, rev26=1025),
 "605117": dict(name="德业股份", price=67.59, mcap=860.61, da_years=9,
                fcf={"悲观": ([25, 30, 34, 37, 39], .025, .105),
                     "中性": ([38, 50, 60, 68, 74], .025, .095),
                     "乐观": ([50, 65, 78, 88, 95], .030, .090)},
                ddm={"悲观": (2.40, 2.60, 2.70, .025, .105),
                     "中性": (2.70, 3.30, 3.60, .025, .095),
                     "乐观": (2.90, 3.70, 4.10, .030, .090)},
                np26=57, np27=74, np29=110, rev26=192),
}

for code, c in CFG.items():
    s = D[code]
    M, BS, CF, INC = s["main"], s["bs"], s["cf"], s["inc"]
    price, mcap = c["price"], c["mcap"]
    sh = mcap / price
    print("=" * 88)
    print(f"{code} {c['name']}  价 {price}  市值 {mcap:.2f}亿  股本 {sh:.4f}亿股")

    rev_ttm = ttm(M, "TOTALOPERATEREVE"); np_ttm = ttm(M, "PARENTNETPROFIT")
    dnp_ttm = ttm(M, "KCFJCXSYJLR"); ocf_ttm = ttm(CF, "NETCASH_OPERATE")
    cap_ttm = ttm(CF, "CONSTRUCT_LONG_ASSET"); op_ttm = ttm(INC, "OPERATE_PROFIT")
    print(f"  TTM: 营收 {rev_ttm:.2f}  归母 {np_ttm:.2f}  扣非 {dnp_ttm:.2f}  OCF {ocf_ttm:.2f}  "
          f"capex {cap_ttm:.2f}  FCF {ocf_ttm-cap_ttm:.2f}")
    print(f"  PE(TTM) {mcap/np_ttm:.2f}x  扣非PE {mcap/dnp_ttm:.2f}x  PS {mcap/rev_ttm:.2f}x  "
          f"OCF/归母 {ocf_ttm/np_ttm*100:.1f}%  扣非/归母 {dnp_ttm/np_ttm*100:.1f}%")

    print("  年度历史（亿元）:")
    for y in ("2021-12-31", "2022-12-31", "2023-12-31", "2024-12-31", "2025-12-31"):
        print(f"    {y[:4]} 营收 {vv(M,y,'TOTALOPERATEREVE'):>9.2f} 归母 {vv(M,y,'PARENTNETPROFIT'):>8.2f} "
              f"扣非 {vv(M,y,'KCFJCXSYJLR'):>8.2f} 毛利 {pc(M,y,'XSMLL'):>5.2f}% ROE {pc(M,y,'ROEJQ'):>5.2f}% "
              f"OCF {vv(CF,y,'NETCASH_OPERATE'):>8.2f} capex {vv(CF,y,'CONSTRUCT_LONG_ASSET'):>7.2f} "
              f"FCF {vv(CF,y,'NETCASH_OPERATE')-vv(CF,y,'CONSTRUCT_LONG_ASSET'):>8.2f}")

    print("  单季（亿元）:")
    for d in ("2025-06-30", "2025-09-30", "2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30"):
        print(f"    {d} 营收 {single(M,d,'TOTALOPERATEREVE'):>8.2f} 归母 {single(M,d,'PARENTNETPROFIT'):>7.2f} "
              f"扣非 {single(M,d,'KCFJCXSYJLR'):>7.2f}")

    ta = vv(BS, "2026-09-30", "TOTAL_ASSETS"); tl = vv(BS, "2026-09-30", "TOTAL_LIABILITIES")
    eq = vv(BS, "2026-09-30", "TOTAL_PARENT_EQUITY"); mi = vv(BS, "2026-09-30", "MINORITY_EQUITY")
    cash = vv(BS, "2026-09-30", "MONETARYFUNDS"); tfa = vv(BS, "2026-09-30", "TRADE_FINASSET_NOTFVTPL")
    debt = sum(vv(BS, "2026-09-30", k) for k in ("SHORT_LOAN", "LONG_LOAN", "NONCURRENT_LIAB_1YEAR",
                                                 "BOND_PAYABLE", "LEASE_LIAB"))
    fixed = vv(BS, "2026-09-30", "FIXED_ASSET"); cip = vv(BS, "2026-09-30", "CIP")
    ar = vv(BS, "2026-09-30", "ACCOUNTS_RECE"); inv = vv(BS, "2026-09-30", "INVENTORY")
    ap = vv(BS, "2026-09-30", "NOTE_ACCOUNTS_PAYABLE")
    ca = vv(BS, "2026-09-30", "TOTAL_CURRENT_ASSETS"); cl = vv(BS, "2026-09-30", "TOTAL_CURRENT_LIAB")
    print(f"  总资产 {ta:.2f}  负债 {tl:.2f}（{tl/ta*100:.2f}%）  归母 {eq:.2f}  少数 {mi:.2f}")
    print(f"  货币 {cash:.2f}  交易性 {tfa:.2f}  有息负债 {debt:.2f}（{debt/ta*100:.2f}%）  净现金 {cash+tfa-debt:.2f}")
    print(f"  固定 {fixed:.2f}（占归母 {fixed/eq*100:.1f}%）  在建 {cip:.2f}  应收 {ar:.2f}（占TTM营收 {ar/rev_ttm*100:.2f}%）")
    print(f"  存货 {inv:.2f}（占TTM营收 {inv/rev_ttm*100:.2f}%）  应付票据账款 {ap:.2f}  流动比 {ca/cl:.2f}")

    da = fixed / c["da_years"]
    ebitda = op_ttm + da
    ev = mcap + debt - cash - tfa
    print(f"  D&A 估算 {da:.2f}（固定/{c['da_years']}年）  营业利润TTM {op_ttm:.2f}  EBITDA≈{ebitda:.2f}")
    print(f"  EV {ev:.2f}  EV/EBITDA {ev/ebitda:.2f}x  EV/营收 {ev/rev_ttm:.2f}x")

    bps = eq / sh
    roe_y = np_ttm / eq * 100
    roe_ann = pc(M, "2026-09-30", "ROEJQ")
    print(f"  BPS {bps:.3f}  PB {price/bps:.2f}x  ROE(TTM/期末) {roe_y:.2f}%  9M加权ROE {roe_ann:.2f}%（年化 {roe_ann*4/3:.2f}%）")

    print("  分红历史:")
    div = s["div"]; byy = {}
    for x in div:
        y = str(x.get("date"))[:4]
        byy[y] = byy.get(y, 0) + n(x.get("bonus")) / 10
    for y in sorted(byy):
        print(f"    {y} 合计 {byy[y]:.3f} 元/股  除息 {[x['exdiv'] for x in div if str(x['date'])[:4]==y]}")
    eps25 = vv(M, "2025-12-31", "PARENTNETPROFIT") / sh
    payout25 = byy.get("2025", 0) / eps25 if eps25 else 0
    print(f"    2025 EPS {eps25:.3f}  支付率 {payout25*100:.1f}%  股息率(2025) {byy.get('2025',0)/price*100:.2f}%")

    pe_ttm = mcap / np_ttm
    N = 0.50 / payout25 if payout25 else 2.0
    print(f"    PR: 支付率 {payout25*100:.1f}% → N={N:.2f}  PE={pe_ttm:.2f}  ROE={roe_y:.2f} → PR={N*pe_ttm/roe_y:.2f}")
    if ocf_ttm > 0:
        print(f"    PCF(市值/OCF TTM) {mcap/ocf_ttm:.2f}x   PCF(市值/FCF TTM) {mcap/(ocf_ttm-cap_ttm):.2f}x")

    usable = cash + tfa + ar + inv + fixed + cip
    print(f"    营运资产价 = ({usable:.2f} - {tl:.2f}) / {sh:.2f} = {(usable-tl)/sh:.2f} 元")

    print("  DCF（显性 FCF 2027-2031 + 终值）:")
    netcash = cash + tfa - debt
    for lab, (path, gt, w) in c["fcf"].items():
        pv = sum(f / (1 + w) ** (i + 1) for i, f in enumerate(path))
        tv = path[-1] * (1 + gt) / (w - gt) / (1 + w) ** 5
        eqv = pv + tv + netcash
        print(f"    {lab}: 显性PV {pv:.0f}  终值PV {tv:.0f}  EV {pv+tv:.0f}  权益 {eqv:.0f}  → {eqv/sh:.2f} 元 "
              f"(g={gt:.1%}, W={w:.0%})")
    path = c["fcf"]["中性"][0]
    print("    敏感性（每股元；行 WACC / 列 g）:")
    gts = [.015, .020, .025, .030, .035]
    print("        " + "".join(f"{g:>9.1%}" for g in gts))
    for w in (.085, .095, .105, .115):
        o = []
        for gt in gts:
            pv = sum(f / (1 + w) ** (i + 1) for i, f in enumerate(path))
            tv = path[-1] * (1 + gt) / (w - gt) / (1 + w) ** 5
            o.append((pv + tv + netcash) / sh)
        print(f"      {w:.1%}" + "".join(f"{x:>9.2f}" for x in o))

    print("  DDM（两阶段）:")
    for lab, (d1, d2, d3, gt, r) in c["ddm"].items():
        val = d1/(1+r) + d2/(1+r)**2 + d3/(1+r)**3 + d3*(1+gt)/(r-gt)/(1+r)**3
        print(f"    {lab}: D1 {d1} D2 {d2} D3 {d3} g {gt:.1%} r {r:.1%} → {val:.2f} 元")
    d0 = byy.get("2025", 0); gs, gl, H, r = .05, .025, 5, .095
    hv = d0*(1+gl)/(r-gl) + d0*H*(gs-gl)/(r-gl)
    print(f"    H 模型(D0 {d0:.2f}, gS 5%→gL 2.5%, H=5, r 9.5%) → {hv:.2f} 元")

    eps26, eps27 = c["np26"]/sh, c["np27"]/sh
    cagr = (c["np29"]/c["np26"])**(1/3) - 1
    print(f"  预测: 2026E 归母 {c['np26']} EPS {eps26:.3f} | 2027E {c['np27']} EPS {eps27:.3f} | 营收26E {c['rev26']}")
    for pe in (10, 15, 18, 20, 25, 30):
        print(f"    PE {pe}x → 2026E {eps26*pe:.2f} 元 / 2027E {eps27*pe:.2f} 元")
    print(f"  2026E→2029E CAGR {cagr*100:.1f}%  |  PEG(TTM PE) {pe_ttm/(cagr*100):.2f}  "
          f"PEG(2026E PE) {(mcap/c['np26'])/(cagr*100):.2f}")
    for roe_use in (roe_y, roe_ann*4/3):
        for gg, rr in ((.025, .095), (.030, .100)):
            pbj = (roe_use/100 - gg) / (rr - gg)
            print(f"    PB公式 ROE {roe_use:.2f}% g {gg:.1%} r {rr:.1%} → {pbj:.2f}x（{pbj*bps:.2f} 元）")
    print(f"  PS: TTM {mcap/rev_ttm:.2f}x | 2026E {mcap/c['rev26']:.2f}x | 2026E 0.8/1.0/1.2x → "
          f"{c['rev26']*0.8/sh:.2f}/{c['rev26']*1.0/sh:.2f}/{c['rev26']*1.2/sh:.2f} 元")

print("=" * 88)
print("SOTP 601138 工业富联")
sh = 8929.84 / 45.00
seg = [("云计算（AI 服务器+通用服务器）", 8900, .037, 18),
       ("通信及移动网络设备", 4400, .056, 14),
       ("工业互联网+精密工具", 100, .080, 30)]
tot = 0
for nm_, rev, nmp, pe in seg:
    npf = rev * nmp; val = npf * pe; tot += val
    print(f"  {nm_}: 收入 {rev} 亿  净利率 {nmp:.1%}  净利 {npf:.1f} 亿  PE {pe}x  → {val:.0f} 亿")
netcash = 979.12 + 2.32 - (1229.48 + 16.49 + 37.93)
print(f"  减：净债务 {netcash:.0f} 亿")
print(f"  合计 {tot+netcash:.0f} 亿 → 每股 {(tot+netcash)/sh:.2f} 元")
