# -*- coding: utf-8 -*-
import json, statistics

lst = {x["f12"]: x for x in json.load(open("_coal_list.json", encoding="utf-8"))}
d = json.load(open("_coal_data.json", encoding="utf-8"))

def find(fin, date):
    for r in fin:
        if r["REPORT_DATE"][:10] == date:
            return r
    return {}

rows = []
for code, v in d.items():
    fin = v["fin"]
    r26q3 = find(fin, "2026-09-30")
    r25 = find(fin, "2025-12-31")
    r25q3 = find(fin, "2025-09-30")
    r24 = find(fin, "2024-12-31")
    r23 = find(fin, "2023-12-31")
    if not r26q3 or not r25:
        continue
    org = v["org"][0] if v["org"] else {}
    q = lst[code]

    mcap = (q.get("f20") or 0) / 1e8
    price = q.get("f2") or 0
    pb = q.get("f23")
    np26q3 = (r26q3.get("PARENTNETPROFIT") or 0) / 1e8
    np25 = (r25.get("PARENTNETPROFIT") or 0) / 1e8
    np25q3 = (r25q3.get("PARENTNETPROFIT") or 0) / 1e8
    ttm = np26q3 + np25 - np25q3
    pe_ttm = mcap / ttm if ttm > 0 else None
    rev26q3 = (r26q3.get("TOTALOPERATEREVE") or 0) / 1e8
    rev25 = (r25.get("TOTALOPERATEREVE") or 0) / 1e8
    roe25 = r25.get("ROEJQ")
    roe26a = (r26q3.get("ROEJQ") or 0) * 4 / 3
    np_yoy = r26q3.get("PARENTNETPROFITTZ")
    rev_yoy = r26q3.get("TOTALOPERATEREVETZ")
    single_np_yoy = r26q3.get("DJD_DPNP_YOY")

    # 2025 分红
    dps25 = 0.0
    dps26i = 0.0
    for x in v["div"]:
        rd = x["REPORT_DATE"][:10]
        amt = (x.get("PRETAX_BONUS_RMB") or 0) / 10.0
        if rd.startswith("2025") and x.get("ASSIGN_PROGRESS") != "取消分红":
            dps25 += amt
        if rd.startswith("2026") and rd == "2026-06-30":
            dps26i += amt
    eps25 = r25.get("EPSJB") or 0
    payout25 = (dps25 / eps25 * 100) if eps25 > 0 else None
    dy25 = (dps25 / price * 100) if price else None
    # 分红连续性 2020-2025
    yrs = set()
    for x in v["div"]:
        rd = x["REPORT_DATE"][:10]
        if rd[:4] in ("2020", "2021", "2022", "2023", "2024", "2025"):
            yrs.add(rd[:4])
    div_years = len(yrs)

    rows.append({
        "code": code, "name": v["name"], "mcap": mcap, "price": price, "pb": pb,
        "pe_ttm": pe_ttm, "np_ttm": ttm, "np26q3": np26q3, "np25": np25,
        "rev26q3": rev26q3, "rev25": rev25, "roe25": roe25, "roe26a": roe26a,
        "rev_yoy": rev_yoy, "np_yoy": np_yoy, "single_np_yoy": single_np_yoy,
        "gross26": r26q3.get("XSMLL"), "gross25": r25.get("XSMLL"),
        "netm26": r26q3.get("XSJLL"),
        "intdebt": r26q3.get("INTEREST_DEBT_RATIO"), "lev": r26q3.get("ZCFZL"),
        "nco_np": r26q3.get("NCO_NETPROFIT"), "ar_rev": r26q3.get("YSZKYYSR"),
        "ocf_pk": (r26q3.get("NETCASH_OPERATE_PK") or 0) / 1e8,
        "capex_pk": (r26q3.get("NETCASH_INVEST_PK") or 0) / 1e8,
        "dps25": dps25, "dps26i": dps26i, "payout25": payout25, "dy25": dy25,
        "div_years": div_years,
        "org_form": org.get("ORG_FORM"), "control": org.get("CONTROL_HOLDER"),
        "real": org.get("REAL_CONTROLER"), "biz": (org.get("MAIN_BUSINESS") or "")[:40],
        "income_stru": org.get("INCOME_STRU_RATIO"),
    })

rows.sort(key=lambda x: -(x["mcap"]))
hdr = f"{'代码':<7}{'名称':<11}{'市值亿':>8}{'PE(TTM)':>9}{'PB':>7}{'ROE25':>7}{'ROE26a':>8}{'净利同比':>9}{'单季同比':>9}{'毛利26':>8}{'有息负债率':>10}{'资产负债率':>10}{'现金流/净利':>10}{'分红率25':>9}{'股息率':>8}{'国资属性':>12}"
print(hdr)
for x in rows:
    f = lambda v, p=1: ("-" if v is None else f"{v:.{p}f}")
    print(f"{x['code']:<7}{x['name']:<11}{x['mcap']:>8.0f}{f(x['pe_ttm']):>9}{f(x['pb'],2):>7}{f(x['roe25']):>7}{f(x['roe26a']):>8}"
          f"{f(x['np_yoy']):>9}{f(x['single_np_yoy']):>9}{f(x['gross26']):>8}{f(x['intdebt'],2):>10}{f(x['lev']):>10}"
          f"{f(x['nco_np'],2):>10}{f(x['payout25']):>9}{f(x['dy25']):>8}{str(x['org_form']):>12}")

json.dump(rows, open("_coal_rows.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n--- 国资属性明细 ---")
for x in rows:
    print(f"{x['code']} {x['name']:<6} {x['org_form']} | 控股:{x['control']} | 实控:{x['real']}")
