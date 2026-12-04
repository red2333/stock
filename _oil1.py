# -*- coding: utf-8 -*-
"""抓取中国石化/中国石油及同业财务、行情、分红数据"""
import urllib.request, urllib.parse, json, time
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
      "Referer": "https://data.eastmoney.com/"}
B1 = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

TARGET = {
    "600028": "中国石化", "601857": "中国石油", "600938": "中国海油",
    "600688": "上海石化", "000059": "华锦股份", "600346": "恒力石化",
    "002493": "荣盛石化", "600256": "广汇能源", "600968": "海油发展",
}

def get(url, retry=3):
    for i in range(retry):
        try:
            req = urllib.request.Request(url, headers=UA)
            return json.loads(urllib.request.urlopen(req, timeout=50).read().decode("utf-8", "ignore"))
        except Exception as e:
            if i == retry - 1:
                print("ERR", url[:100], e); return {}
            time.sleep(1)

def sc(c):
    return c + (".SH" if c.startswith("6") else ".SZ")

def f10(report, code, size=20, sort="REPORT_DATE", filt=None):
    f = filt or f'(SECUCODE="{sc(code)}")'
    return get(B1 + "?" + urllib.parse.urlencode({"reportName": report, "columns": "ALL",
        "filter": f, "pageNumber": "1", "pageSize": str(size),
        "sortTypes": "-1", "sortColumns": sort, "source": "HSF10", "client": "PC"}))

def dd(r):
    return ((r or {}).get("result") or {}).get("data") or []

def quote(code):
    secid = ("1." if code.startswith("6") else "0.") + code
    return get(f"https://push2.eastmoney.com/api/qt/stock/get?fltt=2&invt=2&secid={secid}"
               f"&fields=f43,f44,f45,f46,f47,f48,f57,f58,f60,f84,f85,f116,f117,f162,f164,f167,f168,f169,f170") \
        .get("data") or {}

def kline(code):
    secid = ("1." if code.startswith("6") else "0.") + code
    d = get(f"https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={secid}"
            f"&fields1=f1,f2,f3&fields2=f51,f52,f53,f54,f55,f56&klt=101&fqt=1&end=20500101&lmt=260")
    return ((d.get("data") or {}).get("klines")) or []

def div(code):
    r = get("https://datacenter-web.eastmoney.com/api/data/v1/get?" + urllib.parse.urlencode(
        {"reportName": "RPT_SHAREBONUS_DET", "columns": "ALL", "filter": f'(SECURITY_CODE="{code}")',
         "pageNumber": "1", "pageSize": "40", "sortTypes": "-1", "sortColumns": "REPORT_DATE",
         "source": "WEB", "client": "WEB"}))
    return dd(r)

def fetch(c):
    out = {"name": TARGET[c]}
    out["quote"] = quote(c)
    out["kline"] = kline(c)
    out["bal"] = dd(f10("RPT_F10_FINANCE_GBALANCE", c, 12))
    out["inc"] = dd(f10("RPT_F10_FINANCE_GINCOME", c, 24))
    out["cf"] = dd(f10("RPT_F10_FINANCE_GCASHFLOW", c, 12))
    out["main"] = dd(f10("RPT_F10_FINANCE_MAINFINADATA", c, 20))
    out["mainop"] = dd(f10("RPT_F10_FN_MAINOP", c, 30))
    out["div"] = div(c)
    return c, out

res = {}
with ThreadPoolExecutor(max_workers=4) as ex:
    for c, o in ex.map(fetch, list(TARGET)):
        res[c] = o
        print(c, o["name"], "bal", len(o["bal"]), "inc", len(o["inc"]), "cf", len(o["cf"]),
              "main", len(o["main"]), "mainop", len(o["mainop"]), "div", len(o["div"]),
              "kline", len(o["kline"]), "px", o["quote"].get("f43"))
json.dump(res, open("_oil_data.json", "w", encoding="utf-8"), ensure_ascii=False)
print("saved _oil_data.json")
