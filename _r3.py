﻿# -*- coding: utf-8 -*-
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
        pc(M,"2026-09-30","ROEJQ"), n(row(M,"2026-09-30").get("EPSJB")), n(row(M,"2026-09-30").get("BPS"))))
    print("  单季 营收/归母/扣非/毛利%:")
    for d in ("2025-03-31","2025-06-30","2025-09-30","2025-12-31","2026-03-31","2026-06-30","2026-09-30"):
        if d in M:
            print(f"    {d}  {single(M,d,'TOTALOPERATEREVE'):>10.2f} {single(M,d,'PARENTNETPROFIT'):>9.2f} {single(M,d,'KCFJCXSYJLR'):>9.2f} {pc(M,d,'XSMLL'):>6.2f}%")
    def bsline(d, keys, lab):
        print(f"    {lab} [{d}]: " + " | ".join(f"{k}={vv(BS,d,k):.2f}" for k in keys))
    for d in ("2024-12-31","2025-12-31","2026-09-30"):
        ta=vv(BS,d,"TOTAL_ASSETS"); tl=vv(BS,d,"TOTAL_LIABILITIES"); eq=vv(BS,d,"TOTAL_PARENT_EQUITY"); mi=vv(BS,d,"MINORITY_EQUITY")
        debt=sum(vv(BS,d,k) for k in ("SHORT_LOAN","LONG_LOAN","NONCURRENT_LIAB_1YEAR","BOND_PAYABLE","LEASE_LIAB"))
        cash=vv(BS,d,"MONETARYFUNDS"); tfa=vv(BS,d,"TRADE_FINASSET_NOTFVTPL")
        ca=vv(BS,d,"TOTAL_CURRENT_ASSETS"); cl=vv(BS,d,"TOTAL_CURRENT_LIAB")
        print(f"  资产 [{d}] 总{ta:.2f} 负债{tl:.2f}({tl/ta*100 if ta else 0:.2f}%) 归母{eq:.2f} 少数{mi:.2f} 货币{cash:.2f} 交易性{tfa:.2f} 有息{debt:.2f} 净现金{cash+tfa-debt:.2f} 流动比{ca/cl if cl else 0:.2f}")
        print(f"      固定{vv(BS,d,'FIXED_ASSET'):.2f} 在建{vv(BS,d,'CIP'):.2f} 无形{vv(BS,d,'INTANGIBLE_ASSET'):.2f} 存货{vv(BS,d,'INVENTORY'):.2f} 应收{vv(BS,d,'ACCOUNTS_RECE'):.2f} 应付{vv(BS,d,'NOTE_ACCOUNTS_PAYABLE'):.2f} 长投{vv(BS,d,'LONG_EQUITY_INVEST'):.2f} 其他非流金融{vv(BS,d,'OTHER_NONCURRENT_FINASSET'):.2f}")
    print("  现金流 [2026-09-30]: OCF %.2f 投资CF %.2f 筹资CF %.2f capex %.2f 取得借款 %.2f 偿还债务 %.2f 分红支付 %.2f" % (
        vv(CF,"2026-09-30","NETCASH_OPERATE"), vv(CF,"2026-09-30","NETCASH_INVEST"),
        vv(CF,"2026-09-30","NETCASH_FINANCE"), vv(CF,"2026-09-30","CONSTRUCT_LONG_ASSET"),
        vv(CF,"2026-09-30","RECEIVE_LOAN_CASH"), vv(CF,"2026-09-30","PAY_DEBT_CASH"),
        vv(CF,"2026-09-30","ASSIGN_DIVIDEND_PORFIT")))
    i = row(INC,"2026-09-30")
    op9 = vv(INC,"2026-09-30","OPERATE_PROFIT"); iv = vv(INC,"2026-09-30","INVEST_INCOME")
    fv = vv(INC,"2026-09-30","FAIRVALUE_CHANGE_INCOME"); ad = vv(INC,"2026-09-30","ASSET_DISPOSAL_INCOME")
    oi = vv(INC,"2026-09-30","OTHER_INCOME"); nb = vv(INC,"2026-09-30","NONBUSINESS_INCOME")-vv(INC,"2026-09-30","NONBUSINESS_EXPENSE")
    core = op9-iv-fv-ad
    print(f"  利润表拆解 9M: 营业利润{op9:.2f}({pc(INC,'2026-09-30','OPERATE_PROFIT_YOY'):+.1f}%) 投资收益{iv:.2f}({pc(INC,'2026-09-30','INVEST_INCOME_YOY'):+.0f}%) 公允价值{fv:.2f}({pc(INC,'2026-09-30','FAIRVALUE_CHANGE_INCOME_YOY'):+.0f}%) 资产处置{ad:.2f} 其他收益{oi:.2f} 营业外净{nb:.2f}")
    print(f"      → 主业营业利润 {core:.2f}（占营业利润 {core/op9*100 if op9 else 0:.1f}%）")
    print(f"      费用: 营业成本{vv(INC,'2026-09-30','OPERATE_COST'):.2f} 税金{vv(INC,'2026-09-30','OPERATE_TAX_ADD'):.2f} 销售{vv(INC,'2026-09-30','SALE_EXPENSE'):.2f} 管理{vv(INC,'2026-09-30','MANAGE_EXPENSE'):.2f} 研发{vv(INC,'2026-09-30','RESEARCH_EXPENSE'):.2f} 财务{vv(INC,'2026-09-30','FINANCE_EXPENSE'):.2f} 利息费用{vv(INC,'2026-09-30','FE_INTEREST_EXPENSE'):.2f} 利息收入{vv(INC,'2026-09-30','FE_INTEREST_INCOME'):.2f} 减值得{vv(INC,'2026-09-30','ASSET_IMPAIRMENT_INCOME'):.2f} 减值损{vv(INC,'2026-09-30','ASSET_IMPAIRMENT_LOSS'):.2f} 信用减值{vv(INC,'2026-09-30','CREDIT_IMPAIRMENT_INCOME'):.2f}")
    print(f"      所得税{vv(INC,'2026-09-30','INCOME_TAX'):.2f} 少数股东{vv(INC,'2026-09-30','MINORITY_INTEREST'):.2f} 联营合营投资收益{vv(INC,'2026-09-30','INVEST_JOINT_INCOME'):.2f}")
    div = s.get("div") or []
    byy = {}
    for x in div:
        y = str(x.get("date"))[:4]
        byy[y] = byy.get(y,0)+n(x.get("bonus"))/10
    print("  分红元/股: " + " | ".join(f"{y}:{v:.3f}" for y,v in sorted(byy.items())))
    print("  分红明细: " + " ; ".join(f"{x.get('date')} 每10股送{n(x.get('bonus')):.2f} 除息{x.get('exdiv')}" for x in div[-6:]))
    if ks:
        hs=[k.get("h") for k in ks if k.get("h")]; ls=[k.get("l") for k in ks if k.get("l")]
        print(f"  K线 {len(ks)}根 {ks[0]['d']}~{ks[-1]['d']} 高{max(hs):.2f} 低{min(ls):.2f} 距高{(price/max(hs)-1)*100:+.1f}% 距低{(price/min(ls)-1)*100:+.1f}%")
        print("  近20日收盘: " + " ".join(f"{k['d'][5:]}:{k['c']}" for k in ks[-20:]))
    print("  SURVEY:", json.dumps(s.get("survey"), ensure_ascii=False)[:700])
    print("  BIZ:", json.dumps(s.get("biz"), ensure_ascii=False)[:1800])
