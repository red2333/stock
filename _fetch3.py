# -*- coding: utf-8 -*-
"""抓取拓荆科技/天孚通信/中科仪 三家的完整财务与行情数据"""
import json
import sys
import io
import time
import urllib.request
import urllib.parse

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0"}

TARGETS = [
    {"code": "688072", "name": "拓荆科技", "secucode": "688072.SH", "secid": "1.688072"},
    {"code": "300394", "name": "天孚通信", "secucode": "300394.SZ", "secid": "0.300394"},
    {"code": "920186", "name": "中科仪",   "secucode": "920186.BJ", "secid": "0.920186"},
]

API = "https://datacenter.eastmoney.com/securities/api/data/v1/get"


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def dc(report, filt, page_size=20, sort="REPORT_DATE", sort_type=-1):
    q = urllib.parse.urlencode({
        "reportName": report, "columns": "ALL", "pageSize": page_size,
        "pageNumber": 1, "filter": filt, "sortColumns": sort,
        "sortTypes": sort_type, "source": "HSF10", "client": "PC",
    })
    try:
        d = get(f"{API}?{q}")
        r = d.get("result") or {}
        return r.get("data") or []
    except Exception as e:
        print(f"  [ERR] {report}: {e}")
        return []


def quote(secid):
    u = (f"https://push2.eastmoney.com/api/qt/stock/get?secid={secid}"
         f"&fields=f43,f57,f58,f60,f84,f85,f116,f117,f162,f167,f168,f169,f170")
    d = get(u)
    return d.get("data") or {}


def main():
    out = {}
    for t in TARGETS:
        print(f"\n=== {t['code']} {t['name']} ===")
        rec = {"meta": t}
        f_sec = f'(SECUCODE="{t["secucode"]}")'

        # 主指标（近12期）
        rec["main"] = dc("RPT_F10_FINANCE_MAINFINADATA", f_sec, page_size=12)
        print(f"  主指标 {len(rec['main'])} 期: "
              f"{[m.get('REPORT_DATE','')[:10] for m in rec['main']][:6]}")

        # 资产负债表 2026-09-30 与 2025-12-31
        for dt, key in [("2026-09-30", "bs_q3"), ("2025-12-31", "bs_annual")]:
            rec[key] = dc("RPT_F10_FINANCE_GBALANCE", f'{f_sec}(REPORT_DATE=\'{dt}\')', page_size=1)
            print(f"  {key}: {len(rec[key])} 条")

        # 利润表 / 现金流量表（近8期）
        rec["income"] = dc("RPT_F10_FINANCE_GINCOME", f_sec, page_size=8)
        rec["cash"] = dc("RPT_F10_FINANCE_GCASHFLOW", f_sec, page_size=8)
        print(f"  利润表 {len(rec['income'])} 期 / 现金流 {len(rec['cash'])} 期")

        # 行情
        rec["quote"] = quote(t["secid"])
        q = rec["quote"]
        print(f"  行情: {q.get('f58')} 价={q.get('f43')} 总市值={q.get('f116')} PE={q.get('f162')} PB={q.get('f167')}")

        out[t["code"]] = rec
        time.sleep(0.6)

    with open(r"c:\Users\admin\OneDrive\Desktop\stock\1\_data3.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("\n已保存 _data3.json")

    # 摘要打印：主指标关键字段
    for code, rec in out.items():
        print(f"\n--- {code} 主指标字段样例 ---")
        if rec["main"]:
            keys = [k for k in rec["main"][0].keys()]
            print(", ".join(keys[:80]))


if __name__ == "__main__":
    main()
