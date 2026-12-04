# -*- coding: utf-8 -*-
import sys, json
sys.path.insert(0, r".trae/skills/a-stock-move-diagnosis/scripts")
import fetch_move_context as fm

D = json.load(open("_ana3.json", encoding="utf-8"))
CODES = ["601138", "300308", "605117"]

def f(x, d=2):
    return "—" if x is None else f"{x:,.{d}f}"

def yi(x, d=2):
    return "—" if x is None else f"{x/1e8:,.{d}f}"

def pct(x, d=2):
    return "—" if x is None else f"{x:,.{d}f}"

for code in CODES:
    d = D[code]
    q = d["quote"]
    m = d["main"]
    seq = d["mseq"]
    print("=" * 70)
    print(code, d["name"], "price", f(q.get("f2")), "chg", f(q.get("f3")),
          "mcap亿", yi(q.get("f20")), "fcap亿", yi(q.get("f21")),
          "PE动", f(q.get("f9")), "PB", f(q.get("f23")),
          "shares亿", yi(q.get("f84")), "fshares亿", yi(q.get("f85")))
    sv = d["survey"]
    print("survey:", {k: sv.get(k) for k in ("ORG_NAME", "EM2016", "LISTING_DATE",
                                             "ISSUE_PRICE", "TOTAL_ISSUE_NUM",
                                             "NET_RAISE_FUNDS", "EMP_NUM")})
    print("--- main (14) ---")
    for r in seq:
        row = m[r]
        print(r, "rev", yi(fm.mval(row, "rev")),
              "yoy", f(fm.mval(row, "rev_yoy"), 1),
              "np", yi(fm.mval(row, "np")),
              "npyoy", f(fm.mval(row, "np_yoy"), 1),
              "dnp", yi(fm.mval(row, "dnp")),
              "dnpyoy", f(fm.mval(row, "dnp_yoy"), 1),
              "gm", f(fm.mval(row, "gm"), 2),
              "nm", f(fm.mval(row, "nm"), 2),
              "roe", f(fm.mval(row, "roe"), 2),
              "eps", f(fm.mval(row, "eps"), 3),
              "bps", f(fm.mval(row, "bps"), 3),
              "ocfps", f(fm.mval(row, "ocf_ps"), 3))
    print("--- 单季 ---")
    mm = {"03": "Q1", "06": "Q2", "09": "Q3", "12": "Q4"}
    for r in seq[:10]:
        if r[5:7] not in mm:
            continue
        lab = r[:4] + mm[r[5:7]]
        pv = f"{int(r[:4])-1}{r[4:]}"
        print(lab,
              "rev", yi(fm.single_q(m, "rev", r)),
              "revYoY", f(fm.yoy(fm.single_q(m, "rev", r), fm.single_q(m, "rev", pv)), 1),
              "np", yi(fm.single_q(m, "np", r)),
              "npYoY", f(fm.yoy(fm.single_q(m, "np", r), fm.single_q(m, "np", pv)), 1),
              "dnp", yi(fm.single_q(m, "dnp", r)),
              "dnpYoY", f(fm.yoy(fm.single_q(m, "dnp", r), fm.single_q(m, "dnp", pv)), 1))
    print("--- 资产负债 latest ---")
    cur = d["bsseq"][0]
    b = d["bs"][cur]
    y0 = f"{int(cur[:4])-1}-12-31"
    b0 = d["bs"].get(y0, {})
    for lab, keys in [("总资产", ("TOTAL_ASSETS",)), ("货币", ("MONETARYFUNDS",)),
                      ("交易性金融", ("TRADE_FINASSET_NOTFVTPL",)), ("应收票据账款", ("NOTE_ACCOUNTS_RECE",)),
                      ("应收账款", ("ACCOUNTS_RECE",)), ("存货", ("INVENTORY",)),
                      ("合同资产", ("CONTRACT_ASSET",)), ("其他流动", ("OTHER_CURRENT_ASSET",)),
                      ("固定", ("FIXED_ASSET",)), ("在建", ("CIP",)), ("无形", ("INTANGIBLE_ASSET",)),
                      ("商誉", ("GOODWILL",)), ("短借", ("SHORT_LOAN",)), ("应付票据账款", ("NOTE_ACCOUNTS_PAYABLE",)),
                      ("合同负债", ("CONTRACT_LIAB",)), ("其他应付", ("OTHER_PAYABLE",)),
                      ("长借", ("LONG_LOAN",)), ("一年内到期", ("NONCURRENT_LIAB_1YEAR",)),
                      ("应付债券", ("BOND_PAYABLE",)), ("租赁负债", ("LEASE_LIAB",)),
                      ("递延收益", ("DEFER_INCOME",)),
                      ("负债合计", ("TOTAL_LIABILITIES",)), ("归母权益", ("TOTAL_PARENT_EQUITY",)),
                      ("少数权益", ("MINORITY_EQUITY",)), ("流动负债", ("TOTAL_CURRENT_LIAB",)),
                      ("流动资产", ("TOTAL_CURRENT_ASSETS",))]:
        v = fm.num(fm.v(b, *keys))
        v0 = fm.num(fm.v(b0, *keys))
        chg = f(fm.yoy(v, v0), 1) if v0 else "—"
        print(f"  {lab:8s} {yi(v):>12s}  占总资产 {fm.ratio(v, fm.num(fm.v(b,'TOTAL_ASSETS'))):>8s}  较年初 {chg}")
    print("--- 利润表 latest ---")
    ic = d["inc"][d["incseq"][0]]
    for k in ("TOTAL_OPERATE_INCOME", "OPERATE_COST", "OPERATE_TAX_ADD", "SALE_EXPENSE",
              "MANAGE_EXPENSE", "RESEARCH_EXPENSE", "FINANCE_EXPENSE", "OTHER_INCOME",
              "INVEST_INCOME", "FAIRVALUE_CHANGE_INCOME", "CREDIT_IMPAIRMENT_LOSS",
              "ASSET_IMPAIRMENT_LOSS", "OPERATE_PROFIT", "TOTAL_PROFIT", "INCOME_TAX",
              "PARENT_NETPROFIT", "MINORITY_INTEREST", "BASIC_EPS"):
        print(f"  {k:32s} {yi(fm.num(fm.v(ic, k))):>10s}")
    print("--- 现金流 latest ---")
    c = d["cf"][d["cfseq"][0]]
    for k in ("NETCASH_OPERATE", "NETCASH_INVEST", "NETCASH_FINANCE",
              "CONSTRUCT_LONG_ASSET", "DEPR_FA_COGA_DPBA", "FA_IR_DEPR"):
        print(f"  {k:32s} {yi(fm.num(fm.v(c, k))):>10s}")
    print("--- 主营 ---")
    biz = d["biz"]
    latest = max((fm.d10(fm.v(r, "REPORT_DATE")) for r in biz), default="")
    for r in biz:
        if fm.d10(fm.v(r, "REPORT_DATE")) != latest:
            continue
        ratio = fm.num(fm.v(r, "MBI_RATIO"))
        gp = fm.num(fm.v(r, "GROSS_RPOFIT_RATIO"))
        print(f"  type{fm.v(r,'MAINOP_TYPE')} {fm.v(r,'ITEM_NAME')} "
              f"{yi(fm.num(fm.v(r,'MAIN_BUSINESS_INCOME')))}亿 "
              f"{(ratio*100 if ratio else 0):.2f}% 毛利{(gp*100 if gp else 0):.2f}%")
    print("--- 分红 ---")
    for r in d["div"][:6]:
        print("  ", r)
    print()

print("=" * 70)
print("PEERS")
for r in D["_peers"]:
    print(fm.v(r, "f12"), fm.v(r, "f14"), f(fm.num(fm.v(r, "f2"))),
          f(fm.num(fm.v(r, "f3"))), "mcap亿", yi(fm.num(fm.v(r, "f20"))),
          "PE", f(fm.num(fm.v(r, "f9"))), "PB", f(fm.num(fm.v(r, "f23"))))
