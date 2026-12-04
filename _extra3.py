# -*- coding: utf-8 -*-
"""补充：分红历史 + 周转/偿债指标 + 更长历史"""
import json
import sys
import io
import urllib.request
import urllib.parse

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0"}
API = "https://datacenter.eastmoney.com/securities/api/data/v1/get"


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def dc(report, filt, ps=20, sort="REPORT_DATE", st=-1):
    q = urllib.parse.urlencode({"reportName": report, "columns": "ALL", "pageSize": ps,
                                "pageNumber": 1, "filter": filt, "sortColumns": sort,
                                "sortTypes": st, "source": "HSF10", "client": "PC"})
    try:
        return (get(f"{API}?{q}").get("result") or {}).get("data") or []
    except Exception as e:
        print(f"   ERR {report}: {e}")
        return []


SEC = [("688072", "688072.SH", "拓荆科技"), ("300394", "300394.SZ", "天孚通信"), ("920186", "920186.BJ", "中科仪")]

print("=" * 65, "\n1) 偿债/周转指标（2026-09-30）")
KF = ["ZCFZL", "LD", "SD", "QYCS", "CQBL", "CHZZTS", "YSZKZZTS", "ZZCZZTS", "JYXJLYYSR", "XSJLL", "XSMLL", "ROEJQ"]
for code, sec, nm in SEC:
    rows = dc("RPT_F10_FINANCE_MAINFINADATA", f'(SECUCODE="{sec}")(REPORT_DATE=\'2026-09-30\')', ps=1)
    if rows:
        r = rows[0]
        print(f"  {nm}: " + " | ".join(f"{k}={r.get(k)}" for k in KF))

print("\n" + "=" * 65, "\n2) 近8年年报趋势")
for code, sec, nm in SEC:
    rows = dc("RPT_F10_FINANCE_MAINFINADATA", f'(SECUCODE="{sec}")(REPORT_TYPE="年报")', ps=8)
    print(f"\n  {nm}:")
    for r in rows:
        print(f"    {r.get('REPORT_DATE','')[:4]} 营收 {float(r.get('TOTALOPERATEREVE') or 0)/1e8:7.2f}亿 "
              f"({float(r.get('TOTALOPERATEREVETZ') or 0):6.2f}%) | 归母 {float(r.get('PARENTNETPROFIT') or 0)/1e8:6.2f}亿 "
              f"| 扣非 {float(r.get('KCFJCXSYJLR') or 0)/1e8:6.2f}亿 | ROE {float(r.get('ROEJQ') or 0):5.2f}% "
              f"| 毛利 {float(r.get('XSMLL') or 0):5.2f}% | 每股分红? | 资产负债率 {float(r.get('ZCFZL') or 0):5.2f}%")

print("\n" + "=" * 65, "\n3) 分红记录（近5年）")
for code, sec, nm in SEC:
    got = False
    for rep in ["RPT_SHAREBONUS_DET", "RPT_F10_DIVIDEND_FENHONG"]:
        rows = dc(rep, f'(SECURITY_CODE="{code}")', ps=10, sort="REPORT_DATE")
        if rows:
            print(f"\n  {nm} ({rep}):")
            for r in rows[:8]:
                keys = {k: v for k, v in r.items() if any(x in k for x in
                        ("REPORT", "DIVIDEND", "BONUS", "PRETAX", "PLAN", "IMPLEMENT", "PAYOUT", "RATIO"))}
                print("   ", json.dumps(keys, ensure_ascii=False)[:300])
            got = True
            break
    if not got:
        print(f"\n  {nm}: 分红接口无返回")
