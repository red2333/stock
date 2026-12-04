# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana11.json", encoding="utf-8"))
YI = 1e8
def n(x):
    if x in (None, "", "-", "--", "—"): return 0.0
    try: return float(x)
    except: return 0.0
def row(t, d): return t.get(d) or {}
def vv(t, d, k): return n(row(t, d).get(k)) / YI
def pc(t, d, k): return n(row(t, d).get(k))
def ttm(t, k): return vv(t, "2026-09-30", k) + vv(t, "2025-12-31", k) - vv(t, "2025-09-30", k)
def single(t, d, k):
    y, md = d[:4], d[5:]
    prev = {"03-31": None, "06-30": y+"-03-31", "09-30": y+"-06-30", "12-31": y+"-09-30"}[md]
    return vv(t, d, k) - (vv(t, prev, k) if prev else 0.0)

CODES = ["601872", "000672", "603726"]
for code in CODES:
    s = D[code]
    M, BS, CF, INC = s["main"], s["bs"], s["cf"], s["inc"]
    q = s["quote"]; ks = s["klines"]
    price = n(q.get("f2")); mcap = n(q.get("f20"))/YI; sh = mcap/price if price else 0
    print("="*100)
    print(f"{code} {s['name']} 价{price} 市值{mcap:.2f}亿 股本{sh:.4f}亿股 换手{q.get('f8')}% 动态PE{q.get('f9')} PB{q.get('f23')}")
    rev = ttm(M,"TOTALOPERATEREVE"); npf = ttm(M,"PARENTNETPROFIT"); dnp = ttm(M,"KCFJCXSYJLR")
    ocf = ttm(CF,"NETCASH_OPERATE"); cap = ttm(CF,"CONSTRUCT_LONG_ASSET"); op = ttm(INC,"OPERATE_PROFIT")
    print(f"  TTM 营收{rev:.2f} 归母{npf:.2f} 扣非{dnp:.2f} OCF{ocf:.2f} capex{cap:.2f} FCF{ocf-cap:.2f}")
    print(f"  PE{mcap/npf:.2f}x 扣非PE{mcap/dnp:.2f}x PS{mcap/rev:.2f}x PCF{mcap/ocf:.2f}x OCF/归母{ocf/npf*100:.1f}%")
    print("  年度 营收/归母/扣非/毛利%/ROE%/OCF/capex:")
    for y in ("2020-12-31","2021-12-31","2022-12-31","2023-12-31","2024-12-31","2025-12-31"):
        if y in M:
            print(f"    {y[:4]}  {vv(M,y,'TOTALOPERATEREVE'):>10.2f} {vv(M,y,'PARENTNETPROFIT'):>9.2f} {vv(M,y,'KCFJCXSYJLR'):>9.2f} "
                  f"{pc(M,y,'XSMLL'):>6.2f}% {pc(M,y,'ROEJQ'):>6.2f}% {vv(CF,y,'NETCASH_OPERATE'):>9.2f} {vv(CF,y,'CONSTRUCT_LONG_ASSET'):>8.2f}")
    print("  9M2026 营收%.2f 归母%.2f 扣非%.2f 毛利%.2f%% 净利率%.2f%% ROE%.2f%% EPS%.3f BPS%.3f" % (
        vv(M,"2026-09-30","TOTALOPERATEREVE"), vv(M,"2026-09-30","PARENTNETPROFIT"),
        vv(M,"2026-09-30","KCFJCXSYJLR"), pc(M,"2026-09-30","XSMLL"), pc(M,"2026-09-30","XSJLL"),
        pc(M,"2026-09-30","ROEJQ"), n(row(M,"2026-09-30").get("EPSJB")), n(row(M,"2026-09-30").get("BPS")))
    print("  单季 营收/归母/扣非/毛利%:")