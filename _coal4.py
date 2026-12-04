# -*- coding: utf-8 -*-
import urllib.request, urllib.parse, json, time
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
      "Referer": "https://data.eastmoney.com/"}
B1 = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

def get(base, params, retry=3):
    url = base + "?" + urllib.parse.urlencode(params)
    for i in range(retry):
        try:
            req = urllib.request.Request(url, headers=UA)
            return json.loads(urllib.request.urlopen(req, timeout=45).read().decode("utf-8", "ignore"))
        except Exception as e:
            if i == retry - 1:
                return {"err": str(e)}
            time.sleep(1)

def secucode(code):
    return code + (".SH" if code.startswith("6") else ".SZ")

lst = json.load(open("_coal_list.json", encoding="utf-8"))
codes = [(x["f12"], x["f14"]) for x in lst if not x["f12"].startswith("900")]  # 排除B股

def fetch_one(item):
    code, name = item
    sc = secucode(code)
    fin = get(B1, {"reportName": "RPT_F10_FINANCE_MAINFINADATA", "columns": "ALL",
                   "filter": f'(SECUCODE="{sc}")', "pageNumber": "1", "pageSize": "16",
                   "sortTypes": "-1", "sortColumns": "REPORT_DATE", "source": "HSF10", "client": "PC"})
    org = get(B1, {"reportName": "RPT_F10_ORG_BASICINFO", "columns": "ALL",
                   "filter": f'(SECUCODE="{sc}")', "pageNumber": "1", "pageSize": "2",
                   "source": "HSF10", "client": "PC"})
    div = get("https://datacenter-web.eastmoney.com/api/data/v1/get",
              {"reportName": "RPT_SHAREBONUS_DET", "columns": "ALL",
               "filter": f'(SECURITY_CODE="{code}")', "pageNumber": "1", "pageSize": "30",
               "sortTypes": "-1", "sortColumns": "REPORT_DATE", "source": "WEB", "client": "WEB"})
    def dd(r):
        res = (r or {}).get("result") or {}
        return res.get("data") or []
    return code, name, dd(fin), dd(org), dd(div)

out = {}
with ThreadPoolExecutor(max_workers=6) as ex:
    for code, name, fin, org, div in ex.map(fetch_one, codes):
        out[code] = {"name": name, "fin": fin, "org": org, "div": div}
        print(code, name, len(fin), len(org), len(div))

json.dump(out, open("_coal_data.json", "w", encoding="utf-8"), ensure_ascii=False)
print("saved", len(out))
