# -*- coding: utf-8 -*-
import urllib.request, json, time

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
      "Referer": "https://quote.eastmoney.com/"}
groups = {
 "宝钢可比": ["600019","000898","000932","000959","600808","000708"],
 "稀土可比": ["600111","000831","600392","600259","300748","600366"],
 "云路可比": ["688190","000969","300811","002056","600330","002057"],
}
names = {}
for g, lst in groups.items():
    print("\n" + g)
    vals = []
    for c in lst:
        secid = ("1." if c.startswith("6") else "0.") + c
        url = f"https://push2.eastmoney.com/api/qt/stock/get?fltt=2&invt=2&secid={secid}&fields=f43,f57,f58,f116,f164,f167,f162"
        r = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8","ignore"))
        x = r.get("data") or {}
        price = x.get("f43"); mv = x.get("f116")
        price = price if isinstance(price, (int, float)) else None
        mv = mv if isinstance(mv, (int, float)) else 0
        pe = x.get("f164"); pb = x.get("f167")
        print(f"  {c} {x.get('f58')}: 价 {price} 市值 {mv/1e8:.0f}亿 PE_TTM {pe} PB {pb}")
        vals.append((c, x.get('f58'), price, mv/1e8, pe, pb))
        time.sleep(0.2)
