# -*- coding: utf-8 -*-
import sys, json
sys.path.insert(0, r".trae/skills/a-stock-move-diagnosis/scripts")
import fetch_move_context as fm

D = json.load(open("_hc.json", encoding="utf-8"))

def f(x, d=2):
    return "—" if x is None else f"{x:,.{d}f}"

def yi(x, d=2):
    return "—" if x is None else f"{x/1e8:,.{d}f}"

q = D["quote"]
m, seq = D["main"], D["mseq"]
print("=" * 78)
print("601919 中远海控", "price", f(q.get("f2")), "chg%", f(q.get("f3")),
      "mcap亿", yi(q.get("f20")), "fcap亿", yi(q.get("f21")),
      "PE动", f(q.get("f9")), "PE_TTM", f(q.get("f9")), "PB", f(q.get("f23")),
      "shares亿", yi(q.get("f84")), "fshares亿", yi(q.get("f85")),
      "BPS", f(q.get("f92")), "high", f(q.get("f15")), "low", f(q.get("f16")),
      "vol万手", f(q.get("f5")), "amt亿", yi(q.get("f6")), "turn%", f(q.get("f8")),
      "振幅", f(q.get("f7")), "量比", f(q.get("f10")))

sv = D["survey"]
print("survey:", {k: sv.get(k) for k in ("ORG_NAME", "EM2016", "LISTING_DATE", "ISSUE_PRICE",
                                         "TOTAL_ISSUE_NUM", "NET_RAISE_FUNDS", "EMP_NUM",
                                         "REG_CAPITAL", "ORG_PROFILE") if k in sv})

print("--- 价格位置 250日 ---")
kl = D["klines"]
if kl:
    closes = [x["c"] for x in kl]
    highs = [x["h"] for x in kl]
    lows = [x["l"] for x in kl]
    print("区间", kl[0]["d"], "~", kl[-1]["d"],
          "最高", max(highs), "最低", min(lows),
          "现价距高点", f((closes[-1]/max(highs)-1)*100, 1)+"%",
          "距低点", f((closes[-1]/min(lows)-1)*100, 1)+"%",
          "60日均", f(sum(closes[-60:])/60, 2), "20日均", f(sum(closes[-20:])/20, 2))

print("--- 主指标（年/季，前 24 期）---")
for r in seq[:24]:
    row = m[r]
    print(r, row.get("REPORT_TYPE", ""), "rev", yi(fm.mval(row, "rev")),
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

print("--- 单季（近 14 季）---")
mm = {"03": "Q1", "06": "Q2", "09": "Q3", "12": "Q4"}
for r in seq[:16]:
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
          "dnpYoY", f(fm.yoy(fm.single_q(m, "dnp", r), fm.single_q(m, "dnp", pv)), 1),
          "gm", f(m[r].get("XSMLL"), 2))

print("--- 资产负债 latest & 年初 ---")
cur = D["bsseq"][0]
b = D["bs"][cur]
y0 = f"{int(cur[:4])-1}-12-31"
b0 = D["bs"].get(y0, {})
print("期末", cur, " 年初", y0)
ta = fm.num(fm.v(b, "TOTAL_ASSETS"))
for lab, keys in [("总资产", ("TOTAL_ASSETS",)), ("货币", ("MONETARYFUNDS",)),
                  ("交易性金融", ("TRADE_FINASSET_NOTFVTPL",)),
                  ("应收票据账款", ("NOTE_ACCOUNTS_RECE",)), ("应收账款", ("ACCOUNTS_RECE",)),
                  ("存货", ("INVENTORY",)), ("合同资产", ("CONTRACT_ASSET",)),
                  ("其他流动", ("OTHER_CURRENT_ASSET",)), ("流动资产", ("TOTAL_CURRENT_ASSETS",)),
                  ("长期股权投资", ("LONG_EQUITY_INVEST",)),
                  ("其他非流动金融", ("OTHER_NONCURRENT_FINASSET",)),
                  ("固定", ("FIXED_ASSET",)), ("在建", ("CIP",)), ("无形", ("INTANGIBLE_ASSET",)),
                  ("使用权", ("USERIGHT_ASSET",)), ("商誉", ("GOODWILL",)),
                  ("短借", ("SHORT_LOAN",)), ("应付票据账款", ("NOTE_ACCOUNTS_PAYABLE",)),
                  ("合同负债", ("CONTRACT_LIAB",)), ("其他应付", ("OTHER_PAYABLE",)),
                  ("长借", ("LONG_LOAN",)), ("一年内到期", ("NONCURRENT_LIAB_1YEAR",)),
                  ("应付债券", ("BOND_PAYABLE",)), ("租赁负债", ("LEASE_LIAB",)),
                  ("递延收益", ("DEFER_INCOME",)),
                  ("负债合计", ("TOTAL_LIABILITIES",)), ("流动负债", ("TOTAL_CURRENT_LIAB",)),
                  ("归母权益", ("TOTAL_PARENT_EQUITY",)), ("少数权益", ("MINORITY_EQUITY",))]:
    v = fm.num(fm.v(b, *keys))
    v0 = fm.num(fm.v(b0, *keys))
    chg = f(fm.yoy(v, v0), 1) if v0 else "—"
    print(f"  {lab:12s} {yi(v):>12s}  占总资产 {fm.ratio(v, ta):>8s}  较年初 {chg}")

print("--- 利润表 latest ---")
ic = D["inc"][D["incseq"][0]]
for k in ("TOTAL_OPERATE_INCOME", "OPERATE_COST", "OPERATE_TAX_ADD", "SALE_EXPENSE",
          "MANAGE_EXPENSE", "RESEARCH_EXPENSE", "FINANCE_EXPENSE", "OTHER_INCOME",
          "INVEST_INCOME", "FAIRVALUE_CHANGE_INCOME", "CREDIT_IMPAIRMENT_LOSS",
          "ASSET_IMPAIRMENT_LOSS", "OPERATE_PROFIT", "TOTAL_PROFIT", "INCOME_TAX",
          "PARENT_NETPROFIT", "MINORITY_INTEREST", "BASIC_EPS"):
    print(f"  {k:32s} {yi(fm.num(fm.v(ic, k))):>10s}")

print("--- 现金流 latest ---")
c = D["cf"][D["cfseq"][0]]
for k in ("NETCASH_OPERATE", "NETCASH_INVEST", "NETCASH_FINANCE",
          "CONSTRUCT_LONG_ASSET", "DEPR_FA_COGA_DPBA", "FA_IR_DEPR", "IA_AMORTIZE",
          "USERIGHT_ASSET_AMORTIZE", "ASSIGN_DIVIDEND_PORFIT"):
    print(f"  {k:32s} {yi(fm.num(fm.v(c, k))):>10s}")

print("--- 现金流历史（年报）---")
for r in [x for x in D["cfseq"] if x.endswith("12-31")][:8]:
    cc = D["cf"][r]
    print(" ", r, "OCF", yi(fm.num(fm.v(cc, "NETCASH_OPERATE")),
                            ), "capex", yi(fm.num(fm.v(cc, "CONSTRUCT_LONG_ASSET")),
                                            ), "NB", yi(fm.num(fm.v(cc, "NETPROFIT"))),
          "div", yi(fm.num(fm.v(cc, "ASSIGN_DIVIDEND_PORFIT"))))

print("--- 主营 ---")
biz = D["biz"]
latest = max((fm.d10(fm.v(r, "REPORT_DATE")) for r in biz), default="")
print("最新期", latest)
for r in biz:
    if fm.d10(fm.v(r, "REPORT_DATE")) != latest:
        continue
    ratio = fm.num(fm.v(r, "MBI_RATIO"))
    gp = fm.num(fm.v(r, "GROSS_RPOFIT_RATIO"))
    print(f"  type{fm.v(r,'MAINOP_TYPE')} {fm.v(r,'ITEM_NAME')} "
          f"{yi(fm.num(fm.v(r,'MAIN_BUSINESS_INCOME')))}亿 "
          f"{(ratio*100 if ratio else 0):.2f}% 毛利{(gp*100 if gp else 0):.2f}%")

print("--- 分红 ---")
for r in D["div"][:12]:
    print("  ", r)

print("=" * 78)
print("PEERS")
for r in D["_peers"]:
    print(fm.v(r, "f12"), fm.v(r, "f14"), f(fm.num(fm.v(r, "f2"))),
          "chg", f(fm.num(fm.v(r, "f3"))), "mcap亿", yi(fm.num(fm.v(r, "f20"))),
          "PE", f(fm.num(fm.v(r, "f9"))), "PB", f(fm.num(fm.v(r, "f23"))))
