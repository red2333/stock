# -*- coding: utf-8 -*-
"""中科仪：单季拆分 / DCF敏感性 / 分红记录 / 可比公司"""
import json, sys, io, urllib.request, urllib.parse
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0"}
API = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

def dc(report, filt, ps=10, sort="REPORT_DATE", st=-1):
    q = urllib.parse.urlencode({"reportName": report, "columns": "ALL", "pageSize": ps,
                                "pageNumber": 1, "filter": filt, "sortColumns": sort,
                                "sortTypes": st, "source": "HSF10", "client": "PC"})
    try:
        req = urllib.request.Request(f"{API}?{q}", headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            return (json.loads(r.read().decode("utf-8")).get("result") or {}).get("data") or []
    except Exception as e:
        print("   ERR", e)
        return []

print("【分红记录】")
for r in dc("RPT_SHAREBONUS_DET", '(SECURITY_CODE="920186")', ps=10, sort="REPORT_DATE"):
    print("  %s 每股股利 %s 派现总额 %s 股息率 %s 分红率 %s 除权除息日 %s" % (
        r.get("REPORT_DATE", "")[:10], r.get("PRETAX_BONUS_RMB"), r.get("DIVIDEND_RATIO"),
        r.get("DIVIDENT_RATIO"), r.get("BONUS_RATIO"), r.get("EX_DIVIDEND_DATE")))

print("\n【单季拆分 2026】")
Q = {  # 报告期: 营收, 营业成本, 归母, 扣非, 公允价值, 投资收益, 营业利润
    "2026-09-30": (10.19, 7.21, 12.62, 1.14, 11.75, 1.69, 14.66),
    "2026-06-30": (6.23, 4.48, 18.39, 0.61, 19.56, 1.29, 21.52),
    "2026-03-31": (2.56, 1.75, 1.72, 0.27, 1.66, 0.00, 1.98),
    "2025-09-30": (8.45, 6.07, 5.49, 0.79, 4.63, 0.03, 6.13),
    "2025-06-30": (5.74, 4.13, 1.38, 0.63, 0.05, 0.03, 1.35),
    "2025-03-31": (1.84, 1.36, 0.17, -0.02, 0.15, 0.00, 0.13),
}
def qget(k): return Q[k]
q1, q2, q3 = qget("2026-03-31"), qget("2026-06-30"), qget("2026-09-30")
y1, y2, y3 = qget("2025-03-31"), qget("2025-06-30"), qget("2025-09-30")
rows = []
for i, (c, p) in enumerate(zip([q1, q2, q3], [None, q1, q2])):
    single = [c[j] - (p[j] if p else 0) for j in range(7)]
    rows.append(single)
prev = [None, None, None]
yr = []
for i, (c, p) in enumerate(zip([y1, y2, y3], [None, y1, y2])):
    single = [c[j] - (p[j] if p else 0) for j in range(7)]
    yr.append(single)
print("  季度 | 营收(亿) | 同比 | 归母(亿) | 扣非(亿) | 公允价值(亿) | 投资收益(亿) | 营业利润(亿)")
for i in range(3):
    r, s = rows[i], yr[i]
    print("  2026Q%d | %6.2f | %+7.1f%% | %7.2f | %6.2f | %8.2f | %5.2f | %7.2f" % (
        i + 1, r[0], (r[0] / s[0] - 1) * 100 if s[0] else 0, r[2], r[3], r[4], r[5], r[6]))

print("\n【DCF 敏感性】FCF0=1.0亿, g1=15%(3y), g2=10%(2y), g=2.5%, WACC=10%, 净现金=+7.74亿, 股本2.2384亿")
def dcf(fcf0, g1, n1, g2, n2, wacc, g, shares, netdebt):
    fcf, pv = fcf0, 0.0
    for t in range(1, n1 + 1):
        fcf *= (1 + g1); pv += fcf / (1 + wacc) ** t
    for t in range(n1 + 1, n1 + n2 + 1):
        fcf *= (1 + g2); pv += fcf / (1 + wacc) ** t
    tv = fcf * (1 + g) / (wacc - g)
    pv += tv / (1 + wacc) ** (n1 + n2)
    return (pv - netdebt) / shares
print("        g=2.0%   g=2.5%   g=3.0%")
for w in (0.09, 0.10, 0.11):
    print("  WACC %.0f%%" % (w * 100) + "".join("  %7.1f" % dcf(1.0, 0.15, 3, 0.10, 2, w, g, 2.2384, -7.74)
                                                for g in (0.02, 0.025, 0.03)))

print("\n【扣非PE / 隐含经营估值】")
mc, eq, ttm_kf, e26 = 122.44, 44.28, 1.38, 1.70
cash, fin, other, debt = 9.05, 24.74, 8.22, 1.56
print("  扣非PE-TTM = %.1fx | 扣非PE(2026E) = %.1fx | 表观PE = %.2fx" % (mc / ttm_kf, mc / e26, mc / 16.83))
print("  金融类资产 = %.2f亿(交易性%.2f+其他流动7.73+其他非流动金融0.49) 占净资产 %.0f%%" % (
    fin + other, fin, (fin + other) / eq * 100))
print("  隐含主业估值 = 市值 - 金融资产净额 - 净现金 = %.2f亿 → 扣非PE %.1fx" % (
    mc - (fin + other - 3.48) - (cash - debt), (mc - (fin + other - 3.48) - (cash - debt)) / e26))
print("  合理PB((ROE-g)/(r-g)): ROE=3.8%%,g=2.5%%,r=10%% → %.2fx" % ((0.038 - 0.025) / (0.10 - 0.025)))
