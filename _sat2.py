# -*- coding: utf-8 -*-
import json

d = json.load(open("_sat_data.json", encoding="utf-8"))

def find(fin, date):
    for r in fin:
        if r["REPORT_DATE"][:10] == date:
            return r
    return {}

def g(r, k):
    v = r.get(k)
    return v if isinstance(v, (int, float)) else None

rows = []
for c, v in d.items():
    fin = v["fin"]
    r26 = find(fin, "2026-09-30"); r25 = find(fin, "2025-12-31")
    r25q3 = find(fin, "2025-09-30"); r24 = find(fin, "2024-12-31")
    r23 = find(fin, "2023-12-31"); r26h = find(fin, "2026-06-30")
    org = v["org"][0] if v["org"] else {}
    q = v["quote"]
    price = g(q, "f43"); mcap = (g(q, "f116") or 0) / 1e8
    pb = g(q, "f167"); pe_ttm = g(q, "f164")
    np26 = (g(r26, "PARENTNETPROFIT") or 0) / 1e8
    np25 = (g(r25, "PARENTNETPROFIT") or 0) / 1e8
    np25q3 = (g(r25q3, "PARENTNETPROFIT") or 0) / 1e8
    np26h = (g(r26h, "PARENTNETPROFIT") or 0) / 1e8
    rev26 = (g(r26, "TOTALOPERATEREVE") or 0) / 1e8
    rev25 = (g(r25, "TOTALOPERATEREVE") or 0) / 1e8
    ttm_np = np26 + np25 - np25q3
    np26e = np26 * 4 / 3
    rows.append({
        "code": c, "name": v["name"], "price": price, "mcap": mcap, "pb": pb, "pe_ttm": pe_ttm,
        "pe26": (mcap / np26e) if np26e > 0 else None,
        "rev26": rev26, "rev_yoy": g(r26, "TOTALOPERATEREVETZ"),
        "np26": np26, "np_yoy": g(r26, "PARENTNETPROFITTZ"), "q3_yoy": g(r26, "DJD_DPNP_YOY"),
        "np23": (g(r23, "PARENTNETPROFIT") or 0)/1e8, "np24": (g(r24, "PARENTNETPROFIT") or 0)/1e8,
        "np25": np25, "ttm_np": ttm_np, "np26e": np26e,
        "roe25": g(r25, "ROEJQ"), "roe26a": (g(r26, "ROEJQ") or 0)*4/3,
        "gross": g(r26, "XSMLL"), "netm": g(r26, "XSJLL"),
        "intdebt": g(r26, "INTEREST_DEBT_RATIO"), "lev": g(r26, "ZCFZL"),
        "nco": g(r26, "NCO_NETPROFIT"), "ar": g(r26, "YSZKYYSR"),
        "rg": g(r26, "TOTALOPERATEREVETZ"),
        "ps": (mcap / (rev26*4/3)) if rev26 > 0 else None,
        "org": org.get("ORG_FORM"), "real": org.get("REAL_CONTROLER"),
    })

def n(v, p=1):
    return "—" if v is None else f"{v:.{p}f}"

print(f"{'代码':<7}{'名称':<10}{'价':>7}{'市值亿':>8}{'PE_TTM':>8}{'PE26E':>8}{'PS':>6}{'PB':>6}{'收入YoY':>8}{'净利YoY':>9}{'单季YoY':>9}{'ROEa':>7}{'毛利':>7}{'净利率':>7}{'有息率':>7}{'负债率':>7}{'现/净':>7}{'应收/收':>8}")
for x in sorted(rows, key=lambda z: -z["mcap"]):
    print(f"{x['code']:<7}{x['name']:<9}{n(x['price'],2):>7}{x['mcap']:>8.0f}{n(x['pe_ttm']):>8}{n(x['pe26']):>8}{n(x['ps'],2):>6}{n(x['pb'],2):>6}"
          f"{n(x['rev_yoy']):>8}{n(x['np_yoy']):>9}{n(x['q3_yoy']):>9}{n(x['roe26a']):>7}{n(x['gross']):>7}{n(x['netm']):>7}"
          f"{n(x['intdebt']):>7}{n(x['lev']):>7}{n(x['nco'],2):>7}{n(x['ar']):>8}")

print("\n利润趋势(亿) 23/24/25/26E:")
for x in sorted(rows, key=lambda z: -z["mcap"]):
    print(f"{x['code']} {x['name']:<8} {x['np23']:>7.2f} {x['np24']:>7.2f} {x['np25']:>7.2f} {x['np26e']:>7.2f}  TTM {x['ttm_np']:>7.2f}  {x['org']} / {x['real']}")

print("\n历史ROE:")
for x in sorted(rows, key=lambda z: -(z["roe25"] or -99)):
    print(f"{x['code']} {x['name']:<8} ROE25 {n(x['roe25'])}  ROE26a {n(x['roe26a'])}")

json.dump(rows, open("_sat_rows.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
