# -*- coding: utf-8 -*-
import urllib.request, json

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
      "Referer": "https://quote.eastmoney.com/"}
codes = ["600019","000959","000825","603191","688190","600111","000831","600392","600259",
         "300748","000970","300224","600366","688077","600206","000969"]
out = {}
for c in codes:
    secid = ("1." if c.startswith("6") else "0.") + c
    url = f"https://push2.eastmoney.com/api/qt/stock/get?fltt=2&invt=2&secid={secid}&fields=f43,f57,f58,f116,f117,f162,f167,f164,f92,f60"
    r = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8","ignore"))
    out[c] = r.get("data") or {}
    print(c, out[c])
json.dump(out, open("_mag_quote.json","w",encoding="utf-8"), ensure_ascii=False)
