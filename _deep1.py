# -*- coding: utf-8 -*-
import urllib.request, urllib.parse, json, time
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
      "Referer": "https://data.eastmoney.com/"}
B1 = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

def get(url, retry=3):
    for i in range(retry):
        try:
            req = urllib.request.Request(url, headers=UA)
            return json.loads(urllib.request.urlopen(req, timeout=50).read().decode("utf-8", "ignore"))
        except Exception as e:
            if i == retry - 1:
                print("ERR", url[:120], e); return {}
            time.sleep(1)

def f10(report, code, size=10, sort="REPORT_DATE"):
    sc = code + (".SH" if code.startswith("6") else ".SZ")
    return get(B1 + "?" + urllib.parse.urlencode({"reportName": report, "columns": "ALL",
        "filter": f'(SECUCODE="{sc}")', "pageNumber": "1", "pageSize": str(size),
        "sortTypes": "-1", "sortColumns": sort, "source": "HSF10", "client": "PC"}))

TARGET = {"600019": "宝钢股份", "600111": "北方稀土", "688190": "云路股份"}

def fetch(c):
    out = {"name": TARGET[c]}
    for k, rep in [("bal", "RPT_F10_FINANCE_GBALANCE"), ("inc", "RPT_F10_FINANCE_GINCOME"),
                   ("cf", "RPT_F10_FINANCE_GCASHFLOW")]:
        r = f10(rep, c, 16)
        out[k] = ((r.get("result") or {}).get("data")) or []
    # 主营构成（探测）
    r = f10("RPT_F10_FN_MAINOP", c, 12)
    out["mainop"] = ((r.get("result") or {}).get("data")) or []
    return c, out

with ThreadPoolExecutor(max_workers=3) as ex:
    for c, o in ex.map(fetch, list(TARGET)):
        print(c, o["name"], "bal", len(o["bal"]), "inc", len(o["inc"]), "cf", len(o["cf"]), "mainop", len(o["mainop"]))
        if o["mainop"]:
            print("  MAINOP keys:", list(o["mainop"][0].keys())[:25])
            for x in o["mainop"][:3]:
                print("  ", {k: x.get(k) for k in ("REPORT_DATE","MAINOP_TYPE","ITEM_NAME","MAIN_BUSINESS_INCOME","MBI_RATIO","GROSS_RPOFIT_RATIO")})
        json.dump(o, open(f"_deep_{c}.json", "w", encoding="utf-8"), ensure_ascii=False)
print("done")
