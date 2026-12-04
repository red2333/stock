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
    "600118": "中国卫星", "601698": "中国卫通", "600879": "航天电子", "002025": "航天电器",
    "000901": "航天科技", "002389": "航天彩虹", "300762": "上海瀚讯", "001270": "铖昌科技",
    "688270": "臻镭科技", "688375": "国博电子", "002935": "天奥电子", "002465": "海格通信",
    "300627": "华测导航", "002151": "北斗星通", "300101": "振芯科技", "688066": "航天宏图",
    "688568": "中科星图", "300036": "超图软件", "301117": "佳缘科技", "300342": "天银机电",
    "002829": "星网宇达", "301050": "雷电微力", "688636": "智明达", "688523": "航天环宇",
    "300593": "新雷能", "688311": "盟升电子", "301517": "陕西华达", "000547": "航天发展",
    "300123": "亚光科技", "688282": "理工导航",
}

def secucode(c):
    return c + (".SH" if c.startswith("6") else ".SZ")

def fetch(c):
    sc = secucode(c)
    secid = ("1." if c.startswith("6") else "0.") + c
    q = get(f"https://push2.eastmoney.com/api/qt/stock/get?fltt=2&invt=2&secid={secid}&fields=f43,f57,f58,f60,f116,f164,f167")
    qd = (q.get("data") or {})
    fin = get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_F10_FINANCE_MAINFINADATA", "columns": "ALL",
        "filter": f'(SECUCODE="{sc}")', "pageNumber": "1", "pageSize": "18",
        "sortTypes": "-1", "sortColumns": "REPORT_DATE", "source": "HSF10", "client": "PC"}))
    org = get(B1 + "?" + urllib.parse.urlencode({"reportName": "RPT_F10_ORG_BASICINFO", "columns": "ALL",
        "filter": f'(SECUCODE="{sc}")', "pageNumber": "1", "pageSize": "2", "source": "HSF10", "client": "PC"}))
    dd = lambda r: ((r or {}).get("result") or {}).get("data") or []
    return c, qd, dd(fin), dd(org)

out = {}
with ThreadPoolExecutor(max_workers=6) as ex:
    for c, qd, fin, org in ex.map(fetch, CANDS):
        out[c] = {"name": CANDS[c], "quote": qd, "fin": fin, "org": org}
        print(c, CANDS[c], qd.get("f57"), qd.get("f43"), len(fin), len(org))
json.dump(out, open("_sat_data.json", "w", encoding="utf-8"), ensure_ascii=False)
print("saved", len(out))
