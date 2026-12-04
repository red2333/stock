# -*- coding: utf-8 -*-
import json

d = json.load(open("_mag_data.json", encoding="utf-8"))

def find(fin, date):
    for r in fin:
        if r["REPORT_DATE"][:10] == date:
            return r
    return {}

rows = []
for c, v in d.items():
    fin = v["fin"]
    r26 = find(fin, "2026-09-30"); r25 = find(fin, "2025-12-31")
    r25q3 = find(fin, "2025-09-30"); r24 = find(fin, "2024-12-31")
    if not r26 or not r25:
        continue
    q = v["quote"]; org = v["org"][0] if v["org"] else {}
    pv = q.get("f43")
    price = pv if isinstance(pv, (int, float)) and pv > 0 else None
    mv = q.get("f20")
    mcap = (mv if isinstance(mv, (int, float)) else 0) / 1e8
    pb = q.get("f23") if isinstance(q.get("f23"), (int, float)) else None
    np26 = (r26.get("PARENTNETPROFIT") or 0) / 1e8
    np25 = (r25.get("PARENTNETPROFIT") or 0) / 1e8
    np25q3 = (r25q3.get("PARENTNETPROFIT") or 0) / 1e8
    ttm = np26 + np25 - np25q3
    pe_ttm = mcap / ttm if ttm > 0 else None
    np26e = np26 * 4 / 3
    pe26 = mcap / np26e if np26e > 0 else None
    rev26 = (r26.get("TOTALOPERATEREVE") or 0) / 1e8
    roe25 = r25.get("ROEJQ"); roe26a = (r26.get("ROEJQ") or 0) * 4 / 3
    dps25 = 0.0; dps26i = 0.0
    for x in v["div"]:
        rd = x["REPORT_DATE"][:10]
        if rd.startswith("2025"):
            dps25 += (x.get("PRETAX_BONUS_RMB") or 0) / 10
        if rd == "2026-06-30":
            dps26i += (x.get("PRETAX_BONUS_RMB") or 0) / 10
    eps25 = r25.get("EPSJB") or 0
    payout = dps25 / eps25 * 100 if eps25 > 0 else None
    dy = dps25 / price * 100 if price else None
    rows.append({"code": c, "name": v["name"], "price": price, "mcap": mcap, "pb": pb,
                 "pe_ttm": pe_ttm, "pe26": pe26, "np26": np26, "np25": np25, "np26e": np26e,
                 "np24": (r24.get("PARENTNETPROFIT") or 0) / 1e8,
                 "rev26": rev26, "rev_yoy": r26.get("TOTALOPERATEREVETZ"), "np_yoy": r26.get("PARENTNETPROFITTZ"),
                 "q3_yoy": r26.get("DJD_DPNP_YOY"), "roe25": roe25, "roe26a": roe26a,
                 "gross": r26.get("XSMLL"), "netm": r26.get("XSJLL"),
                 "intdebt": r26.get("INTEREST_DEBT_RATIO"), "lev": r26.get("ZCFZL"),
                 "nco": r26.get("NCO_NETPROFIT"), "ar": r26.get("YSZKYYSR"),
                 "dps25": dps25, "dps26i": dps26i, "payout": payout, "dy": dy,
                 "org": org.get("ORG_FORM"), "ctrl": org.get("CONTROL_HOLDER"), "real": org.get("REAL_CONTROLER"),
                 "biz": (org.get("MAIN_BUSINESS") or "")[:50]})

def n(v, p=1):
    return "—" if v is None else f"{v:.{p}f}"

print(f"{'代码':<7}{'名称':<10}{'价':>7}{'市值亿':>8}{'PE26E':>8}{'PE_TTM':>8}{'PB':>6}{'ROE25':>7}{'ROE26a':>8}{'收入YoY':>9}{'净利YoY':>9}{'单季YoY':>9}{'毛利':>7}{'净利率':>7}{'有息率':>7}{'负债率':>8}{'现/净':>7}{'分红率':>8}{'股息率':>7}{'属性':>8}")
for x in sorted(rows, key=lambda z: -z["mcap"]):
    print(f"{x['code']:<7}{x['name']:<10}{n(x['price'],2):>7}{x['mcap']:>8.0f}{n(x['pe26']):>8}{n(x['pe_ttm']):>8}{n(x['pb'],2):>6}"
          f"{n(x['roe25']):>7}{n(x['roe26a']):>8}{n(x['rev_yoy']):>9}{n(x['np_yoy']):>9}{n(x['q3_yoy']):>9}{n(x['gross']):>7}{n(x['netm']):>7}"
          f"{n(x['intdebt']):>7}{n(x['lev']):>8}{n(x['nco'],2):>7}{n(x['payout']):>8}{n(x['dy'],2):>7}{str(x['org']):>8}")

print("\n--- 主营与实控 ---")
for x in rows:
    print(f"{x['code']} {x['name']}: {x['org']} | {x['ctrl']} | {x['real']} | {x['biz']}")
json.dump(rows, open("_mag_rows.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
