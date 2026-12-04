# -*- coding: utf-8 -*-
import json

d = json.load(open("_mag_data.json", encoding="utf-8"))
q = json.load(open("_mag_quote.json", encoding="utf-8"))

def find(fin, date):
    for r in fin:
        if r["REPORT_DATE"][:10] == date:
            return r
    return {}

rows = []
for c, v in d.items():
    fin = v["fin"]; r26 = find(fin, "2026-09-30"); r25 = find(fin, "2025-12-31")
    r25q3 = find(fin, "2025-09-30"); r24 = find(fin, "2024-12-31"); r23 = find(fin, "2023-12-31")
    org = v["org"][0] if v["org"] else {}
    qq = q.get(c, {})
    price = qq.get("f43") if isinstance(qq.get("f43"), (int, float)) else None
    mcap = (qq.get("f116") or 0) / 1e8
    pb = qq.get("f167"); pe_ttm = qq.get("f164")
    np26 = (r26.get("PARENTNETPROFIT") or 0) / 1e8
    np25 = (r25.get("PARENTNETPROFIT") or 0) / 1e8
    np25q3 = (r25q3.get("PARENTNETPROFIT") or 0) / 1e8
    ttm = np26 + np25 - np25q3
    np26e = np26 * 4 / 3
    dps25 = 0.0; dps26i = 0.0
    for x in v["div"]:
        rd = x["REPORT_DATE"][:10]
        if rd.startswith("2025"): dps25 += (x.get("PRETAX_BONUS_RMB") or 0) / 10
        if rd == "2026-06-30": dps26i += (x.get("PRETAX_BONUS_RMB") or 0) / 10
    eps25 = r25.get("EPSJB") or 0
    rows.append({"code": c, "name": v["name"], "price": price, "mcap": mcap, "pb": pb, "pe_ttm": pe_ttm,
                 "pe26": (mcap / np26e) if np26e > 0 else None, "np23": (r23.get("PARENTNETPROFIT") or 0)/1e8,
                 "np24": (r24.get("PARENTNETPROFIT") or 0)/1e8, "np25": np25, "np26": np26, "np26e": np26e,
                 "rev26": (r26.get("TOTALOPERATEREVE") or 0)/1e8, "rev_yoy": r26.get("TOTALOPERATEREVETZ"),
                 "np_yoy": r26.get("PARENTNETPROFITTZ"), "q3_yoy": r26.get("DJD_DPNP_YOY"),
                 "roe25": r25.get("ROEJQ"), "roe26a": (r26.get("ROEJQ") or 0)*4/3,
                 "gross": r26.get("XSMLL"), "netm": r26.get("XSJLL"), "intdebt": r26.get("INTEREST_DEBT_RATIO"),
                 "lev": r26.get("ZCFZL"), "nco": r26.get("NCO_NETPROFIT"), "ar": r26.get("YSZKYYSR"),
                 "dps25": dps25, "payout": (dps25/eps25*100) if eps25 > 0 else None,
                 "dy": (dps25/price*100) if price and dps25 else None, "dps26i": dps26i,
                 "org": org.get("ORG_FORM"), "real": org.get("REAL_CONTROLER")})

def n(v, p=1):
    return "—" if v is None else f"{v:.{p}f}"

print(f"{'代码':<7}{'名称':<10}{'价':>7}{'市值亿':>8}{'PE26E':>8}{'PE_TTM':>8}{'PB':>6}{'ROE25':>7}{'ROE26a':>8}{'收入YoY':>9}{'净利YoY':>9}{'单季YoY':>9}{'毛利':>7}{'净利率':>7}{'有息率':>7}{'负债率':>8}{'现/净':>7}{'分红率':>8}{'股息率':>7}")
for x in sorted(rows, key=lambda z: -z["mcap"]):
    print(f"{x['code']:<7}{x['name']:<10}{n(x['price'],2):>7}{x['mcap']:>8.0f}{n(x['pe26']):>8}{n(x['pe_ttm']):>8}{n(x['pb'],2):>6}"
          f"{n(x['roe25']):>7}{n(x['roe26a']):>8}{n(x['rev_yoy']):>9}{n(x['np_yoy']):>9}{n(x['q3_yoy']):>9}{n(x['gross']):>7}{n(x['netm']):>7}"
          f"{n(x['intdebt']):>7}{n(x['lev']):>8}{n(x['nco'],2):>7}{n(x['payout']):>8}{n(x['dy'],2):>7}")

print("\n趋势与分红:")
for x in rows:
    print(f"{x['code']} {x['name']}: 2023 {x['np23']:.1f} / 2024 {x['np24']:.1f} / 2025 {x['np25']:.1f} / 2026E {x['np26e']:.1f}亿; DPS25 {x['dps25']:.3f}, 2026中期 {x['dps26i']:.3f}; {x['org']}, {x['real']}")
json.dump(rows, open("_mag_rows2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
