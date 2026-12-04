# -*- coding: utf-8 -*-
"""同业2026三季报财务指标 + 完整资产负债表科目导出"""
import json
import sys
import io
import urllib.request
import urllib.parse

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0"}
API = "https://datacenter.eastmoney.com/securities/api/data/v1/get"


def dc(report, filt, ps=1, sort="REPORT_DATE", st=-1):
    q = urllib.parse.urlencode({"reportName": report, "columns": "ALL", "pageSize": ps,
                                "pageNumber": 1, "filter": filt, "sortColumns": sort,
                                "sortTypes": st, "source": "HSF10", "client": "PC"})
    try:
        req = urllib.request.Request(f"{API}?{q}", headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            return (json.loads(r.read().decode("utf-8")).get("result") or {}).get("data") or []
    except Exception:
        return []


PEERS = {
    "半导体设备(拓荆组)": [("002371", "北方华创", "002371.SZ"), ("688012", "中微公司", "688012.SH"),
                    ("688082", "盛美上海", "688082.SH"), ("688120", "华海清科", "688120.SH"),
                    ("688037", "芯源微", "688037.SH")],
    "光通信(天孚组)": [("300308", "中际旭创", "300308.SZ"), ("300502", "新易盛", "300502.SZ"),
                   ("002281", "光迅科技", "002281.SZ"), ("300570", "太辰光", "300570.SZ"),
                   ("301205", "联特科技", "301205.SZ")],
    "真空/仪器(中科仪组)": [("002158", "汉钟精机", "002158.SZ"), ("300441", "鲍斯股份", "300441.SZ"),
                     ("688652", "京仪装备", "688652.SH"), ("300706", "阿石创", "300706.SZ")],
}
print("=" * 78, "\n同业 2026Q1-3 关键指标")
for grp, lst in PEERS.items():
    print(f"\n[{grp}]")
    print(f"  {'公司':10s} {'营收(亿)':>9s} {'营收同比':>8s} {'归母(亿)':>9s} {'净利同比':>9s} "
          f"{'ROE':>7s} {'毛利率':>7s} {'净利率':>7s} {'负债率':>7s}")
    for code, nm, sec in lst:
        rows = dc("RPT_F10_FINANCE_MAINFINADATA", f'(SECUCODE="{sec}")(REPORT_DATE=\'2026-09-30\')', ps=1)
        if rows:
            r = rows[0]
            f = lambda k: float(r.get(k) or 0)
            print(f"  {nm:10s} {f('TOTALOPERATEREVE')/1e8:9.2f} {f('TOTALOPERATEREVETZ'):8.2f} "
                  f"{f('PARENTNETPROFIT')/1e8:9.2f} {f('PARENTNETPROFITTZ'):9.2f} "
                  f"{f('ROEJQ'):7.2f} {f('XSMLL'):7.2f} {f('XSJLL'):7.2f} {f('ZCFZL'):7.2f}")
        else:
            print(f"  {nm:10s} 无数据")

# ---- 完整资产负债表科目（中文映射） ----
MAP = [
    ("MONETARYFUNDS", "货币资金"), ("TRADE_FINASSET", "交易性金融资产"),
    ("TRADE_FINASSET_NOTFVTPL", "交易性金融资产(非FVTPL)"), ("NOTE_RECE", "应收票据"),
    ("ACCOUNTS_RECE", "应收账款"), ("FINANCE_RECE", "应收款项融资"), ("OTHER_RECE", "其他应收款"),
    ("PREPAYMENT", "预付款项"), ("CONTRACT_ASSET", "合同资产"), ("INVENTORY", "存货"),
    ("NONCURRENT_ASSET_1YEAR", "一年内到期的非流动资产"), ("OTHER_CURRENT_ASSET", "其他流动资产"),
    ("TOTAL_CURRENT_ASSETS", "流动资产合计"),
    ("DEBT_INVEST", "债权投资"), ("OTHER_DEBT_INVEST", "其他债权投资"),
    ("LONG_EQUITY_INVEST", "长期股权投资"), ("OTHER_EQUITY_INVEST", "其他权益工具投资"),
    ("OTHER_NONCURRENT_FINASSET", "其他非流动金融资产"), ("INVEST_REALESTATE", "投资性房地产"),
    ("FIXED_ASSET", "固定资产"), ("CIP", "在建工程"), ("RIGHT_USE_ASSET", "使用权资产"),
    ("INTANGIBLE_ASSET", "无形资产"), ("DEVELOP_EXPENSE", "开发支出"), ("GOODWILL", "商誉"),
    ("LONG_PREPAID_EXPENSE", "长期待摊费用"), ("DEFER_TAX_ASSET", "递延所得税资产"),
    ("OTHER_NONCURRENT_ASSET", "其他非流动资产"), ("TOTAL_NONCURRENT_ASSETS", "非流动资产合计"),
    ("TOTAL_ASSETS", "资产总计"),
    ("SHORT_LOAN", "短期借款"), ("TRADE_FINASSET_LIAB", "交易性金融负债"),
    ("NOTE_PAYABLE", "应付票据"), ("ACCOUNTS_PAYABLE", "应付账款"),
    ("ADVANCE_RECEIVABLES", "预收款项"), ("CONTRACT_LIAB", "合同负债"),
    ("EMPLOYEE_PAYABLE", "应付职工薪酬"), ("TAX_PAYABLE", "应交税费"),
    ("OTHER_PAYABLE", "其他应付款"), ("NONCURRENT_LIAB_1YEAR", "一年内到期的非流动负债"),
    ("OTHER_CURRENT_LIAB", "其他流动负债"), ("TOTAL_CURRENT_LIAB", "流动负债合计"),
    ("LONG_LOAN", "长期借款"), ("BOND_PAYABLE", "应付债券"), ("LEASE_LIAB", "租赁负债"),
    ("LONG_PAYABLE", "长期应付款"), ("ESTIMATE_LIAB", "预计负债"), ("DEFER_INCOME", "递延收益"),
    ("DEFER_TAX_LIAB", "递延所得税负债"), ("OTHER_NONCURRENT_LIAB", "其他非流动负债"),
    ("TOTAL_NONCURRENT_LIAB", "非流动负债合计"), ("TOTAL_LIABILITIES", "负债合计"),
    ("SHARE_CAPITAL", "股本"), ("OTHER_EQUITY_TOOL", "其他权益工具"), ("CAPITAL_RESERVE", "资本公积"),
    ("SURPLUS_RESERVE", "盈余公积"), ("UNASSIGN_RPOFIT", "未分配利润"),
    ("TOTAL_PARENT_EQUITY", "归属于母公司股东权益合计"), ("MINORITY_EQUITY", "少数股东权益"),
    ("TOTAL_EQUITY", "所有者权益合计"),
]
print("\n" + "=" * 78, "\n完整资产负债表科目（2026-09-30，亿元）")
for code, sec, nm in [("688072", "688072.SH", "拓荆科技"), ("300394", "300394.SZ", "天孚通信"), ("920186", "920186.BJ", "中科仪")]:
    rows = dc("RPT_F10_FINANCE_GBALANCE", f'(SECUCODE="{sec}")(REPORT_DATE=\'2026-09-30\')', ps=1)
    print(f"\n[{nm}]")
    if rows:
        r = rows[0]
        for k, label in MAP:
            v = r.get(k)
            if isinstance(v, (int, float)) and abs(v) > 1e4:
                print(f"  {label:26s} {v/1e8:10.2f}")
