# -*- coding: utf-8 -*-
"""查非经常性损益明细 + 公司简介 + 可比公司估值"""
import json
import sys
import io
import time
import urllib.request
import urllib.parse

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0"}
API = "https://datacenter.eastmoney.com/securities/api/data/v1/get"


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def dc(report, filt, ps=3, sort="REPORT_DATE", st=-1):
    q = urllib.parse.urlencode({"reportName": report, "columns": "ALL", "pageSize": ps,
                                "pageNumber": 1, "filter": filt, "sortColumns": sort,
                                "sortTypes": st, "source": "HSF10", "client": "PC"})
    try:
        return (get(f"{API}?{q}").get("result") or {}).get("data") or []
    except Exception as e:
        return []


def yi(v):
    try:
        return f"{float(v)/1e8:,.2f}"
    except (TypeError, ValueError):
        return "-"


# ---------- 1. 公司简介 ----------
print("=" * 60, "\n公司简介")
for code, sec in [("688072", "688072.SH"), ("300394", "300394.SZ"), ("920186", "920186.BJ")]:
    rows = dc("RPT_F10_BASIC_ORGINFO", f'(SECUCODE="{sec}")', ps=1)
    if rows:
        r = rows[0]
        print(f"\n{code} {r.get('SECURITY_NAME_ABBR')} | 行业: {r.get('EM2016') or r.get('INDUSTRYCSRC1')} | "
              f"上市日: {str(r.get('LISTING_DATE'))[:10]} | 地区: {r.get('PROVINCE')}")
        prof = (r.get("ORG_PROFILE") or "")[:400]
        print(f"  简介: {prof}")
        print(f"  主营: {(r.get('BUSINESS_SCOPE') or '')[:200]}")
    else:
        print(f"{code}: 无简介返回")

# ---------- 2. 利润表明细（找非经常性来源） ----------
print("\n" + "=" * 60, "\n利润表非经常性科目明细（2026-09-30）")
FIELDS = ["OTHER_INCOME", "INVEST_INCOME", "FAIRVALUE_CHANGE_INCOME", "EXCHANGE_INCOME",
          "ASSET_DISPOSAL_INCOME", "NON_OPERATE_INCOME", "NON_OPERATE_EXPENSE",
          "OPERATE_PROFIT", "TOTAL_PROFIT", "NETPROFIT", "PARENT_NETPROFIT",
          "RESEARCH_EXPENSE", "SALE_EXPENSE", "MANAGE_EXPENSE", "FINANCE_EXPENSE",
          "TOTAL_OPERATE_INCOME", "OPERATE_COST", "TAX", "MINORITY_INTEREST"]
for code, sec in [("688072", "688072.SH"), ("300394", "300394.SZ"), ("920186", "920186.BJ")]:
    rows = dc("RPT_F10_FINANCE_GINCOME", f'(SECUCODE="{sec}")(REPORT_DATE=\'2026-09-30\')', ps=1)
    print(f"\n{code}:")
    if rows:
        r = rows[0]
        for k in FIELDS:
            if k in r and r[k] not in (None, 0):
                print(f"  {k:26s} {yi(r[k])} 亿")

# ---------- 3. 资产负债表其余流动资产 ----------
print("\n" + "=" * 60, "\n资产负债表关键金融资产（2026-09-30）")
BSF = ["TRADE_FINASSET", "TRADE_FINASSET_NOTFVTPL", "OTHER_CURRENT_ASSET",
       "OTHER_NONCURRENT_FINASSET", "LONG_EQUITY_INVEST", "OTHER_EQUITY_INVEST",
       "SHARE_CAPITAL", "SHORT_LOAN", "NONCURRENT_LIAB_1YEAR", "BOND_PAYABLE", "LONG_LOAN"]
for code, sec in [("688072", "688072.SH"), ("300394", "300394.SZ"), ("920186", "920186.BJ")]:
    rows = dc("RPT_F10_FINANCE_GBALANCE", f'(SECUCODE="{sec}")(REPORT_DATE=\'2026-09-30\')', ps=1)
    print(f"\n{code}:")
    if rows:
        r = rows[0]
        for k in BSF:
            if k in r and r[k]:
                print(f"  {k:28s} {yi(r[k])} 亿")

# ---------- 4. 可比公司估值 ----------
print("\n" + "=" * 60, "\n可比公司估值（PE-TTM / PB / 市值）")
PEERS = {
    "拓荆科技": ["002371", "688012", "688082", "688120", "688037"],
    "天孚通信": ["300308", "300502", "002281", "300570", "301205"],
    "中科仪":   ["002158", "300441", "688652", "300706", "688037"],
}
NAME = {"002371": "北方华创", "688012": "中微公司", "688082": "盛美上海", "688120": "华海清科",
        "688037": "芯源微", "300308": "中际旭创", "300502": "新易盛", "002281": "光迅科技",
        "300570": "太辰光", "301205": "联特科技", "002158": "汉钟精机", "300441": "鲍斯股份",
        "688652": "京仪装备", "300706": "阿石创"}
SECID = {"002371": "0.002371", "688012": "1.688012", "688082": "1.688082", "688120": "1.688120",
         "688037": "1.688037", "300308": "0.300308", "300502": "0.300502", "002281": "0.002281",
         "300570": "0.300570", "301205": "0.301205", "002158": "0.002158", "300441": "0.300441",
         "688652": "1.688652", "300706": "0.300706"}
for grp, codes in PEERS.items():
    print(f"\n[对照 {grp}]")
    for c in codes:
        u = (f"https://push2.eastmoney.com/api/qt/stock/get?secid={SECID[c]}"
             f"&fields=f43,f58,f116,f162,f167,f173")
        try:
            d = (get(u).get("data") or {})
            pe = d.get("f162"); pb = d.get("f167"); mc = d.get("f116")
            print(f"  {c} {NAME[c]:8s} PE={pe/100 if isinstance(pe,(int,float)) else '-':>8} "
                  f"PB={pb/100 if isinstance(pb,(int,float)) else '-':>6} "
                  f"市值={mc/1e8 if isinstance(mc,(int,float)) else '-':>9,.0f}亿")
        except Exception as e:
            print(f"  {c} {NAME[c]} 拉取失败 {e}")
        time.sleep(0.35)
