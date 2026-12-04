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
            return json.loads(urllib.request.urlopen(req, timeout=45).read().decode("utf-8", "ignore"))
        except Exception as e:
            if i == retry - 1:
                return {"err": str(e)}
            time.sleep(1)

CANDS = {
    "600019": "宝钢股份", "000959": "首钢股份", "000825": "太钢不锈",
    "603191": "望变电气", "688190": "云路股份",
    "600111": "北方稀土", "000831": "中国稀土", "600392": "盛和资源",
    "600259": "广晟有色", "300748": "金力永磁", "000970": "中科三环",
    "300224": "正海磁材", "600366": "宁波韵升", "688077": "大地熊",
    "600206": "有研新材", "000969": "安泰科技",
}

def secucode(c):
    return c + (".SH" if c.startswith("6") else ".SZ")

def fetch(c):
    sc = secucode(c)
    secid = ("1." if c.startswith("6") else "0.") + c
    q = get(f"https://push2.eastmoney.com/api/qt/stock/get?fltt=2&invt=2&secid={secid}&fields=f43,f57,f58,f20,f21,f9,f23,f60,f116,f117")
    qd = (q.get("data") or {})
    fin = get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_F10_FINANCE_MAINFINADATA", "columns": "ALL",
        "filter": f'(SECUCODE="{sc}")', "pageNumber": "1", "pageSize": "16",
        "sortTypes": "-1", "sortColumns": "REPORT_DATE", "source": "HSF10", "client": "PC"}))
    org = get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_F10_ORG_BASICINFO", "columns": "ALL",
        "filter": f'(SECUCODE="{sc}")', "pageNumber": "1", "pageSize": "2", "source": "HSF10", "client": "PC"}))
    div = get("https://datacenter-web.eastmoney.com/api/data/v1/get?" + urllib.parse.urlencode(
        {"reportName": "RPT_SHAREBONUS_DET", "columns": "ALL", "filter": f'(SECURITY_CODE="{c}")',
         "pageNumber": "1", "pageSize": "30", "sortTypes": "-1", "sortColumns": "REPORT_DATE",
         "source": "WEB", "client": "WEB"}))
    dd = lambda r: ((r or {}).get("result") or {}).get("data") or []
    return c, qd, dd(fin), dd(org), dd(div)

out = {}
with ThreadPoolExecutor(max_workers=6) as ex:
    for c, qd, fin, org, div in ex.map(fetch, CANDS):
        out[c] = {"name": CANDS[c], "quote": qd, "fin": fin, "org": org, "div": div}
        print(c, CANDS[c], qd.get("f57"), qd.get("f43"), len(fin), len(org), len(div))
json.dump(out, open("_mag_data.json", "w", encoding="utf-8"), ensure_ascii=False)
print("saved", len(out))
