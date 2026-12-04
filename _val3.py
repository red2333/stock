# -*- coding: utf-8 -*-
"""折旧摊销 + 综合估值计算（三家公司）"""
import json
import sys
import io
import urllib.request
import urllib.parse

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0"}
API = "https://datacenter.eastmoney.com/securities/api/data/v1/get"


def dc(report, filt, ps=3, sort="REPORT_DATE", st=-1):
    q = urllib.parse.urlencode({"reportName": report, "columns": "ALL", "pageSize": ps,
                                "pageNumber": 1, "filter": filt, "sortColumns": sort,
                                "sortTypes": st, "source": "HSF10", "client": "PC"})
    try:
        req = urllib.request.Request(f"{API}?{q}", headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            return (json.loads(r.read().decode("utf-8")).get("result") or {}).get("data") or []
    except Exception as e:
        print(f"   ERR {e}")
        return []


print("=" * 60, "\n折旧摊销（2025年报，现金流量表附注）")
FOR = [("688072", "688072.SH", "拓荆科技"), ("300394", "300394.SZ", "天孚通信"), ("920186", "920186.BJ", "中科仪")]
DA = {}
for code, sec, nm in FOR:
    rows = dc("RPT_F10_FINANCE_GCASHFLOW", f'(SECUCODE="{sec}")(REPORT_DATE=\'2025-12-31\')', ps=1)
    if rows:
        r = rows[0]
        keys = ["FA_IR_DEPR", "IA_AMORTIZE", "LPE_AMORTIZE", "LONG_PREPAID_AMORTIZE",
                "CW_FIXED_ASSET", "CW_INTANGIBLE_ASSET", "CW_OTHER", "ASSET_IMPAIRMENT",
                "CREDIT_IMPAIRMENT", "OP_PROFIT", "DEPR_FA_COGA_DPBA"]
        vals = {k: (float(r[k]) if isinstance(r.get(k), (int, float)) else None)
                for k in keys if k in r and r.get(k) is not None}
        print(f"  {nm}: " + ", ".join(f"{k}={v/1e8:.2f}亿" if v else f"{k}=0" for k, v in vals.items()))
        dep = sum(v or 0 for k, v in vals.items() if k in ("FA_IR_DEPR", "IA_AMORTIZE", "LPE_AMORTIZE", "LONG_PREPAID_AMORTIZE"))
        DA[code] = dep / 1e8
print(f"\n  合计折旧摊销: {DA}")

# ================= 估值计算 =================
def dcf(fcf0, g1, n1, g2, n2, wacc, g_term, shares, net_debt, ncf_adj=0):
    """两阶段FCF折现，返回每股价值"""
    fcf = fcf0
    pv = 0.0
    for t in range(1, n1 + 1):
        fcf = fcf * (1 + g1)
        pv += fcf / (1 + wacc) ** t
    last = fcf
    for t in range(n1 + 1, n1 + n2 + 1):
        last = last * (1 + g2)
        pv += last / (1 + wacc) ** t
    tv = last * (1 + g_term) / (wacc - g_term)
    pv += tv / (1 + wacc) ** (n1 + n2)
    ev = pv + ncf_adj
    equity = ev - net_debt
    return equity / shares  # 元/股


def show_dcf(name, fcf0, g1, n1, g2, n2, wacc, g, shares, net_debt, adj=0):
    base = dcf(fcf0, g1, n1, g2, n2, wacc, g, shares, net_debt, adj)
    print(f"\n  【{name}】2026E FCF={fcf0:.1f}亿 净债务={net_debt:+.1f}亿 股本={shares:.4f}亿股 → 每股 {base:.1f} 元")
    print(f"    敏感性（行=WACC，列=永续增长率g）:")
    print("           " + "".join(f"{gx:>9.1%}" for gx in [g - .005, g, g + .005]))
    for w in [wacc - .01, wacc, wacc + .01]:
        row = "".join(f"{dcf(fcf0, g1, n1, g2, n2, w, gx, shares, net_debt, adj):>9.1f}" for gx in [g - .005, g, g + .005])
        print(f"    {w:5.1%} {row}")
    return base


print("\n" + "=" * 60, "\n一、DCF（自由现金流折现）")
# 拓荆：扣非净利13.3亿，FCF按55%转化=7.3亿；现金75.4+金融资产11.5+18.5+6.2=111.6，有息13.3 → 净现金约98亿(金融资产按70%计)
d1 = show_dcf("拓荆科技", 7.3, 0.25, 3, 0.15, 2, 0.10, 0.03, 2.9217, -98.0)
# 天孚：归母28.8亿，FCF转化70%=20.2亿；现金26.6-有息0.02 → 净现金26.6
d2 = show_dcf("天孚通信", 20.2, 0.22, 3, 0.12, 2, 0.10, 0.03, 10.9083, -26.6)
# 中科仪：扣非1.7亿，FCF=1.0亿；净现金=货币9.05-长贷1.31=7.74（金融资产24.7单独用SOTP计）
d3 = show_dcf("中科仪", 1.0, 0.15, 3, 0.10, 2, 0.10, 0.025, 2.2384, -7.74)

print("\n" + "=" * 60, "\n二、PE / PB / PEG / PS / EV_EBITDA")
DATA = [
    # name, 价, 股本, 市值, 2026E净利(扣非), TTM净利(归母推算), 净资产(归母), 营收2026E, EBITDA2026E, 2027E净利, 2028E净利
    ("拓荆科技", 407.73, 2.9217, 1191.28, 13.3, 28.0, 138.20, 77.0, 13.3 + 5.90 + DA.get("688072", 0), 19.5, 24.5),
    ("天孚通信", 148.00, 10.9083, 1614.42, 28.5, 26.1, 65.80, 66.0, 28.8 + DA.get("300394", 0), 35.0, 41.0),
    ("中科仪", 54.70, 2.2384, 122.44, 1.70, 1.38, 44.28, 15.0, 1.7 + DA.get("920186", 0), 2.0, 2.3),
]
for nm, px, sh, mc, e26, ttm, eq, rev26, ebitda, e27, e28 in DATA:
    g2y = ((e28 / e26) ** 0.5 - 1) * 100
    out = {
        "PE(2026E扣非)": mc / e26,
        "PEG(2年CAGR)": (mc / e26) / g2y,
        "PB": mc / eq,
        "PS": mc / rev26,
        "EV/EBITDA": (mc + 0 - 0) / ebitda if ebitda > 0 else None,
    }
    print(f"\n  【{nm}】2026E扣非净利 {e26:.2f}亿 | 27-28E CAGR {g2y:.1f}% | 净资产 {eq:.1f}亿")
    for k, v in out.items():
        if v:
            print(f"    {k:16s} {v:8.1f}")
    # 市赚率 PR = N × PE / ROE / 100
    roe = e26 / eq * 100
    print(f"    2026E扣非ROE {roe:.1f}%")

print("\n" + "=" * 60, "\n三、合理PB（(ROE-g)/(r-g)） & 三阶段")
for nm, roe, r, g in [("拓荆", 10.0, 0.10, 0.03), ("天孚", 43.0, 0.10, 0.03), ("中科仪", 3.8, 0.10, 0.025)]:
    pb = (roe / 100 - g) / (r - g)
    print(f"  {nm}: ROE={roe}% → 合理PB {pb:.2f}x")
